import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models.user import User
from app.models.media import Media
from app.models.media_tag import MediaTag
from app.models.fact import Fact
from app.models.activity_log import ActivityLog
from app.models.sync_log import SyncLog
from app.models.category import Category
from app.models.image_classification import ImageClassification
from app.models.image_embedding import ImageEmbedding
from app.services.ai.classification_engine import AIClassificationEngine


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Always ensure categories are seeded
        AIClassificationEngine.ensure_categories_seeded(db)

        # Check if already seeded
        if db.query(User).count() > 0:
            print("Users already seeded. Checking AI classifications and embeddings...")
            media_items = db.query(Media).all()
            for m in media_items:
                if not m.embedding or not m.image_categories:
                    try:
                        AIClassificationEngine.classify_image(db, m.id)
                    except Exception as e:
                        print(f"Classification note for {m.id}: {e}")
            db.commit()
            print("Successfully verified CWS database seeding!")
            return

        print("Seeding initial CWS archive dataset...")

        # 1. Users
        users = [
            User(
                id="usr-debajyoti",
                full_name="Debajyoti Ghosh",
                email="debajyoti0607@gmail.com",
                role="admin",
                title="Administrator & Systems Lead",
                organisation="Centre for Wildlife Studies (CWS)",
                is_active=True,
                is_activated=True,
            ),
            User(
                id="usr-admin",
                full_name="Dr. Krithi K. Karanth",
                email="krithi.karanth@cwsindia.org",
                role="admin",
                title="Chief Conservation Scientist & Admin",
                organisation="Centre for Wildlife Studies (CWS)",
                is_active=True,
                is_activated=True,
            ),
            User(
                id="usr-reviewer",
                full_name="Dr. V. Menon",
                email="v.menon@cwsindia.org",
                role="reviewer",
                title="Lead Ecologist & Fact Reviewer",
                is_active=True,
            ),
            User(
                id="usr-editor",
                full_name="M. Sharma",
                email="m.sharma@cwsindia.org",
                role="editor",
                title="Media & Outreach Coordinator",
                is_active=True,
            ),
            User(
                id="usr-viewer",
                full_name="Authorised CWS Staff",
                email="outreach.staff@cwsindia.org",
                role="viewer",
                title="Media Outreach Team",
                is_active=True,
            ),
        ]
        db.add_all(users)
        db.flush()

        # 2. Media Items & Detailed Tags
        media_records = [
            {
                "id": "med-001",
                "drive_file_id": "1A9xY8Z_elephant_bandipur_01",
                "file_name": "CWS_IMG_20231104_ELEPHANT_01.jpg",
                "drive_url": "https://drive.google.com/file/d/1A9xY8Z_elephant_bandipur_01/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 4821000,
                "description": "Adult female Asian Elephant leading herd through dense bamboo corridor near Moyar river basin.",
                "species_common": "Asian Elephant",
                "species_scientific": "Elephas maximus",
                "location": "Bandipur Tiger Reserve, Karnataka",
                "capture_date": "2023-11-04",
                "photographer": "Dr. K. Ranganathan",
                "programme": "Wild Surakshe Corridor Monitoring",
                "keywords": ["elephant", "corridor", "bamboo", "moyar", "herd", "western ghats"],
                "usage_rights_status": "known",
                "usage_license": "CC-BY-NC 4.0 CWS Archive",
                "credit_requirements": "Credit: Centre for Wildlife Studies / Dr. K. Ranganathan",
                "consent_status": "Authorised for scientific outreach and educational publications",
                "review_status": "verified",
                "tags": [
                    {"id": "t-1", "name": "Asian Elephant", "source": "manual", "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 11, 5, tzinfo=timezone.utc)},
                    {"id": "t-2", "name": "Bandipur", "source": "manual", "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 11, 5, tzinfo=timezone.utc)},
                    {"id": "t-3", "name": "Elephant", "source": "ai", "confidence": 0.98, "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 11, 5, tzinfo=timezone.utc)},
                    {"id": "t-4", "name": "Terrestrial animal", "source": "ai", "confidence": 0.89, "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 11, 5, tzinfo=timezone.utc)},
                    {"id": "t-5", "name": "Trunk", "source": "ai", "confidence": 0.94, "status": "suggested"},
                    {"id": "t-6", "name": "Tusk", "source": "ai", "confidence": 0.72, "status": "rejected", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 11, 5, tzinfo=timezone.utc)},
                ]
            },
            {
                "id": "med-002",
                "drive_file_id": "1B8wX7Y_tiger_camera_trap_04",
                "file_name": "CAMTRAP_GRID4B_20240115_TIGER_04.jpg",
                "drive_url": "https://drive.google.com/file/d/1B8wX7Y_tiger_camera_trap_04/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 3120000,
                "description": "Male Bengal Tiger captured during automated camera-trap census along trail ridge.",
                "species_common": "Bengal Tiger",
                "species_scientific": "Panthera tigris tigris",
                "location": "Nagarahole National Park, Karnataka",
                "capture_date": "2024-01-15",
                "photographer": "CWS Long-term Monitoring Team",
                "programme": "Tiger Population Demographics Study",
                "keywords": ["tiger", "camera-trap", "census", "nagarahole", "carnivore", "stripe-pattern"],
                "usage_rights_status": "restricted",
                "usage_license": "CWS Research Only - Restricted Publication",
                "credit_requirements": "Strict credit required. Do not disclose exact GPS coordinates publicly.",
                "consent_status": "Internal conservation research only",
                "review_status": "verified",
                "tags": [
                    {"id": "t-11", "name": "Bengal Tiger", "source": "ai", "confidence": 0.99, "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 1, 16, tzinfo=timezone.utc)},
                    {"id": "t-12", "name": "Tiger", "source": "ai", "confidence": 0.98, "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 1, 16, tzinfo=timezone.utc)},
                    {"id": "t-13", "name": "Camera Trap", "source": "manual", "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 1, 16, tzinfo=timezone.utc)},
                    {"id": "t-14", "name": "Individual ID: NH-M-114", "source": "manual", "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 1, 16, tzinfo=timezone.utc)},
                    {"id": "t-15", "name": "Whiskers", "source": "ai", "confidence": 0.81, "status": "suggested"},
                ]
            },
            {
                "id": "med-003",
                "drive_file_id": "1C7vW6X_leopard_rock_outcrop_08",
                "file_name": "CWS_LEOPARD_KABINI_20240210_RAW.jpg",
                "drive_url": "https://drive.google.com/file/d/1C7vW6X_leopard_rock_outcrop_08/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1456926631375-92c8ce872def?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1456926631375-92c8ce872def?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 6540000,
                "description": "Indian Leopard resting on granitic boulder near Kabini backwaters during early morning survey.",
                "species_common": "Indian Leopard",
                "species_scientific": "Panthera pardus fusca",
                "location": "Kabini, Nagarahole Buffer Zone",
                "capture_date": "2024-02-10",
                "photographer": "A. Nambiar",
                "programme": "Coexistence & Conflict Mitigation",
                "keywords": ["leopard", "kabini", "rock", "boulder", "predator", "buffer-zone"],
                "usage_rights_status": "known",
                "usage_license": "CC-BY 4.0 CWS Media Library",
                "credit_requirements": "Photo: A. Nambiar / Centre for Wildlife Studies",
                "consent_status": "Full public media rights granted by photographer",
                "review_status": "pending",
                "tags": [
                    {"id": "t-21", "name": "Leopard", "source": "ai", "confidence": 0.95, "status": "suggested"},
                    {"id": "t-22", "name": "Jaguar", "source": "ai", "confidence": 0.65, "status": "rejected", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 2, 11, tzinfo=timezone.utc)},
                    {"id": "t-23", "name": "Cheetah", "source": "ai", "confidence": 0.42, "status": "rejected", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 2, 11, tzinfo=timezone.utc)},
                    {"id": "t-24", "name": "Felidae", "source": "ai", "confidence": 0.92, "status": "suggested"},
                ]
            },
            {
                "id": "med-004",
                "drive_file_id": "1D6uV5W_dhole_pack_wayanad_02",
                "file_name": "DHOLE_PACK_BANDIPUR_ROAD_20231201.mp4",
                "drive_url": "https://drive.google.com/file/d/1D6uV5W_dhole_pack_wayanad_02/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1544979590-37e9b47eb705?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1544979590-37e9b47eb705?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "video/mp4",
                "media_type": "video",
                "file_size_bytes": 42100000,
                "description": "Video recording of a pack of seven Asiatic Wild Dogs (Dhole) crossing highway corridor at dusk.",
                "species_common": "Dhole / Asiatic Wild Dog",
                "species_scientific": "Cuon alpinus",
                "location": "Bandipur National Park, Karnataka",
                "capture_date": "2023-12-01",
                "photographer": "S. Gopinath",
                "programme": "Linear Infrastructure Wildlife Impact",
                "keywords": ["dhole", "wild dog", "pack", "highway", "crossing", "video", "bandipur"],
                "usage_rights_status": "known",
                "usage_license": "CWS Educational & News Media Use",
                "credit_requirements": "Credit: S. Gopinath / CWS Highway Ecology Study",
                "consent_status": "Approved for broadcast and press releases",
                "review_status": "verified",
                "tags": [
                    {"id": "t-31", "name": "Dhole", "source": "manual", "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 12, 2, tzinfo=timezone.utc)},
                    {"id": "t-32", "name": "Canidae", "source": "ai", "confidence": 0.94, "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 12, 2, tzinfo=timezone.utc)},
                    {"id": "t-33", "name": "Dog", "source": "ai", "confidence": 0.88, "status": "rejected", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 12, 2, tzinfo=timezone.utc)},
                ]
            },
            {
                "id": "med-005",
                "drive_file_id": "1E5tU4V_gaur_herd_bhadra_07",
                "file_name": "CAMTRAP_BHADRA_WATERHOLE_20240302_GAUR.jpg",
                "drive_url": "https://drive.google.com/file/d/1E5tU4V_gaur_herd_bhadra_07/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 3890000,
                "description": "Adult Gaur bull accompanied by sub-adult at natural waterhole in Bhadra sanctuary.",
                "species_common": "Gaur / Indian Bison",
                "species_scientific": "Bos gaurus",
                "location": "Bhadra Tiger Reserve, Karnataka",
                "capture_date": "2024-03-02",
                "photographer": "CWS Field Team 3",
                "programme": "Herbivore Density Estimation",
                "keywords": ["gaur", "bison", "waterhole", "bhadra", "ungulate", "herbivore"],
                "usage_rights_status": "unknown",
                "usage_license": "Pending rights determination",
                "credit_requirements": "Verify rights before external publication.",
                "consent_status": "Unspecified",
                "review_status": "pending",
                "tags": [
                    {"id": "t-41", "name": "Bovid", "source": "ai", "confidence": 0.93, "status": "suggested"},
                    {"id": "t-42", "name": "Cattle", "source": "ai", "confidence": 0.89, "status": "suggested"},
                    {"id": "t-43", "name": "Horn", "source": "ai", "confidence": 0.91, "status": "suggested"},
                ]
            },
            {
                "id": "med-006",
                "drive_file_id": "1F4sT3U_hornbill_canopy_valparai_12",
                "file_name": "CWS_HORNBILL_NESTING_VALPARAI_20240120.jpg",
                "drive_url": "https://drive.google.com/file/d/1F4sT3U_hornbill_canopy_valparai_12/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1549608276-5786777e6587?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1549608276-5786777e6587?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 5120000,
                "description": "Great Hornbill pair observed at emergent rainforest canopy nest cavity in tea plantation fragment.",
                "species_common": "Great Hornbill",
                "species_scientific": "Buceros bicornis",
                "location": "Valparai Plateau, Anamalai Hills, Tamil Nadu",
                "capture_date": "2024-01-20",
                "photographer": "P. Krishnan",
                "programme": "Rainforest Restoration & Canopy Connectivity",
                "keywords": ["hornbill", "canopy", "nesting", "valparai", "anamalai", "rainforest", "frugivore"],
                "usage_rights_status": "known",
                "usage_license": "CC-BY-SA 4.0 CWS Media",
                "credit_requirements": "Photo: P. Krishnan / CWS Western Ghats Project",
                "consent_status": "Granted for outreach and press use",
                "review_status": "verified",
                "tags": [
                    {"id": "t-51", "name": "Great hornbill", "source": "ai", "confidence": 0.97, "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 1, 21, tzinfo=timezone.utc)},
                    {"id": "t-52", "name": "Toucan", "source": "ai", "confidence": 0.61, "status": "rejected", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 1, 21, tzinfo=timezone.utc)},
                    {"id": "t-53", "name": "Beak", "source": "ai", "confidence": 0.95, "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 1, 21, tzinfo=timezone.utc)},
                ]
            },
            {
                "id": "med-007",
                "drive_file_id": "1G3rS2T_liontailed_macaque_silent_valley_03",
                "file_name": "LION_TAILED_MACAQUE_AGUMBE_20230918.jpg",
                "drive_url": "https://drive.google.com/file/d/1G3rS2T_liontailed_macaque_silent_valley_03/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1540573133985-87b6da6d54a9?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1540573133985-87b6da6d54a9?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 4200000,
                "description": "Lion-tailed Macaque feeding on Cullenia exarillata flowers in evergreen rainforest canopy.",
                "species_common": "Lion-tailed Macaque",
                "species_scientific": "Macaca silenus",
                "location": "Agumbe Rainforest, Karnataka",
                "capture_date": "2023-09-18",
                "photographer": "R. Kulkarni",
                "programme": "Endemic Primate Population Assessment",
                "keywords": ["macaque", "lion-tailed", "agumbe", "evergreen", "primate", "endemic"],
                "usage_rights_status": "restricted",
                "usage_license": "CWS Research Archive - Non-commercial academic only",
                "credit_requirements": "Mandatory attribution: R. Kulkarni / Centre for Wildlife Studies",
                "consent_status": "Limited to academic journals and CWS reports",
                "review_status": "pending",
                "tags": [
                    {"id": "t-61", "name": "Primate", "source": "ai", "confidence": 0.98, "status": "suggested"},
                    {"id": "t-62", "name": "Macaque", "source": "ai", "confidence": 0.91, "status": "suggested"},
                    {"id": "t-63", "name": "Baboon", "source": "ai", "confidence": 0.44, "status": "rejected", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2023, 9, 19, tzinfo=timezone.utc)},
                ]
            },
            {
                "id": "med-008",
                "drive_file_id": "1H2qR1S_wild_seve_community_meeting_05",
                "file_name": "WILD_SEVE_COMMUNITY_WORKSHOP_GUNDLUPET_20240228.jpg",
                "drive_url": "https://drive.google.com/file/d/1H2qR1S_wild_seve_community_meeting_05/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "image/jpeg",
                "media_type": "image",
                "file_size_bytes": 3450000,
                "description": "Wild Seve field coordinators conducting ex-gratia claim documentation workshop with local farmers.",
                "species_common": None,
                "species_scientific": None,
                "location": "Gundlupet Taluk, Bandipur Border",
                "capture_date": "2024-02-28",
                "photographer": "CWS Outreach Communications",
                "programme": "Wild Seve Human-Wildlife Coexistence",
                "keywords": ["wild seve", "community", "outreach", "farmers", "ex-gratia", "gundlupet", "workshop"],
                "usage_rights_status": "known",
                "usage_license": "CWS Institutional Outreach License",
                "credit_requirements": "Credit: Centre for Wildlife Studies Outreach Team",
                "consent_status": "Subject consent recorded in field register",
                "review_status": "verified",
                "tags": [
                    {"id": "t-71", "name": "Wild Seve", "source": "manual", "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 3, 1, tzinfo=timezone.utc)},
                    {"id": "t-72", "name": "Community Outreach", "source": "manual", "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 3, 1, tzinfo=timezone.utc)},
                    {"id": "t-73", "name": "People", "source": "ai", "confidence": 0.96, "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 3, 1, tzinfo=timezone.utc)},
                    {"id": "t-74", "name": "Workshop", "source": "ai", "confidence": 0.88, "status": "approved", "reviewed_by": "Dr. V. Menon", "reviewed_at": datetime(2024, 3, 1, tzinfo=timezone.utc)},
                ]
            },
            {
                "id": "med-009",
                "drive_file_id": "1J1pQ0R_elephant_herd_waterhole_video",
                "file_name": "ELEPHANT_WATERHOLE_KABINI_SUMMER_2024.mp4",
                "drive_url": "https://drive.google.com/file/d/1J1pQ0R_elephant_herd_waterhole_video/view",
                "thumbnail_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80",
                "preview_url": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=1600&q=85",
                "mime_type": "video/mp4",
                "media_type": "video",
                "file_size_bytes": 84300000,
                "description": "Video footage of multi-family elephant congregation bathing and mud-wallowing at Kabini reservoir.",
                "species_common": "Asian Elephant",
                "species_scientific": "Elephas maximus",
                "location": "Kabini Reservoir, Nagarahole",
                "capture_date": "2024-03-12",
                "photographer": "A. Nambiar",
                "programme": "Elephant Ethology & Social Dynamics",
                "keywords": ["elephant", "kabini", "waterhole", "bathing", "video", "congregation"],
                "usage_rights_status": "known",
                "usage_license": "CC-BY-NC 4.0 CWS Media Archive",
                "credit_requirements": "Credit: A. Nambiar / Centre for Wildlife Studies",
                "consent_status": "Open for non-commercial educational broadcasting",
                "review_status": "verified",
                "tags": [
                    {"id": "t-81", "name": "Asian Elephant", "source": "manual", "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 3, 13, tzinfo=timezone.utc)},
                    {"id": "t-82", "name": "Elephant", "source": "ai", "confidence": 0.99, "status": "approved", "reviewed_by": "M. Sharma", "reviewed_at": datetime(2024, 3, 13, tzinfo=timezone.utc)},
                    {"id": "t-83", "name": "Water", "source": "ai", "confidence": 0.92, "status": "suggested"},
                ]
            }
        ]

        for item in media_records:
            tags_data = item.pop("tags")
            m = Media(**item)
            db.add(m)
            db.flush()

            for t in tags_data:
                tag = MediaTag(
                    id=t["id"],
                    media_id=m.id,
                    tag_name=t["name"],
                    tag_source=t["source"],
                    confidence_score=t.get("confidence"),
                    verification_status=t["status"],
                    reviewed_by=t.get("reviewed_by"),
                    reviewed_at=t.get("reviewed_at"),
                )
                db.add(tag)

        # 3. Facts
        facts = [
            Fact(
                id="fact-001",
                title="Wild Seve Toll-Free Conflict Claims Processed (Annual)",
                fact_value="42,850+ human-wildlife conflict claims assisted through toll-free helpline across Bandipur and Nagarahole landscape.",
                description="Total cumulative claims filed for crop loss, property damage, and livestock predation assisted by CWS field coordinators.",
                category="Programme",
                reporting_period="July 2015 – March 2024",
                source_document_name="CWS Wild Seve 8-Year Landscape Impact Report (Doc Ref: CWS-WS-2024-V2)",
                source_drive_file_id="1K9zY8X_cws_wild_seve_impact_2024",
                source_url="https://drive.google.com/file/d/1K9zY8X_cws_wild_seve_impact_2024/view",
                approval_status="approved",
                approved_by="Dr. Krithi K. Karanth (Chief Conservation Scientist)",
                approved_at=datetime(2024, 4, 10, 14, 30, tzinfo=timezone.utc),
                last_reviewed_at=datetime(2024, 4, 10, 14, 30, tzinfo=timezone.utc),
                created_by="M. Sharma",
            ),
            Fact(
                id="fact-002",
                title="Wild Surakshe Rural Community Health & Safety Outreach",
                fact_value="520,000+ individuals reached across 4,800+ villages bordering wildlife sanctuaries in Karnataka and Goa.",
                description="Workshops focused on zoonotic disease prevention, emergency first-aid for wildlife encounters, and safe agricultural practices.",
                category="Conservation",
                reporting_period="April 2020 – December 2023",
                source_document_name="Wild Surakshe Comprehensive Phase-1 Evaluation Report",
                source_drive_file_id="1L8yX7W_wild_surakshe_phase1_eval",
                source_url="https://drive.google.com/file/d/1L8yX7W_wild_surakshe_phase1_eval/view",
                approval_status="approved",
                approved_by="Dr. Krithi K. Karanth (Chief Conservation Scientist)",
                approved_at=datetime(2024, 2, 18, 10, 15, tzinfo=timezone.utc),
                last_reviewed_at=datetime(2024, 2, 18, 10, 15, tzinfo=timezone.utc),
                created_by="M. Sharma",
            ),
            Fact(
                id="fact-003",
                title="Wild Shaale Environmental Education Student Reach",
                fact_value="38,000+ rural schoolchildren graduated through the 4-day environmental curriculum across 750+ government schools.",
                description="Curriculum designed to nurture empathy for local wildlife, reduce fear, and teach conflict avoidance protocols.",
                category="Programme",
                reporting_period="2018 – 2023 Academic Cycle",
                source_document_name="Wild Shaale Programmatic Overview & Academic Assessment 2023",
                source_drive_file_id="1M7xW6V_wild_shaale_annual_2023",
                source_url="https://drive.google.com/file/d/1M7xW6V_wild_shaale_annual_2023/view",
                approval_status="approved",
                approved_by="M. Sharma (Director of Outreach)",
                approved_at=datetime(2023, 12, 15, 16, 0, tzinfo=timezone.utc),
                last_reviewed_at=datetime(2023, 12, 15, 16, 0, tzinfo=timezone.utc),
                created_by="M. Sharma",
            ),
            Fact(
                id="fact-004",
                title="Camera Trap Effort in Western Ghats Ecological Corridors",
                fact_value="22,400+ trap-nights logged in fragmented corridors between Nagarahole, Wayanad, and Bandipur.",
                description="Systematic photo-capture census monitoring tiger, leopard, and large herbivore movement across highway choke points.",
                category="Statistics",
                reporting_period="November 2022 – May 2023 Survey Season",
                source_document_name="Western Ghats Carnivore Metapopulation Technical Monograph #14",
                source_drive_file_id="1N6wV5U_camtrap_effort_monograph_14",
                source_url="https://drive.google.com/file/d/1N6wV5U_camtrap_effort_monograph_14/view",
                approval_status="approved",
                approved_by="Dr. V. Menon (Lead Ecologist)",
                approved_at=datetime(2023, 9, 1, 11, 45, tzinfo=timezone.utc),
                last_reviewed_at=datetime(2023, 9, 1, 11, 45, tzinfo=timezone.utc),
                created_by="Dr. V. Menon",
            ),
            Fact(
                id="fact-005",
                title="Ex-Gratia Compensation Payout Velocity (Average Duration)",
                fact_value="Average payout assistance turnaround reduced to 64 days compared to baseline of 180+ days.",
                description="Measurement of elapsed time from farmer claim submission via Wild Seve to receipt of government ex-gratia bank transfer.",
                category="Statistics",
                reporting_period="Calendar Year 2024 Q1 Audit",
                source_document_name="Wild Seve Operational Metrics & Audit Brief Q1-2024",
                source_drive_file_id="1P5vU4T_wild_seve_q1_2024_audit",
                source_url="https://drive.google.com/file/d/1P5vU4T_wild_seve_q1_2024_audit/view",
                approval_status="pending",
                approved_by=None,
                approved_at=None,
                last_reviewed_at=None,
                created_by="M. Sharma",
            ),
            Fact(
                id="fact-006",
                title="Voluntary Village Resettlement Assistance Count",
                fact_value="984 families assisted in voluntary, equitable relocation from core tiger habitats to agro-suitable buffer settlements.",
                description="Documentation of families voluntarily relocated with comprehensive land grants and government compensation packages.",
                category="Conservation",
                reporting_period="2004 – 2018 Historic Program Phase",
                source_document_name="CWS Historic Resettlement Monograph (Archival Summary)",
                source_drive_file_id="1Q4tT3S_historic_resettlement_archive",
                source_url="https://drive.google.com/file/d/1Q4tT3S_historic_resettlement_archive/view",
                approval_status="outdated",
                approved_by="Senior Directorate",
                approved_at=datetime(2019, 1, 15, 12, 0, tzinfo=timezone.utc),
                last_reviewed_at=datetime(2023, 1, 10, 9, 0, tzinfo=timezone.utc),
                created_by="Senior Directorate",
            ),
            Fact(
                id="fact-007",
                title="Institutional Founding & Non-Profit Registration Year",
                fact_value="Centre for Wildlife Studies established in 1984 as a registered non-profit trust dedicated to wildlife research and conservation.",
                description="Official incorporation and legal status confirmation for grant filings, media releases, and annual audits.",
                category="Organisation",
                reporting_period="Permanent Institutional Baseline",
                source_document_name="CWS Trust Deed and Institutional Bylaws (Restated 2021)",
                source_drive_file_id="1R3sS2R_cws_trust_bylaws_official",
                source_url="https://drive.google.com/file/d/1R3sS2R_cws_trust_bylaws_official/view",
                approval_status="approved",
                approved_by="Trustee Board",
                approved_at=datetime(2021, 6, 1, 10, 0, tzinfo=timezone.utc),
                last_reviewed_at=datetime(2024, 1, 5, 11, 0, tzinfo=timezone.utc),
                created_by="Trustee Board",
            ),
        ]
        db.add_all(facts)

        # 4. Activity Logs
        activities = [
            ActivityLog(
                id="act-001",
                user_id="usr-admin",
                user_name="Dr. Krithi K. Karanth",
                user_role="Chief Scientist",
                action="fact_approved",
                action_label="Approved institutional fact",
                entity_type="fact",
                entity_id="fact-001",
                entity_title="Wild Seve Toll-Free Conflict Claims Processed (Annual)",
                details="Verified source document CWS-WS-2024-V2; signed off reporting period 2015-2024.",
                created_at=datetime(2024, 4, 10, 14, 30, tzinfo=timezone.utc),
            ),
            ActivityLog(
                id="act-002",
                user_id="usr-reviewer",
                user_name="Dr. V. Menon",
                user_role="Reviewer",
                action="tag_approved",
                action_label="Approved AI suggested tags",
                entity_type="ai_review",
                entity_id="med-002",
                entity_title="CAMTRAP_GRID4B_20240115_TIGER_04.jpg",
                details='Approved labels: "Bengal Tiger", "Tiger". Added manual ID: "NH-M-114".',
                created_at=datetime(2024, 1, 16, 16, 45, tzinfo=timezone.utc),
            ),
            ActivityLog(
                id="act-003",
                user_id="usr-editor",
                user_name="M. Sharma",
                user_role="Editor",
                action="media_updated",
                action_label="Updated media metadata",
                entity_type="media",
                entity_id="med-001",
                entity_title="CWS_IMG_20231104_ELEPHANT_01.jpg",
                details='Updated location to "Bandipur Tiger Reserve, Karnataka" and set usage license.',
                created_at=datetime(2023, 11, 5, 14, 20, tzinfo=timezone.utc),
            ),
            ActivityLog(
                id="act-004",
                user_id="usr-editor",
                user_name="M. Sharma",
                user_role="Editor",
                action="fact_created",
                action_label="Created pending institutional fact",
                entity_type="fact",
                entity_id="fact-005",
                entity_title="Ex-Gratia Compensation Payout Velocity (Average Duration)",
                details="Submitted for scientific director review with Q1-2024 audit memo.",
                created_at=datetime(2024, 4, 12, 15, 0, tzinfo=timezone.utc),
            ),
            ActivityLog(
                id="act-005",
                user_id="usr-admin",
                user_name="System Automation",
                user_role="Admin",
                action="drive_synced",
                action_label="Synchronised Google Drive index",
                entity_type="drive",
                entity_id="sync-001",
                entity_title="Google Drive Media Archive Sync",
                details="Scanned 14 folders, indexed 9 items, 0 deleted from index.",
                created_at=datetime(2024, 4, 12, 18, 0, tzinfo=timezone.utc),
            ),
            ActivityLog(
                id="act-006",
                user_id="usr-editor",
                user_name="M. Sharma",
                user_role="Reviewer",
                action="tag_rejected",
                action_label="Rejected inaccurate AI tag",
                entity_type="ai_review",
                entity_id="med-003",
                entity_title="CWS_LEOPARD_KABINI_20240210_RAW.jpg",
                details='Rejected AI suggested labels "Jaguar" (0.65) and "Cheetah" (0.42).',
                created_at=datetime(2024, 2, 11, 9, 12, tzinfo=timezone.utc),
            ),
        ]
        db.add_all(activities)

        # 5. Sync Log
        initial_sync = SyncLog(
            id="sync-001",
            sync_type="manual",
            status="success",
            files_scanned=14,
            files_added=9,
            files_updated=0,
            files_skipped=5,
            error_count=0,
            error_details=None,
            started_at=datetime(2024, 4, 12, 17, 58, tzinfo=timezone.utc),
            completed_at=datetime(2024, 4, 12, 18, 0, tzinfo=timezone.utc),
            triggered_by="Dr. Krithi K. Karanth",
        )
        db.add(initial_sync)

        # Ensure all media items have AI classifications, categories, and embeddings
        media_items = db.query(Media).all()
        for m in media_items:
            if not m.embedding or not m.image_categories:
                try:
                    AIClassificationEngine.classify_image(db, m.id)
                except Exception as e:
                    print(f"Classification note for {m.id}: {e}")

        db.commit()
        print("Successfully seeded CWS database!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
