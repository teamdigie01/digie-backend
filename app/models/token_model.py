from sqlalchemy import Column, String, Text, UUID, ForeignKey, Enum as SAEnum, Integer
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class TokenStatusEnum(str, PyEnum):
    ACTIVE = "active"
    ASSIGNED = "assigned"
    REVOKED = "revoked"


class Token(BaseModel):
    __tablename__ = "tokens"

    token_value = Column(String(255), nullable=False, unique=True, index=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    unit_number = Column(String(255), nullable=False)

    status = Column(
        SAEnum(
            "active", "assigned", "revoked", name="tokenstatusenum", native_enum=False
        ),
        nullable=False,
        default=TokenStatusEnum.ACTIVE.value,
    )

    period_days = Column(Integer, nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=True)
    sale_id = Column(UUID(as_uuid=True), ForeignKey("sales.id"), nullable=True)

    product = relationship(
        "Product", back_populates="tokens", foreign_keys="[Token.product_id]"
    )
    customer = relationship("Customer", foreign_keys="[Token.customer_id]")
    sale = relationship("Sale", back_populates="tokens", foreign_keys="[Token.sale_id]")
