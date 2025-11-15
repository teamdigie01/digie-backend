from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from .exceptions import (
    BaseAPIException,
    UserAuthenticationError,
    UserAuthorizationError,
    UserValidationError,
    UserTokenError,
    UserRateLimitError,
)
from sqlalchemy.exc import IntegrityError, DataError, OperationalError


async def base_api_exception_handler(request: Request, exc: BaseAPIException):
    return JSONResponse(
        status_code=400,
        content={
            "success": False,
            "error_code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


async def auth_exception_handler(request: Request, exc: UserAuthenticationError):
    return JSONResponse(
        status_code=401,
        content={
            "success": False,
            "error_code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


async def authorization_exception_handler(
    request: Request, exc: UserAuthorizationError
):
    return JSONResponse(
        status_code=403,
        content={
            "success": False,
            "error_code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


async def sqlalchemy_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, IntegrityError):
        message = "Database integrity error (duplicate or constraint violation)"
        code = "DB_INTEGRITY_ERROR"
        status_code = status.HTTP_400_BAD_REQUEST
    elif isinstance(exc, DataError):
        message = "Invalid data for database operation"
        code = "DB_DATA_ERROR"
        status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    elif isinstance(exc, OperationalError):
        message = "Database operational error"
        code = "DB_OPERATIONAL_ERROR"
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    else:
        message = "Unknown database error"
        code = "DB_ERROR"
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error_code": code,
            "message": message,
            "details": {},
        },
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    missing_fields = []

    for err in exc.errors():
        loc = err.get("loc", [])
        field = loc[-1] if len(loc) > 1 else ".".join(str(l) for l in loc)
        error_type = err.get("type", "")
        msg = err.get("msg", "Invalid input")

        if error_type == "missing":
            message = f"The field '{field}' is required."
            missing_fields.append(field)
        else:
            message = msg.replace("Field required", f"The field '{field}' is required.")

        errors.append({"field": field, "message": message})

    if missing_fields:
        main_message = f"Missing required field(s): {', '.join(missing_fields)}."
    else:
        main_message = "There were validation errors in your request."

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error_code": "VALIDATION_ERROR",
            "message": main_message,
            "details": errors,
        },
    )


async def generic_exception_handler(request: Request, exc: Exception):

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": str(exc) or "Internal server error",
            "details": {},
        },
    )
