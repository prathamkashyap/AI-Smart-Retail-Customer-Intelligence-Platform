from __future__ import annotations

from collections import Counter
from contextvars import ContextVar
from dataclasses import dataclass
from time import perf_counter

request_id_context: ContextVar[str] = ContextVar("request_id", default="-")


@dataclass
class InferenceSnapshot:
    admitted: int
    rejected: int
    timed_out: int
    failed: int
    succeeded: int
    in_flight: int
    latency_count: int
    latency_total_ms: float


class Metrics:
    """Small in-process counters with deliberately fixed metric dimensions."""

    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()
        self.latency_total_ms = 0.0

    def increment(self, name: str) -> None:
        self.counts[name] += 1

    def observe_latency(self, elapsed_seconds: float) -> None:
        self.counts["latency_count"] += 1
        self.latency_total_ms += elapsed_seconds * 1000

    def snapshot(self) -> InferenceSnapshot:
        return InferenceSnapshot(
            admitted=self.counts["admitted"],
            rejected=self.counts["rejected"],
            timed_out=self.counts["timed_out"],
            failed=self.counts["failed"],
            succeeded=self.counts["succeeded"],
            in_flight=self.counts["in_flight"],
            latency_count=self.counts["latency_count"],
            latency_total_ms=round(self.latency_total_ms, 3),
        )


metrics = Metrics()


def timed_call_started() -> float:
    return perf_counter()
