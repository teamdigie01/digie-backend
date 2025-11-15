from sqlalchemy import (
    Column,
    String,
    DateTime,
    Boolean,
    ForeignKey,
    UUID,
    CheckConstraint,
)
from sqlalchemy.orm import relationship
from datetime import datetime, timedelta
from .base_model import BaseModel
import uuid


class RefreshToken(BaseModel):
    """
    Database model for storing opaque refresh tokens.
    This model is polymorphic and can link to either a User or a Customer.
    """

    __tablename__ = "refresh_tokens"

    token = Column(String(128), unique=True, nullable=False, index=True)

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,  # Was False, now True
    )
    customer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False, nullable=False)

    user = relationship("User", back_populates="refresh_tokens")
    customer = relationship("Customer", back_populates="refresh_tokens")

    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND customer_id IS NULL) OR "
            "(user_id IS NULL AND customer_id IS NOT NULL)",
            name="chk_refresh_token_subject_one_and_only_one",
        ),
    )

    @classmethod
    def create(
        cls, days_valid: int = 30, user_id: str = None, customer_id: str = None
    ) -> "RefreshToken":
        """
        Helper to create a new refresh token instance for either a user OR a customer.
        """
        if not (user_id or customer_id) or (user_id and customer_id):
            raise ValueError("Must provide exactly one of user_id or customer_id")

        now = datetime.utcnow()
        token_value = str(uuid.uuid4())
        return cls(
            token=token_value,
            user_id=user_id,
            customer_id=customer_id,
            created_at=now,
            expires_at=now + timedelta(days=days_valid),
            revoked=False,
        )
