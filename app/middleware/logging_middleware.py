from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.orm import Session
from app.utils.logger import DBHandler, logger
from app.db.session import get_db
from app.utils.auth_util import get_current_user
from app.models.user_model import User


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware that logs every API request to both digie.log and the database.
    Tracks: user_id, IP, method, endpoint, status_code, and response time.
    """

    async def dispatch(self, request: Request, call_next):
        db: Session = next(get_db())
        current_user: User | None = None
        user_id = None

        try:
            # Trying to get authenticated user
            current_user = await get_current_user(request)
            if isinstance(current_user, User):
                user_id = str(current_user.id)
        except Exception:
            pass  # Non-authenticated request; proceed

        # Process request and get response
        response = await call_next(request)

        ip_address = request.client.host if request.client else "unknown"
        method = request.method
        endpoint = str(request.url.path)
        status_code = response.status_code

        # Database logging handler
        try:
            db_handler = DBHandler(
                db=db,
                user_id=user_id,
                ip_address=ip_address,
                method=method,
                endpoint=endpoint,
                status_code=status_code,
            )
            logger.addHandler(db_handler)
            logger.info(f"{method} {endpoint} - {status_code} | IP: {ip_address}")
            logger.removeHandler(db_handler) 
        except Exception as e:
            logger.error(f"Failed to log to DB: {e}")

        return response
