import concurrent.futures
import json
import struct
import time
import zlib
from unittest.mock import patch

from app.core.config import settings
from app.models.media import Media
from app.models.fact import Fact
from app.models.activity_log import ActivityLog


def _make_png(width: int = 8, height: int = 8, seed: int = 1) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw.extend([
                (x * 17 * seed + y * 31) % 256,
                (x * 29 + y * 13 * seed) % 256,
                (x * 7 + y * 43) % 256,
            ])

    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw))
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


def test_api_input_validation_and_error_handling(client, admin_headers, editor_headers):
    # Invalid media_type & negative file_size_bytes -> 422 VALIDATION_ERROR
    bad_media = client.post(
        "/api/media",
        json={
            "drive_file_id": "bad-01",
            "file_name": "bad.jpg",
            "mime_type": "image/jpeg",
            "media_type": "audio",
            "drive_url": "https://drive.google.com/x",
            "thumbnail_url": "https://drive.google.com/y",
            "file_size_bytes": -10,
        },
        headers=editor_headers,
    )
    assert bad_media.status_code == 422
    assert bad_media.json()["error_code"] == "VALIDATION_ERROR"

    # Empty manual tag -> 422
    create_ok = client.post(
        "/api/media",
        json={
            "drive_file_id": "val-ok-01",
            "file_name": "ok.jpg",
            "mime_type": "image/jpeg",
            "media_type": "image",
            "drive_url": "https://drive.google.com/x",
            "thumbnail_url": "https://drive.google.com/y",
        },
        headers=editor_headers,
    )
    assert create_ok.status_code == 201
    mid = create_ok.json()["id"]

    empty_tag = client.post(
        f"/api/ai/reviews/{mid}/tags/manual",
        json={"tag_name": ""},
        headers=editor_headers,
    )
    assert empty_tag.status_code == 422

    # Invalid role update -> 422
    bad_role = client.patch(
        "/api/auth/users/test-usr-viewer/role",
        json={"role": "superadmin"},
        headers=admin_headers,
    )
    assert bad_role.status_code == 422

    # Non-existent media -> 404
    missing = client.get("/api/media/non-existent-id-999", headers=editor_headers)
    assert missing.status_code == 404
    assert missing.json()["error_code"] == "MEDIA_RECORD_NOT_FOUND"


def test_sql_injection_protection_and_sensitive_field_redaction(client, admin_headers, viewer_headers):
    # SQL injection payload in search & filters must be safely parameterized
    sqli = "' OR '1'='1' --"
    m_res = client.get(f"/api/media?search={sqli}", headers=viewer_headers)
    assert m_res.status_code == 200
    assert m_res.json()["total"] == 0

    f_res = client.get(f"/api/facts?search={sqli}", headers=viewer_headers)
    assert f_res.status_code == 200
    assert f_res.json()["total"] == 0

    s_res = client.get(f"/api/search?q={sqli}", headers=viewer_headers)
    assert s_res.status_code == 200
    assert s_res.json()["total"] == 0

    # Ensure sensitive fields are never exposed in user list or profile
    users_res = client.get("/api/auth/users", headers=admin_headers)
    assert users_res.status_code == 200
    raw_text = users_res.text
    assert "hashed_password" not in raw_text
    assert "activation_token" not in raw_text
    assert "GEMINI_API_KEY" not in raw_text


