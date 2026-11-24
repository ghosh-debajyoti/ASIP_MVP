def test_create_and_get_media(client, editor_headers):
    payload = {
        "drive_file_id": "test_drive_tiger_001",
        "file_name": "TIGER_BANDIPUR_TEST.jpg",
        "mime_type": "image/jpeg",
        "media_type": "image",
        "drive_url": "https://drive.google.com/file/d/test_drive_tiger_001/view",
        "thumbnail_url": "https://images.unsplash.com/photo-tiger",
        "description": "Bengal tiger near waterhole in Bandipur",
        "species_common": "Bengal Tiger",
        "species_scientific": "Panthera tigris",
        "location": "Bandipur Tiger Reserve",
        "capture_date": "2024-02-01",
        "photographer": "CWS Field Researcher",
        "programme": "Tiger Monitoring",
        "keywords": ["tiger", "waterhole", "bandipur"],
        "usage_rights_status": "known",
        "usage_license": "CC-BY 4.0 CWS Archive",
    }
    response = client.post("/api/media", json=payload, headers=editor_headers)
    assert response.status_code == 201
    created = response.json()
    assert created["drive_file_id"] == "test_drive_tiger_001"
    assert created["review_status"] == "pending"

    # Get by id
    get_res = client.get(f"/api/media/{created['id']}", headers=editor_headers)
    assert get_res.status_code == 200
    assert get_res.json()["species_common"] == "Bengal Tiger"


def test_prevent_duplicate_drive_file_id(client, editor_headers):
    payload = {
        "drive_file_id": "duplicate_drive_id_999",
        "file_name": "TEST_FILE_1.jpg",
        "mime_type": "image/jpeg",
        "media_type": "image",
        "drive_url": "https://drive.google.com/file/d/dup/view",
        "thumbnail_url": "https://images.unsplash.com/photo-dup",
    }
    res1 = client.post("/api/media", json=payload, headers=editor_headers)
    assert res1.status_code == 201

    # Attempt second insertion with same drive_file_id
    res2 = client.post("/api/media", json=payload, headers=editor_headers)
    assert res2.status_code == 409
    assert res2.json()["error_code"] == "DUPLICATE_RESOURCE"


def test_media_search_and_filters(client, editor_headers, viewer_headers):
    # Add test items
    client.post(
        "/api/media",
        json={
            "drive_file_id": "filter_ele_01",
            "file_name": "ELEPHANT_CORRIDOR.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/ele/view",
            "thumbnail_url": "https://images.unsplash.com/photo-ele",
            "species_common": "Asian Elephant",
            "location": "Wayanad Corridor",
            "capture_date": "2023-05-10",
        },
        headers=editor_headers,
    )
    client.post(
        "/api/media",
        json={
            "drive_file_id": "filter_dhole_video_01",
            "file_name": "DHOLE_HUNTING.mp4",
            "mime_type": "video/mp4",
            "media_type": "video",
            "drive_url": "https://drive.google.com/file/d/dhole/view",
            "thumbnail_url": "https://images.unsplash.com/photo-dhole",
            "species_common": "Dhole",
            "location": "Nagarahole",
            "capture_date": "2023-08-15",
        },
        headers=editor_headers,
    )

    # Search for Elephant
    search_res = client.get("/api/media?search=Elephant", headers=viewer_headers)
    assert search_res.status_code == 200
    assert any("Elephant" in item["species_common"] for item in search_res.json()["items"])

    # Filter by video
    video_res = client.get("/api/media?media_type=video", headers=viewer_headers)
    assert video_res.status_code == 200
    assert all(item["media_type"] == "video" for item in video_res.json()["items"])


def test_update_media_metadata(client, editor_headers):
    create_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "update_meta_01",
            "file_name": "UPDATE_TEST.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/update/view",
            "thumbnail_url": "https://images.unsplash.com/photo-update",
            "location": "Initial Location",
        },
        headers=editor_headers,
    )
    media_id = create_res.json()["id"]

    patch_res = client.patch(
        f"/api/media/{media_id}",
        json={"location": "Updated Kudremukh National Park", "species_common": "Lion-tailed Macaque"},
        headers=editor_headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["location"] == "Updated Kudremukh National Park"
    assert patch_res.json()["species_common"] == "Lion-tailed Macaque"


def test_delete_media_index_admin_only(client, admin_headers, editor_headers):
    create_res = client.post(
        "/api/media",
        json={
            "drive_file_id": "delete_test_01",
            "file_name": "TO_BE_DELETED.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/file/d/del/view",
            "thumbnail_url": "https://images.unsplash.com/photo-del",
        },
        headers=editor_headers,
    )
    media_id = create_res.json()["id"]

    # Editor cannot delete media index
    editor_del = client.delete(f"/api/media/{media_id}", headers=editor_headers)
    assert editor_del.status_code == 403

    # Admin can delete media index
    admin_del = client.delete(f"/api/media/{media_id}", headers=admin_headers)
    assert admin_del.status_code == 200
    assert "Original Drive file was not modified" in admin_del.json()["message"]

    # Verify subsequent lookup is 404
    get_res = client.get(f"/api/media/{media_id}", headers=admin_headers)
    assert get_res.status_code == 404
