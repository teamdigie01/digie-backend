from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from app.models.product_model import ProductPaymentMethodEnum

# ---------- Base Product ----------
class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    price: float
    category_id: UUID
    unit_number: str
    warranty_period_days: Optional[int] = None

# ---------- Product Create ----------
class ProductCreate(ProductBase):
    initial_quantity: int = 0
    payment_methods: List[ProductPaymentMethodEnum]

# ---------- Product Update ----------
class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category_id: Optional[UUID] = None
    unit_number: Optional[str] = None
    warranty_period_days: Optional[int] = None
    payment_methods: Optional[List[ProductPaymentMethodEnum]] = None

# ---------- Product Response ----------
class ProductResponse(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    price: float
    category_id: UUID
    unit_number: str
    warranty_period_days: Optional[int] = None
    payment_methods: List[ProductPaymentMethodEnum]
    created_at: datetime
    updated_at: datetime

    model_config = dict(from_attributes=True)
