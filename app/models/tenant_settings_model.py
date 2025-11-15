from sqlalchemy import Column, String, ForeignKey, UUID, Enum as SAEnum
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum


class CurrencyEnum(str, PyEnum):
    MWK = "MWK"
    ZMW = "ZMW"


class TimezoneEnum(str, PyEnum):
    CAT_MALAWI = "Africa/Blantyre"
    CAT_ZAMBIA = "Africa/Lusaka"


class TenantSettings(BaseModel):
    __tablename__ = "tenant_settings"

    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    currency = Column(
        SAEnum("MWK", "ZMW", name="currencyenum", native_enum=False),
        nullable=False,
        default=CurrencyEnum.MWK.value,
    )

    timezone = Column(
        SAEnum(
            "Africa/Blantyre", "Africa/Lusaka", name="timezoneenum", native_enum=False
        ),
        nullable=False,
        default=TimezoneEnum.CAT_MALAWI.value,
    )

    tenant = relationship("Tenant", back_populates="settings")
