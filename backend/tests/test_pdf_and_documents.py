"""Tests for PDF upload, validation, PyMuPDF extraction, chunking, duplicates, and deletion."""

import pymupdf as fitz
from tests.conftest import create_test_pdf_bytes, make_jwt


def test_pdf_upload_extraction_page_preservation_and_deletion(test_env):
    client, store, _settings = test_env
    token = make_jwt("user-1")
    headers = {"Authorization": f"Bearer {token}"}

    pdf_bytes = create_test_pdf_bytes(
        [
            "Page 1 Overview: Hyundai Alcazar bold SUV with 6 and 7 seating options.",
            "Page 2 Engine: 1.5L Turbo GDi Petrol producing 160 PS and 253 Nm torque.",
            "Page 3 Safety: 6 Airbags, ESC, VSM, Hill-Start Assist, and Level 2 ADAS.",
        ]
    )

    res = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Alcazar"},
        files={"file": ("hyundai_alcazar_brochure.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 201
    doc = res.json()
    assert doc["processing_status"] == "completed"
    assert doc["page_count"] == 3
    assert doc["chunk_count"] >= 3
    assert doc["vehicle_model"] == "Hyundai Alcazar"
    assert doc["storage_path"] in store.storage

    # Verify page numbers preserved accurately in chunks
    detail = client.get(f"/api/documents/{doc['id']}", headers=headers)
    assert detail.status_code == 200
    chunks = detail.json()["chunks_preview"]
    page_nums = {c["page_number"] for c in chunks}
    assert page_nums == {1, 2, 3}
    assert any("160 PS" in c["content"] and c["page_number"] == 2 for c in chunks)
    assert any("Level 2 ADAS" in c["content"] and c["page_number"] == 3 for c in chunks)

    # Duplicate upload should return 409 Conflict
    dup_res = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Alcazar"},
        files={"file": ("hyundai_alcazar_duplicate.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup_res.status_code == 409

    # Search and filter
    filtered = client.get(
        "/api/documents",
        headers=headers,
        params={"vehicle_model": "Alcazar", "status": "completed", "search": "alcazar"},
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1

    # Delete document & verify cleanup of storage and vectors
    del_res = client.delete(f"/api/documents/{doc['id']}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True
    assert doc["storage_path"] not in store.storage
    assert len([c for c in store.chunks if c["document_id"] == doc["id"]]) == 0


def test_invalid_file_rejection_and_empty_pdf_failure(test_env):
    client, _store, _settings = test_env
    token = make_jwt("user-1")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Wrong file extension
    res_txt = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Creta"},
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert res_txt.status_code == 400

    # 2. Fake .pdf without %PDF- magic bytes
    res_fake = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Creta"},
        files={"file": ("fake.pdf", b"<html>not a real pdf</html>", "application/pdf")},
    )
    assert res_fake.status_code == 400

    # 3. Empty file
    res_empty = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Creta"},
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert res_empty.status_code == 400

    # 4. Valid PDF with zero extractable text -> marked failed with clear error message
    blank_doc = fitz.open()
    blank_doc.new_page()
    blank_bytes = blank_doc.tobytes()
    blank_doc.close()

    res_blank = client.post(
        "/api/documents/upload",
        headers=headers,
        data={"vehicle_model": "Hyundai Creta"},
        files={"file": ("scanned_blank.pdf", blank_bytes, "application/pdf")},
    )
    assert res_blank.status_code == 201
    body = res_blank.json()
    assert body["processing_status"] == "failed"
    assert "No extractable text" in body["error_message"]
