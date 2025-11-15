from sqlalchemy import (
    Column,
    UUID,
    ForeignKey,
)
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class CustomerPurchasedToken(BaseModel):
    __tablename__ = "customer_purchased_tokens"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    token_id = Column(UUID(as_uuid=True), ForeignKey("tokens.id"), nullable=False)
