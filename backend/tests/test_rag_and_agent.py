"""End-to-end RAG, citation grounding, follow-up, and automotive agent tests."""

from tests.conftest import create_test_pdf_bytes, make_jwt


def _seed_hyundai_brochures(client, headers):
    alcazar_pdf = create_test_pdf_bytes(
        [
            "Hyundai Alcazar Overview: Premium 6-seater (with captain seats) and 7-seater family SUV. Panoramic sunroof and dual-zone automatic climate control.",
            "Hyundai Alcazar Engine Specifications: 1.5L Turbo GDi Petrol (160 PS, 253 Nm, 6-speed MT / 7-speed DCT) and 1.5L U2 CRDi Diesel (116 PS, 250 Nm, 6-speed MT / 6-speed AT).",
            "Hyundai Alcazar Variants: Prestige variant includes 6 airbags, ESC, 10.25-inch touchscreen, LED headlamps. Signature variant adds ventilated front seats, Bose 8-speaker audio, 360-degree Surround View Monitor, Level 2 ADAS, and 2nd-row wireless charger.",
        ]
    )
    creta_pdf = create_test_pdf_bytes(
        [
            "Hyundai Creta Overview: 5-seater mid-size SUV featuring voice-enabled panoramic sunroof, ventilated front seats, and dual-zone climate control.",
            "Hyundai Creta Engine & Safety: 1.5L MPi Petrol (115 PS), 1.5L Turbo GDi Petrol (160 PS), and 1.5L U2 CRDi Diesel (116 PS). Equipped with 6 airbags standard, ESC, and Hyundai SmartSense Level 2 ADAS.",
        ]
    )
    i20_pdf = create_test_pdf_bytes(
        [
            "Hyundai i20 Overview: Sporty 5-seater premium hatchback with 1.2L Kappa Petrol engine (83 PS MT / 88 PS IVT), 10.25-inch HD touchscreen, Bose 7-speaker sound system, and electric sunroof.",
            "Hyundai i20 Safety: 6 airbags standard, Electronic Stability Control (ESC), Vehicle Stability Management, and Hill-Start Assist Control.",
        ]
    )
    aura_pdf = create_test_pdf_bytes(
        [
            "Hyundai Aura Overview: Stylish 5-seater compact sedan with 1.2L Kappa Petrol (83 PS, 5-speed MT / AMT) and Hy-CNG Duo factory-fitted CNG option, offering spacious 402-litre boot space.",
            "Hyundai Aura Safety & Comfort: 6 airbags standard, footwell lighting, rear AC vents, wireless phone charger, and 8-inch touchscreen display audio.",
        ]
    )

    uploads = [
        ("Hyundai Alcazar", "alcazar_brochure.pdf", alcazar_pdf),
        ("Hyundai Creta", "creta_brochure.pdf", creta_pdf),
        ("Hyundai i20", "i20_brochure.pdf", i20_pdf),
        ("Hyundai Aura", "aura_brochure.pdf", aura_pdf),
    ]
    for model, fname, data in uploads:
        res = client.post(
            "/api/documents/upload",
            headers=headers,
            data={"vehicle_model": model},
            files={"file": (fname, data, "application/pdf")},
        )
        assert res.status_code == 201
        assert res.json()["processing_status"] == "completed"


def test_seven_assessment_questions_and_followups(test_env):
    client, _store, _settings = test_env
    token = make_jwt("consultant-1")
    headers = {"Authorization": f"Bearer {token}"}

    _seed_hyundai_brochures(client, headers)

    # 1. List all features of Hyundai Alcazar
    q1 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "List all features of Hyundai Alcazar."},
    )
    assert q1.status_code == 200
    b1 = q1.json()
    assert b1["has_sufficient_evidence"] is True
    assert len(b1["citations"]) >= 1
    assert any(c["filename"] == "alcazar_brochure.pdf" for c in b1["citations"])
    assert "alcazar_brochure.pdf" in b1["assistant_message"]["content"]

    # Follow-up question in the same conversation
    conv_id = b1["conversation_id"]
    followup = client.post(
        "/api/chat",
        headers=headers,
        json={"conversation_id": conv_id, "message": "What about its ADAS and safety features?"},
    )
    assert followup.status_code == 200
    assert followup.json()["has_sufficient_evidence"] is True
    assert any(
        "ADAS" in c["excerpt"] or "6 airbags" in c["excerpt"]
        for c in followup.json()["citations"]
    )

    # Verify conversation history persisted both turns (4 messages total)
    hist = client.get(f"/api/conversations/{conv_id}", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["messages"]) == 4

    # 2. Compare Hyundai Alcazar and Hyundai Creta
    q2 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Compare Hyundai Alcazar and Hyundai Creta."},
    )
    assert q2.status_code == 200
    cited_models_q2 = {c["vehicle_model"] for c in q2.json()["citations"]}
    assert "Hyundai Alcazar" in cited_models_q2
    assert "Hyundai Creta" in cited_models_q2

    # 3. Compare the available Hyundai Alcazar variants
    q3 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Compare the available Hyundai Alcazar variants Prestige and Signature."},
    )
    assert q3.status_code == 200
    assert any(
        "Prestige" in c["excerpt"] or "Signature" in c["excerpt"]
        for c in q3.json()["citations"]
    )

    # 4. Should I choose Hyundai i20 or Hyundai Aura?
    q4 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Should I choose Hyundai i20 or Hyundai Aura?"},
    )
    assert q4.status_code == 200
    cited_models_q4 = {c["vehicle_model"] for c in q4.json()["citations"]}
    assert "Hyundai i20" in cited_models_q4
    assert "Hyundai Aura" in cited_models_q4

    # 5. What are the engine specifications of Hyundai Alcazar?
    q5 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "What are the engine specifications of Hyundai Alcazar?"},
    )
    assert q5.status_code == 200
    assert any("1.5L Turbo" in c["excerpt"] for c in q5.json()["citations"])
    assert any(c["page_number"] == 2 for c in q5.json()["citations"])

    # 6. Which vehicle is suitable for a family requiring more seating capacity?
    q6 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "Which vehicle is suitable for a family requiring more seating capacity?"},
    )
    assert q6.status_code == 200
    assert any(
        "6-seater" in c["excerpt"] or "7-seater" in c["excerpt"]
        for c in q6.json()["citations"]
    )

    # 7. What information is missing / unrelated unsupported question
    q7 = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "What is the NASA Mars rover nuclear battery voltage?"},
    )
    assert q7.status_code == 200
    assert q7.json()["has_sufficient_evidence"] is False
    assert "do not contain enough supporting information" in q7.json()["assistant_message"]["content"]


