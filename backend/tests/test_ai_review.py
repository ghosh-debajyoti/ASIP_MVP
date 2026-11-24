def test_ai_tagging_workflow_and_pending_status(client, editor_headers, reviewer_headers):
    # 1. Create a media item
    create_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "ai_test_ele_01",
            "file_name": "ELEPHANT_AI_TEST.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/ele_ai/view",
            "thumbnail_url": "https://images.unsplash.com/photo-elephant",
        },
        headers=editor_headers,
    )
    media_id = create_res.json()["id"]

    # 2. Trigger AI labeling
    ai_res = client.post(f"/api/ai/tag/{media_id}", headers=editor_headers)
    assert ai_res.status_code == 200
    media_data = ai_res.json()

    # AI suggested tags must be present and initially pending ('suggested')
    assert len(media_data["detailed_tags"]) > 0
    assert all(t["status"] == "suggested" for t in media_data["detailed_tags"])
    # Verified tags must be empty (NO automatic verification!)
    assert len(media_data["verified_tags"]) == 0
    assert media_data["review_status"] == "pending"

    # 3. Get pending reviews queue
    queue_res = client.get("/api/ai/reviews", headers=reviewer_headers)
    assert queue_res.status_code == 200
    assert any(m["id"] == media_id for m in queue_res.json())

    # 4. Reviewer approves one tag
    target_tag = media_data["detailed_tags"][0]
    approve_res = client.post(
        f"/api/ai/reviews/{media_id}/tags/{target_tag['id']}/approve",
        headers=reviewer_headers,
    )
    assert approve_res.status_code == 200
    updated_tags = approve_res.json()["detailed_tags"]
    approved_tag = next(t for t in updated_tags if t["id"] == target_tag["id"])
    assert approved_tag["status"] == "approved"
    assert target_tag["name"] in approve_res.json()["verified_tags"]


def test_reject_ai_tag(client, editor_headers, reviewer_headers):
    create_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "ai_test_tiger_02",
            "file_name": "TIGER_AI_TEST.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/tiger_ai/view",
            "thumbnail_url": "https://images.unsplash.com/photo-tiger",
        },
        headers=editor_headers,
    )
    media_id = create_res.json()["id"]
    client.post(f"/api/ai/tag/{media_id}", headers=editor_headers)

    get_media = client.get(f"/api/media/{media_id}", headers=reviewer_headers)
    tag_to_reject = get_media.json()["detailed_tags"][0]

    reject_res = client.post(
        f"/api/ai/reviews/{media_id}/tags/{tag_to_reject['id']}/reject",
        headers=reviewer_headers,
    )
    assert reject_res.status_code == 200
    updated_tags = reject_res.json()["detailed_tags"]
    rejected = next(t for t in updated_tags if t["id"] == tag_to_reject["id"])
    assert rejected["status"] == "rejected"
    assert tag_to_reject["name"] not in reject_res.json()["verified_tags"]


def test_add_manual_verified_tag(client, editor_headers, reviewer_headers):
    create_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "manual_tag_test_03",
            "file_name": "MANUAL_TAG_TEST.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/manual/view",
            "thumbnail_url": "https://images.unsplash.com/photo-manual",
        },
        headers=editor_headers,
    )
    media_id = create_res.json()["id"]

    manual_res = client.post(
        f"/api/ai/reviews/{media_id}/tags/manual",
        json={"tag_name": "Bandipur Moyar Basin"},
        headers=reviewer_headers,
    )
    assert manual_res.status_code == 200
    assert "Bandipur Moyar Basin" in manual_res.json()["verified_tags"]


def test_restricted_media_blocks_external_ai(client, editor_headers):
    create_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "restricted_media_99",
            "file_name": "CONFIDENTIAL_NEST.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/confidential",
            "thumbnail_url": "https://images.unsplash.com/confidential",
            "usage_rights_status": "restricted",
        },
        headers=editor_headers,
    )
    media_id = create_res.json()["id"]

    # Triggering external AI on restricted media must be blocked
    ai_res = client.post(f"/api/ai/tag/{media_id}", headers=editor_headers)
    assert ai_res.status_code == 422
    assert "restricted" in ai_res.json()["message"].lower()
