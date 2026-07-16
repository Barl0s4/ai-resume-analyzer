"""FastAPI app factory: CORS, routers, envelope-shaped error handling."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.backend.config import get_settings
from app.backend.routers import analysis
from app.backend.schemas import Envelope, ErrorDetail, HealthData
from app.utils.exceptions import AppError
from app.utils.logging_config import setup_logging


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    envelope = Envelope[None](error=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status_code, content=envelope.model_dump())


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(422, "request_validation_error", str(exc.errors()))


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
