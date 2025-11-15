from sqlalchemy.orm import Session
from uuid import UUID
from fastapi import HTTPException

from app.models.kyc_model import KYC, KYCDocumentTypeEnum, KYCStatusEnum
from app.exceptions import UserValidationError

class KYCService:
    def __init__(self, db: Session):
        self.db = db

    def is_customer_verified(self, customer_id: UUID) -> bool:
        """
        Checks if a customer has a VERIFIED National ID.
        """
        verified_national_id = (
            self.db.query(KYC)
            .filter(
                KYC.customer_id == customer_id,
                KYC.document_type == KYCDocumentTypeEnum.NATIONAL_ID.value,
                KYC.verified == KYCStatusEnum.VERIFIED.value
            )
            .first()
        )
        
        return verified_national_id is not None