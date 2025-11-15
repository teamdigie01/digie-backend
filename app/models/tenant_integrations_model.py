from sqlalchemy import Column, String, Text, ForeignKey, UUID, Enum as SAEnum
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class PaymentGatewayEnum(str, PyEnum):
    NONE = "none"
    PAYSTACK = "paystack"
    FLUTTERWAVE = "flutterwave"
    AIRTEL_MONEY = "airtel_money"
    TNM_MPAMBA = "tnm_mpamba"
    STRIPE = "stripe"
    PAYPAL = "paypal"
    PAYCHANGU = "paychangu"


class PaymentEnvironmentEnum(str, PyEnum):
    NONE = "none"
    TEST = "test"
    LIVE = "live"


class TenantIntegrations(BaseModel):
    __tablename__ = "tenant_integrations"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    sms_sender_id = Column(String(11), nullable=True)

    payment_gateway = Column(
        SAEnum(
            "none",
            "paystack",
            "flutterwave",
            "airtel_money",
            "tnm_mpamba",
            "stripe",
            "paypal",
            "paychangu",
            name="paymentgatewayenum",
            native_enum=False,
        ),
        nullable=False,
        default=PaymentGatewayEnum.PAYCHANGU.value,
    )

    payment_public_key = Column(Text, nullable=True)
    payment_secret_key = Column(Text, nullable=True)  

    payment_environment = Column(
        SAEnum(
            "none", "test", "live", name="paymentenvironmentenum", native_enum=False
        ),
        nullable=False,
        default=PaymentEnvironmentEnum.NONE.value,
    )

    tenant = relationship("Tenant", back_populates="integrations")
