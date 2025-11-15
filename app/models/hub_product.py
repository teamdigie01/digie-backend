from sqlalchemy import Column, String, Text, ForeignKey, UUID, Integer
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class HubProducts(BaseModel):
    """Hub products details for tenants"""

    __tablename__ = "hub_products"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    hub_id = Column(UUID(as_uuid=True), ForeignKey("hubs.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)

    hub = relationship("Hub", back_populates="hub_products")
    product = relationship("Product")
 