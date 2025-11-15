from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Union, List, Optional  # <-- 1. IMPORT Optional

from app.db.session import get_db
from app.models.user_model import User
from app.models.customer_model import (
    Customer,
    CustomerStatusEnum,
)
from app.services.auth_service import AuthService
from app.utils.logger import log_event
from app.exceptions import (
    UserValidationError,
    UserAuthenticationError,
)

# This is your existing bearer scheme (forces auth)
security = HTTPBearer()

# --- 2. THIS IS THE FIX ---
# Create a new, separate bearer scheme for *optional* auth
security_optional = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    request: Request = None,
) -> User:
    # ... (This function is correct, no changes needed) ...
    if not credentials or not isinstance(credentials, HTTPAuthorizationCredentials):
        log_event("AUTH", "Missing or invalid token", request=request, level="warning")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    auth_service = AuthService(db)
    try:
        payload = auth_service.verify_token(token)
        if payload.get("type") != "access":
            log_event(
                "AUTH",
                "Invalid token type, expected 'access'",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError("Invalid token type")
        user_id = payload.get("user_id")
        if not user_id:
            log_event(
                "AUTH",
                "Invalid or malformed token (missing user_id)",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError("Invalid authentication token")
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            log_event(
                "AUTH",
                f"User not found for token ID {user_id}",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError("User not found")
        status_value = getattr(user.status, "value", user.status)
        if status_value != "active":
            log_event(
                "AUTH",
                f"User {user.email} is {status_value}, access denied",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError(
                f"User account is {status_value}. Contact support."
            )
        log_event(
            "AUTH",
            f"User {user.email} authenticated successfully from {request.client.host}",
            request=request,
            level="info",
        )
        return user
    except UserAuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except HTTPException:
        raise
    except Exception as e:
        log_event(
            "AUTH",
            f"Token verification failed: {str(e)}",
            request=request,
            level="error",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_permissions(required_permissions: Union[str, List[str]]):
    # ... (This function is correct, no changes needed) ...
    if isinstance(required_permissions, str):
        required_permissions = [required_permissions]

    async def permission_dependency(
        request: Request,
        current_user: User = Depends(get_current_user),
    ) -> User:
        user_role = current_user.role
        if not user_role:
            raise UserValidationError(message="User has no assigned role.")
        user_permissions = [perm.code for perm in user_role.permissions]
        missing_permissions = [
            p for p in required_permissions if p not in user_permissions
        ]
        if missing_permissions:
            log_event(
                "AUTH",
                f"Permission denied for {current_user.email}. Missing: {missing_permissions}",
                request=request,
                level="warning",
            )
            raise UserValidationError(
                message="Insufficient permissions", details=missing_permissions
            )
        log_event(
            "AUTH",
            f"Permission granted for {current_user.email} to access {request.url.path}",
            request=request,
            level="info",
        )
        return current_user

    return permission_dependency


async def get_current_customer(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
    request: Request = None,
) -> Customer:
    # ... (This function is correct, no changes needed) ...
    if not credentials or not isinstance(credentials, HTTPAuthorizationCredentials):
        log_event(
            "AUTH",
            "Missing or invalid token (customer)",
            request=request,
            level="warning",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    auth_service = AuthService(db)
    try:
        payload = auth_service.verify_token(token)
        customer_id = payload.get("user_id")
        if not customer_id:
            log_event(
                "AUTH",
                "Invalid or malformed customer token (missing user_id)",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError("Invalid authentication token")
        customer = db.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            log_event(
                "AUTH",
                f"Customer not found for token ID {customer_id}",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError("Customer not found")
        status_value = getattr(customer.status, "value", customer.status)
        if status_value != "active":
            log_event(
                "AUTH",
                f"Customer {customer.account_number} is {status_value}, access denied",
                request=request,
                level="warning",
            )
            raise UserAuthenticationError(
                f"Customer account is {status_value}. Contact support."
            )
        log_event(
            "AUTH",
            f"Customer {customer.account_number} authenticated successfully from {request.client.host}",
            request=request,
            level="info",
        )
        return customer
    except UserAuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except HTTPException:
        raise
    except Exception as e:
        log_event(
            "AUTH",
            f"Customer token verification failed: {str(e)}",
            request=request,
            level="error",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# --- 3. THIS IS THE UPDATED FUNCTION ---
async def get_optional_current_user(
    # Use the new 'security_optional' scheme
    # and type hint as 'Optional'
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional),
    db: Session = Depends(get_db),
    request: Request = None,
) -> Optional[User]:
    """
    Tries to get the current staff/agent, but returns None if not authenticated.
    """
    if not credentials:
        return None
    try:
        # Re-use your existing logic, but catch exceptions
        return await get_current_user(credentials, db, request)
    except HTTPException:
        return None


# --- 4. THIS IS THE UPDATED FUNCTION ---
async def get_optional_current_customer(
    # Use the new 'security_optional' scheme
    # and type hint as 'Optional'
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional),
    db: Session = Depends(get_db),
    request: Request = None,
) -> Optional[Customer]:
    """
    Tries to get the current customer, but returns None if not authenticated.
    """
    if not credentials:
        return None
    try:
        # Re-use your existing logic, but catch exceptions
        return await get_current_customer(credentials, db, request)
    except HTTPException:
        return None
