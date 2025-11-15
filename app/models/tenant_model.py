from sqlalchemy import Column, String, Text, ForeignKey, UUID, Boolean
from sqlalchemy.orm import relationship
from .base_model import BaseModel


class Tenant(BaseModel):
    """Tenants of the platform"""

    __tablename__ = "tenants"

    name = Column(String(100), nullable=False, unique=True)
    sub_domain = Column(String(255), nullable=False, unique=True)
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    email = Column(String(255), nullable=False, unique=True)
    admin_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    users = relationship(
        "User",
        back_populates="tenant",
        foreign_keys="[User.tenant_id]",
    )

    admin = relationship("User", foreign_keys=[admin_id])

    customers = relationship(
        "Customer", back_populates="tenant", foreign_keys="[Customer.tenant_id]"
    )

    hubs = relationship("Hub", back_populates="tenant", foreign_keys="[Hub.tenant_id]")

    products = relationship(
        "Product", back_populates="tenant", foreign_keys="[Product.tenant_id]"
    )

    sales = relationship(
        "Sale", back_populates="tenant", foreign_keys="[Sale.tenant_id]"
    )

    locations = relationship(
        "Location", back_populates="tenant", foreign_keys="[Location.tenant_id]"
    )

    branding = relationship(
        "Branding", back_populates="tenant", uselist=False, cascade="all, delete-orphan"
    )

    settings = relationship(
        "TenantSettings",
        back_populates="tenant",
        uselist=False,
        cascade="all, delete-orphan",
    )

    integrations = relationship(
        "TenantIntegrations",
        back_populates="tenant",
        uselist=False,
        cascade="all, delete-orphan",
    )
