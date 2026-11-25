from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.services.media.media_service import MediaService
from app.services.facts.facts_service import FactsService


class UnifiedSearchService:
    @classmethod
    def global_search(
        cls,
        db: Session,
        query: str,
        limit_per_module: int = 5,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Executes unified search across both Wildlife Media and Approved Facts.
        Returns grouped results conforming to Section 10 of the backend specification.
        """
        if not query or not query.strip():
            return {
                "media": [],
                "facts": [],
                "total": 0,
                "success": True,
            }

        media_res = MediaService.get_media_list(
            db=db,
            search=query,
            page=1,
            page_size=limit_per_module,
            user=user,
        )

        facts_res = FactsService.get_facts_list(
            db=db,
            search=query,
            page=1,
            page_size=limit_per_module,
            user=user,
        )

        total_count = (media_res.get("total") or 0) + (facts_res.get("total") or 0)

        return {
            "media": media_res["items"],
            "facts": facts_res["items"],
            "total": total_count,
            "success": True,
        }
