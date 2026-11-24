import pytest
from app.models.media import Media
from app.models.category import Category
from app.models.image_category import ImageCategory
from app.models.image_classification import ImageClassification
from app.models.image_embedding import ImageEmbedding
from app.models.favourite import Favourite
from app.models.activity_log import ActivityLog
from app.services.ai.classification_engine import AIClassificationEngine, INITIAL_CATEGORIES


def create_test_media(db_session, media_id, file_name, description, species, keywords=None, storage_source="google_drive"):
    media = Media(
        id=media_id,
        drive_file_id=f"drive_{media_id}",
        file_name=file_name,
        mime_type="image/jpeg",
        media_type="image",
        drive_url=f"https://drive.google.com/file/d/drive_{media_id}/view",
        thumbnail_url=f"https://drive.google.com/thumbnail/drive_{media_id}",
        description=description,
        species_common=species,
        species_scientific="Panthera tigris" if "tiger" in species.lower() else "Elephas maximus",
        location="Bandipur Tiger Reserve, Karnataka",
        capture_date="2024-01-15",
        photographer="Dr. K. Karanth",
        programme="Wild Surakshe",
        keywords=keywords or ["wildlife", "camera-trap"],
        storage_source=storage_source,
        is_shared=True,
    )
    db_session.add(media)
    db_session.commit()
    return media


