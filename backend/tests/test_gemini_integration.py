"""Tests verifying Google Gemini free-tier SDK integration, 1536-dim embeddings, 429 handling, and re-indexing."""

import math
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from google.genai.errors import APIError
import pytest

from core.errors import GeminiRateLimitError
from rag.embedder import GeminiEmbedder
from rag.generator import GeminiClient
from tests.conftest import create_test_pdf_bytes, make_jwt


def test_gemini_embedder_produces_normalized_1536_dim_vectors():
    mock_client = MagicMock()
    raw_vec = [float((i % 7) + 1) for i in range(1536)]
    mock_client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=raw_vec)]
    )

    with patch("rag.embedder.genai.Client", return_value=mock_client):
        embedder = GeminiEmbedder(
            api_key="test-gemini-key",
            model="gemini-embedding-001",
            dimensions=1536,
        )
        doc_vecs = embedder.embed_texts(["Hyundai Alcazar 1.5L Turbo GDi engine"])
        query_vec = embedder.embed_query("Alcazar engine specs")

    assert len(doc_vecs) == 1
    assert len(doc_vecs[0]) == 1536
    assert len(query_vec) == 1536

    # Verify L2 normalization (~1.0)
    norm = math.sqrt(sum(v * v for v in doc_vecs[0]))
    assert abs(norm - 1.0) < 1e-6

    # Verify exact model & dimensionality config passed for document vs query
    calls = mock_client.models.embed_content.call_args_list
    assert calls[0].kwargs["model"] == "gemini-embedding-001"
    assert calls[0].kwargs["config"].output_dimensionality == 1536
    assert calls[0].kwargs["config"].task_type == "RETRIEVAL_DOCUMENT"

    assert calls[1].kwargs["model"] == "gemini-embedding-001"
    assert calls[1].kwargs["config"].output_dimensionality == 1536
    assert calls[1].kwargs["config"].task_type == "RETRIEVAL_QUERY"


def test_gemini_client_calls_flash_model_with_history_and_system_prompt():
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text="Hyundai Alcazar offers 6 and 7 seating options [Document: alcazar.pdf, Page 1]."
    )

    with patch("rag.generator.genai.Client", return_value=mock_client):
        client = GeminiClient(api_key="test-gemini-key", model="gemini-3.8-flash")
        output = client.complete(
            system_prompt="You are a Hyundai automotive consultant.",
            messages=[
                {"role": "user", "content": "Tell me about Alcazar"},
                {"role": "assistant", "content": "Alcazar is a 3-row SUV."},
                {"role": "user", "content": "What seating options does it have?"},
            ],
            temperature=0.1,
        )

    assert "alcazar.pdf" in output
    call_kwargs = mock_client.models.generate_content.call_args.kwargs
    assert call_kwargs["model"] == "gemini-3.8-flash"
    assert call_kwargs["config"].system_instruction == "You are a Hyundai automotive consultant."
    roles = [c.role for c in call_kwargs["contents"]]
    assert roles == ["user", "model", "user"]


def test_gemini_free_tier_429_rate_limit_handled_gracefully(test_env):
    client, _store, _settings = test_env
    token = make_jwt("rate-limit-user")
    headers = {"Authorization": f"Bearer {token}"}

    # Direct embedder 429 translation
    mock_genai = MagicMock()
    mock_genai.models.embed_content.side_effect = APIError(
        429, {"error": {"message": "RESOURCE_EXHAUSTED: Quota exceeded for free tier"}}
    )
    with patch("rag.embedder.genai.Client", return_value=mock_genai):
        embedder = GeminiEmbedder(api_key="test-key")
        with pytest.raises(GeminiRateLimitError, match="free-tier rate limit"):
            embedder.embed_query("Alcazar features")

    # Direct generator 429 translation -> HTTP 429 from FastAPI endpoint
    pdf = create_test_pdf_bytes(["Hyundai Alcazar: 6-seater and 7-seater SUV with 6 airbags."])
    up = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Alcazar"},
        files={"file": ("alcazar.pdf", pdf, "application/pdf")},
    )
    assert up.status_code == 201

    mock_gen_client = MagicMock()
    mock_gen_client.models.generate_content.side_effect = APIError(
        429, {"error": {"message": "RESOURCE_EXHAUSTED: Rate limit exceeded"}}
    )
    with patch("rag.generator.genai.Client", return_value=mock_gen_client):
        from core.dependencies import get_chat_service, get_vehicle_agent_service
        from services.chat_service import ChatService
        from services.vehicle_agent_service import VehicleAgentService
        from rag.generator import RAGGenerator
        from main import app

        gemini_llm = GeminiClient(api_key="test-key", model="gemini-3.8-flash")
        orig_chat = app.dependency_overrides[get_chat_service]()
        orig_agent = app.dependency_overrides[get_vehicle_agent_service]()

        app.dependency_overrides[get_chat_service] = lambda: ChatService(
            conv_repo=orig_chat.conv_repo,
            doc_repo=orig_chat.doc_repo,
            profile_repo=orig_chat.profile_repo,
            retriever=orig_chat.retriever,
            generator=RAGGenerator(llm=gemini_llm),
        )
        app.dependency_overrides[get_vehicle_agent_service] = lambda: VehicleAgentService(
            doc_repo=orig_agent.doc_repo,
            retriever=orig_agent.retriever,
            generator=RAGGenerator(llm=gemini_llm),
        )

        chat_429 = client.post(
            "/api/chat",
            headers=headers,
            json={"message": "List Alcazar features"},
        )
        assert chat_429.status_code == 429
        assert "free-tier" in chat_429.json()["detail"].lower()

        compare_429 = client.post(
            "/api/vehicles/compare",
            headers=headers,
            json={
                "comparison_type": "models",
                "vehicle_a": "Hyundai Alcazar",
                "vehicle_b": "Hyundai Creta",
            },
        )
        assert compare_429.status_code == 429
        assert "free-tier" in compare_429.json()["detail"].lower()


def test_safe_document_reindexing_procedure(test_env):
    client, _store, _settings = test_env
    token = make_jwt("reindex-user")
    headers = {"Authorization": f"Bearer {token}"}

    pdf = create_test_pdf_bytes(["Hyundai Creta: 1.5L Turbo GDi Petrol and panoramic sunroof."])
    up = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Creta"},
        files={"file": ("creta.pdf", pdf, "application/pdf")},
    )
    assert up.status_code == 201
    doc_id = up.json()["id"]

    reindex = client.post("/api/documents/reindex", headers=headers)
    assert reindex.status_code == 200
    body = reindex.json()
    assert body["embedding_model"] == "gemini-embedding-001"
    assert body["embedding_dimensions"] == 1536
    assert body["reindexed_count"] == 1
    assert body["failed_count"] == 0
    assert doc_id in body["document_ids"]

    detail = client.get(f"/api/documents/{doc_id}", headers=headers)
    assert detail.status_code == 200
    chunk_meta = detail.json()["chunks_preview"][0]["metadata"]
    assert chunk_meta["embedding_model"] == "gemini-embedding-001"
    assert chunk_meta["embedding_dimensions"] == 1536
