from sqlalchemy import Column, String, Text, UUID, ForeignKey, Enum
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class SubscriptionStatusEnum(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    CANCELED = "canceled"


class Subscription(BaseModel):
    """Subscriptions for customers"""

    __tablename__ = "subscriptions"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    start_date = Column(String(50), nullable=False)
    end_date = Column(String(50), nullable=True)
    status = Column(
        Enum(SubscriptionStatusEnum),
        nullable=False,
        default=SubscriptionStatusEnum.ACTIVE,
    )
    plan_id = Column(
        UUID(as_uuid=True), ForeignKey("tenant_subscription_plans.id"), nullable=False
    )
