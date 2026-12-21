from datetime import datetime, timezone

from app.models.media import Media
from app.models.media_tag import MediaTag


def _seed_search_corpus(db_session):
    now = datetime.now(timezone.utc)
    records = [
        Media(
            id="t3-med-tiger",
            drive_file_id="1T3DriveTiger001",
            source_provider="google_drive",
            file_name="IMG_T3_BANDIPUR_TIGER.jpg",
            mime_type="image/jpeg",
            media_type="image",
            drive_url="https://drive.google.com/file/d/1T3DriveTiger001/view",
            thumbnail_url="https://lh3.googleusercontent.com/t3_tiger",
            description="Adult male foraging near waterhole at dusk trail",
            species_common="Bengal Tiger",
            species_scientific="Panthera tigris",
            location="Bandipur Reserve",
            capture_date="2025-02-10",
            photographer="Ananya Rao",
            programme="Carnivore Corridor Study",
            keywords=["camera_trap_night", "waterhole_monitor"],
            usage_rights_status="cleared",
            rights_verified_by="Dr. V. Menon",
            rights_verified_at=now,
            review_status="verified",
            external_use_status="approved",
            ai_analysis_status="completed",
            ai_categories=[
                {"name": "Nature & Wildlife", "confidence": 0.96},
                {"name": "Research Friendly", "confidence": 0.91},
            ],
            owner_user_id="test-usr-editor",
            is_shared=True,
        ),
        Media(
            id="t3-med-elephant",
            drive_file_id="1T3DriveElephant002",
            source_provider="google_drive",
            file_name="KABINI_HERD_CLIP.mp4",
            mime_type="video/mp4",
            media_type="video",
            drive_url="https://drive.google.com/file/d/1T3DriveElephant002/view",
            thumbnail_url="https://lh3.googleusercontent.com/t3_elephant",
            description="Elephant matriarch crossing river channel",
            species_common="Asian Elephant",
            species_scientific="Elephas maximus",
            location="Kabini Backwaters",
            capture_date="2025-03-15T14:20:00Z",
            photographer="Rohan Kulkarni",
            programme="Human-Elephant Coexistence",
            keywords=["herd_crossing", "kabini_transect"],
            usage_rights_status="pending_verification",
            review_status="pending",
            external_use_status="not_approved",
            ai_analysis_status="completed",
            ai_categories=[{"name": "Educational", "confidence": 0.88}],
            owner_user_id="test-usr-editor",
            is_shared=True,
        ),
        Media(
            id="t3-med-dhole-1",
            drive_file_id="1T3DriveDhole003",
            source_provider="google_drive",
            file_name="DHOLE_PACK_PATROL_01.jpg",
            mime_type="image/jpeg",
            media_type="image",
            drive_url="https://drive.google.com/file/d/1T3DriveDhole003/view",
            thumbnail_url="https://lh3.googleusercontent.com/t3_dhole1",
            description="Pack moving along fireline road",
            species_common="Dhole",
            species_scientific="Cuon alpinus",
            location="Nagarahole Sector B",
            capture_date="2025-04-01",
            photographer="Ananya Rao",
            programme="Carnivore Corridor Study",
            keywords=["fireline_patrol"],
            usage_rights_status="restricted",
            review_status="verified",
            external_use_status="blocked",
            ai_analysis_status="completed",
            ai_categories=[{"name": "Nature & Wildlife", "confidence": 0.93}],
            owner_user_id="test-usr-editor",
            is_shared=True,
        ),
        Media(
            id="t3-med-dhole-2",
            drive_file_id="1T3DriveDhole004",
            source_provider="google_drive",
            file_name="DHOLE_PACK_PATROL_02.jpg",
            mime_type="image/jpeg",
            media_type="image",
            drive_url="https://drive.google.com/file/d/1T3DriveDhole004/view",
            thumbnail_url="https://lh3.googleusercontent.com/t3_dhole2",
            description="Second patrol frame",
            species_common="Dhole",
            species_scientific="Cuon alpinus",
            location="Nagarahole Sector B",
            capture_date="2025-04-02",
            photographer="Ananya Rao",
            programme="Carnivore Corridor Study",
            keywords=["fireline_patrol"],
            usage_rights_status="unclear",
            review_status="pending",
            external_use_status="blocked",
            ai_analysis_status="uncertain",
            ai_categories=[{"name": "Nature & Wildlife", "confidence": 0.81}],
            owner_user_id="test-usr-editor",
            is_shared=True,
        ),
        Media(
            id="t3-med-dhole-3",
            drive_file_id="1T3DriveDhole005",
            source_provider="google_drive",
            file_name="DHOLE_PACK_PATROL_03.jpg",
            mime_type="image/jpeg",
            media_type="image",
            drive_url="https://drive.google.com/file/d/1T3DriveDhole005/view",
            thumbnail_url="https://lh3.googleusercontent.com/t3_dhole3",
            description="Third patrol frame",
            species_common="Dhole",
            species_scientific="Cuon alpinus",
            location="Nagarahole Sector B",
            capture_date="2025-04-03",
            photographer="Ananya Rao",
            programme="Carnivore Corridor Study",
            keywords=["fireline_patrol"],
            usage_rights_status="unknown",
            review_status="pending",
            external_use_status="blocked",
            ai_analysis_status="not_analyzed",
            ai_categories=[],
            owner_user_id="test-usr-editor",
            is_shared=True,
        ),
        Media(
            id="t3-med-private-admin",
            drive_file_id="1T3DrivePrivateSecret006",
            source_provider="google_drive",
            file_name="SECRET_LEOPARD_POACHING_SITE.jpg",
            mime_type="image/jpeg",
            media_type="image",
            drive_url="https://drive.google.com/file/d/1T3DrivePrivateSecret006/view",
            thumbnail_url="https://lh3.googleusercontent.com/t3_private",
            description="Restricted GPS poaching investigation site",
            species_common="Indian Leopard",
            species_scientific="Panthera pardus",
            location="Confidential Sanctuary Zone X",
            capture_date="2025-05-01",
            photographer="Private Ranger Lead",
            programme="Sensitive Anti-Poaching Programme",
            keywords=["confidential_gps_leak"],
            usage_rights_status="restricted",
            review_status="verified",
            external_use_status="blocked",
            ai_analysis_status="completed",
            ai_categories=[{"name": "Documents & Screenshots", "confidence": 0.90}],
            owner_user_id="test-usr-admin",
            is_shared=False,
        ),
    ]
    db_session.add_all(records)
    db_session.flush()

    tags = [
        # Verified tags on tiger (plus duplicate prefix word across multiple tags)
        MediaTag(
            id="t3-tag-1",
            media_id="t3-med-tiger",
            tag_name="verified_corridor_tag",
            tag_source="manual",
            verification_status="verified",
            reviewed_by="Dr. V. Menon",
            reviewed_at=now,
        ),
        MediaTag(
            id="t3-tag-2",
            media_id="t3-med-tiger",
            tag_name="stripe_cam_verified",
            tag_source="ai",
            verification_status="verified",
            reviewed_by="Dr. V. Menon",
            reviewed_at=now,
        ),
        MediaTag(
            id="t3-tag-3",
            media_id="t3-med-tiger",
            tag_name="stripe_cam_pending_ai",
            tag_source="ai",
            verification_status="pending",
        ),
        # Pending AI-suggested tag on elephant (must remain pending when searched!)
        MediaTag(
            id="t3-tag-4",
            media_id="t3-med-elephant",
            tag_name="ai_trail_silhouette",
            tag_source="ai",
            verification_status="pending",
        ),
        # Rejected AI tag must NOT appear in plain-word search
        MediaTag(
            id="t3-tag-5",
            media_id="t3-med-elephant",
            tag_name="false_zebra_hallucination",
            tag_source="ai",
            verification_status="rejected",
        ),
        # Pending AI tag on private admin file
        MediaTag(
            id="t3-tag-6",
            media_id="t3-med-private-admin",
            tag_name="private_leopard_ai_tag",
            tag_source="ai",
            verification_status="pending",
        ),
    ]
    db_session.add_all(tags)
    db_session.commit()


