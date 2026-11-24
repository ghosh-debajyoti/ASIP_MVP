def test_get_drive_sync_status(client, viewer_headers):
    response = client.get("/api/drive/sync-status", headers=viewer_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "connected" in data
    assert "sync_state" in data
    assert "files_scanned" in data


def test_trigger_drive_synchronisation(client, editor_headers):
    sync_res = client.post("/api/drive/sync", headers=editor_headers)
    assert sync_res.status_code == 200
    data = sync_res.json()
    assert data["success"] is True
    assert data["sync_state"] == "success"
    assert data["files_scanned"] > 0

    # Ensure no duplicates on repeated synchronisation
    sync_res_again = client.post("/api/drive/sync", headers=editor_headers)
    assert sync_res_again.status_code == 200
    data2 = sync_res_again.json()
    assert data2["new_indexed"] == 0  # No new files inserted on duplicate run
    assert data2["updated_indexed"] > 0
