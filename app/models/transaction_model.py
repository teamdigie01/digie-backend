from sqlalchemy import (
    Column,
    String,
    Text,
    UUID,
    ForeignKey,
    Float,
    Enum as SAEnum,
    DateTime,
    Integer,
)
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum
from sqlalchemy.sql import func


# --- Python Enums (for type hints) ---
# These are correct (inheriting from str)
class TransactionStatusEnum(str, PyEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class PaymentMethodEnum(str, PyEnum):
    CREDIT_CARD = "credit_card"
    AIRTEL_MONEY = "airtel_money"
    TNM_MPAMBA = "tnm_mpamba"
    CASH = "cash"


class ReconciliationStatusEnum(str, PyEnum):
    NOT_APPLICABLE = "n_a"
    UNRECONCILED = "unreconciled"
    RECONCILED = "reconciled"
    DISCREPANCY = "discrepancy"


class Transaction(BaseModel):
    __tablename__ = "transactions"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    sale_id = Column(UUID(as_uuid=True), ForeignKey("sales.id"), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(
        SAEnum(
            "pending",
            "completed",
            "failed",
            name="transactionstatusenum",
            native_enum=False,
        ),
        nullable=False,
        default=TransactionStatusEnum.PENDING.value,
    )

    payment_method = Column(
        SAEnum(
            "credit_card",
            "airtel_money",
            "tnm_mpamba",
            "cash",
            name="paymentmethodenum",
            native_enum=False,
        ),
        nullable=False,
    )

    description = Column(Text, nullable=True)
    token_id = Column(UUID(as_uuid=True), ForeignKey("tokens.id"), nullable=True)
    created_by_user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )

    reconciliation_status = Column(
        SAEnum(
            "n_a",
            "unreconciled",
            "reconciled",
            "discrepancy",
            name="reconciliationstatusenum",
            native_enum=False,
        ),
        nullable=False,
        default=ReconciliationStatusEnum.NOT_APPLICABLE.value,
    )

    reconciled_by_user_id = Column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    reconciled_at = Column(DateTime(timezone=True), nullable=True)
    token_period_days = Column(Integer, nullable=True)
    token_id = Column(UUID(as_uuid=True), ForeignKey("tokens.id"), nullable=True)
    gateway_reference_id = Column(String(255), nullable=True, index=True)

    sale = relationship("Sale", back_populates="transactions", foreign_keys=[sale_id])
    token = relationship("Token", foreign_keys=[token_id])
    created_by = relationship("User", foreign_keys=[created_by_user_id])
    reconciled_by = relationship("User", foreign_keys=[reconciled_by_user_id])
