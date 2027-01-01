"""Run model calls in threads, so that one assessment doesn't stop the whole server."""

import asyncio
from collections.abc import Callable, Iterable

# Calls in progress at the same time for one request.
MODEL_CALLS = 5


async def run_all[T, R](work: Callable[[T], R], items: Iterable[T]) -> list[R]:
    """Return work(item) for each item, in the same order."""
    slots = asyncio.Semaphore(MODEL_CALLS)

    async def one(item: T) -> R:
        async with slots:
            return await asyncio.to_thread(work, item)

    return await asyncio.gather(*(one(item) for item in items))
