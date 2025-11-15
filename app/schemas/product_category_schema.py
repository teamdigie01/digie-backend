from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.product_category import StatusEnum


# ---------- Base ----------
class ProductCategoryBase(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[StatusEnum] = StatusEnum.ACTIVE


# ---------- Create ----------
class ProductCategoryCreate(ProductCategoryBase):
    pass


# ---------- Update ----------
class ProductCategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[StatusEnum] = None


# ---------- Response ----------
class ProductCategoryResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    tenant_id: UUID
    status: StatusEnum
    created_at: datetime
    updated_at: datetime

    model_config = dict(from_attributes=True)