def test_task3_plain_word_search_covers_all_recorded_fields_and_keeps_ai_distinct(
    client, db_session, viewer_headers
):
    _seed_search_corpus(db_session)

    search_expectations = [
        ("IMG_T3_BANDIPUR_TIGER.jpg", {"t3-med-tiger"}),  # filename
        ("waterhole tuskless twilight", set()),  # non-existent combined words -> 0
        ("waterhole foraging", {"t3-med-tiger"}),  # description multi-word
        ("Bengal Tiger", {"t3-med-tiger"}),  # common species
        ("Panthera tigris", {"t3-med-tiger"}),  # scientific species
        ("Kabini Backwaters", {"t3-med-elephant"}),  # location
        ("Rohan Kulkarni", {"t3-med-elephant"}),  # photographer
        ("Human-Elephant Coexistence", {"t3-med-elephant"}),  # programme
        ("verified_corridor_tag", {"t3-med-tiger"}),  # verified tag
        ("camera_trap_night", {"t3-med-tiger"}),  # Media.keywords JSON
        ("ai_trail_silhouette", {"t3-med-elephant"}),  # AI-suggested tag (pending)
        ("Educational", {"t3-med-elephant"}),  # Media.ai_categories JSON
        ("bEnGaL bAnDiPuR waterhole", {"t3-med-tiger"}),  # case-insensitive multi-word across fields
    ]

    for query_text, expected_ids in search_expectations:
        res = client.get("/api/media", params={"search": query_text}, headers=viewer_headers)
        assert res.status_code == 200, (query_text, res.text)
        got_ids = {item["id"] for item in res.json()["items"]}
        assert got_ids == expected_ids, (query_text, got_ids, expected_ids)

    # Searching an AI-suggested tag must never auto-verify or approve it
    ai_res = client.get("/api/media", params={"search": "ai_trail_silhouette"}, headers=viewer_headers)
    assert ai_res.status_code == 200
    ele = ai_res.json()["items"][0]
    assert "ai_trail_silhouette" in ele["ai_suggested_tags"]
    assert "ai_trail_silhouette" not in ele["verified_tags"]
    assert ele["review_status"] == "pending"

    # Rejected AI tags must not match plain-word search
    rej_res = client.get("/api/media", params={"search": "false_zebra_hallucination"}, headers=viewer_headers)
    assert rej_res.status_code == 200
    assert rej_res.json()["total"] == 0

    # JSON key words ('confidence') should not falsely match ai_categories structure
    conf_res = client.get("/api/media", params={"search": "confidence"}, headers=viewer_headers)
    assert conf_res.status_code == 200
    assert conf_res.json()["total"] == 0

    # Empty & whitespace search handled safely; multiple matching tags never duplicate rows
    empty_res = client.get("/api/media", params={"search": "   "}, headers=viewer_headers)
    assert empty_res.status_code == 200
    assert empty_res.json()["total"] == 5

    dup_res = client.get("/api/media", params={"search": "stripe_cam"}, headers=viewer_headers)
    assert dup_res.status_code == 200
    assert dup_res.json()["total"] == 1
    assert len(dup_res.json()["items"]) == 1
    assert dup_res.json()["items"][0]["id"] == "t3-med-tiger"