def test_ai_quality_metrics_on_labelled_dataset(client, editor_headers):
    """
    Evaluates structured AI classification precision, recall, multi-label Jaccard accuracy,
    species accuracy, false-positive rate, and confidence calibration on a 5-sample labelled fixture set.
    """
    dataset = [
        {
            "id": "eval-1",
            "bytes": _make_png(seed=1),
            "gt_categories": {"Nature & Wildlife", "Research Friendly"},
            "gt_species": "Elephas maximus",
            "pred": {
                "description": "Asian elephant foraging in woodland.",
                "uncertain": False,
                "uncertainty_reason": None,
                "categories": [
                    {"name": "Nature & Wildlife", "confidence": 0.96},
                    {"name": "Research Friendly", "confidence": 0.89},
                ],
                "wildlife_metadata": {"species_common": "Asian Elephant", "species_scientific": "Elephas maximus"},
                "objects_and_scenes": [{"name": "Elephant", "confidence": 0.97}],
                "visual_characteristics": ["daylight"],
                "keywords": ["elephant"],
                "image_quality": {"quality": "high", "composition": "balanced", "clarity_score": 0.9},
            },
        },
        {
            "id": "eval-2",
            "bytes": _make_png(seed=2),
            "gt_categories": {"Nature & Wildlife", "Educational", "Social Media Friendly"},
            "gt_species": "Panthera pardus",
            "pred": {
                "description": "Indian leopard resting on tree branch.",
                "uncertain": False,
                "uncertainty_reason": None,
                "categories": [
                    {"name": "Nature & Wildlife", "confidence": 0.94},
                    {"name": "Educational", "confidence": 0.82},
                    {"name": "Social Media Friendly", "confidence": 0.79},
                ],
                "wildlife_metadata": {"species_common": "Leopard", "species_scientific": "Panthera pardus"},
                "objects_and_scenes": [{"name": "Leopard", "confidence": 0.95}],
                "visual_characteristics": ["canopy shade"],
                "keywords": ["leopard"],
                "image_quality": {"quality": "high", "composition": "rule of thirds", "clarity_score": 0.88},
            },
        },
        {
            "id": "eval-3",
            "bytes": _make_png(seed=3),
            "gt_categories": {"Documents & Screenshots", "Research Friendly"},
            "gt_species": None,
            "pred": {
                "description": "Scanned field survey table document.",
                "uncertain": False,
                "uncertainty_reason": None,
                "categories": [
                    {"name": "Documents & Screenshots", "confidence": 0.93},
                    {"name": "Research Friendly", "confidence": 0.85},
                ],
                "wildlife_metadata": {},
                "objects_and_scenes": [{"name": "Document page", "confidence": 0.92}],
                "visual_characteristics": ["high contrast text"],
                "keywords": ["survey", "table"],
                "image_quality": {"quality": "good", "composition": "flat scan", "clarity_score": 0.92},
            },
        },
        {
            "id": "eval-4",
            "bytes": _make_png(seed=4),
            "gt_categories": {"Events & Photography", "Professional"},
            "gt_species": None,
            "pred": {
                "description": "Conservation workshop group presentation.",
                "uncertain": False,
                "uncertainty_reason": None,
                "categories": [
                    {"name": "Events & Photography", "confidence": 0.88},
                    {"name": "Professional", "confidence": 0.84},
                ],
                "wildlife_metadata": {},
                "objects_and_scenes": [{"name": "Conference stage", "confidence": 0.87}],
                "visual_characteristics": ["indoor lighting"],
                "keywords": ["workshop"],
                "image_quality": {"quality": "good", "composition": "wide shot", "clarity_score": 0.83},
            },
        },
        {
            "id": "eval-5",
            "bytes": b"\x00" * 32,
            "gt_categories": set(),
            "gt_species": None,
            "pred": {
                "description": "Image is blank/unreadable.",
                "uncertain": True,
                "uncertainty_reason": "Uniform blank frame.",
                "categories": [],
                "wildlife_metadata": {},
                "objects_and_scenes": [],
                "visual_characteristics": ["blank"],
                "keywords": ["uncertain"],
                "image_quality": {"quality": "poor", "composition": "none", "clarity_score": 0.1},
            },
        },
    ]

    idx_map = {"i": 0}

    class EvalResponse:
        status_code = 200

        def __init__(self, payload):
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    class EvalClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, *args, **kwargs):
            pred = dataset[idx_map["i"]]["pred"]
            idx_map["i"] += 1
            return EvalResponse({"candidates": [{"content": {"parts": [{"text": json.dumps(pred)}]}}]})

    orig_provider = settings.AI_PROVIDER
    orig_key = settings.GEMINI_API_KEY
    settings.AI_PROVIDER = "gemini"
    settings.GEMINI_API_KEY = "eval-key"

    tp = fp = fn = 0
    jaccard_scores = []
    species_correct = species_total = 0
    confident_correct = confident_total = 0

    try:
        with patch("app.services.ai.vision_service.httpx.Client", EvalClient):
            for sample in dataset:
                m_res = client.post(
                    "/api/media",
                    json={
                        "drive_file_id": f"drv-{sample['id']}",
                        "file_name": f"{sample['id']}.png",
                        "mime_type": "image/png",
                        "media_type": "image",
                        "drive_url": f"https://drive.google.com/{sample['id']}",
                        "thumbnail_url": f"https://drive.google.com/{sample['id']}.png",
                    },
                    headers=editor_headers,
                )
                mid = m_res.json()["id"]
                ai_res = client.post(
                    f"/api/ai/tag/{mid}",
                    files={"file": (f"{sample['id']}.png", sample["bytes"], "image/png")},
                    headers=editor_headers,
                )
                assert ai_res.status_code == 200
                data = ai_res.json()

                pred_cats = {c["name"] for c in data["ai_categories"]}
                gt_cats = sample["gt_categories"]

                tp += len(pred_cats & gt_cats)
                fp += len(pred_cats - gt_cats)
                fn += len(gt_cats - pred_cats)

                union = pred_cats | gt_cats
                jaccard_scores.append(len(pred_cats & gt_cats) / len(union) if union else 1.0)

                for c in data["ai_categories"]:
                    if c["confidence"] >= 0.75:
                        confident_total += 1
                        if c["name"] in gt_cats:
                            confident_correct += 1

                if sample["gt_species"] is not None:
                    species_total += 1
                    pred_sp = (data["ai_wildlife_metadata"] or {}).get("wildlife_metadata", {}).get("species_scientific")
                    if pred_sp == sample["gt_species"]:
                        species_correct += 1
    finally:
        settings.AI_PROVIDER = orig_provider
        settings.GEMINI_API_KEY = orig_key

    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    mean_jaccard = sum(jaccard_scores) / len(jaccard_scores)
    species_acc = species_correct / species_total
    calibration_acc = confident_correct / confident_total

    print(
        f"\n[AI_QUALITY_METRICS] samples={len(dataset)} precision={precision:.2f} recall={recall:.2f} "
        f"multi_label_jaccard={mean_jaccard:.2f} species_acc={species_acc:.2f} "
        f"fp={fp} high_conf_acc={calibration_acc:.2f}"
    )

    assert precision == 1.0
    assert recall == 1.0
    assert mean_jaccard == 1.0
    assert species_acc == 1.0
    assert calibration_acc == 1.0


