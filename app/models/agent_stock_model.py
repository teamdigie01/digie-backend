from sqlalchemy import Column, ForeignKey, UUID, Integer, UniqueConstraint
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class AgentStock(BaseModel):
    __tablename__ = "agent_stock"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=0)

    tenant = relationship("Tenant")
    product = relationship("Product")
    agent = relationship("User", back_populates="agent_stock")

    __table_args__ = (
        UniqueConstraint("agent_id", "product_id", name="uq_agent_product"),
    )