def test_task3_all_filters_combined_pagination_reset_and_filter_options(
    client, db_session, viewer_headers, admin_headers
):
    _seed_search_corpus(db_session)

    # Individual filters
    assert {m["id"] for m in client.get("/api/media?media_type=video", headers=viewer_headers).json()["items"]} == {
        "t3-med-elephant"
    }
    assert {m["id"] for m in client.get("/api/media?species=Cuon+alpinus", headers=viewer_headers).json()["items"]} == {
        "t3-med-dhole-1",
        "t3-med-dhole-2",
        "t3-med-dhole-3",
    }
    assert {m["id"] for m in client.get("/api/media?location=Kabini", headers=viewer_headers).json()["items"]} == {
        "t3-med-elephant"
    }
    assert {m["id"] for m in client.get("/api/media?photographer=Ananya+Rao", headers=viewer_headers).json()["items"]} == {
        "t3-med-tiger",
        "t3-med-dhole-1",
        "t3-med-dhole-2",
        "t3-med-dhole-3",
    }
    assert {
        m["id"] for m in client.get("/api/media?programme=Carnivore+Corridor+Study", headers=viewer_headers).json()["items"]
    } == {"t3-med-tiger", "t3-med-dhole-1", "t3-med-dhole-2", "t3-med-dhole-3"}
    assert {
        m["id"] for m in client.get("/api/media?date_from=2025-03-01&date_to=2025-03-15", headers=viewer_headers).json()["items"]
    } == {"t3-med-elephant"}
    assert {m["id"] for m in client.get("/api/media?review_status=verified", headers=viewer_headers).json()["items"]} == {
        "t3-med-tiger",
        "t3-med-dhole-1",
    }
    assert {m["id"] for m in client.get("/api/media?usage_rights=cleared", headers=viewer_headers).json()["items"]} == {
        "t3-med-tiger"
    }
    assert {m["id"] for m in client.get("/api/media?usage_rights=restricted", headers=viewer_headers).json()["items"]} == {
        "t3-med-dhole-1"
    }
    assert {m["id"] for m in client.get("/api/media?usage_rights=unclear", headers=viewer_headers).json()["items"]} == {
        "t3-med-dhole-2"
    }
    assert {m["id"] for m in client.get("/api/media?usage_rights=unknown", headers=viewer_headers).json()["items"]} == {
        "t3-med-dhole-3"
    }
    assert {
        m["id"] for m in client.get("/api/media?usage_rights=pending_verification", headers=viewer_headers).json()["items"]
    } == {"t3-med-elephant"}
    assert {
        m["id"] for m in client.get("/api/media", params={"category": "Nature & Wildlife"}, headers=viewer_headers).json()["items"]
    } == {"t3-med-tiger", "t3-med-dhole-1", "t3-med-dhole-2"}

    # Combined plain-word search + multiple filters
    combined = client.get(
        "/api/media",
        params={
            "search": "fireline_patrol",
            "species": "Dhole",
            "location": "Nagarahole Sector B",
            "photographer": "Ananya Rao",
            "programme": "Carnivore Corridor Study",
            "media_type": "image",
            "review_status": "verified",
            "usage_rights": "restricted",
            "category": "Nature & Wildlife",
            "date_from": "2025-04-01",
            "date_to": "2025-04-05",
        },
        headers=viewer_headers,
    )
    assert combined.status_code == 200
    assert [m["id"] for m in combined.json()["items"]] == ["t3-med-dhole-1"]

    # Pagination after applying filters (3 Dhole rows, page_size=2)
    p1 = client.get(
        "/api/media",
        params={"species": "Dhole", "sort_by": "name_asc", "page": 1, "page_size": 2},
        headers=viewer_headers,
    ).json()
    p2 = client.get(
        "/api/media",
        params={"species": "Dhole", "sort_by": "name_asc", "page": 2, "page_size": 2},
        headers=viewer_headers,
    ).json()
    assert p1["total"] == 3
    assert p2["total"] == 3
    assert [m["id"] for m in p1["items"]] == ["t3-med-dhole-1", "t3-med-dhole-2"]
    assert [m["id"] for m in p2["items"]] == ["t3-med-dhole-3"]

    # Passing 'all' / resetting filters returns complete accessible archive
    reset_res = client.get(
        "/api/media",
        params={
            "species": "all",
            "location": "all",
            "photographer": "all",
            "programme": "all",
            "category": "all",
            "media_type": "all",
            "review_status": "all",
            "usage_rights": "all",
        },
        headers=viewer_headers,
    )
    assert reset_res.status_code == 200
    assert reset_res.json()["total"] == 5

    # Filter options populated strictly from authorized indexed records
    viewer_opts = client.get("/api/media/filter-options", headers=viewer_headers).json()
    assert viewer_opts["total_accessible"] == 5
    assert "Bengal Tiger" in viewer_opts["species"]
    assert "Bandipur Reserve" in viewer_opts["locations"]
    assert "Ananya Rao" in viewer_opts["photographers"]
    assert "Carnivore Corridor Study" in viewer_opts["programmes"]
    assert "Nature & Wildlife" in viewer_opts["categories"]
    # Private admin values NEVER leak to unauthorized viewer filter options
    assert "Indian Leopard" not in viewer_opts["species"]
    assert "Confidential Sanctuary Zone X" not in viewer_opts["locations"]
    assert "Private Ranger Lead" not in viewer_opts["photographers"]
    assert "Sensitive Anti-Poaching Programme" not in viewer_opts["programmes"]

    # Admin sees all 6 records and private filter options
    admin_opts = client.get("/api/media/filter-options", headers=admin_headers).json()
    assert admin_opts["total_accessible"] == 6
    assert "Indian Leopard" in admin_opts["species"]


