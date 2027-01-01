import logging
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, resource: str):
        super().__init__(f"{resource.upper()}_NOT_FOUND", f"{resource} not found", 404)


class ForbiddenError(AppError):
    def __init__(self):
        super().__init__("FORBIDDEN", "Insufficient permissions", 403)


class MissingStepError(ValueError):
    """A step was asked for before the step that it needs."""


class ModelUnavailableError(AppError):
    def __init__(self):
        super().__init__(
            "MODEL_UNAVAILABLE",
            "The language model gave no answers. Check the model settings, or answer by hand.",
            503,
        )


class TooManyRequestsError(AppError):
    def __init__(self):
        super().__init__("TOO_MANY_REQUESTS", "Too many requests. Try again in a minute.", 429)


class UnauthorizedError(AppError):
    def __init__(self):
        super().__init__("UNAUTHORIZED", "Authentication required", 401)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


async def missing_step_handler(request: Request, exc: MissingStepError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


async def generic_error_handler(request: Request, exc: Exception) -> JSONResponse:
    correlation_id = str(uuid.uuid4())[:8]
    logger.exception("Unhandled error [%s]", correlation_id)
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "correlation_id": correlation_id}},
    )
