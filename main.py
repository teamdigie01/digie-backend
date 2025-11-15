import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, APIRouter, Request, status
from fastapi.responses import JSONResponse, HTMLResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles


from sqlalchemy.exc import IntegrityError, DataError, OperationalError

# --- Routes ---
from app.routes.auth_routes import router as auth_router
from app.routes.user_routes import router as user_router
from app.routes.role_routes import router as role_router
from app.routes.permission_routes import router as permission_router
from app.routes.district_routes import router as district_router
from app.routes.location_routes import router as location_router
from app.routes.hub_routes import router as hub_router
from app.routes.tenant_router import router as tenant_router
from app.routes.product_category_routes import router as product_category_router
from app.routes.product_router import router as product_router
from app.routes.inventory_routes import router as inventory_router
from app.routes.customer_routes import router as customer_router
from app.routes.sales_route import router as sales_router
from app.routes.transaction_routes import router as transaction_router
from app.routes.dashboard_routes import router as dashboard_router
from app.routes.tenant_settings_routes import router as branding_settings_router
from app.routes.settings_routes import router as tenant_settings_router

# --- Handlers and Exceptions ---
from app.handlers import (
    base_api_exception_handler,
    auth_exception_handler,
    authorization_exception_handler,
    sqlalchemy_exception_handler,
    generic_exception_handler,
    validation_exception_handler,
)
from app.exceptions import (
    BaseAPIException,
    UserAuthenticationError,
    UserAuthorizationError,
)

# --- Utilities ---
from app.utils.dashboard import load_html
from app.middleware.logging_middleware import LoggingMiddleware

logger = logging.getLogger(__name__)


# -----------------------------
# Lifespan
# -----------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up...")
    yield
    logger.info("Shutting down...")


# -----------------------------
# App Initialization
# -----------------------------
app = FastAPI(
    title="DIGIE | Sustainable Energy Solution",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# -----------------------------
# Middleware
# -----------------------------
app.add_middleware(LoggingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"],
)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.middleware("http")
async def disable_cache_middleware(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# -----------------------------
# Exception Handlers
# -----------------------------
app.add_exception_handler(BaseAPIException, base_api_exception_handler)
app.add_exception_handler(UserAuthenticationError, auth_exception_handler)
app.add_exception_handler(UserAuthorizationError, authorization_exception_handler)

# SQLAlchemy errors
app.add_exception_handler(IntegrityError, sqlalchemy_exception_handler)
app.add_exception_handler(DataError, sqlalchemy_exception_handler)
app.add_exception_handler(OperationalError, sqlalchemy_exception_handler)

# Validation errors
app.add_exception_handler(RequestValidationError, validation_exception_handler)

# Catch-all
app.add_exception_handler(Exception, generic_exception_handler)


# -----------------------------
# Health check
# -----------------------------
@app.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}


# -----------------------------
# Root endpoint
# -----------------------------
@app.get("/", include_in_schema=False)
async def root(request: Request):
    base_url = str(request.url_for("root")).rstrip("/")
    html_content = load_html(base_url)
    return HTMLResponse(content=html_content)


# -----------------------------
# API Router
# -----------------------------
api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(auth_router)
api_v1.include_router(user_router)
api_v1.include_router(role_router)
api_v1.include_router(permission_router)
api_v1.include_router(district_router)
api_v1.include_router(location_router)
api_v1.include_router(hub_router)
api_v1.include_router(tenant_router)
api_v1.include_router(product_category_router)
api_v1.include_router(product_router)
api_v1.include_router(inventory_router)
api_v1.include_router(customer_router)
api_v1.include_router(sales_router)
api_v1.include_router(transaction_router)
api_v1.include_router(dashboard_router)
api_v1.include_router(branding_settings_router)
api_v1.include_router(tenant_settings_router)

app.include_router(api_v1)


# -----------------------------
# Run Uvicorn
# -----------------------------
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
