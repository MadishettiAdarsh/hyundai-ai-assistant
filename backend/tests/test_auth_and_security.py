"""Tests for JWT authentication, protected endpoints, and cross-user isolation."""

from tests.conftest import create_test_pdf_bytes, make_jwt


def test_health_endpoint_does_not_leak_secrets(test_env):
    client, _store, settings = test_env
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["tier"] == "free-tier-only"
    assert body["models"]["generation_model"] == "gemini-3.8-flash"
    assert body["models"]["embedding_model"] == "gemini-embedding-001"
    assert body["models"]["embedding_dimensions"] == 1536
    assert body["integrations"]["supabase_configured"] is True
    assert body["integrations"]["gemini_configured"] is True
    assert body["integrations"]["gemini_embeddings_configured"] is True
    raw = str(body)
    assert settings.GEMINI_API_KEY not in raw
    assert settings.SUPABASE_JWT_SECRET not in raw


def test_protected_endpoints_reject_missing_and_invalid_tokens(test_env):
    client, _store, _settings = test_env

    endpoints = [
        ("GET", "/api/documents"),
        ("POST", "/api/chat"),
        ("GET", "/api/conversations"),
        ("POST", "/api/vehicles/features"),
        ("POST", "/api/vehicles/compare"),
        ("POST", "/api/vehicles/recommend"),
    ]

    for method, url in endpoints:
        res_no_auth = client.request(method, url)
        assert res_no_auth.status_code == 401, f"Expected 401 on {method} {url} without token"

        res_bad_auth = client.request(
            method, url, headers={"Authorization": "Bearer invalid.jwt.token"}
        )
        assert res_bad_auth.status_code == 401, f"Expected 401 on {method} {url} with bad token"

    expired_token = make_jwt("user-1", expired=True)
    res_expired = client.get(
        "/api/documents", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert res_expired.status_code == 401


def test_cross_user_isolation_for_documents_and_conversations(test_env):
    client, _store, _settings = test_env
    user_a_token = make_jwt("user-a", "a@cyepro.com")
    user_b_token = make_jwt("user-b", "b@cyepro.com")

    pdf = create_test_pdf_bytes(
        ["Hyundai Alcazar Page 1: 6-seater and 7-seater SUV with 1.5L Turbo GDi engine."]
    )
    upload_res = client.post(
        "/api/documents/upload",
        headers={"Authorization": f"Bearer {user_a_token}"},
        data={"vehicle_model": "Hyundai Alcazar"},
        files={"file": ("alcazar.pdf", pdf, "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc_id = upload_res.json()["id"]

    # User B cannot see or delete User A's document
    list_b = client.get("/api/documents", headers={"Authorization": f"Bearer {user_b_token}"})
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0

    detail_b = client.get(
        f"/api/documents/{doc_id}", headers={"Authorization": f"Bearer {user_b_token}"}
    )
    assert detail_b.status_code == 404

    delete_b = client.delete(
        f"/api/documents/{doc_id}", headers={"Authorization": f"Bearer {user_b_token}"}
    )
    assert delete_b.status_code == 404

    # User A creates a conversation; User B cannot access it or query User A's vectors
    chat_a = client.post(
        "/api/chat",
        headers={"Authorization": f"Bearer {user_a_token}"},
        json={"message": "What engine does Hyundai Alcazar have?"},
    )
    assert chat_a.status_code == 200
    conv_id = chat_a.json()["conversation_id"]

    conv_b = client.get(
        f"/api/conversations/{conv_id}",
        headers={"Authorization": f"Bearer {user_b_token}"},
    )
    assert conv_b.status_code == 404

    chat_b = client.post(
        "/api/chat",
        headers={"Authorization": f"Bearer {user_b_token}"},
        json={"message": "What engine does Hyundai Alcazar have?"},
    )
    assert chat_b.status_code == 200
    assert chat_b.json()["has_sufficient_evidence"] is False
    assert chat_b.json()["citations"] == []