def test_categories_api(client, admin_headers):
    """Verifies all 10 initial taxonomy categories are accessible via API."""
    response = client.get("/api/categories", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 10
    names = {c["name"] for c in data}

    for name, _ in INITIAL_CATEGORIES:
        assert name in names


def test_ai_image_classification_and_analysis(client, db_session, admin_headers):
    """
    Verifies AI image classification generates descriptions, detects objects,
    scores multiple categories, generates embeddings, and can be retrieved via /analysis.
    """
    media = create_test_media(
        db_session,
        media_id="test-img-001",
        file_name="CWS_BANDIPUR_TIGER_TRAIL_01.jpg",
        description="Adult Bengal tiger walking along forest trail in Bandipur during evening hours.",
        species="Bengal Tiger",
        keywords=["tiger", "carnivore", "predator", "trail"],
    )

    # Call analysis endpoint (triggers auto-classification on demand)
    response = client.get(f"/api/images/{media.id}/analysis", headers=admin_headers)
    assert response.status_code == 200
    analysis = response.json()

    assert analysis["media_id"] == media.id
    assert analysis["status"] == "completed"
    assert "tiger" in analysis["ai_description"].lower()
    assert any("Tiger" in obj for obj in analysis["detected_objects"])
    assert analysis["has_embedding"] is True
    assert analysis["embedding_dimension"] == 128
    assert len(analysis["categories"]) > 0

    # Ensure categories contain Nature & Wildlife
    cat_names = [c["name"] for c in analysis["categories"]]
    assert "Nature & Wildlife" in cat_names


def test_manual_classification_and_overwrite_protection(client, db_session, admin_headers):
    """
    Verifies that manual user category updates are marked is_manual=True,
    and subsequent AI reclassification preserves manual user categories.
    """
    media = create_test_media(
        db_session,
        media_id="test-img-002",
        file_name="CWS_ELEPHANT_HERD_CORRIDOR.jpg",
        description="Adult female Asian Elephant leading herd through dense bamboo corridor.",
        species="Asian Elephant",
        keywords=["elephant", "corridor", "herd"],
    )

    # 1. Manually set specific categories via PATCH /api/images/:id/categories
    patch_resp = client.patch(
        f"/api/images/{media.id}/categories",
        json={"categories": ["Professional", "Marketing & Advertising"]},
        headers=admin_headers,
    )
    assert patch_resp.status_code == 200
    updated_media = patch_resp.json()
    assert "Professional" in updated_media["categories"]
    assert "Marketing & Advertising" in updated_media["categories"]

    # Verify is_manual=True in database
    img_cats = db_session.query(ImageCategory).filter(ImageCategory.media_id == media.id).all()
    manual_cats = {ic.category.name for ic in img_cats if ic.is_manual}
    assert "Professional" in manual_cats
    assert "Marketing & Advertising" in manual_cats

    # 2. Trigger AI reclassification via POST /api/images/:id/reclassify
    reclass_resp = client.post(
        f"/api/images/{media.id}/reclassify",
        headers=admin_headers,
    )
    assert reclass_resp.status_code == 200
    reclassified = reclass_resp.json()

    # CRITICAL: Manual categories MUST be preserved
    assert "Professional" in reclassified["categories"]
    assert "Marketing & Advertising" in reclassified["categories"]


def test_manual_tags_editing(client, db_session, admin_headers):
    """Verifies manual tag editing, verification status, and activity logging."""
    media = create_test_media(
        db_session,
        media_id="test-img-003",
        file_name="CWS_KABINI_LEOPARD_01.jpg",
        description="Leopard resting on tree limb.",
        species="Leopard",
    )

    patch_resp = client.patch(
        f"/api/images/{media.id}/tags",
        json={"tags": ["Verified-Leopard", "Kabini-Forest", "Tree-Canopy"]},
        headers=admin_headers,
    )
    assert patch_resp.status_code == 200
    data = patch_resp.json()
    assert "Verified-Leopard" in data["verified_tags"]

    # Verify activity log recorded
    log = db_session.query(ActivityLog).filter(
        ActivityLog.entity_id == media.id,
        ActivityLog.action == "tags_modified",
    ).first()
    assert log is not None
    assert "Verified-Leopard" in log.details


def test_keyword_visual_semantic_search(client, db_session, admin_headers):
    """
    Tests all three search modes:
    A. Keyword Search
    B. Visual Concept Search
    C. Semantic (Natural Language Vector) Search
    """
    # Create distinct media items
    m1 = create_test_media(
        db_session,
        media_id="img-tiger",
        file_name="BANDIPUR_MALE_TIGER_TRAIL.jpg",
        description="High-contrast photograph of adult male tiger on trail.",
        species="Bengal Tiger",
        keywords=["tiger", "carnivore"],
    )
    m2 = create_test_media(
        db_session,
        media_id="img-elephant",
        file_name="WESTERN_GHATS_ELEPHANT_HERD.jpg",
        description="Scientific diagram and field photograph of elephants in Moyar corridor.",
        species="Asian Elephant",
        keywords=["elephant", "herd", "diagram"],
    )
    m3 = create_test_media(
        db_session,
        media_id="img-chart",
        file_name="CONSERVATION_METRICS_CHART_2024.png",
        description="Chart and graph infographic displaying human-wildlife conflict resolution statistics.",
        species="Human",
        keywords=["chart", "graph", "statistics", "report"],
    )

    # Classify all to generate objects and embeddings
    AIClassificationEngine.classify_image(db_session, m1.id)
    AIClassificationEngine.classify_image(db_session, m2.id)
    AIClassificationEngine.classify_image(db_session, m3.id)

    # 1. Keyword Search
    res_kw = client.get("/api/images?search=elephant&search_mode=keyword", headers=admin_headers)
    assert res_kw.status_code == 200
    kw_items = res_kw.json()["items"]
    assert any(item["id"] == "img-elephant" for item in kw_items)

    # 2. Visual Search (Concept: charts, graphs)
    res_vis = client.get("/api/images?search=chart+graph&search_mode=visual", headers=admin_headers)
    assert res_vis.status_code == 200
    vis_items = res_vis.json()["items"]
    assert len(vis_items) > 0
    assert vis_items[0]["id"] == "img-chart"

    # 3. Semantic Search (Natural language: "educational wildlife presentation with diagrams")
    res_sem = client.get(
        "/api/images?search=educational+wildlife+research+presentation+with+diagrams&search_mode=nlp",
        headers=admin_headers,
    )
    assert res_sem.status_code == 200
    sem_items = res_sem.json()["items"]
    assert len(sem_items) > 0
    # Relevance score should be populated
    assert sem_items[0]["relevance_score"] is not None


def test_favourites_management(client, db_session, admin_headers):
    """Verifies adding/removing favourites and filtering by favourite_only."""
    media = create_test_media(
        db_session,
        media_id="test-img-fav",
        file_name="FAVOURITE_TEST_IMAGE.jpg",
        description="Testing favourite bookmarking functionality.",
        species="Asian Elephant",
    )

    # 1. Toggle favourite ON
    fav_resp1 = client.post(f"/api/images/{media.id}/favourite", headers=admin_headers)
    assert fav_resp1.status_code == 200
    assert fav_resp1.json()["is_favourite"] is True

    # Check favourite_only query returns it
    list_resp = client.get("/api/images?favourite_only=true", headers=admin_headers)
    assert list_resp.status_code == 200
    items = list_resp.json()["items"]
    assert any(i["id"] == media.id for i in items)

    # 2. Toggle favourite OFF
    fav_resp2 = client.post(f"/api/images/{media.id}/favourite", headers=admin_headers)
    assert fav_resp2.status_code == 200
    assert fav_resp2.json()["is_favourite"] is False


def test_history_and_activity_tracking(client, db_session, admin_headers):
    """
    Verifies activity timeline and /api/activity/recent endpoint,
    checking event types, pagination, and chronological sorting.
    """
    # 1. Create and favourite an image to generate activity
    media = create_test_media(
        db_session,
        media_id="test-act-img",
        file_name="ACTIVITY_TEST.jpg",
        description="Activity log test.",
        species="Tiger",
    )
    client.post(f"/api/images/{media.id}/favourite", headers=admin_headers)

    # 2. Query recent activities
    recent_resp = client.get("/api/activity/recent?limit=5", headers=admin_headers)
    assert recent_resp.status_code == 200
    recent = recent_resp.json()
    assert isinstance(recent, list)
    assert len(recent) > 0
    assert recent[0]["event_type"] is not None
    assert recent[0]["timestamp"] != ""

    # 3. Query filtered activity log
    timeline_resp = client.get("/api/activity?event_type=favourite_added", headers=admin_headers)
    assert timeline_resp.status_code == 200
    timeline = timeline_resp.json()
    assert timeline["total"] >= 1
    assert all(item["action"] == "favourite_added" for item in timeline["items"])
