from sqlalchemy import (
    Column,
    String,
    Text,
    ForeignKey,
    UUID,
    Integer,
    Float,
    Enum,
    Table,
)
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class BillingCycleEnum(PyEnum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


subscription_plan_features = Table(
    "subscription_plan_features",
    BaseModel.metadata,
    Column(
        "subscription_plan_id",
        UUID(as_uuid=True),
        ForeignKey("tenant_subscription_plans.id"),
    ),
    Column("feature_id", UUID(as_uuid=True), ForeignKey("features.id")),
)


class Feature(BaseModel):
    __tablename__ = "features"

    name = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)


class TenantSubscriptionPlan(BaseModel):
    __tablename__ = "tenant_subscription_plans"

    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    billing_cycle = Column(Enum(BillingCycleEnum), nullable=False)
    max_users = Column(Integer, nullable=False)

    features = relationship(
        "Feature",
        secondary = subscription_plan_features,
        backref="subscription_plans",
    )
