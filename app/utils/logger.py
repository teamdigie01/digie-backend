import logging
from logging.handlers import RotatingFileHandler
from app.db.session import get_db
from app.models.log_model import Log

# --- Configure file logger ---
LOG_FILE = "app/logs/digie.log"
file_handler = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
file_handler.setFormatter(formatter)

logger = logging.getLogger("digie")
logger.setLevel(logging.INFO)

if not logger.handlers:
    logger.addHandler(file_handler)


class DBHandler(logging.Handler):
    """Custom log handler that writes logs into the database."""

    def __init__(self, db, user_id=None, ip_address=None, method=None, endpoint=None, status_code=None):
        super().__init__()
        self.db = db
        self.user_id = user_id
        self.ip_address = ip_address
        self.method = method
        self.endpoint = endpoint
        self.status_code = status_code

    def emit(self, record):
        try:
            log_entry = Log(
                user_id=self.user_id,
                ip_address=self.ip_address,
                method=self.method,
                endpoint=self.endpoint,
                status_code=self.status_code,
                message=self.format(record),
                level=record.levelname,
            )
            self.db.add(log_entry)
            self.db.commit()
        except Exception:
            self.db.rollback()


def log_event(event_type: str, message: str, request=None, user_id=None, level="info", status_code=None):
    """
    Unified logging function to log events to file and database only.
    """
    ip_address = getattr(request.client, "host", None) if request else None
    method = request.method if request else None
    endpoint = str(request.url.path) if request else None

    log_message = f"[{event_type}] {message}"
    if method and endpoint:
        log_message += f" | {method} {endpoint}"
    if ip_address:
        log_message += f" | IP: {ip_address}"
    if user_id:
        log_message += f" | UserID: {user_id}"
    if status_code:
        log_message += f" | Status: {status_code}"

    # Log to file
    getattr(logger, level.lower(), logger.info)(log_message)

    # Log to database
    try:
        db = next(get_db())
        db_handler = DBHandler(
            db=db,
            user_id=user_id,
            ip_address=ip_address,
            method=method,
            endpoint=endpoint,
            status_code=status_code
        )
        record = logging.LogRecord(
            name="digie",
            level=getattr(logging, level.upper(), logging.INFO),
            pathname=__file__,
            lineno=0,
            msg=log_message,
            args=(),
            exc_info=None
        )
        db_handler.emit(record)
    except Exception as e:
        # Still log DB errors to the file
        logger.error(f"DB logging failed: {e}")