def test_vehicle_agent_endpoints_features_compare_recommend(test_env):
    client, _store, _settings = test_env
    token = make_jwt("consultant-2")
    headers = {"Authorization": f"Bearer {token}"}

    _seed_hyundai_brochures(client, headers)

    # Features endpoint
    feat_res = client.post(
        "/api/vehicles/features",
        headers=headers,
        json={"vehicle_model": "Hyundai Alcazar"},
    )
    assert feat_res.status_code == 200
    feat_body = feat_res.json()
    assert feat_body["has_sufficient_evidence"] is True
    assert len(feat_body["feature_groups"]) >= 1
    assert len(feat_body["citations"]) >= 1

    # Model Comparison endpoint (Alcazar vs Creta)
    cmp_models = client.post(
        "/api/vehicles/compare",
        headers=headers,
        json={
            "comparison_type": "models",
            "vehicle_a": "Hyundai Alcazar",
            "vehicle_b": "Hyundai Creta",
        },
    )
    assert cmp_models.status_code == 200
    cmp_body = cmp_models.json()
    assert cmp_body["has_sufficient_evidence"] is True
    assert len(cmp_body["rows"]) >= 1
    cited_models = {c["vehicle_model"] for c in cmp_body["citations"]}
    assert {"Hyundai Alcazar", "Hyundai Creta"}.issubset(cited_models)

    # Variant Comparison endpoint (Alcazar Prestige vs Signature)
    cmp_vars = client.post(
        "/api/vehicles/compare",
        headers=headers,
        json={
            "comparison_type": "variants",
            "vehicle_a": "Hyundai Alcazar",
            "vehicle_b": "Hyundai Alcazar",
            "variant_a": "Prestige",
            "variant_b": "Signature",
        },
    )
    assert cmp_vars.status_code == 200
    var_body = cmp_vars.json()
    assert var_body["has_sufficient_evidence"] is True
    assert var_body["variant_details"] is not None
    assert len(var_body["variant_details"]["common_features"]) >= 1
    assert len(var_body["variant_details"]["unique_to_b"]) >= 1

    # Recommendation endpoint
    rec_res = client.post(
        "/api/vehicles/recommend",
        headers=headers,
        json={
            "budget": "20 Lakhs",
            "family_members": 6,
            "seating_requirement": "6/7-seater",
            "daily_driving": "30 km city",
            "highway_usage": "Frequent family road trips",
            "comfort_priorities": ["Panoramic Sunroof", "Captain Seats"],
            "safety_priorities": ["6 Airbags", "ADAS"],
            "technology_preferences": ["Bose Audio"],
            "performance_expectations": "Turbo Petrol",
        },
    )
    assert rec_res.status_code == 200
    rec_body = rec_res.json()
    assert rec_body["has_sufficient_evidence"] is True
    assert rec_body["recommended_vehicle"] == "Hyundai Alcazar"
    assert len(rec_body["supporting_evidence"]) >= 1
    assert len(rec_body["advantages"]) >= 1
    assert len(rec_body["limitations"]) >= 1
    assert len(rec_body["citations"]) >= 1


def test_conversation_deletion_and_missing_info_query(test_env):
    client, _store, _settings = test_env
    token = make_jwt("consultant-3")
    headers = {"Authorization": f"Bearer {token}"}

    _seed_hyundai_brochures(client, headers)

    # Question about missing info (e.g., exact price/mileage not in brochures)
    chat_res = client.post(
        "/api/chat",
        headers=headers,
        json={"message": "What information is missing from the uploaded brochures such as ex-showroom pricing?"},
    )
    assert chat_res.status_code == 200
    conv_id = chat_res.json()["conversation_id"]

    # List conversations -> contains conv_id
    list_res = client.get("/api/conversations", headers=headers)
    assert list_res.status_code == 200
    assert any(c["id"] == conv_id for c in list_res.json()["conversations"])

    # Delete conversation -> subsequent GET returns 404
    del_res = client.delete(f"/api/conversations/{conv_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True

    get_after = client.get(f"/api/conversations/{conv_id}", headers=headers)
    assert get_after.status_code == 404

