from app.models.fact import Fact
from app.models.media import Media


def test_milestone2_fact_extraction_approval_and_selected_document_lookup(
    client, editor_headers, reviewer_headers, viewer_headers
):
    """
    Covers end-to-end Milestone 2 Fact Lookup workflow:
    - Deterministic extraction from a submitted document starts strictly in Pending status.
    - Pending extracted facts are excluded from /api/facts/ask even if selected explicitly.
    - Separate reviewer approves one fact -> listed in /api/facts/documents -> searchable
      via ordinary questions and selected approved documents with excerpt, link, date, and approval status.
    """
    # 1. Extract facts deterministically from submitted sample passage (starts Pending)
    extract_res = client.post(
        "/api/facts/extract",
        json={
            "source_document_name": "Western Ghats Tiger & Habitat Baseline 2024",
            "reporting_period": "2024 Field Season",
            "category": "Conservation",
            "source_drive_file_id": "1ApprovedTigerDoc2024",
            "source_url": "https://drive.google.com/file/d/1ApprovedTigerDoc2024/view",
            "source_published_at": "2024-10-12",
            "source_modified_at": "2024-10-14T08:00:00Z",
            "document_text": (
                "Bengal tiger individuals were recorded at 42 transects in moist deciduous teak-bamboo forest habitat. "
                "Secondary buffer zones maintained active anti-poaching foot patrols."
            ),
        },
        headers=editor_headers,
    )
    assert extract_res.status_code == 201, extract_res.text
    extracted = extract_res.json()
    assert extracted["extracted_count"] == 2
    tiger_fact_id = extracted["items"][0]["id"]
    buffer_fact_id = extracted["items"][1]["id"]
    assert all(item["approval_status"] == "pending" for item in extracted["items"])
    assert "42 transects in moist deciduous teak-bamboo forest habitat" in extracted["items"][0]["supporting_excerpt"]

    # 2. Pending facts must NEVER answer questions even if user targets that document
    pre_qa = client.post(
        "/api/facts/ask",
        json={
            "question": "What does the approved document say about the tiger habitat?",
            "selected_document_names": ["Western Ghats Tiger & Habitat Baseline 2024"],
        },
        headers=viewer_headers,
    )
    assert pre_qa.status_code == 200
    assert pre_qa.json()["sufficient_evidence"] is False
    assert (
        pre_qa.json()["fallback_message"]
        == "I don't have sufficient approved source information to answer this question."
    )

    # 3. Separate reviewer approves the first fact; leave second pending
    app_res = client.post(f"/api/facts/{tiger_fact_id}/approve", headers=reviewer_headers)
    assert app_res.status_code == 200
    assert app_res.json()["approval_status"] == "approved"

    # Viewer sees only approved group in /api/facts/documents; Editor sees approved + excluded pending group
    viewer_docs = client.get("/api/facts/documents", headers=viewer_headers).json()
    assert viewer_docs["approved_count"] == 1
    assert viewer_docs["excluded_count"] == 0
    assert viewer_docs["documents"][0]["fact_ids"] == [tiger_fact_id]

    editor_docs = client.get("/api/facts/documents", headers=editor_headers).json()
    assert editor_docs["approved_count"] == 1
    assert editor_docs["excluded_count"] == 1
    excluded_doc = next(d for d in editor_docs["documents"] if not d["usable_for_answers"])
    assert excluded_doc["approval_status"] == "pending"
    assert excluded_doc["fact_ids"] == [buffer_fact_id]

    # 4. Conversational questions against selected approved document succeed with full attribution
    for q in (
        "What does the approved document say about the tiger?",
        "What habitat is recorded for the Bengal tiger?",
    ):
        qa_res = client.post(
            "/api/facts/ask",
            json={
                "question": q,
                "selected_document_names": ["Western Ghats Tiger & Habitat Baseline 2024"],
            },
            headers=viewer_headers,
        )
        assert qa_res.status_code == 200, (q, qa_res.text)
        body = qa_res.json()
        assert body["evidence_status"] == "supported"
        assert body["sufficient_evidence"] is True
        assert "teak-bamboo forest habitat" in body["answer_summary"]
        assert len(body["sources"]) == 1
        src = body["sources"][0]
        assert src["source_id"] == tiger_fact_id
        assert src["title"] == "Western Ghats Tiger & Habitat Baseline 2024"
        assert src["approval_status"] == "approved"
        assert src["supporting_excerpt"].startswith("Bengal tiger individuals")
        assert src["display_publication_date"] == "2024-10-12"
        assert src["original_url"] == "https://drive.google.com/file/d/1ApprovedTigerDoc2024/view"
        # Pending second sentence from same document must NOT leak
        assert "anti-poaching foot patrols" not in body["answer_summary"]

    # 5. Selected document excluding unrelated query still refuses to invent an answer
    unmatched_in_selected = client.post(
        "/api/facts/ask",
        json={
            "question": "Which whale sharks were documented?",
            "selected_document_names": ["Western Ghats Tiger & Habitat Baseline 2024"],
        },
        headers=viewer_headers,
    )
    assert unmatched_in_selected.status_code == 200
    assert unmatched_in_selected.json()["sufficient_evidence"] is False
    assert (
        unmatched_in_selected.json()["fallback_message"]
        == "I don't have sufficient approved source information to answer this question."
    )


