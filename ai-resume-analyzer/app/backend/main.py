"""FastAPI app factory: CORS, routers, envelope-shaped error handling."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.backend.config import get_settings
from app.backend.routers import analysis
from app.backend.schemas import Envelope, ErrorDetail, HealthData
from app.utils.exceptions import AppError
from app.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)

_HTTP_ERROR_CODES = {404: "not_found", 405: "method_not_allowed"}


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    envelope = Envelope[None](error=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status_code, content=envelope.model_dump())


def _format_request_errors(exc: RequestValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in error.get('loc', ()))}:"
        f" {error.get('msg', 'invalid')}"
        for error in exc.errors()
    )


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            422, "request_validation_error", _format_request_errors(exc)
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = _HTTP_ERROR_CODES.get(exc.status_code, "http_error")
        return _error_response(exc.status_code, code, str(exc.detail))

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled error on %s %s", request.method, request.url.path, exc_info=exc
        )
        return _error_response(500, "internal_error", "internal server error")


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(title=settings.app_name, version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(analysis.router, prefix=settings.api_v1_prefix)
    _register_exception_handlers(app)

    @app.get(f"{settings.api_v1_prefix}/health", response_model=Envelope[HealthData])
    def health() -> Envelope[HealthData]:
        return Envelope(data=HealthData())

    return app


app = create_app()
