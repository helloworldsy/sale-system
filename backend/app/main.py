"""FastAPI application entrypoint."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.responses import ApiError
from app.api.v1.router import api_router
from app.config import get_settings
from app.exceptions import ApplicationException
from app.logging_config import configure_logging
from app.middleware import RateLimitMiddleware, SecurityHeadersMiddleware, TraceIdMiddleware


def create_app() -> FastAPI:
    """Build and configure the FastAPI app."""

    settings = get_settings()
    configure_logging(json_logs=not settings.debug)

    expose = settings.expose_openapi
    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs" if expose else None,
        redoc_url="/redoc" if expose else None,
        openapi_url="/openapi.json" if expose else None,
    )

    cors_origins, cors_credentials = settings.get_cors_config()
    application.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=cors_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if settings.security_headers_enabled:
        application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RateLimitMiddleware, redis_url=settings.redis_url)
    application.add_middleware(TraceIdMiddleware)
    application.include_router(api_router, prefix=settings.api_v1_prefix)

    @application.exception_handler(ApplicationException)
    async def app_exception_handler(
        _request: Request, exc: ApplicationException
    ) -> JSONResponse:
        body = ApiError(code=exc.code, message=exc.message, detail=exc.detail)
        status_code = status.HTTP_400_BAD_REQUEST
        if exc.code == 4041:
            status_code = status.HTTP_404_NOT_FOUND
        elif exc.code == 4091:
            status_code = status.HTTP_409_CONFLICT
        elif exc.code == 4011:
            status_code = status.HTTP_401_UNAUTHORIZED
        return JSONResponse(status_code=status_code, content=body.model_dump())

    @application.exception_handler(RequestValidationError)
    async def validation_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        body = ApiError(
            code=4001,
            message="Validation error",
            detail={"errors": exc.errors()},
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=body.model_dump(),
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logging.getLogger(__name__).exception("unhandled_error", exc_info=exc)
        detail: dict[str, Any] = {}
        if settings.debug:
            detail = {"exception": repr(exc)}
        body = ApiError(
            code=5000,
            message="Internal server error",
            detail=detail,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=body.model_dump(),
        )

    return application


app = create_app()


@app.get("/health", tags=["system"])
async def root_health() -> dict[str, Any]:
    """Liveness probe without DB."""

    return {"status": "ok"}
