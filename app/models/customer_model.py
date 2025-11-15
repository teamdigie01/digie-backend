from sqlalchemy import (
    Column,
    String,
    Text,
    ForeignKey,
    UUID,
    Enum as SAEnum,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class CustomerStatusEnum(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class Customer(BaseModel):
    """Customers of tenants"""

    __tablename__ = "customers"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=True)
    account_number = Column(String(50), nullable=False, index=True)

    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)

    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=False)

    address = Column(Text)
    password = Column(String(255), nullable=False)

    status = Column(
        SAEnum(
            "active",
            "inactive",
            "suspended",
            name="customerstatusenum",
            native_enum=False,
        ),
        nullable=False,
        default=CustomerStatusEnum.ACTIVE.value,
    )

    added_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    hub_id = Column(UUID(as_uuid=True), ForeignKey("hubs.id"), nullable=False)

    tenant = relationship(
        "Tenant", back_populates="customers", foreign_keys="[Customer.tenant_id]"
    )
    hub = relationship(
        "Hub", back_populates="customers", foreign_keys="[Customer.hub_id]"
    )
    added_by = relationship(
        "User", back_populates="added_customers", foreign_keys="[Customer.added_by_id]"
    )

    sales = relationship(
        "Sale", back_populates="customer", cascade="all, delete-orphan"
    )
    kyc_docs = relationship(
        "KYC", back_populates="customer", cascade="all, delete-orphan"
    )
    refresh_tokens = relationship(
        "RefreshToken", back_populates="customer", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "account_number", name="uq_tenant_account_number"
        ),
        UniqueConstraint("tenant_id", "phone", name="uq_tenant_phone"),
        UniqueConstraint("tenant_id", "email", name="uq_tenant_email"),
    )
