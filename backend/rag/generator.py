"""Answer generation and structured analysis via Google Gemini free-tier API."""

import json
import re
from typing import Any, Dict, List, Optional, Protocol
from google import genai
from google.genai import types
from google.genai.errors import APIError

from core.config import Settings, get_settings
from core.errors import GeminiConfigurationError, GeminiRateLimitError, raise_for_gemini_api_error
from core.logging import logger
from rag.prompts import (
    CHAT_GROUNDING_INSTRUCTIONS,
    QUERY_CONTEXTUALIZE_PROMPT,
    RAG_SYSTEM_PROMPT,
)
from rag.retriever import RetrievedChunk, format_chunks_for_prompt


class LLMProvider(Protocol):
    def complete(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> str:
        ...


class GeminiClient:
    """Wrapper around Google GenAI SDK targeting free-tier Gemini Flash models."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.8-flash",
        default_max_tokens: int = 2048,
    ):
        if not api_key:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is not configured. Add GEMINI_API_KEY in backend/.env."
            )
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.default_max_tokens = default_max_tokens

    def complete(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 0,
    ) -> str:
        contents = [
            types.Content(
                role="model" if m.get("role") == "assistant" else "user",
                parts=[types.Part.from_text(text=str(m.get("content", "")))],
            )
            for m in messages
            if m.get("content")
        ]
        if not contents:
            return ""

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                    max_output_tokens=max_tokens or self.default_max_tokens,
                ),
            )
        except APIError as exc:
            raise_for_gemini_api_error(exc, operation="answer generation")

        text = getattr(response, "text", None)
        if text:
            return text.strip()

        # Fallback extraction from candidate parts if .text is empty
        parts: List[str] = []
        for candidate in getattr(response, "candidates", None) or []:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", None) or []:
                part_text = getattr(part, "text", None)
                if part_text:
                    parts.append(part_text)
        return "\n".join(parts).strip()


def get_llm_client(settings: Optional[Settings] = None) -> LLMProvider:
    cfg = settings or get_settings()
    return GeminiClient(
        api_key=cfg.GEMINI_API_KEY,
        model=cfg.GEMINI_MODEL,
        default_max_tokens=cfg.GEMINI_MAX_TOKENS,
    )


def parse_json_response(raw_text: str) -> Dict[str, Any]:
    """Extract and parse a JSON object from an LLM response."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError as exc:
            logger.warning("Failed to parse JSON from Gemini output: %s", exc)

    raise ValueError("Gemini response did not contain a valid JSON object.")


class RAGGenerator:
    """Generates strictly grounded Hyundai consultant answers and structured analyses."""

    INSUFFICIENT_EVIDENCE_MESSAGE = (
        "The uploaded Hyundai brochures do not contain enough supporting information "
        "to answer this request accurately. Please upload the relevant vehicle brochure PDF "
        "or verify that the document finished processing."
    )

    def __init__(self, llm: LLMProvider):
        self.llm = llm

    def contextualize_query(
        self, latest_question: str, history: List[Dict[str, str]]
    ) -> str:
        """Rewrite follow-up queries using recent conversation history for better vector retrieval."""
        if not history:
            return latest_question
        recent = history[-6:]
        formatted_history = "\n".join(
            f"{m['role'].capitalize()}: {m['content'][:500]}" for m in recent
        )
        prompt = (
            f"Conversation history:\n{formatted_history}\n\n"
            f"Latest user question: {latest_question}"
        )
        try:
            rewritten = self.llm.complete(
                system_prompt=QUERY_CONTEXTUALIZE_PROMPT,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=150,
            )
            return rewritten.strip() or latest_question
        except GeminiRateLimitError:
            raise
        except Exception as exc:
            logger.warning("Query contextualization skipped due to error: %s", exc)
            return latest_question

    def generate_chat_answer(
        self,
        question: str,
        chunks: List[RetrievedChunk],
        history: Optional[List[Dict[str, str]]] = None,
    ) -> tuple[str, bool]:
        """Generate a grounded conversational answer and return (answer_text, has_evidence)."""
        if not chunks:
            return self.INSUFFICIENT_EVIDENCE_MESSAGE, False

        context_block = format_chunks_for_prompt(chunks)
        messages: List[Dict[str, str]] = []

        if history:
            for item in history[-8:]:
                role = item.get("role")
                content = item.get("content", "")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content})

        user_prompt = (
            f"RETRIEVED BROCHURE EXCERPTS:\n{context_block}\n\n"
            f"CUSTOMER QUESTION:\n{question}\n\n"
            "Answer strictly using the retrieved brochure excerpts above and cite "
            "[Document: <filename>, Page <page_number>] for specifications and features."
        )
        messages.append({"role": "user", "content": user_prompt})

        system = f"{RAG_SYSTEM_PROMPT}\n\n{CHAT_GROUNDING_INSTRUCTIONS}"
        answer = self.llm.complete(system_prompt=system, messages=messages, temperature=0.1)
        return answer, True

    def generate_structured_task(
        self,
        task_instructions: str,
        user_request_summary: str,
        chunks: List[RetrievedChunk],
    ) -> Dict[str, Any]:
        """Run a structured JSON extraction/comparison/recommendation task grounded in chunks."""
        context_block = format_chunks_for_prompt(chunks)
        prompt = (
            f"{task_instructions}\n\n"
            f"REQUEST CONTEXT:\n{user_request_summary}\n\n"
            f"RETRIEVED BROCHURE EXCERPTS:\n{context_block}"
        )
        raw = self.llm.complete(
            system_prompt=RAG_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
        )
        return parse_json_response(raw)
