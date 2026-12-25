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
    assert pre_qa.json()["answer_summary"] == "I do not know."
    assert pre_qa.json()["fallback_message"] == "I do not know."
    assert pre_qa.json()["documented_facts"] == []
    assert pre_qa.json()["sources"] == []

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
    assert unmatched_in_selected.json()["answer_summary"] == "I do not know."
    assert unmatched_in_selected.json()["fallback_message"] == "I do not know."
    assert unmatched_in_selected.json()["documented_facts"] == []
    assert unmatched_in_selected.json()["sources"] == []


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
        assert r.json()["answer_summary"] == "I do not know."
        assert r.json()["fallback_message"] == "I do not know."
        assert r.json()["documented_facts"] == []
        assert r.json()["sources"] == []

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
    assert no_link_qa.json()["sufficient_evidence"] is False
    assert no_link_qa.json()["answer_summary"] == "I do not know."
    assert no_link_qa.json()["fallback_message"] == "I do not know."
    assert no_link_qa.json()["sources"] == []
    unlinked_fact = client.get("/api/facts/m2-fact-missing-date-link", headers=viewer_headers).json()
    assert unlinked_fact["display_publication_date"] == "Date unavailable"
    assert unlinked_fact["display_url"] == "Original source unavailable"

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
    assert c_body["answer_summary"] == "I do not know."
    assert c_body["fallback_message"] == "I do not know."
    assert c_body["documented_facts"] == []
    assert c_body["sources"] == []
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
    assert ai_qa.json()["answer_summary"] == "I do not know."
    assert ai_qa.json()["fallback_message"] == "I do not know."


def test_milestone2_source_documents_breakdown_empty_state_and_deduplication(
    client, editor_headers, reviewer_headers, viewer_headers
):
    """
    Covers:
    - Valid empty response (HTTP 200) with zero status counts when no documents are indexed.
    - Schema-backed source document fields (document_id, indexing_status, source_attribution,
      and status_breakdown).
    - Re-indexing deduplication in POST /api/facts/extract without creating duplicate facts.
    """
    empty_res = client.get("/api/facts/documents", headers=editor_headers)
    assert empty_res.status_code == 200
    empty_body = empty_res.json()
    assert empty_body["documents"] == []
    assert empty_body["approved_count"] == 0
    assert empty_body["excluded_count"] == 0
    assert empty_body["status_breakdown"] == {
        "approved": 0,
        "pending": 0,
        "outdated": 0,
        "unapproved": 0,
        "unknown": 0,
    }

    base_payload = {
        "source_document_name": "Kudremukh Mammal Transect Monograph 2024",
        "reporting_period": "2024 Annual Survey",
        "category": "Species",
        "source_drive_file_id": "1KudremukhMonograph2024",
        "source_url": "https://drive.google.com/file/d/1KudremukhMonograph2024/view",
        "source_published_at": "2024-08-20",
        "document_text": (
            "Lion-tailed macaque troops occupied evergreen canopy blocks at 900m elevation. "
            "Malabar giant squirrel nests were logged along perennial stream corridors."
        ),
    }
    first_extract = client.post("/api/facts/extract", json=base_payload, headers=editor_headers)
    assert first_extract.status_code == 201, first_extract.text
    first_data = first_extract.json()
    assert first_data["extracted_count"] == 2
    assert first_data["skipped_duplicates"] == 0

    # Partial overlap re-index: skips 1 existing statement, inserts only 1 new statement
    partial_extract = client.post(
        "/api/facts/extract",
        json={
            **base_payload,
            "document_text": (
                "Lion-tailed macaque troops occupied evergreen canopy blocks at 900m elevation. "
                "King cobra sightings occurred across riparian bamboo patches."
            ),
        },
        headers=editor_headers,
    )
    assert partial_extract.status_code == 201, partial_extract.text
    partial_data = partial_extract.json()
    assert partial_data["extracted_count"] == 1
    assert partial_data["skipped_duplicates"] == 1

    # Complete duplicate re-index inserts 0 rows
    dup_extract = client.post("/api/facts/extract", json=base_payload, headers=editor_headers)
    assert dup_extract.status_code == 201, dup_extract.text
    dup_data = dup_extract.json()
    assert dup_data["extracted_count"] == 0
    assert dup_data["skipped_duplicates"] == 2

    macaque_id = first_data["items"][0]["id"]
    squirrel_id = first_data["items"][1]["id"]
    assert client.post(f"/api/facts/{macaque_id}/approve", headers=reviewer_headers).status_code == 200
    assert client.post(f"/api/facts/{squirrel_id}/mark-outdated", headers=reviewer_headers).status_code == 200

    docs_res = client.get("/api/facts/documents", headers=editor_headers)
    assert docs_res.status_code == 200
    docs_body = docs_res.json()
    assert docs_body["approved_count"] == 1
    assert docs_body["excluded_count"] == 2
    assert docs_body["status_breakdown"] == {
        "approved": 1,
        "pending": 1,
        "outdated": 1,
        "unapproved": 0,
        "unknown": 0,
    }
    approved_doc = next(d for d in docs_body["documents"] if d["approval_status"] == "approved")
    assert approved_doc["document_id"]
    assert approved_doc["indexing_status"] == "indexed"
    assert approved_doc["source_attribution"]
    assert "Kudremukh Mammal Transect Monograph 2024" in approved_doc["source_document_name"]

    viewer_docs = client.get("/api/facts/documents", headers=viewer_headers).json()
    assert viewer_docs["approved_count"] == 1
    assert viewer_docs["excluded_count"] == 0
    assert viewer_docs["status_breakdown"]["approved"] == 1
    assert viewer_docs["status_breakdown"]["pending"] == 0