def test_milestone2_excludes_unknown_unapproved_and_enforces_restricted_source_isolation(
    client, db_session, editor_headers, admin_headers, viewer_headers
):
    """
    Confirms:
    - Documents with unknown, unapproved, pending, or outdated status are excluded cleanly.
    - Private restricted underlying sources cannot leak to unauthorized viewers via
      /api/facts, /api/facts/{id}, /api/facts/documents, /api/facts/ask, or /api/search/ask.
    - Missing dates & links report 'Date unavailable' / 'Original source unavailable'.
    """
    private_media = Media(
        id="m2-private-doc-backing",
        drive_file_id="1PrivateProtectedReport99",
        source_provider="google_drive",
        file_name="RESTRICTED_SANCTUARY_AUDIT.pdf",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1PrivateProtectedReport99/view",
        thumbnail_url="",
        owner_user_id="test-usr-admin",
        is_shared=False,
    )
    unknown_fact = Fact(
        id="m2-fact-unknown",
        title="Unknown Status Elephant Count",
        fact_value="77 elephants counted in unverified sheet.",
        category="Statistics",
        reporting_period="2024",
        source_document_name="Unclassified Field Sheet",
        source_drive_file_id="1UnknownDoc01",
        source_url="https://drive.google.com/file/d/1UnknownDoc01/view",
        supporting_excerpt="Unclassified note: 77 elephants.",
        approval_status="unknown",
    )
    unapproved_fact = Fact(
        id="m2-fact-unapproved",
        title="Rejected Gaur Survey",
        fact_value="140 gaur in preliminary log.",
        category="Statistics",
        reporting_period="2024",
        source_document_name="Rejected Gaur Memo",
        source_drive_file_id="1UnapprovedDoc02",
        source_url="https://drive.google.com/file/d/1UnapprovedDoc02/view",
        supporting_excerpt="Rejected draft note: 140 gaur.",
        approval_status="unapproved",
    )
    restricted_approved_fact = Fact(
        id="m2-fact-restricted-private",
        title="Restricted Nesting GPS Summary",
        fact_value="3 active cliff nests at Sector Alpha Ridge.",
        category="Conservation",
        reporting_period="2024",
        source_document_name="Confidential Nesting Dossier",
        source_drive_file_id="1PrivateProtectedReport99",
        source_url="https://drive.google.com/file/d/1PrivateProtectedReport99/view",
        supporting_excerpt="Exact coordinate log: Sector Alpha Ridge holds 3 active nests.",
        approval_status="approved",
        approved_by="Dr. Krithi K. Karanth",
    )
    undated_unlinked_approved = Fact(
        id="m2-fact-missing-date-link",
        title="King Cobra Corridor Presence",
        fact_value="Verified nesting presence documented in riparian bamboo.",
        category="Conservation",
        reporting_period="2024",
        source_document_name="Herpetology Voucher Register",
        source_drive_file_id="x",
        source_url="unavailable",
        supporting_excerpt="Voucher ledger confirms king cobra presence in riparian bamboo.",
        approval_status="approved",
        approved_by="Dr. V. Menon",
        source_published_at=None,
    )
    db_session.add_all(
        [
            private_media,
            unknown_fact,
            unapproved_fact,
            restricted_approved_fact,
            undated_unlinked_approved,
        ]
    )
    db_session.commit()

    # Unknown & unapproved sources must never answer factual questions
    for q in ("77 elephants unclassified", "140 gaur preliminary"):
        r = client.post("/api/facts/ask", json={"question": q}, headers=viewer_headers)
        assert r.status_code == 200
        assert r.json()["sufficient_evidence"] is False
        assert r.json()["fallback_message"] == "I don't have sufficient approved source information to answer this question."

    # Restricted private-media-linked approved fact must NOT leak to viewer
    priv_qa = client.post(
        "/api/facts/ask",
        json={"question": "Sector Alpha Ridge nesting"},
        headers=viewer_headers,
    )
    assert priv_qa.status_code == 200
    assert priv_qa.json()["sufficient_evidence"] is False
    assert priv_qa.json()["documented_facts"] == []
    assert priv_qa.json()["sources"] == []
    assert "3 active cliff nests" not in priv_qa.text
    assert "Confidential Nesting Dossier" not in priv_qa.text

    assert client.get("/api/facts/m2-fact-restricted-private", headers=viewer_headers).status_code == 403
    viewer_facts = client.get("/api/facts?search=Sector+Alpha", headers=viewer_headers).json()
    assert viewer_facts["total"] == 0
    viewer_docs = client.get("/api/facts/documents", headers=viewer_headers).json()
    assert all(d["source_document_name"] != "Confidential Nesting Dossier" for d in viewer_docs["documents"])

    # Admin owner can access restricted approved fact cleanly
    admin_qa = client.post(
        "/api/facts/ask",
        json={"question": "Sector Alpha Ridge nesting"},
        headers=admin_headers,
    )
    assert admin_qa.status_code == 200
    assert admin_qa.json()["sufficient_evidence"] is True
    assert "Sector Alpha Ridge" in admin_qa.json()["answer_summary"]

    # Missing publication date & link never fabricate values
    no_link_qa = client.post(
        "/api/facts/ask",
        json={"question": "What does Herpetology Voucher Register state about king cobra?"},
        headers=viewer_headers,
    )
    assert no_link_qa.status_code == 200
    assert no_link_qa.json()["evidence_status"] == "source_inaccessible"
    assert no_link_qa.json()["sources"][0]["display_publication_date"] == "Date unavailable"
    assert no_link_qa.json()["sources"][0]["display_url"] == "Original source unavailable"

    # Editor / Reviewer can inspect normalized unknown/unapproved records in register while Viewers only see Approved
    editor_unknown = client.get("/api/facts?approval_status=unknown", headers=editor_headers).json()
    assert any(f["id"] == "m2-fact-unknown" for f in editor_unknown["items"])
    viewer_all = client.get("/api/facts", headers=viewer_headers).json()
    assert all(f["approval_status"] == "approved" for f in viewer_all["items"])


