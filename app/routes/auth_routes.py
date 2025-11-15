from fastapi import (
    APIRouter,
    Depends,
    status,
    Response,
    Cookie,
    HTTPException,
    Header,
    Request,
)
from app.schemas.auth_schema import (
    AuthResponse,
    UserRegistration,
    UserLogin,
    CustomerLogin,
    CustomerAuthResponse,
)
from app.services.auth_service import AuthService
from app.db.session import get_db
from sqlalchemy.orm import Session
from app.config.config import settings

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/sign-up", response_model=AuthResponse, status_code=status.HTTP_201_CREATED
)
def sign_up_route(
    request: UserRegistration,
    response: Response,
    db: Session = Depends(get_db),
):
    """User registration endpoint."""
    auth_service = AuthService(db)
    auth_response = auth_service.sign_up(user_data=request)

    user_id = auth_response["user"]["id"]
    auth_service.generate_refresh_token(user_id=user_id, response=response)

    return auth_response


@router.post("/sign-in", response_model=AuthResponse, status_code=status.HTTP_200_OK)
def sign_in_route(
    request: UserLogin, response: Response, db: Session = Depends(get_db)
):
    """User login endpoint."""
    auth_service = AuthService(db)
    auth_response = auth_service.sign_in(
        email=request.email, password=request.password, response=response
    )

    access_token = auth_response["tokens"]["access_token"]

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return auth_response


@router.post(
    "/customer/sign-in",
    response_model=CustomerAuthResponse,
    status_code=status.HTTP_200_OK,
)
def customer_sign_in_route(
    request: CustomerLogin, response: Response, db: Session = Depends(get_db)
):
    """Customer login endpoint."""
    auth_service = AuthService(db)
    auth_response = auth_service.customer_sign_in(
        customerId=request.customerId, password=request.password, response=response
    )

    access_token = auth_response["tokens"]["access_token"]

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return auth_response


# ---------------------------------


@router.post("/refresh-token", status_code=status.HTTP_200_OK)
def refresh_token_route(
    refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
    response: Response = None,
):
    """Issue a new access token using refresh token from cookie."""
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token missing")

    auth_service = AuthService(db)
    access_token = auth_service.refresh_access_token(
        refresh_token=refresh_token, response=response
    )
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/validate")
def validate_route(authorization: str = Header(...), db: Session = Depends(get_db)):
    """
    Validate access token and return detailed user info.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = authorization.split(" ")[1]
    auth_service = AuthService(db)

    user_data = auth_service.validate_access_token(token)
    return {"success": True, "user": user_data}


@router.post("/sign-out", status_code=status.HTTP_200_OK)
def sign_out_route(request: Request, db: Session = Depends(get_db)):
    """Invalidate the refresh token for the current user."""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"success": False, "message": "Authorization header missing"},
        )
    refresh_token = auth_header.split(" ")[1]

    auth_service = AuthService(db)
    auth_service.invalidate_refresh_token(refresh_token)

    return {"success": True, "message": "Signed out successfully"}