def test_task3_search_and_filters_preserve_privacy_and_rights_enforcement(
    client, db_session, viewer_headers, admin_headers
):
    _seed_search_corpus(db_session)

    # Unauthorized viewer searching private metadata terms receives 0 results across both endpoints
    for q in ("SECRET_LEOPARD", "Confidential Sanctuary", "confidential_gps_leak", "private_leopard_ai_tag"):
        media_res = client.get("/api/media", params={"search": q}, headers=viewer_headers)
        assert media_res.status_code == 200
        assert media_res.json()["total"] == 0

        global_res = client.get("/api/search", params={"q": q}, headers=viewer_headers)
        assert global_res.status_code == 200
        assert global_res.json()["media"] == []

    # Filtering by private photographer/programme also returns 0 to viewer
    assert (
        client.get("/api/media", params={"photographer": "Private Ranger Lead"}, headers=viewer_headers).json()["total"]
        == 0
    )

    # Searching a restricted/unclear image leaves external-use enforcement strictly intact (HTTP 422)
    search_restricted = client.get("/api/media", params={"search": "fireline_patrol"}, headers=admin_headers).json()
    assert len(search_restricted["items"]) == 3
    for item in search_restricted["items"]:
        assert item["external_use_status"] == "blocked"
        ext_try = client.post(
            f"/api/media/{item['id']}/external-use",
            json={"approved": True, "reason": "Bypass test"},
            headers=admin_headers,
        )
        assert ext_try.status_code == 422
