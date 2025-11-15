from sqlalchemy.orm import Session, selectinload
from datetime import datetime, timedelta
import bcrypt
import jwt
import secrets
from uuid import uuid4
from fastapi import HTTPException, Response, status
from sqlalchemy.exc import SQLAlchemyError


from app.models.user_model import User, SexEnum
from app.models.role_model import Role
from app.models.refresh_token_model import RefreshToken
from app.models.hub_agent import HubAgent
from app.models.tenant_model import Tenant
from app.models.customer_model import Customer
from app.config.config import settings
from app.schemas.auth_schema import UserRegistration
from app.exceptions import (
    UserAuthenticationError,
    UserAuthorizationError,
    UserValidationError,
)


class AuthService:
    """Authentication service using access and refresh tokens with secure cookie storage."""

    def __init__(self, db: Session):
        self.db = db

    # -------------------------------
    # Password Handling
    # -------------------------------
    def hash_password(self, password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def verify_password(self, password: str, hashed: str) -> bool:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

    # -------------------------------
    # Token Generation
    # -------------------------------
    def generate_access_token(self, user_id: str, tenant_id: str = None) -> str:
        """
        Generates an access token for a subject (User or Customer).
        The payload 'user_id' key is used for legacy reasons, but holds the subject's ID.
        """
        now = datetime.utcnow()
        payload = {
            "user_id": str(user_id), # Subject ID (could be User or Customer)
            "iat": now,
            "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
            "type": "access",
        }
        if tenant_id:
            payload["tenant_id"] = str(tenant_id)

        token = jwt.encode(
            payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
        )
        return token
        
    def _generate_refresh_token(
        self, response: Response, user_id: str = None, customer_id: str = None
    ) -> str:
        """
        Internal method to create refresh token using the polymorphic create method.
        """
        if not user_id and not customer_id:
            raise ValueError("Must provide either user_id or customer_id")
        
        refresh_token = RefreshToken.create(
            days_valid=settings.REFRESH_TOKEN_EXPIRE_DAYS,
            user_id=user_id,
            customer_id=customer_id
        )
        
        self.db.add(refresh_token)
        self.db.commit()

        # Set as httpOnly cookie
        response.set_cookie(
            key="refresh_token",
            value=refresh_token.token,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite="strict",
            expires=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            path="/api/v1/auth/refresh-token", # Check this path
        )
        return refresh_token.token

    def generate_user_refresh_token(self, user_id: str, response: Response) -> str:
        """Public helper to generate a refresh token for a User"""
        return self._generate_refresh_token(response=response, user_id=user_id)

    def generate_customer_refresh_token(self, customer_id: str, response: Response) -> str:
        """Public helper to generate a refresh token for a Customer"""
        return self._generate_refresh_token(response=response, customer_id=customer_id)

    # -------------------------------
    # Token Verification
    # -------------------------------
    def verify_token(self, token: str, token_type: str = "access") -> dict:
        """Decode and verify JWT"""
        try:
            payload = jwt.decode(
                token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
            )
            if payload.get("type") != token_type:
                raise UserAuthenticationError("Invalid token type")
            return payload
        except jwt.ExpiredSignatureError:
            raise UserAuthenticationError("Token has expired")
        except Exception:
            raise UserAuthenticationError("Invalid token")

    # -------------------------------
    # Sign Up (User)
    # -------------------------------
    def sign_up(self, user_data: UserRegistration) -> dict:
        """
        Create tenant + user atomically and return access token.
        Refresh token must be set by the *router* after calling this.
        """
        try:
            with self.db.begin():  # Transaction ensures atomic commit/rollback
                # Check duplicates
                if self.db.query(User).filter(User.email == user_data.email).first():
                    raise UserValidationError("Email already exists.")
                if (
                    user_data.phone
                    and self.db.query(User)
                    .filter(User.phone == user_data.phone)
                    .first()
                ):
                    raise UserValidationError("Phone number already exists.")

                # Create tenant
                sub_domain = user_data.sub_domain or user_data.name.lower().replace(
                    " ", "-"
                )
                tenant = Tenant(
                    name=user_data.name
                    or f"{user_data.first_name} {user_data.last_name}",
                    email=user_data.email,
                    sub_domain=sub_domain,
                    is_active=True,
                )
                self.db.add(tenant)
                self.db.flush()  # Assign tenant.id

                # Get tenant admin role
                tenant_super_admin_role = (
                    self.db.query(Role).filter(Role.name == "tenant_super_admin").first()
                )
                if not tenant_super_admin_role:
                    raise UserValidationError("Tenant super admin role not found.")

                # Create user
                new_user = User(
                    first_name=user_data.first_name,
                    last_name=user_data.last_name,
                    email=user_data.email,
                    phone=user_data.phone,
                    password=self.hash_password(user_data.password),
                    role_id=tenant_super_admin_role.id,
                    tenant_id=tenant.id,
                    sex=user_data.sex,
                    must_change_password=user_data.must_change_password,
                    added_by_id=user_data.added_by_id,
                )
                self.db.add(new_user)
                self.db.flush()  # Assign new_user.id

                tenant.admin_id = new_user.id
                self.db.add(tenant)

            # Outside transaction: generate access token
            access_token = self.generate_access_token(new_user.id, tenant.id)

            return {
                "user": {
                    "id": str(new_user.id),
                    "first_name": new_user.first_name,
                    "last_name": new_user.last_name,
                    "email": new_user.email,
                    "tenant_id": str(tenant.id),
                    "role": tenant_super_admin_role.name,
                    "tenant_name": tenant.name,
                    "tenant_subdomain": tenant.sub_domain,
                },
                "tokens": {
                    "access_token": access_token,
                    "token_type": "bearer",
                },
            }

        except SQLAlchemyError as e:
            self.db.rollback()
            raise UserValidationError(f"Sign-up failed: {str(e)}")

    # -------------------------------
    # Sign In (User)
    # -------------------------------
    def sign_in(self, email: str, password: str, response: Response) -> dict:
        user = (
            self.db.query(User)
            .options(selectinload(User.role))
            .filter(User.email == email)
            .first()
        )
        if not user or not self.verify_password(password, user.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
            )

        if user.status.value != "active":
            raise UserAuthorizationError(f"User account is {user.status.value}")

        # Reset login attempts & last login
        user.failed_login_attempts = 0
        user.last_login = datetime.utcnow()
        self.db.commit()

        access_token = self.generate_access_token(user.id, user.tenant_id)

        # --- FIXED ---
        # Call the new, correct helper for Users
        self.generate_user_refresh_token(user.id, response)

        return {
            "user": {
                "id": str(user.id),
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "tenant_id": str(user.tenant_id) if user.tenant_id else None,
                "role": user.role.name if user.role else None,
            },
            "tokens": {
                "access_token": access_token,
                "token_type": "bearer",
            },
        }

    # -------------------------------
    # Sign In (Customer)
    # -------------------------------
    def customer_sign_in(
        self, customerId: str, password: str, response: Response
    ) -> dict:
        """Handles sign-in logic for a Customer."""
        customer = (
            self.db.query(Customer)
            .filter(Customer.account_number == customerId)
            .first()
        )

        if not customer or not self.verify_password(password, customer.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid account number or password",
            )
        
        if hasattr(customer, "status") and customer.status != "active":
            raise UserAuthorizationError(f"Customer account is {customer.status}")
        elif hasattr(customer, "is_active") and not customer.is_active:
             raise UserAuthorizationError("Customer account is inactive")
        
        if hasattr(customer, "failed_login_attempts"):
            customer.failed_login_attempts = 0
        if hasattr(customer, "last_login"):
            customer.last_login = datetime.utcnow()

        self.db.commit()

        access_token = self.generate_access_token(customer.id, customer.tenant_id)
        
        # This is already correct
        self.generate_customer_refresh_token(customer.id, response)

        return {
            "customer": { "id": str(customer.id), "first_name": customer.first_name, "last_name": customer.last_name, "email": customer.email, "tenant_id": str(customer.tenant_id) if customer.tenant_id else None, },
            "tokens": { "access_token": access_token, "token_type": "bearer", },
        }

    # -------------------------------
    # Refresh Access Token
    # -------------------------------
    def refresh_access_token(self, refresh_token_str: str, response: Response) -> dict:
        """Rotate refresh token and return new access token for user or customer"""
        refresh_token = (
            self.db.query(RefreshToken)
            .filter(
                RefreshToken.token == refresh_token_str,
                RefreshToken.expires_at > datetime.utcnow(),
                RefreshToken.revoked == False,
            )
            .first()
        )
        if not refresh_token:
            raise UserAuthenticationError("Invalid or expired refresh token")

        subject_id = None
        tenant_id = None
        new_token_func = None

        if refresh_token.user_id:
            user = self.db.query(User).filter(User.id == refresh_token.user_id).first()
            if not user:
                raise UserAuthenticationError("User not found")
            subject_id = user.id
            tenant_id = user.tenant_id
            new_token_func = self.generate_user_refresh_token

        elif refresh_token.customer_id:
            customer = self.db.query(Customer).filter(Customer.id == refresh_token.customer_id).first()
            if not customer:
                raise UserAuthenticationError("Customer not found")
            subject_id = customer.id
            tenant_id = customer.tenant_id
            new_token_func = self.generate_customer_refresh_token
        
        else:
            raise UserAuthenticationError("Invalid refresh token subject")

        # Mark old token as revoked
        refresh_token.revoked = True
        self.db.commit()

        # Generate new refresh token
        new_token_func(subject_id, response)

        # Generate new access token
        access_token = self.generate_access_token(subject_id, tenant_id)

        return { "access_token": access_token, "token_type": "bearer", }

    # -------------------------------
    # Validate Access Token
    # -------------------------------
    def validate_access_token(self, token: str) -> dict:
        """
        Validate access token and return detailed user OR customer info.
        """
        payload = self.verify_token(token)

        if payload.get("type") != "access":
            raise UserAuthenticationError("Invalid access token")

        # --- FIXED: Now polymorphic ---
        # 1. Check if it's a User
        user = (
            self.db.query(User)
            .options(
                selectinload(User.role),
                selectinload(User.hub_association).selectinload(HubAgent.hub),
            )
            .filter(User.id == payload["user_id"])
            .first()
        )
        
        # 2. If not a User, check if it's a Customer
        if not user:
            customer = self.db.query(Customer).filter(Customer.id == payload["user_id"]).first()
            if not customer:
                # Neither User nor Customer found with this ID
                raise UserAuthenticationError("Subject (User or Customer) not found")
            
            # It IS a Customer. Return customer data.
            tenant = None
            if customer.tenant_id:
                tenant = self.db.query(Tenant).filter(Tenant.id == customer.tenant_id).first()
            
            return {
                "id": str(customer.id),
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "email": customer.email,
                "role": "customer", # Hardcode role as 'customer'
                "tenant_id": str(customer.tenant_id) if customer.tenant_id else None,
                "tenant_name": tenant.name if tenant else None,
                "tenant_subdomain": tenant.sub_domain if tenant else None,
                "is_hub_manager": False, # Customers are not hub managers
                "hub_id": None,
                "hub_name": None,
            }

        # 3. It IS a User. Proceed with User logic.
        tenant = None
        if user.tenant_id:
            tenant = self.db.query(Tenant).filter(Tenant.id == user.tenant_id).first()

        is_hub_manager = False
        hub_id = None
        hub_name = None

        if user.hub_association:
            is_hub_manager = any(link.is_manager for link in user.hub_association)
            
            if user.hub_association: # Check again to be safe before indexing
                first_link = user.hub_association[0]
                hub_id = str(first_link.hub_id)
                if first_link.hub:
                    hub_name = first_link.hub.hub_name

        return {
            "id": str(user.id),
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "role": user.role.name if user.role else None,
            "tenant_id": str(user.tenant_id) if user.tenant_id else None,
            "tenant_name": tenant.name if tenant else None,
            "tenant_subdomain": tenant.sub_domain if tenant else None,
            "is_hub_manager": is_hub_manager,
            "hub_id": hub_id,
            "hub_name": hub_name,
        }

    def invalidate_refresh_token(self, refresh_token: str):
        """
        Revoke a refresh token in the database to log out a user.
        """
        token_obj = (
            self.db.query(RefreshToken)
            .filter(RefreshToken.token == refresh_token)
            .first()
        )
        
        if token_obj and not token_obj.revoked:
            token_obj.revoked = True
            self.db.commit()