from __future__ import annotations

import asyncio
from collections.abc import Callable
from functools import partial
from typing import Any, TypeVar

import anyio

from app.config import settings
from app.errors import ApiError
from app.observability import metrics, timed_call_started

T = TypeVar("T")


class BoundedInferenceExecutor:
    """Admission bounded thread execution for synchronous local ML libraries."""

    def __init__(self) -> None:
        self._admission = asyncio.BoundedSemaphore(settings.INFERENCE_MAX_QUEUE)
        self._execution = asyncio.BoundedSemaphore(settings.INFERENCE_MAX_CONCURRENCY)
        self._running: set[asyncio.Task[Any]] = set()

    async def run(self, operation: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        try:
            await asyncio.wait_for(self._admission.acquire(), timeout=settings.INFERENCE_QUEUE_TIMEOUT_SECONDS)
        except TimeoutError as exc:
            metrics.increment("rejected")
            raise ApiError(429, "inference_overloaded", "Inference capacity is currently unavailable.") from exc

        async def execute() -> T:
            async with self._execution:
                return await anyio.to_thread.run_sync(partial(operation, *args, **kwargs), abandon_on_cancel=False)

        task = asyncio.create_task(execute())
        self._running.add(task)
        metrics.increment("admitted")
        metrics.increment("in_flight")
        started = timed_call_started()

        def release(completed: asyncio.Task[Any]) -> None:
            self._running.discard(completed)
            self._admission.release()
            metrics.counts["in_flight"] -= 1
            metrics.observe_latency(timed_call_started() - started)

        task.add_done_callback(release)
        try:
            result = await asyncio.wait_for(asyncio.shield(task), timeout=settings.INFERENCE_EXECUTION_TIMEOUT_SECONDS)
        except TimeoutError as exc:
            metrics.increment("timed_out")
            raise ApiError(504, "inference_timeout", "Inference did not finish before the execution deadline.") from exc
        except asyncio.CancelledError:
            # The worker keeps its admission permit until the thread actually exits.
            raise
        except Exception:
            metrics.increment("failed")
            raise
        metrics.increment("succeeded")
        return result

    def snapshot(self) -> dict[str, int | float]:
        return metrics.snapshot().__dict__

    async def shutdown(self) -> int:
        """Wait only for already-admitted workers; native work is never force-killed."""
        running = tuple(self._running)
        if not running:
            return 0
        _complete, pending = await asyncio.wait(
            running,
            timeout=settings.INFERENCE_EXECUTION_TIMEOUT_SECONDS,
        )
        if pending:
            metrics.increment("shutdown_pending")
        return len(pending)


inference_executor = BoundedInferenceExecutor()
