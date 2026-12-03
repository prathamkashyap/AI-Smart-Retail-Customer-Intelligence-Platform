from __future__ import annotations

import asyncio
import threading
import time

import pytest

from app.config import settings
from app.errors import ApiError
from app.inference import BoundedInferenceExecutor


def test_saturated_executor_rejects_then_recovers(monkeypatch):
    monkeypatch.setattr(settings, "INFERENCE_MAX_CONCURRENCY", 1)
    monkeypatch.setattr(settings, "INFERENCE_MAX_QUEUE", 1)
    monkeypatch.setattr(settings, "INFERENCE_QUEUE_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(settings, "INFERENCE_EXECUTION_TIMEOUT_SECONDS", 1.0)
    executor = BoundedInferenceExecutor()
    started = threading.Event()
    release = threading.Event()

    def blocked() -> str:
        started.set()
        release.wait(timeout=1)
        return "done"

    async def exercise() -> None:
        first = asyncio.create_task(executor.run(blocked))
        await asyncio.to_thread(started.wait, 1)
        with pytest.raises(ApiError) as rejected:
            await executor.run(lambda: "not-admitted")
        assert rejected.value.code == "inference_overloaded"
        release.set()
        assert await first == "done"
        assert await executor.run(lambda: "recovered") == "recovered"

    asyncio.run(exercise())


def test_timeout_retains_permit_until_thread_finishes(monkeypatch):
    monkeypatch.setattr(settings, "INFERENCE_MAX_CONCURRENCY", 1)
    monkeypatch.setattr(settings, "INFERENCE_MAX_QUEUE", 1)
    monkeypatch.setattr(settings, "INFERENCE_QUEUE_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(settings, "INFERENCE_EXECUTION_TIMEOUT_SECONDS", 0.01)
    executor = BoundedInferenceExecutor()

    async def exercise() -> None:
        with pytest.raises(ApiError) as timed_out:
            await executor.run(lambda: time.sleep(0.06))
        assert timed_out.value.code == "inference_timeout"
        assert executor.snapshot()["in_flight"] >= 1
        with pytest.raises(ApiError) as rejected:
            await executor.run(lambda: "not-admitted")
        assert rejected.value.code == "inference_overloaded"
        await asyncio.sleep(0.08)
        assert await executor.run(lambda: "recovered") == "recovered"

    asyncio.run(exercise())


def test_shutdown_reports_workers_that_outlive_the_grace_period(monkeypatch):
    monkeypatch.setattr(settings, "INFERENCE_MAX_CONCURRENCY", 1)
    monkeypatch.setattr(settings, "INFERENCE_MAX_QUEUE", 1)
    monkeypatch.setattr(settings, "INFERENCE_QUEUE_TIMEOUT_SECONDS", 0.01)
    monkeypatch.setattr(settings, "INFERENCE_EXECUTION_TIMEOUT_SECONDS", 0.01)
    executor = BoundedInferenceExecutor()
    started = threading.Event()

    def blocked() -> None:
        started.set()
        time.sleep(0.05)

    async def exercise() -> None:
        request = asyncio.create_task(executor.run(blocked))
        await asyncio.to_thread(started.wait, 1)
        assert await executor.shutdown() == 1
        with pytest.raises(ApiError):
            await request
        await asyncio.sleep(0.06)
        assert await executor.shutdown() == 0

    asyncio.run(exercise())
