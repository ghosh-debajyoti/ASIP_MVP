def test_create_pending_fact(client, editor_headers):
    payload = {
        "title": "Camera Trap Census Nights 2024",
        "fact_value": "18,500+ trap-nights completed across Central Western Ghats.",
        "description": "Systematic tiger and leopard monitoring survey.",
        "category": "Statistics",
        "reporting_period": "January 2024 – June 2024",
        "source_document_name": "CWS Western Ghats Camera Trap Monograph #15",
        "source_drive_file_id": "drive-doc-fact-15",
        "source_url": "https://drive.google.com/file/d/drive-doc-fact-15/view",
    }
    response = client.post("/api/facts", json=payload, headers=editor_headers)
    assert response.status_code == 201
    fact = response.json()
    assert fact["title"] == payload["title"]
    assert fact["approval_status"] == "pending"  # Always begins pending


def test_fact_requires_source_and_period(client, editor_headers):
    # Missing source document name
    payload = {
        "title": "Invalid Fact Without Source",
        "fact_value": "Some statistic",
        "category": "Statistics",
        "reporting_period": "2024",
        "source_document_name": "",  # Empty
        "source_url": "https://drive.google.com",
    }
    response = client.post("/api/facts", json=payload, headers=editor_headers)
    assert response.status_code == 422


def test_viewer_retrieves_approved_only_by_default(client, editor_headers, reviewer_headers, viewer_headers):
    # 1. Create a pending fact by editor
    create_res = client.post(
        "/api/facts",
        json={
            "title": "Pending Fact For Visibility Check",
            "fact_value": "Unapproved value",
            "category": "Programme",
            "reporting_period": "2024 Q2",
            "source_document_name": "Draft Report 2024",
            "source_url": "https://drive.google.com/draft",
        },
        headers=editor_headers,
    )
    fact_id = create_res.json()["id"]

    # 2. Viewer search should NOT include the pending fact
    viewer_res = client.get("/api/facts?search=Visibility", headers=viewer_headers)
    assert viewer_res.status_code == 200
    assert not any(f["id"] == fact_id for f in viewer_res.json()["items"])

    # 3. Reviewer approves it
    approve_res = client.post(
        f"/api/facts/{fact_id}/approve",
        json={"reviewer": "Dr. V. Menon"},
        headers=reviewer_headers,
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["approval_status"] == "approved"

    # 4. Now viewer search DOES include the fact
    viewer_res2 = client.get("/api/facts?search=Visibility", headers=viewer_headers)
    assert viewer_res2.status_code == 200
    assert any(f["id"] == fact_id for f in viewer_res2.json()["items"])


def test_prevent_creator_self_approval(client, reviewer_headers):
    # If a reviewer user creates a fact:
    create_res = client.post(
        "/api/facts",
        json={
            "title": "Self-Submitted Fact",
            "fact_value": "Self created metric",
            "category": "Organisation",
            "reporting_period": "2024",
            "source_document_name": "Memo #1",
            "source_url": "https://drive.google.com/memo1",
        },
        headers=reviewer_headers,  # created by Dr. V. Menon
    )
    fact_id = create_res.json()["id"]

    # Reviewer attempts to approve their own fact
    approve_res = client.post(
        f"/api/facts/{fact_id}/approve",
        json={"reviewer": "Dr. V. Menon"},
        headers=reviewer_headers,
    )
    # Must be blocked by backend self-approval check!
    assert approve_res.status_code == 403
    assert "Creators are not permitted to sign off on their own submitted facts" in approve_res.json()["message"]


def test_edit_approved_fact_triggers_rereview_and_preserves_version(client, admin_headers, reviewer_headers):
    # 1. Create and approve fact
    create_res = client.post(
        "/api/facts",
        json={
            "title": "Baseline Tiger Density",
            "fact_value": "12 tigers per 100 sq km",
            "category": "Statistics",
            "reporting_period": "2023",
            "source_document_name": "Census Monograph 2023",
            "source_url": "https://drive.google.com/census2023",
        },
        headers=reviewer_headers,
    )
    fact_id = create_res.json()["id"]

    # Approve by Admin
    client.post(f"/api/facts/{fact_id}/approve", json={"reviewer": "Dr. Krithi K. Karanth"}, headers=admin_headers)

    # 2. Modify value
    patch_res = client.patch(
        f"/api/facts/{fact_id}",
        json={
            "fact_value": "14.5 tigers per 100 sq km (recalculated with spatially-explicit capture-recapture)",
            "change_reason": "Updated following SECR re-analysis",
        },
        headers=reviewer_headers,
    )
    assert patch_res.status_code == 200
    updated_fact = patch_res.json()

    # Must reset status to pending for re-review!
    assert updated_fact["approval_status"] == "pending"

    # Version history must preserve historical snapshot
    assert updated_fact["versions"] is not None
    assert len(updated_fact["versions"]) >= 2
    assert updated_fact["versions"][0]["previous_value"] == "12 tigers per 100 sq km"


def test_mark_fact_outdated(client, reviewer_headers):
    create_res = client.post(
        "/api/facts",
        json={
            "title": "Old Program Target 2019",
            "fact_value": "Old milestone",
            "category": "Programme",
            "reporting_period": "2019",
            "source_document_name": "Archive Plan",
            "source_url": "https://drive.google.com/plan",
        },
        headers=reviewer_headers,
    )
    fact_id = create_res.json()["id"]

    outdate_res = client.post(
        f"/api/facts/{fact_id}/mark-outdated",
        json={"reason": "Program completed and superseded by phase 2."},
        headers=reviewer_headers,
    )
    assert outdate_res.status_code == 200
    assert outdate_res.json()["approval_status"] == "outdated"
