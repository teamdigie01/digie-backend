from sqlalchemy import Column, String, Text, UUID, ForeignKey, DateTime, Enum as SAEnum
from sqlalchemy.orm import relationship
from .base_model import BaseModel
from enum import Enum as PyEnum 


class KYCDocumentTypeEnum(str, PyEnum):
    NATIONAL_ID = "national_id"
    PASSPORT = "passport"
    DRIVERS_LICENSE = "drivers_license"
    OTHER = "other"

class KYCStatusEnum(str, PyEnum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"

class KYC(BaseModel):
    __tablename__ = "kyc"

    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    document_type = Column(SAEnum(
        'national_id', 'passport', 'drivers_license', 'other', 
        name='kycdocumenttypeenum', 
        native_enum=False 
    ), nullable=False)
    
    document_number = Column(String(100), nullable=False, unique=True)
    issue_date = Column(DateTime(timezone=True), nullable=True)
    expiry_date = Column(DateTime(timezone=True), nullable=True)
    document_image_front = Column(Text, nullable=True)
    document_image_back = Column(Text, nullable=True)
    verified = Column(SAEnum(
        'pending', 'verified', 'rejected',
        name='kycstatusenum',
        native_enum=False
    ), nullable=False, default=KYCStatusEnum.PENDING.value) 

    tenant = relationship("Tenant")
    customer = relationship("Customer", back_populates="kyc_docs")