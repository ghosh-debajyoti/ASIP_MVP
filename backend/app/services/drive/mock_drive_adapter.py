from typing import List, Dict, Any, Optional
from app.services.drive.base import BaseDriveAdapter


class MockDriveAdapter(BaseDriveAdapter):
    """
    Mock Google Drive adapter for development, prototyping, and testing
    when authorized organization Google Drive credentials are not yet linked.
    """

    def is_connected(self) -> bool:
        return True

    def list_media_files(self, page_size: int = 100, page_token: Optional[str] = None) -> Dict[str, Any]:
        sample_files = [
            {
                "id": "1A9xY8Z_elephant_bandipur_01",
                "name": "CWS_IMG_20231104_ELEPHANT_01.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1A9xY8Z_elephant_bandipur_01/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80",
                "size": 4821000,
                "createdTime": "2023-11-05T09:30:00Z",
                "modifiedTime": "2023-11-05T14:20:00Z",
            },
            {
                "id": "1B8wX7Y_tiger_camera_trap_04",
                "name": "CAMTRAP_GRID4B_20240115_TIGER_04.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1B8wX7Y_tiger_camera_trap_04/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=800&q=80",
                "size": 3120000,
                "createdTime": "2024-01-16T11:00:00Z",
                "modifiedTime": "2024-01-16T16:45:00Z",
            },
            {
                "id": "1C7vW6X_leopard_rock_outcrop_08",
                "name": "CWS_LEOPARD_KABINI_20240210_RAW.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1C7vW6X_leopard_rock_outcrop_08/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1456926631375-92c8ce872def?auto=format&fit=crop&w=800&q=80",
                "size": 6540000,
                "createdTime": "2024-02-11T08:15:00Z",
                "modifiedTime": "2024-02-11T08:15:00Z",
            },
            {
                "id": "1D6uV5W_dhole_pack_wayanad_02",
                "name": "DHOLE_PACK_BANDIPUR_ROAD_20231201.mp4",
                "mimeType": "video/mp4",
                "webViewLink": "https://drive.google.com/file/d/1D6uV5W_dhole_pack_wayanad_02/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1544979590-37e9b47eb705?auto=format&fit=crop&w=800&q=80",
                "size": 42100000,
                "createdTime": "2023-12-02T10:00:00Z",
                "modifiedTime": "2023-12-02T10:00:00Z",
            },
            {
                "id": "1E5tU4V_gaur_herd_bhadra_07",
                "name": "CAMTRAP_BHADRA_WATERHOLE_20240302_GAUR.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1E5tU4V_gaur_herd_bhadra_07/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=800&q=80",
                "size": 3890000,
                "createdTime": "2024-03-03T14:10:00Z",
                "modifiedTime": "2024-03-03T14:10:00Z",
            },
            {
                "id": "1F4sT3U_hornbill_canopy_valparai_12",
                "name": "CWS_HORNBILL_NESTING_VALPARAI_20240120.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1F4sT3U_hornbill_canopy_valparai_12/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1549608276-5786777e6587?auto=format&fit=crop&w=800&q=80",
                "size": 5120000,
                "createdTime": "2024-01-21T11:20:00Z",
                "modifiedTime": "2024-01-21T11:20:00Z",
            },
            {
                "id": "1G3rS2T_liontailed_macaque_silent_valley_03",
                "name": "LION_TAILED_MACAQUE_AGUMBE_20230918.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1G3rS2T_liontailed_macaque_silent_valley_03/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1540573133985-87b6da6d54a9?auto=format&fit=crop&w=800&q=80",
                "size": 4200000,
                "createdTime": "2023-09-19T07:45:00Z",
                "modifiedTime": "2023-09-19T07:45:00Z",
            },
            {
                "id": "1H2qR1S_wild_seve_community_meeting_05",
                "name": "WILD_SEVE_COMMUNITY_WORKSHOP_GUNDLUPET_20240228.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1H2qR1S_wild_seve_community_meeting_05/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=800&q=80",
                "size": 3450000,
                "createdTime": "2024-03-01T09:00:00Z",
                "modifiedTime": "2024-03-01T09:00:00Z",
            },
            {
                "id": "1J1pQ0R_elephant_herd_waterhole_video",
                "name": "ELEPHANT_WATERHOLE_KABINI_SUMMER_2024.mp4",
                "mimeType": "video/mp4",
                "webViewLink": "https://drive.google.com/file/d/1J1pQ0R_elephant_herd_waterhole_video/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80",
                "size": 84300000,
                "createdTime": "2024-03-13T12:30:00Z",
                "modifiedTime": "2024-03-13T12:30:00Z",
            },
            # Additional discovered files from Drive sync
            {
                "id": "1K0oP9Q_king_cobra_agumbe_rainforest",
                "name": "KING_COBRA_CANOPY_SURVEY_AGUMBE_20240401.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1K0oP9Q_king_cobra_agumbe_rainforest/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1531384441138-2736e62e0919?auto=format&fit=crop&w=800&q=80",
                "size": 5600000,
                "createdTime": "2024-04-01T10:00:00Z",
                "modifiedTime": "2024-04-01T10:00:00Z",
            },
            {
                "id": "1L9nO8P_sloth_bear_daroji_rocky_scrub",
                "name": "SLOTH_BEAR_DAROJI_CAVE_20240402.jpg",
                "mimeType": "image/jpeg",
                "webViewLink": "https://drive.google.com/file/d/1L9nO8P_sloth_bear_daroji_rocky_scrub/view",
                "thumbnailLink": "https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=800&q=80",
                "size": 4750000,
                "createdTime": "2024-04-02T15:30:00Z",
                "modifiedTime": "2024-04-02T15:30:00Z",
            }
        ]

        return {
            "files": sample_files,
            "next_page_token": None,
            "total_scanned": len(sample_files) + 4,  # Includes skipped non-media files
        }
