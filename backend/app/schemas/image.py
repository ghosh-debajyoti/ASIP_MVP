from typing import List, Optional
from pydantic import BaseModel


class CategoriesUpdatePayload(BaseModel):
    categories: List[str]


class TagsUpdatePayload(BaseModel):
    tags: List[str]


class ReclassifyPayload(BaseModel):
    force: Optional[bool] = True
