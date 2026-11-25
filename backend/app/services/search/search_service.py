from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.user import User
from app.services.search.ai_search_service import AISearchService
from app.services.facts.facts_service import FactsService


class UnifiedSearchService:
    @classmethod
    def global_search(
        cls,
        db: Session,
        query: str,
        search_mode: str = "keyword",
        category: Optional[str] = None,
        storage_source: Optional[str] = None,
        limit_per_module: int = 5,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Executes unified search across both Wildlife Media (AI-powered keyword/visual/semantic)
        and Approved Facts.
        """
        if not query or not query.strip():
            return {
                "media": [],
                "images": [],
                "facts": [],
                "total": 0,
                "success": True,
            }

        media_res = AISearchService.search_images(
            db=db,
            query=query,
            search_mode=search_mode,
            category=category,
            storage_source=storage_source,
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
            "images": media_res["items"],
            "facts": facts_res["items"],
            "total": total_count,
            "success": True,
        }
