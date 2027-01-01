"""Request limits: for each address, and for each signed-in session on the model steps.

Counts are kept in memory, so each worker process counts on its own.
"""

import hashlib

from fastapi import Depends, Request
from limits import parse
from limits.aio.storage import MemoryStorage
from limits.aio.strategies import MovingWindowRateLimiter

from app.config.settings import get_settings
from app.errors import TooManyRequestsError

settings = get_settings()
ALL_REQUESTS = parse(settings.rate_limit_default)
MODEL_REQUESTS = parse(settings.rate_limit_llm)
_counter = MovingWindowRateLimiter(MemoryStorage())


def address(request: Request) -> str:
    # nginx sets this header. Without nginx, use the address of the connection.
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "none")


def session(request: Request) -> str:
    """Count people who share an address apart. A made-up cookie gains nothing: sign-in fails."""
    for name, value in request.cookies.items():
        if name.endswith("session_token"):
            return hashlib.sha256(value.encode()).hexdigest()
    return address(request)


async def limit_requests(request: Request) -> None:
    if not await _counter.hit(ALL_REQUESTS, "all", address(request)):
        raise TooManyRequestsError()


async def limit_model_requests(request: Request) -> None:
    """One count for all routes that call the model."""
    if not await _counter.hit(MODEL_REQUESTS, "model", session(request)):
        raise TooManyRequestsError()


model_limit = [Depends(limit_model_requests)]
