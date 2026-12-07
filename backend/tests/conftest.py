"""Pytest fixtures providing real PyMuPDF PDFs, cosine-similarity vector store, and JWT tokens."""

from datetime import datetime, timezone
import hashlib
import json
import math
import re
from typing import Any, Dict, List, Optional
import uuid

import pymupdf as fitz  # PyMuPDF
import jwt
import pytest
from fastapi.testclient import TestClient

from core.config import Settings, get_settings
from core.dependencies import (
    get_chat_service,
    get_conversation_service_readonly,
    get_document_service,
    get_vehicle_agent_service,
)
from main import app
from rag.generator import RAGGenerator
from rag.retriever import VectorRetriever
from services.chat_service import ChatService
from services.document_service import DocumentService
from services.vehicle_agent_service import VehicleAgentService


TEST_JWT_SECRET = "test-super-secret-jwt-key-for-smartdrive-ai-32bytes"


def create_test_pdf_bytes(pages_text: List[str]) -> bytes:
    """Create a real multi-page PDF document in memory using PyMuPDF."""
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        rect = fitz.Rect(50, 50, 545, 790)
        page.insert_textbox(rect, text, fontsize=11, fontname="helv")
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class DeterministicSemanticEmbedder:
    """Produces normalized 1536-dim semantic vectors using hashed token & bigram projections."""

    DIMENSIONS = 1536

    @classmethod
    def _embed_one(cls, text: str) -> List[float]:
        vec = [0.0] * cls.DIMENSIONS
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            return vec
        bigrams = [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
        for tok in tokens + bigrams:
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % cls.DIMENSIONS
            sign = 1.0 if (digest[4] % 2 == 0) else -1.0
            weight = 1.5 if tok in ("alcazar", "creta", "i20", "aura", "prestige", "signature") else 1.0
            vec[idx] += sign * weight
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        return [self._embed_one(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        return self._embed_one(query)


def cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class InMemorySupabaseStore:
    """In-memory implementation of Supabase tables, pgvector RPC, and Storage."""

    def __init__(self):
        self.profiles: Dict[str, Dict[str, Any]] = {}
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.chunks: List[Dict[str, Any]] = []
        self.storage: Dict[str, bytes] = {}
        self.conversations: Dict[str, Dict[str, Any]] = {}
        self.messages: List[Dict[str, Any]] = []


class FakeProfileRepo:
    def __init__(self, store: InMemorySupabaseStore):
        self.store = store

    def ensure_profile(self, user_id: str, email: str = "", full_name: str = "") -> None:
        if user_id not in self.store.profiles:
            self.store.profiles[user_id] = {
                "id": user_id,
                "email": email,
                "full_name": full_name,
            }


class FakeDocumentRepo:
    def __init__(self, store: InMemorySupabaseStore):
        self.store = store

    def find_duplicate(self, user_id: str, file_hash: str) -> Optional[Dict[str, Any]]:
        for doc in self.store.documents.values():
            if (
                doc["user_id"] == user_id
                and doc["file_hash"] == file_hash
                and doc["processing_status"] != "failed"
            ):
                return doc
        return None

    def create_document(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        row = {
            **payload,
            "upload_timestamp": now,
            "updated_at": now,
        }
        self.store.documents[row["id"]] = row
        return row

    def update_document(
        self, document_id: str, user_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        doc = self.store.documents.get(document_id)
        if not doc or doc["user_id"] != user_id:
            return None
        doc.update(updates)
        doc["updated_at"] = datetime.now(timezone.utc).isoformat()
        return doc

    def list_documents(
        self,
        user_id: str,
        vehicle_model: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        results = [d for d in self.store.documents.values() if d["user_id"] == user_id]
        if vehicle_model:
            results = [
                d for d in results if vehicle_model.lower() in d["vehicle_model"].lower()
            ]
        if status:
            results = [d for d in results if d["processing_status"] == status]
        if search:
            s = search.lower()
            results = [
                d
                for d in results
                if s in d["original_filename"].lower() or s in d["vehicle_model"].lower()
            ]
        return sorted(results, key=lambda d: d["upload_timestamp"], reverse=True)

    def get_document(self, document_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        doc = self.store.documents.get(document_id)
        if doc and doc["user_id"] == user_id:
            return doc
        return None

    def get_document_chunks_preview(
        self, document_id: str, user_id: str, limit: int = 20
    ) -> List[Dict[str, Any]]:
        chunks = [
            c
            for c in self.store.chunks
            if c["document_id"] == document_id and c["user_id"] == user_id
        ]
        chunks.sort(key=lambda c: c["chunk_number"])
        return chunks[:limit]

    def insert_chunks(self, chunks: List[Dict[str, Any]], batch_size: int = 50) -> int:
        for ch in chunks:
            self.store.chunks.append({"id": str(uuid.uuid4()), **ch})
        return len(chunks)

    def delete_chunks_by_document(self, document_id: str, user_id: str) -> None:
        self.store.chunks = [
            c
            for c in self.store.chunks
            if not (c["document_id"] == document_id and c["user_id"] == user_id)
        ]

    def delete_document_record(self, document_id: str, user_id: str) -> bool:
        doc = self.store.documents.get(document_id)
        if doc and doc["user_id"] == user_id:
            del self.store.documents[document_id]
            return True
        return False

    def get_user_vehicle_models(self, user_id: str) -> List[Dict[str, Any]]:
        counts: Dict[str, Dict[str, Any]] = {}
        for d in self.store.documents.values():
            if d["user_id"] == user_id and d["processing_status"] == "completed":
                m = d["vehicle_model"]
                entry = counts.setdefault(
                    m, {"vehicle_model": m, "document_count": 0, "total_chunks": 0}
                )
                entry["document_count"] += 1
                entry["total_chunks"] += d["chunk_count"]
        return sorted(counts.values(), key=lambda x: x["vehicle_model"])

    def upload_pdf_to_storage(self, storage_path: str, file_bytes: bytes) -> None:
        self.store.storage[storage_path] = file_bytes

    def download_pdf_from_storage(self, storage_path: str) -> bytes:
        return self.store.storage[storage_path]

    def delete_pdf_from_storage(self, storage_path: str) -> None:
        self.store.storage.pop(storage_path, None)


class FakeVectorSearchRepo:
    def __init__(self, store: InMemorySupabaseStore):
        self.store = store

    def match_chunks(
        self,
        user_id: str,
        query_embedding: List[float],
        match_threshold: float = 0.25,
        match_count: int = 10,
        vehicle_models: Optional[List[str]] = None,
        document_ids: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        scored: List[Dict[str, Any]] = []
        for c in self.store.chunks:
            if c["user_id"] != user_id:
                continue
            doc = self.store.documents.get(c["document_id"])
            if not doc or doc["processing_status"] != "completed":
                continue
            if vehicle_models:
                m_lower = c["vehicle_model"].lower()
                if not any(
                    fm.lower() == m_lower or fm.lower() in m_lower for fm in vehicle_models
                ):
                    continue
            if document_ids and c["document_id"] not in document_ids:
                continue

            sim = cosine_similarity(query_embedding, c["embedding"])
            if sim >= match_threshold:
                scored.append(
                    {
                        **c,
                        "original_filename": doc["original_filename"],
                        "similarity": sim,
                    }
                )
        scored.sort(key=lambda r: r["similarity"], reverse=True)
        return scored[:match_count]


class FakeConversationRepo:
    def __init__(self, store: InMemorySupabaseStore):
        self.store = store

    def create_conversation(self, user_id: str, title: str) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        row = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "title": title[:120],
            "created_at": now,
            "updated_at": now,
        }
        self.store.conversations[row["id"]] = row
        return row

    def list_conversations(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        rows = [c for c in self.store.conversations.values() if c["user_id"] == user_id]
        rows.sort(key=lambda c: c["updated_at"], reverse=True)
        return rows[:limit]

    def get_conversation(self, conversation_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        c = self.store.conversations.get(conversation_id)
        if c and c["user_id"] == user_id:
            return c
        return None

    def touch_conversation(self, conversation_id: str, user_id: str) -> None:
        c = self.get_conversation(conversation_id, user_id)
        if c:
            c["updated_at"] = datetime.now(timezone.utc).isoformat()

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        c = self.get_conversation(conversation_id, user_id)
        if not c:
            return False
        del self.store.conversations[conversation_id]
        self.store.messages = [
            m for m in self.store.messages if m["conversation_id"] != conversation_id
        ]
        return True

    def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str,
        citations: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        row = {
            "id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "user_id": user_id,
            "role": role,
            "content": content,
            "citations": citations or [],
            "metadata": metadata or {},
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self.store.messages.append(row)
        return row

    def get_messages(
        self, conversation_id: str, user_id: str, limit: int = 50
    ) -> List[Dict[str, Any]]:
        rows = [
            m
            for m in self.store.messages
            if m["conversation_id"] == conversation_id and m["user_id"] == user_id
        ]
        return rows[:limit]


class GroundedTestLLM:
    """Deterministic LLM test double that strictly inspects retrieved brochure excerpts."""

    def complete(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> str:
        last_user = messages[-1]["content"]

        # Contextualizer call
        if "Rewrite" in system_prompt or "standalone search query" in system_prompt:
            # Combine previous user topic with current question
            if "Conversation history:" in last_user and "Latest user question:" in last_user:
                parts = last_user.split("Latest user question:")
                latest = parts[1].strip()
                hist = parts[0]
                for model in ("Alcazar", "Creta", "i20", "Aura"):
                    if model.lower() in hist.lower() and model.lower() not in latest.lower():
                        return f"Hyundai {model} {latest}"
                return latest

        # Parse excerpt blocks from prompt
        excerpts = re.findall(
            r"Source Document:\s*(.+?)\nVehicle Model:\s*(.+?)\nPage Number:\s*(\d+)\n.*?Content:\n([\s\S]*?)(?=\n--- EXCERPT|\Z)",
            last_user,
            flags=re.DOTALL,
        )

        # Structured JSON tasks
        if "Return a valid JSON object" in last_user:
            if "Extract and organize all documented features" in last_user:
                items = [
                    f"{content.strip().splitlines()[0]} [{fname.strip()}, Page {pg}]"
                    for fname, _m, pg, content in excerpts[:5]
                ]
                cites = [f"{fname.strip()} (Page {pg})" for fname, _m, pg, _c in excerpts[:5]]
                return json.dumps(
                    {
                        "summary": f"Features extracted from {len(excerpts)} brochure excerpts.",
                        "feature_groups": [
                            {"category": "Documented Features", "items": items, "citations": cites}
                        ],
                        "unavailable_categories": ["On-road Pricing"],
                    }
                )

            if "Compare the two Hyundai variants" in last_user:
                return json.dumps(
                    {
                        "summary": "Variant comparison grounded strictly in uploaded brochure matrix.",
                        "rows": [
                            {
                                "category": "Comfort & Convenience",
                                "specification": "Ventilated Front Seats",
                                "vehicle_a_value": "Not available in Prestige",
                                "vehicle_b_value": "Available in Signature",
                                "is_different": True,
                                "citations_a": [f"{excerpts[0][0]} (Page {excerpts[0][2]})"] if excerpts else [],
                                "citations_b": [f"{excerpts[0][0]} (Page {excerpts[0][2]})"] if excerpts else [],
                            }
                        ],
                        "variant_details": {
                            "common_features": [
                                f"6 Airbags and ESC standard [{excerpts[0][0]}, Page {excerpts[0][2]}]"
                            ]
                            if excerpts
                            else [],
                            "unique_to_a": ["Standard Prestige trim package"],
                            "unique_to_b": ["Bose 8-speaker audio and Ventilated seats"],
                            "engine_transmission_differences": [
                                "Both offer 1.5L Turbo GDi Petrol and 1.5L U2 CRDi Diesel options."
                            ],
                            "safety_differences": ["Signature adds 360-degree Surround View Monitor."],
                            "comfort_tech_differences": ["Signature adds 2nd-row wireless charger."],
                        },
                    }
                )

            if "Compare the two Hyundai vehicles" in last_user:
                models_found = {m.strip(): (fn.strip(), pg, txt.strip()) for fn, m, pg, txt in excerpts}
                model_names = list(models_found.keys())
                a_txt = models_found.get(model_names[0], ("", "1", "Not available in uploaded documents."))
                b_txt = (
                    models_found.get(model_names[1], ("", "1", "Not available in uploaded documents."))
                    if len(model_names) > 1
                    else ("", "1", "Not available in uploaded documents.")
                )
                return json.dumps(
                    {
                        "summary": f"Comparison grounded in uploaded brochures ({', '.join(model_names)}).",
                        "rows": [
                            {
                                "category": "Seating",
                                "specification": "Seating Configuration",
                                "vehicle_a_value": a_txt[2][:120],
                                "vehicle_b_value": b_txt[2][:120] if len(model_names) > 1 else "Not available in uploaded documents.",
                                "is_different": True,
                                "citations_a": [f"{a_txt[0]} (Page {a_txt[1]})"] if a_txt[0] else [],
                                "citations_b": [f"{b_txt[0]} (Page {b_txt[1]})"] if b_txt[0] else [],
                            }
                        ],
                    }
                )

            if "Analyze the customer's requirements and recommend" in last_user:
                has_alcazar = any("alcazar" in m.lower() for _, m, _, _ in excerpts)
                rec = "Hyundai Alcazar" if has_alcazar else (excerpts[0][1].strip() if excerpts else "Insufficient brochure evidence")
                cite_str = f"[{excerpts[0][0].strip()}, Page {excerpts[0][2]}]" if excerpts else ""
                return json.dumps(
                    {
                        "customer_requirement_summary": "Family vehicle requiring higher seating capacity and safety.",
                        "recommended_vehicle": rec,
                        "alternative_vehicle": "Hyundai Creta" if any("creta" in m.lower() for _, m, _, _ in excerpts) else None,
                        "supporting_evidence": [f"{rec} offers 6 and 7 seater configurations {cite_str}"],
                        "advantages": [f"3-row seating for families and 6 airbags standard {cite_str}"],
                        "limitations": ["Exact on-road price is not available in uploaded brochures."],
                        "unavailable_information": ["Exact ex-showroom / on-road pricing"],
                        "detailed_rationale": f"Based on uploaded brochures, {rec} matches multi-passenger family seating requirements {cite_str}.",
                    }
                )

        # Standard Chat RAG answer grounded strictly in retrieved excerpts
        if not excerpts:
            return "The uploaded brochures do not provide enough information to answer this question."

        cited_lines = []
        for fname, model, pg, content in excerpts[:4]:
            snippet = " ".join(content.strip().splitlines()[:2])
            cited_lines.append(f"- **{model}**: {snippet} [Document: {fname.strip()}, Page {pg}]")
        return "Based on the uploaded Hyundai brochures:\n\n" + "\n".join(cited_lines)


def make_jwt(user_id: str, email: str = "consultant@cyepro.com", expired: bool = False) -> str:
    now = int(datetime.now(timezone.utc).timestamp())
    exp = now - 3600 if expired else now + 3600
    return jwt.encode(
        {"sub": user_id, "email": email, "role": "authenticated", "exp": exp},
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


@pytest.fixture()
def test_env():
    store = InMemorySupabaseStore()
    embedder = DeterministicSemanticEmbedder()
    llm = GroundedTestLLM()
    settings = Settings(
        SUPABASE_JWT_SECRET=TEST_JWT_SECRET,
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SERVICE_ROLE_KEY="test-service-role",
        GEMINI_API_KEY="test-gemini-free-tier-key",
        GEMINI_MODEL="gemini-3.8-flash",
        GEMINI_EMBEDDING_MODEL="gemini-embedding-001",
        GEMINI_EMBEDDING_DIMENSIONS=1536,
        RAG_MATCH_THRESHOLD=0.12,
        RAG_TOP_K=10,
    )

    doc_repo = FakeDocumentRepo(store)
    profile_repo = FakeProfileRepo(store)
    vector_repo = FakeVectorSearchRepo(store)
    conv_repo = FakeConversationRepo(store)

    retriever = VectorRetriever(
        vector_repo=vector_repo,
        embedder=embedder,
        default_threshold=settings.RAG_MATCH_THRESHOLD,
        default_top_k=settings.RAG_TOP_K,
    )
    generator = RAGGenerator(llm=llm)

    doc_service = DocumentService(
        doc_repo=doc_repo,
        profile_repo=profile_repo,
        embedder=embedder,
        settings=settings,
    )
    chat_service = ChatService(
        conv_repo=conv_repo,
        doc_repo=doc_repo,
        profile_repo=profile_repo,
        retriever=retriever,
        generator=generator,
    )
    vehicle_service = VehicleAgentService(
        doc_repo=doc_repo,
        retriever=retriever,
        generator=generator,
    )

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_document_service] = lambda: doc_service
    app.dependency_overrides[get_chat_service] = lambda: chat_service
    app.dependency_overrides[get_conversation_service_readonly] = lambda: chat_service
    app.dependency_overrides[get_vehicle_agent_service] = lambda: vehicle_service

    with TestClient(app) as client:
        yield client, store, settings

    app.dependency_overrides.clear()