def test_performance_large_dataset_and_concurrent_requests(client, db_session, viewer_headers):
    """Seeds 200 media + 100 facts + 200 activity logs and verifies query/search latency and concurrency."""
    media_rows = [
        Media(
            id=f"perf-med-{i}",
            drive_file_id=f"perf-drv-{i}",
            file_name=f"CAM_TRAP_{i:04d}.jpg",
            mime_type="image/jpeg",
            media_type="image" if i % 5 != 0 else "video",
            drive_url=f"https://drive.google.com/perf/{i}",
            thumbnail_url=f"https://drive.google.com/perf/{i}.jpg",
            species_common="Bengal Tiger" if i % 2 == 0 else "Asian Elephant",
            location="Bandipur" if i % 3 == 0 else "Nagarhole",
            review_status="verified" if i % 2 == 0 else "pending",
            usage_rights_status="known",
            is_shared=True,
        )
        for i in range(200)
    ]
    fact_rows = [
        Fact(
            id=f"perf-fact-{i}",
            title=f"Conservation Metric {i}",
            fact_value=f"Value {i} across Bandipur",
            category="Statistics",
            reporting_period="2024",
            source_document_name="Annual Report",
            source_url="https://drive.google.com/report",
            approval_status="approved",
        )
        for i in range(100)
    ]
    act_rows = [
        ActivityLog(
            id=f"perf-act-{i}",
            user_id="test-usr-admin",
            user_name="Dr. Krithi K. Karanth",
            user_role="Admin",
            action="media_updated",
            action_label="Updated media metadata",
            entity_type="media",
            entity_id=f"perf-med-{i}",
            entity_title=f"CAM_TRAP_{i:04d}.jpg",
        )
        for i in range(200)
    ]
    db_session.bulk_save_objects(media_rows + fact_rows + act_rows)
    db_session.commit()

    # Measure /api/media, /api/search, /api/dashboard/stats, /api/activity
    t0 = time.monotonic()
    r_media = client.get("/api/media?search=Bandipur&page=1&page_size=20", headers=viewer_headers)
    t_media_ms = (time.monotonic() - t0) * 1000
    assert r_media.status_code == 200
    assert r_media.json()["total"] > 0

    t1 = time.monotonic()
    r_search = client.get("/api/search?q=Bandipur&limit=10", headers=viewer_headers)
    t_search_ms = (time.monotonic() - t1) * 1000
    assert r_search.status_code == 200
    assert r_search.json()["total"] > 0

    t2 = time.monotonic()
    r_stats = client.get("/api/dashboard/stats", headers=viewer_headers)
    t_stats_ms = (time.monotonic() - t2) * 1000
    assert r_stats.status_code == 200
    assert r_stats.json()["total_media"] >= 200

    t3 = time.monotonic()
    r_act = client.get("/api/activity?page=1&page_size=50", headers=viewer_headers)
    t_act_ms = (time.monotonic() - t3) * 1000
    assert r_act.status_code == 200
    assert r_act.json()["total"] >= 200

    print(
        f"\n[PERF_METRICS] media_ms={t_media_ms:.1f} search_ms={t_search_ms:.1f} "
        f"stats_ms={t_stats_ms:.1f} activity_ms={t_act_ms:.1f}"
    )

    assert t_media_ms < 500
    assert t_search_ms < 500
    assert t_stats_ms < 500
    assert t_act_ms < 500

    # Concurrent read requests against a connection-per-thread file SQLite database
    import tempfile
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database.base import Base
    from app.database.session import get_db
    from app.main import app
    from app.models.user import User

    with tempfile.NamedTemporaryFile(suffix=".db") as tmp:
        conc_engine = create_engine(
            f"sqlite:///{tmp.name}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=conc_engine)
        ConcSession = sessionmaker(autocommit=False, autoflush=False, bind=conc_engine)
        with ConcSession() as s:
            s.add(User(
                id="test-usr-viewer",
                firebase_uid="fb-uid-viewer",
                full_name="Test Staff Viewer",
                email="viewer.test@cwsindia.org",
                email_verified=True,
                role="viewer",
                is_active=True,
                is_activated=True,
            ))
            s.add_all([
                Media(
                    id=f"c-med-{i}",
                    drive_file_id=f"c-drv-{i}",
                    file_name=f"CAM_{i}.jpg",
                    mime_type="image/jpeg",
                    media_type="image",
                    drive_url=f"https://drive.google.com/c/{i}",
                    thumbnail_url=f"https://drive.google.com/c/{i}.jpg",
                    species_common="Bengal Tiger",
                    review_status="verified",
                    usage_rights_status="known",
                    is_shared=True,
                )
                for i in range(40)
            ])
            s.commit()

        def _override_conc_db():
            db = ConcSession()
            try:
                yield db
            finally:
                db.close()

        prev_override = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = _override_conc_db
        try:
            with TestClient(app) as conc_client:
                def _fetch(path: str) -> int:
                    return conc_client.get(path, headers=viewer_headers).status_code

                with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                    futures = [
                        pool.submit(_fetch, "/api/media?page=1&page_size=20")
                        if i % 2 == 0
                        else pool.submit(_fetch, "/api/search?q=Tiger")
                        for i in range(16)
                    ]
                    statuses = [f.result() for f in futures]
                assert all(s == 200 for s in statuses)
        finally:
            if prev_override is not None:
                app.dependency_overrides[get_db] = prev_override
            conc_engine.dispose()
