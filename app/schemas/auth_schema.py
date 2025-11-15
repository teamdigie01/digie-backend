from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.user_model import SexEnum
import re


class Token(BaseModel):
    """Schema for the JWT access and refresh tokens."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserRegistration(BaseModel):
    """Schema for user registration input"""

    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(..., description="Valid email address")
    phone: str = Field(
        ..., min_length=10, max_length=15, description="Valid Malawian phone number"
    )
    password: str = Field(..., min_length=6)
    sex: Optional[SexEnum] = Field(default=None)
    added_by_id: Optional[UUID] = None
    must_change_password: Optional[bool] = False
    name: str
    sub_domain: Optional[str] = None

    # ----------- PHONE VALIDATION -----------
    @field_validator("phone")
    def validate_malawian_phone(cls, v: str):
        """
        Valid Malawian phone numbers:
        - 10 digits: starts with 08 or 09 (e.g. 0881234567, 0997654321)
        - International format: +2658 or +2659 followed by 8 digits (e.g. +265881234567)
        """
        v = v.strip()
        pattern_local = r"^(08|09)\d{8}$"
        pattern_international = r"^\+265(8|9)\d{8}$"

        if not re.match(pattern_local, v) and not re.match(pattern_international, v):
            raise ValueError(
                "Invalid Malawian phone number. Use formats like '0881234567' or '+265881234567'."
            )
        return v

    # ----------- EMAIL VALIDATION -----------
    @field_validator("email")
    def validate_email_domain(cls, v: str):
        """Ensures email has a valid structure."""
        pattern = r"^[^@]+@[^@]+\.[^@]+$"
        if not re.match(pattern, v):
            raise ValueError("Invalid email address format.")
        return v

    # ----------- SEX VALIDATION -----------
    @field_validator("sex", mode="before")
    def handle_optional_sex(cls, v):
        """Allows sex to be optional (None or missing)."""
        if v in (None, "", "null"):
            return None
        if isinstance(v, str):
            v = v.lower()
            if v not in ("male", "female"):
                raise ValueError("Sex must be either 'male' or 'female'.")
        return v


# ---------- USER LOGIN ----------
class UserLogin(BaseModel):
    """Schema for login input"""

    email: EmailStr
    password: str = Field(..., min_length=6)

 
# ---------- CUSTOMER LOGIN ----------    
class CustomerLogin(BaseModel):
    """Schema for customer login input"""

    customerId: str
    password: str = Field(..., min_length=6)


# ---------- PASSWORD CHANGE ----------
class ChangePassword(BaseModel):
    """Schema for password change request"""

    old_password: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserBasicResponse(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: EmailStr
    tenant_id: Optional[UUID] = None
    role: Optional[str] = None
    must_change_password: Optional[bool] = False


class AuthResponse(BaseModel):
    user: UserBasicResponse
    tokens: TokenResponse


class CustomerBasicResponse(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: EmailStr
    tenant_id: Optional[UUID] = None


class CustomerAuthResponse(BaseModel):
    customer: CustomerBasicResponse
    tokens: TokenResponse