def test_milestone2_conflicting_approved_facts_and_ai_unverified_exclusion(
    client, db_session, editor_headers, reviewer_headers, viewer_headers
):
    """
    Confirms:
    - Conflicting approved sources return evidence_status='conflicting_evidence' cleanly without inventing a winner.
    - Unverified AI-suggested tags on Media never answer questions as approved facts.
    """
    from app.models.media_tag import MediaTag

    f_a = client.post(
        "/api/facts",
        json={
            "title": "Nagarahole Prey Biomass Survey A",
            "fact_value": "5200 kg prey biomass per sq km recorded in Nagarahole.",
            "category": "Statistics",
            "reporting_period": "2024",
            "source_document_name": "Nagarahole Prey Audit A",
            "source_drive_file_id": "1NagaraholeA",
            "source_url": "https://drive.google.com/file/d/1NagaraholeA/view",
            "supporting_excerpt": "Estimate A reports 5200 kg prey biomass per sq km.",
            "source_published_at": "2024-06-01",
        },
        headers=editor_headers,
    ).json()["id"]
    f_b = client.post(
        "/api/facts",
        json={
            "title": "Nagarahole Prey Biomass Survey B",
            "fact_value": "3100 kg prey biomass per sq km recorded in Nagarahole.",
            "category": "Statistics",
            "reporting_period": "2024",
            "source_document_name": "Nagarahole Prey Audit B",
            "source_drive_file_id": "1NagaraholeB",
            "source_url": "https://drive.google.com/file/d/1NagaraholeB/view",
            "supporting_excerpt": "Estimate B reports 3100 kg prey biomass per sq km.",
            "source_published_at": "2024-07-01",
        },
        headers=editor_headers,
    ).json()["id"]
    assert client.post(f"/api/facts/{f_a}/approve", headers=reviewer_headers).status_code == 200
    assert client.post(f"/api/facts/{f_b}/approve", headers=reviewer_headers).status_code == 200

    conflict_qa = client.post(
        "/api/facts/ask",
        json={"question": "What prey biomass was recorded in Nagarahole in 2024?"},
        headers=viewer_headers,
    )
    assert conflict_qa.status_code == 200
    c_body = conflict_qa.json()
    assert c_body["evidence_status"] == "conflicting_evidence"
    assert c_body["sufficient_evidence"] is False
    assert c_body["fallback_message"] == "I don't have sufficient approved source information to answer this question."
    assert len(c_body["conflicts"]) >= 1

    # Unverified AI media & AI-suggested tag must never yield a supported factual answer
    ai_media = Media(
        id="m2-unverified-ai-med",
        drive_file_id="1AiOnlyMedia001",
        source_provider="google_drive",
        file_name="AI_ONLY_RHINO_GUESS.jpg",
        mime_type="image/jpeg",
        media_type="image",
        drive_url="https://drive.google.com/file/d/1AiOnlyMedia001/view",
        thumbnail_url="",
        species_common="Greater One-horned Rhino",
        review_status="pending",
        is_shared=True,
        owner_user_id="test-usr-editor",
    )
    db_session.add(ai_media)
    db_session.add(
        MediaTag(
            id="m2-tag-ai-rhino",
            media_id="m2-unverified-ai-med",
            tag_name="Rhinoceros unicornis",
            tag_source="ai",
            verification_status="pending",
        )
    )
    db_session.commit()

    ai_qa = client.post(
        "/api/facts/ask",
        json={"question": "What does archive state about Greater One-horned Rhino?"},
        headers=viewer_headers,
    )
    assert ai_qa.status_code == 200
    assert ai_qa.json()["sufficient_evidence"] is False
    assert ai_qa.json()["evidence_status"] == "insufficient_evidence"
    assert ai_qa.json()["sufficiency_reason"] == "only_unverified_ai_or_media"
    assert ai_qa.json()["fallback_message"] == "I don't have sufficient approved source information to answer this question."
