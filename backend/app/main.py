import logging
from contextlib import asynccontextmanager

logger = logging.getLogger("cws.api")
from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.core.config import settings
from app.core.exceptions import CWSException
from app.database.session import engine, SessionLocal
from app.database.base import Base
from app.database.migrations import run_schema_migrations
import app.models  # ensure models are loaded

# Routers
from app.api.v1.auth import router as auth_router
from app.api.v1.media import router as media_router
from app.api.v1.facts import router as facts_router
from app.api.v1.ai import router as ai_router
from app.api.v1.drive import router as drive_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.activity import router as activity_router
from app.api.v1.search import router as search_router
from app.api.v1.images import router as images_router
from app.api.v1.categories import router as categories_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_schema_migrations(engine)
    if settings.SEED_INITIAL_DATA:
        try:
            try:
                from scripts.seed_data import seed_database
            except ImportError:
                import sys, os
                base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
                if base_dir not in sys.path:
                    sys.path.insert(0, base_dir)
                from scripts.seed_data import seed_database
            seed_database()
        except Exception as e:
            print(f"Startup seed notice: {e}")
    yield


app = FastAPI(
    title="CWS SMART ARCHIVE API",
    description="Drive-Connected Intelligent Media & Information Discovery Platform for Centre for Wildlife Studies",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS configuration
origins = settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else [str(settings.CORS_ORIGINS)]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception Handlers
@app.exception_handler(CWSException)
async def cws_exception_handler(request: Request, exc: CWSException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "error_code": exc.error_code,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    error_messages = []
    for err in exc.errors():
        loc = " -> ".join([str(l) for l in err.get("loc", [])])
        msg = err.get("msg", "Invalid value")
        error_messages.append(f"{loc}: {msg}")

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "success": False,
            "message": "Validation failure: " + "; ".join(error_messages),
            "error_code": "VALIDATION_ERROR",
            "details": jsonable_encoder(exc.errors(), custom_encoder={Exception: str}),
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server exception on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "An internal server error occurred.",
            "error_code": "INTERNAL_SERVER_ERROR",
        },
    )


# Health Check
@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "version": "1.0.0",
        "success": True,
    }


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "CWS SMART ARCHIVE API is active.",
        "documentation": "/docs",
        "health": "/health",
    }


# Include Routers under both /api and /api/v1 for universal client compatibility
api_routers = [
    auth_router,
    media_router,
    facts_router,
    ai_router,
    drive_router,
    dashboard_router,
    activity_router,
    search_router,
    images_router,
    categories_router,
]

for r in api_routers:
    app.include_router(r, prefix="/api")
    app.include_router(r, prefix="/api/v1")
