from sqlalchemy import Column, String, Text, ForeignKey, UUID, Enum
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class StatusEnum(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ProductCategory(BaseModel):
    """Product categories for tenant products"""

    __tablename__ = "product_categories"

    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    status = Column(Enum(StatusEnum), default=StatusEnum.ACTIVE)

    products = relationship("Product", back_populates="category")
 