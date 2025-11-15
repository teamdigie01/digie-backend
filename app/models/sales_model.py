from sqlalchemy import Column, String, Text, UUID, ForeignKey, Enum as SAEnum, Float
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class PaymentTypeEnum(str, PyEnum):
    PAY_GO = "pay_go"
    FULL_PAYMENT = "full_payment"
    LEASE = "lease"


class Sale(BaseModel):
    __tablename__ = "sales"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    hub_id = Column(UUID(as_uuid=True), ForeignKey("hubs.id"), nullable=False)

    payment_type = Column(
        SAEnum(
            "pay_go", "full_payment", "lease", name="paymenttypeenum", native_enum=False
        ),
        nullable=False,
    )

    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    balance = Column(Float, nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # --- Relationships ---

    tenant = relationship(
        "Tenant", back_populates="sales", foreign_keys="[Sale.tenant_id]"
    )
    hub = relationship("Hub", back_populates="sales", foreign_keys="[Sale.hub_id]")
    customer = relationship(
        "Customer", back_populates="sales", foreign_keys="[Sale.customer_id]"
    )
    product = relationship(
        "Product", back_populates="sales", foreign_keys="[Sale.product_id]"
    )

    agent = relationship("User", back_populates="sales", foreign_keys=[agent_id])

    transactions = relationship("Transaction", back_populates="sale")
    tokens = relationship("Token", back_populates="sale")
