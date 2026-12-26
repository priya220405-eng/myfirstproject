import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from shiftsaver_voice_api.api.caretakers import router as caretaker_router
from shiftsaver_voice_api.config import Settings
from shiftsaver_voice_api.database.connection import Database
from shiftsaver_voice_api.errors import APIError

logger = logging.getLogger("shiftsaver_voice_api")


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        runtime_settings = settings or Settings.from_env()
        database = Database(runtime_settings.database_path)
        database.initialize(
            carecenter_id=runtime_settings.carecenter_id,
            display_name=runtime_settings.carecenter_display_name,
            timezone=runtime_settings.carecenter_timezone,
        )
        application.state.settings = runtime_settings
        application.state.database = database
        yield

    application = FastAPI(
        title="ShiftSaver Voice Caretaker Record API",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.include_router(caretaker_router)

    @application.exception_handler(APIError)
    async def handle_api_error(_: Request, error: APIError) -> JSONResponse:
        return error_response(error.status_code, error.code, error.message)

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _: Request, _error: RequestValidationError
    ) -> JSONResponse:
        return error_response(
            422,
            "validation_error",
            "Request validation failed.",
        )

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        _: Request, error: StarletteHTTPException
    ) -> JSONResponse:
        if error.status_code == 404:
            return error_response(404, "not_found", "The requested resource was not found.")
        if error.status_code == 405:
            return error_response(405, "method_not_allowed", "Method not allowed.")
        return error_response(
            error.status_code,
            "request_error",
            "The request could not be completed.",
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(
        _: Request, error: Exception
    ) -> JSONResponse:
        logger.error(
            "Unhandled API failure type=%s",
            type(error).__name__,
        )
        return error_response(500, "internal_error", "An internal error occurred.")

    return application


app = create_app()
