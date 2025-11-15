from sqlalchemy import (
    Column,
    String,
    DateTime,
    Integer,
    Enum,
    Boolean,
    ForeignKey,
    UUID,
)
from sqlalchemy.orm import relationship
from enum import Enum as PyEnum
from .base_model import BaseModel


class SexEnum(PyEnum):
    MALE = "male"
    FEMALE = "female"
    NONE = None


class StatusEnum(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    TERMINATED = "terminated"


class User(BaseModel):
    """Platform users"""

    __tablename__ = "users"

    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    sex = Column(Enum(SexEnum, native_enum=False, validate_strings=True), nullable=True)
    email = Column(String(255), unique=True, nullable=False)
    phone = Column(String(50), unique=True)
    password = Column(String(255))
    status = Column(Enum(StatusEnum), default=StatusEnum.ACTIVE)
    last_login = Column(DateTime)
    failed_login_attempts = Column(Integer, default=0)
    must_change_password = Column(Boolean, default=False)
    is_agent = Column(Boolean, default=False)
    agent_code = Column(String(50), unique=True, nullable=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=True)
    added_by_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=True)

    tenant = relationship(
        "Tenant", back_populates="users", foreign_keys="[User.tenant_id]"
    )
    role = relationship("Role", back_populates="users")
    refresh_tokens = relationship(
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    added_by = relationship(
        "User", remote_side="[User.id]", foreign_keys="[User.added_by_id]"
    )

    managed_hub = relationship(
        "Hub", back_populates="manager", foreign_keys="[Hub.manager_id]"
    )

    hub_association = relationship(
        "HubAgent",
        back_populates="agent",
        foreign_keys="[HubAgent.agent_id]",
        cascade="all, delete-orphan",
    )

    agent_stock = relationship(
        "AgentStock", back_populates="agent", cascade="all, delete-orphan"
    )

    added_customers = relationship(
        "Customer", back_populates="added_by", foreign_keys="[Customer.added_by_id]"
    )

    inventory_added = relationship(
        "Inventory", back_populates="added_by", foreign_keys="[Inventory.added_by_id]"
    )

    sales = relationship("Sale", back_populates="agent", foreign_keys="[Sale.agent_id]")
