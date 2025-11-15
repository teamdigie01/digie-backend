from sqlalchemy import Column, String, ForeignKey, UUID, Integer
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class Inventory(BaseModel):
    __tablename__ = "inventories"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    last_restock_date = Column(String(50), nullable=True)
    quantity = Column(Integer, default=0)
    added_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    tenant = relationship("Tenant")
    product = relationship("Product", passive_deletes=True)
    added_by = relationship("User")
    