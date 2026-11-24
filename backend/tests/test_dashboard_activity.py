def test_dashboard_stats(client, viewer_headers):
    response = client.get("/api/dashboard/stats", headers=viewer_headers)
    assert response.status_code == 200
    data = response.json()
    assert "total_media" in data
    assert "photographs" in data
    assert "videos" in data
    assert "approved_facts" in data
    assert "pending_reviews" in data


def test_recent_media_and_facts(client, viewer_headers):
    media_res = client.get("/api/dashboard/recent-media?limit=2", headers=viewer_headers)
    assert media_res.status_code == 200
    assert isinstance(media_res.json(), list)

    facts_res = client.get("/api/dashboard/recent-facts?limit=2", headers=viewer_headers)
    assert facts_res.status_code == 200
    assert isinstance(facts_res.json(), list)


def test_activity_logging(client, editor_headers):
    # Trigger an action that writes an activity log
    client.post(
        "/api/facts",
        json={
            "title": "Activity Test Fact",
            "fact_value": "Some fact value",
            "category": "Organisation",
            "reporting_period": "2024",
            "source_document_name": "Test Memo",
            "source_url": "https://drive.google.com/test",
        },
        headers=editor_headers,
    )

    activity_res = client.get("/api/activity?entity_type=fact", headers=editor_headers)
    assert activity_res.status_code == 200
    items = activity_res.json()["items"]
    assert any(a["entity_title"] == "Activity Test Fact" for a in items)


def test_unified_global_search(client, viewer_headers):
    response = client.get("/api/search?q=CWS", headers=viewer_headers)
    assert response.status_code == 200
    data = response.json()
    assert "media" in data
    assert "facts" in data
    assert "total" in data
