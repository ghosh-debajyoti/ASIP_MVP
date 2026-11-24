from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.services.drive.base import BaseDriveAdapter


class MockDriveAdapter(BaseDriveAdapter):
    """
    Multi-User Mock Google Drive adapter for development, prototyping, and testing.
    Provides isolated, persona-specific Google Drive file trees for different users
    (User A, User B, etc.) so multi-user isolation can be thoroughly tested and evaluated
    without requiring real Google Cloud Console API credentials.
    """

    def __init__(self, user_identifier: Optional[str] = None):
        self.user_identifier = str(user_identifier or "default").lower()

    def is_connected(self) -> bool:
        return True

    def _get_user_tree(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        uid = (user_id or self.user_identifier).lower()

        # Generate persona-specific datasets
        if "reviewer" in uid or "menon" in uid:
            return {
                "account_email": "v.menon.drive@cwsindia.org",
                "folders": {
                    "fld_rev_01": {
                        "id": "fld_rev_01",
                        "name": "Wayanad Forest Division Surveys",
                        "parent_id": "root",
                    },
                    "fld_rev_02": {
                        "id": "fld_rev_02",
                        "name": "Species Identification Submissions",
                        "parent_id": "root",
                    },
                    "fld_rev_sub_01": {
                        "id": "fld_rev_sub_01",
                        "name": "Canopy Camera Trap Batch A",
                        "parent_id": "fld_rev_01",
                    },
                },
                "files": [
                    # Root files
                    {
                        "id": "gdrive_rev_001",
                        "name": "WAYANAD_ELEPHANT_CORRIDOR_SURVEY_2024.jpg",
                        "mimeType": "image/jpeg",
                        "size": 5120000,
                        "createdTime": "2024-02-10T09:30:00Z",
                        "modifiedTime": "2024-02-10T11:20:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_rev_001/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1557050543-4d5f4e07ef46?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "root",
                    },
                    {
                        "id": "gdrive_rev_002",
                        "name": "WAYANAD_ANNUAL_WILDLIFE_CENSUS_REPORT.pdf",
                        "mimeType": "application/pdf",
                        "size": 2400000,
                        "createdTime": "2024-01-15T08:00:00Z",
                        "modifiedTime": "2024-01-15T08:00:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_rev_002/view",
                        "thumbnailLink": None,
                        "parent_id": "root",
                    },
                    # Files in fld_rev_01
                    {
                        "id": "gdrive_rev_003",
                        "name": "DHOLE_PACK_WAYANAD_BORDER_TRAIL.mp4",
                        "mimeType": "video/mp4",
                        "size": 38400000,
                        "createdTime": "2024-02-18T14:10:00Z",
                        "modifiedTime": "2024-02-18T14:10:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_rev_003/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1544979590-37e9b47eb705?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "fld_rev_01",
                    },
                    # Files in fld_rev_sub_01
                    {
                        "id": "gdrive_rev_004",
                        "name": "MALABAR_GIANT_SQUIRREL_FEEDING.jpg",
                        "mimeType": "image/jpeg",
                        "size": 4200000,
                        "createdTime": "2024-03-01T10:15:00Z",
                        "modifiedTime": "2024-03-01T10:15:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_rev_004/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1549608276-5786777e6587?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "fld_rev_sub_01",
                    },
                ],
            }

        elif "editor" in uid or "sharma" in uid:
            return {
                "account_email": "m.sharma.drive@cwsindia.org",
                "folders": {
                    "fld_ed_01": {
                        "id": "fld_ed_01",
                        "name": "Community Workshop Outreach 2024",
                        "parent_id": "root",
                    },
                    "fld_ed_02": {
                        "id": "fld_ed_02",
                        "name": "Press & Publication Media Kits",
                        "parent_id": "root",
                    },
                },
                "files": [
                    {
                        "id": "gdrive_ed_001",
                        "name": "WILD_SEVE_FARMER_INTERACTION_GUNDLUPET.jpg",
                        "mimeType": "image/jpeg",
                        "size": 3950000,
                        "createdTime": "2024-02-25T11:00:00Z",
                        "modifiedTime": "2024-02-25T11:00:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_ed_001/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "root",
                    },
                    {
                        "id": "gdrive_ed_002",
                        "name": "CWS_ANNUAL_REPORT_INFOGRAPHICS.pdf",
                        "mimeType": "application/pdf",
                        "size": 5200000,
                        "createdTime": "2024-01-30T16:20:00Z",
                        "modifiedTime": "2024-01-30T16:20:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_ed_002/view",
                        "thumbnailLink": None,
                        "parent_id": "root",
                    },
                    {
                        "id": "gdrive_ed_003",
                        "name": "COMMUNITY_LIVELIHOODS_AUDIO_CLIPS.mp4",
                        "mimeType": "video/mp4",
                        "size": 61200000,
                        "createdTime": "2024-03-05T13:40:00Z",
                        "modifiedTime": "2024-03-05T13:40:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_ed_003/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1540573133985-87b6da6d54a9?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "fld_ed_01",
                    },
                ],
            }

        elif "user_b" in uid or "user-b" in uid or "researcher_b" in uid:
            return {
                "account_email": "researcher.b@gmail.com",
                "folders": {
                    "fld_user_b_01": {
                        "id": "fld_user_b_01",
                        "name": "Nagarahole Herbivore Camera Grid",
                        "parent_id": "root",
                    },
                },
                "files": [
                    {
                        "id": "gdrive_b_001",
                        "name": "NAGARAHOLE_GAUR_HERD_WATERING.jpg",
                        "mimeType": "image/jpeg",
                        "size": 4720000,
                        "createdTime": "2024-03-10T08:15:00Z",
                        "modifiedTime": "2024-03-10T08:15:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_b_001/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "root",
                    },
                    {
                        "id": "gdrive_b_002",
                        "name": "SAMBAR_DEER_ALARM_CALL_VIDEO.mp4",
                        "mimeType": "video/mp4",
                        "size": 52100000,
                        "createdTime": "2024-03-11T12:00:00Z",
                        "modifiedTime": "2024-03-11T12:00:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_b_002/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "fld_user_b_01",
                    },
                ],
            }

        else:
            # Default / Admin (Dr. Krithi K. Karanth)
            return {
                "account_email": "krithi.karanth.personal@gmail.com" if "personal" in uid else "krithi.karanth@cwsindia.org",
                "folders": {
                    "fld_adm_01": {
                        "id": "fld_adm_01",
                        "name": "Bandipur Tiger Camera Traps 2024",
                        "parent_id": "root",
                    },
                    "fld_adm_02": {
                        "id": "fld_adm_02",
                        "name": "Western Ghats Long-Term Research",
                        "parent_id": "root",
                    },
                    "fld_adm_sub_01": {
                        "id": "fld_adm_sub_01",
                        "name": "Block 4 Night Transects",
                        "parent_id": "fld_adm_01",
                    },
                },
                "files": [
                    {
                        "id": "gdrive_adm_001",
                        "name": "CWS_BANDIPUR_MALE_TIGER_TRAIL_01.jpg",
                        "mimeType": "image/jpeg",
                        "size": 4821000,
                        "createdTime": "2024-01-10T14:20:00Z",
                        "modifiedTime": "2024-01-10T14:20:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_adm_001/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1561731216-c3a4d99437d5?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "root",
                    },
                    {
                        "id": "gdrive_adm_002",
                        "name": "KABINI_LEOPARD_RESTING_TREE.jpg",
                        "mimeType": "image/jpeg",
                        "size": 6540000,
                        "createdTime": "2024-02-11T08:15:00Z",
                        "modifiedTime": "2024-02-11T08:15:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_adm_002/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1456926631375-92c8ce872def?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "root",
                    },
                    {
                        "id": "gdrive_adm_003",
                        "name": "WESTERN_GHATS_ECOSYSTEM_HEALTH_REPORT_2024.pdf",
                        "mimeType": "application/pdf",
                        "size": 8900000,
                        "createdTime": "2024-03-01T10:00:00Z",
                        "modifiedTime": "2024-03-01T10:00:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_adm_003/view",
                        "thumbnailLink": None,
                        "parent_id": "root",
                    },
                    # Files in fld_adm_01
                    {
                        "id": "gdrive_adm_004",
                        "name": "ELEPHANT_HERD_CROSSING_KABINI_SUMMER.mp4",
                        "mimeType": "video/mp4",
                        "size": 84300000,
                        "createdTime": "2024-03-13T12:30:00Z",
                        "modifiedTime": "2024-03-13T12:30:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_adm_004/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1549366021-9f761d450615?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "fld_adm_01",
                    },
                    # Files in fld_adm_sub_01
                    {
                        "id": "gdrive_adm_005",
                        "name": "NIGHT_CAMERA_TRAP_SLOTH_BEAR.jpg",
                        "mimeType": "image/jpeg",
                        "size": 3670000,
                        "createdTime": "2024-03-14T22:15:00Z",
                        "modifiedTime": "2024-03-14T22:15:00Z",
                        "webViewLink": "https://drive.google.com/file/d/gdrive_adm_005/view",
                        "thumbnailLink": "https://images.unsplash.com/photo-1589656966895-2f33e7653819?auto=format&fit=crop&w=800&q=80",
                        "parent_id": "fld_adm_sub_01",
                    },
                ],
            }

    def list_files(
        self,
        folder_id: Optional[str] = None,
        search: Optional[str] = None,
        mime_filter: Optional[str] = None,
        page_size: int = 50,
        page_token: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        tree = self._get_user_tree(user_id)
        current_folder_id = folder_id if folder_id and folder_id != "root" else "root"

        # 1. Gather child folders
        folders_result = []
        if not search:  # Folder browsing mode
            for f_id, f_data in tree["folders"].items():
                if f_data.get("parent_id") == current_folder_id:
                    folders_result.append({
                        "id": f_id,
                        "name": f_data["name"],
                        "mimeType": "application/vnd.google-apps.folder",
                        "mime_type": "application/vnd.google-apps.folder",
                        "is_folder": True,
                        "parent_id": f_data.get("parent_id"),
                        "createdTime": "2024-01-01T00:00:00Z",
                        "modifiedTime": "2024-01-01T00:00:00Z",
                    })

        # 2. Gather child files
        files_result = []
        for file_item in tree["files"]:
            # If search is active, match anywhere in the user's Drive
            if search:
                if search.lower() not in file_item["name"].lower():
                    continue
            else:
                # Browse within current folder
                if file_item.get("parent_id") != current_folder_id:
                    continue

            # Mime filter
            mime = file_item["mimeType"].lower()
            if mime_filter:
                f_type = mime_filter.lower()
                if f_type == "image" and not mime.startswith("image/"):
                    continue
                elif f_type == "video" and not mime.startswith("video/"):
                    continue
                elif f_type == "pdf" and "pdf" not in mime:
                    continue
                elif f_type == "document" and not ("pdf" in mime or "text" in mime or "document" in mime or "msword" in mime):
                    continue

            files_result.append({
                **file_item,
                "mime_type": file_item.get("mimeType"),
                "thumbnail_url": file_item.get("thumbnailLink"),
                "web_view_link": file_item.get("webViewLink"),
                "created_time": file_item.get("createdTime"),
                "modified_time": file_item.get("modifiedTime"),
                "is_folder": False,
            })

        # Calculate breadcrumbs
        breadcrumbs = [{"id": "root", "name": "My Google Drive"}]
        curr = current_folder_id
        path_segments = []
        while curr and curr != "root":
            f_info = tree["folders"].get(curr)
            if f_info:
                path_segments.insert(0, {"id": curr, "name": f_info["name"]})
                curr = f_info.get("parent_id")
            else:
                break
        breadcrumbs.extend(path_segments)

        current_folder_meta = None
        if current_folder_id != "root" and current_folder_id in tree["folders"]:
            current_folder_meta = {
                "id": current_folder_id,
                "name": tree["folders"][current_folder_id]["name"],
            }
        else:
            current_folder_meta = {"id": "root", "name": "My Google Drive"}

        combined = folders_result + files_result
        return {
            "files": combined,
            "next_page_token": None,
            "current_folder": current_folder_meta,
            "breadcrumbs": breadcrumbs,
            "total_count": len(combined),
        }

    def get_folder_details(self, folder_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.list_files(folder_id=folder_id, user_id=user_id)

    def get_file_metadata(self, file_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        tree = self._get_user_tree(user_id)
        for f in tree["files"]:
            if f["id"] == file_id:
                return f
        return None

    def list_media_files(self, page_size: int = 100, page_token: Optional[str] = None) -> Dict[str, Any]:
        """Backward-compatible method for background sync indexer."""
        tree = self._get_user_tree(self.user_identifier)
        media_files = [f for f in tree["files"] if f["mimeType"].startswith("image/") or f["mimeType"].startswith("video/")]
        return {
            "files": media_files,
            "next_page_token": None,
            "total_scanned": len(tree["files"]),
        }

    def get_start_page_token(self) -> str:
        return f"mock_token_{self.user_identifier}_v1"

    def list_changes(self, page_token: str, page_size: int = 100) -> Dict[str, Any]:
        tree = self._get_user_tree(self.user_identifier)
        changes = []
        for f in tree["files"]:
            changes.append({
                "fileId": f["id"],
                "removed": False,
                "file": {
                    "id": f["id"],
                    "name": f["name"],
                    "mimeType": f["mimeType"],
                    "trashed": False,
                    "size": f.get("size"),
                    "createdTime": f.get("createdTime"),
                    "modifiedTime": f.get("modifiedTime"),
                    "thumbnailLink": f.get("thumbnailLink"),
                    "webViewLink": f.get("webViewLink"),
                    "md5Checksum": f.get("md5Checksum", "mock_checksum_hash"),
                },
            })
        return {
            "changes": changes,
            "next_page_token": None,
            "new_start_page_token": f"mock_token_{self.user_identifier}_v2",
        }