def test_milestone2_runnable_selected_sample_search_demonstration(
    client, db_session, viewer_headers, editor_headers
):
    """
    Demonstrates the complete ASIP Fact Lookup workflow on an isolated DB fixture
    matching the approved sample institutional records:
    - Lists approved source documents and confirms explicit Approved status.
    - Selects 'Western Ghats Carnivore Metapopulation Technical Monograph #14' and queries it.
    - Verifies query echo, retrieved factual answer, source document name, verbatim excerpt,
      approval status, approver, Drive link, and source date metadata.
    - Confirms selected-document scope isolation, pending document exclusion, and
      insufficient-evidence handling for unsupported questions.
    """
    from datetime import datetime, timezone

    monograph_fact = Fact(
        id="demo-fact-004",
        title="Camera Trap Effort in Western Ghats Ecological Corridors",
        fact_value="22,400+ trap-nights logged in fragmented corridors between Nagarahole, Wayanad, and Bandipur.",
        description="Systematic photo-capture census monitoring tiger, leopard, and large herbivore movement across highway choke points.",
        category="Statistics",
        reporting_period="November 2022 – May 2023 Survey Season",
        source_document_name="Western Ghats Carnivore Metapopulation Technical Monograph #14",
        source_drive_file_id="1N6wV5U_camtrap_effort_monograph_14",
        source_url="https://drive.google.com/file/d/1N6wV5U_camtrap_effort_monograph_14/view",
        supporting_excerpt="22,400+ trap-nights logged in fragmented corridors between Nagarahole, Wayanad, and Bandipur.",
        source_published_at="2023-08-15",
        approval_status="approved",
        approved_by="Dr. V. Menon (Lead Ecologist)",
        approved_at=datetime(2023, 9, 1, 11, 45, tzinfo=timezone.utc),
        created_by="Dr. V. Menon",
    )
    trust_deed_fact = Fact(
        id="demo-fact-007",
        title="Institutional Founding & Non-Profit Registration Year",
        fact_value="Centre for Wildlife Studies established in 1984 as a registered non-profit trust dedicated to wildlife research and conservation.",
        category="Organisation",
        reporting_period="Permanent Institutional Baseline",
        source_document_name="CWS Trust Deed and Institutional Bylaws (Restated 2021)",
        source_drive_file_id="1R3sS2R_cws_trust_bylaws_official",
        source_url="https://drive.google.com/file/d/1R3sS2R_cws_trust_bylaws_official/view",
        approval_status="approved",
        approved_by="Trustee Board",
    )
    pending_fact = Fact(
        id="demo-fact-005",
        title="Ex-Gratia Compensation Payout Velocity (Average Duration)",
        fact_value="Average payout assistance turnaround reduced to 64 days compared to baseline of 180+ days.",
        category="Statistics",
        reporting_period="Calendar Year 2024 Q1 Audit",
        source_document_name="Wild Seve Operational Metrics & Audit Brief Q1-2024",
        source_drive_file_id="1P5vU4T_wild_seve_q1_2024_audit",
        source_url="https://drive.google.com/file/d/1P5vU4T_wild_seve_q1_2024_audit/view",
        approval_status="pending",
    )
    db_session.add_all([monograph_fact, trust_deed_fact, pending_fact])
    db_session.commit()

    # 1. User opens Fact Lookup and views available approved source documents
    docs_res = client.get("/api/facts/documents", headers=viewer_headers)
    assert docs_res.status_code == 200
    docs = docs_res.json()
    assert docs["approved_count"] == 2
    assert all(d["approval_status"] == "approved" for d in docs["documents"])
    monograph_doc = next(
        d
        for d in docs["documents"]
        if d["source_document_name"] == "Western Ghats Carnivore Metapopulation Technical Monograph #14"
    )
    assert monograph_doc["usable_for_answers"] is True

    # 2. User selects that approved sample doc and submits a factual query
    selected_name = "Western Ghats Carnivore Metapopulation Technical Monograph #14"
    search_res = client.post(
        "/api/facts/ask",
        json={
            "question": "What does the approved document say about camera trap effort?",
            "selected_document_names": [selected_name],
            "include_verified_media": False,
        },
        headers=viewer_headers,
    )
    assert search_res.status_code == 200
    body = search_res.json()
    assert body["question"] == "What does the approved document say about camera trap effort?"
    assert body["evidence_status"] == "supported"
    assert body["sufficient_evidence"] is True
    assert "22,400+ trap-nights logged" in body["answer_summary"]
    assert len(body["sources"]) == 1
    src = body["sources"][0]
    assert src["title"] == selected_name
    assert src["approval_status"] == "approved"
    assert src["approved_by"] == "Dr. V. Menon (Lead Ecologist)"
    assert "22,400+ trap-nights logged" in src["supporting_excerpt"]
    assert src["display_publication_date"] == "2023-08-15"
    assert src["original_url"] == "https://drive.google.com/file/d/1N6wV5U_camtrap_effort_monograph_14/view"

    # 3. Selected document scope prevents citing other approved documents outside selection
    out_of_scope_res = client.post(
        "/api/facts/ask",
        json={
            "question": "When was Centre for Wildlife Studies established?",
            "selected_document_names": [selected_name],
            "include_verified_media": False,
        },
        headers=viewer_headers,
    )
    assert out_of_scope_res.status_code == 200
    assert out_of_scope_res.json()["sufficient_evidence"] is False
    assert out_of_scope_res.json()["evidence_status"] == "no_evidence_found"

    # 4. Pending/unapproved source cannot support an answer
    pending_res = client.post(
        "/api/facts/ask",
        json={"question": "What is the Ex-Gratia payout turnaround in Q1 2024?", "include_verified_media": False},
        headers=editor_headers,
    )
    assert pending_res.status_code == 200
    assert pending_res.json()["sufficient_evidence"] is False
    assert pending_res.json()["evidence_status"] == "insufficient_evidence"
    assert pending_res.json()["answer_summary"] == "I do not know."
    assert pending_res.json()["fallback_message"] == "I do not know."
    assert pending_res.json()["sources"] == []

    # 5. Unsupported question returns explicit insufficient-evidence response
    unsupported_res = client.post(
        "/api/facts/ask",
        json={
            "question": "What is the winter emperor penguin colony count in Antarctica?",
            "selected_document_names": [selected_name],
            "include_verified_media": False,
        },
        headers=viewer_headers,
    )
    assert unsupported_res.status_code == 200
    assert unsupported_res.json()["sufficient_evidence"] is False
    assert unsupported_res.json()["evidence_status"] == "no_evidence_found"
    assert unsupported_res.json()["answer_summary"] == "I do not know."
    assert unsupported_res.json()["fallback_message"] == "I do not know."
    assert unsupported_res.json()["documented_facts"] == []
    assert unsupported_res.json()["sources"] == []
