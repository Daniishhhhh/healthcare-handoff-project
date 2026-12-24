"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from http import HTTPStatus
import logging
import os

from app.config import settings
from app.exceptions import BaseAPIException
from app.middleware import BodyLimit
from app.auth.routes import router as auth_router
from app.api.v1.patients import router as patients_router
from app.api.v1.handoffs import router as handoffs_router
from app.api.v1.items import router as items_router
from app.api.v1.users import router as users_router
from app.api.v1.checks import router as checks_router
from app.api.v1.me import router as me_router
from app.api.v1.my_tasks import router as my_tasks_router

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Healthcare Handoff Management Backend",
        # never debug: it answers a crash with a traceback
        debug=False,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )

    # added first, so inside CORS: a browser can then read the refusal
    app.add_middleware(BodyLimit, max_bytes=settings.max_body_bytes)

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(BaseAPIException)
    async def api_exception_handler(request, exc: BaseAPIException):
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def request_error_handler(request, exc: RequestValidationError):
        # field and message only: the raw errors echo the input, passwords included
        errors = {}
        for error in exc.errors():
            location = error["loc"]
            field = ".".join(str(part) for part in location[1:]) or str(location[0])
            errors[field] = error["msg"]

        return JSONResponse(
            status_code=422,
            content={
                "error": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": errors,
            },
        )

    # unknown paths and methods; the API's own exceptions have their handler above
    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request, exc: StarletteHTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": HTTPStatus(exc.status_code).name,
                "message": str(exc.detail),
            },
            headers=exc.headers,
        )

    @app.exception_handler(ValidationError)
    async def validation_exception_handler(request, exc: ValidationError):
        errors = {}
        for error in exc.errors():
            field = ".".join(str(x) for x in error["loc"][1:])
            errors[field] = error["msg"]

        return JSONResponse(
            status_code=422,
            content={
                "error": "VALIDATION_ERROR",
                "message": "Validation failed",
                "details": errors,
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
            },
        )

    @app.exception_handler(OperationalError)
    async def database_error_handler(request, exc: OperationalError):
        # SQLite gives up this way when another writer holds the file too long
        if "database is locked" in str(exc.orig):
            return JSONResponse(
                status_code=503,
                content={
                    "error": "DATABASE_BUSY",
                    "message": "The database is busy. Try again.",
                },
            )
        return await general_exception_handler(request, exc)

    # Include routers
    app.include_router(auth_router)
    app.include_router(patients_router)
    app.include_router(handoffs_router)
    app.include_router(items_router)
    app.include_router(users_router)
    app.include_router(checks_router)
    app.include_router(me_router)
    app.include_router(my_tasks_router)

    @app.on_event("startup")
    async def startup_event():
        logger.info(f"Starting {settings.app_name} v{settings.app_version}")

    @app.on_event("shutdown")
    async def shutdown_event():
        logger.info("Shutting down application")

    return app


app = create_app()