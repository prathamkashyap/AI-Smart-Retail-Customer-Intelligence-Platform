"""Small local-only inference benchmark; it does not write to the database."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
import resource
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.inference import inference_executor
from app.pipeline import pipeline
from app.services.nlp_service import nlp_service


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=2)
    args = parser.parse_args()
    if not 1 <= args.requests <= 200 or not 1 <= args.concurrency <= 16:
        raise SystemExit("requests must be 1..200 and concurrency must be 1..16")

    pipeline.initialize()
    semaphore = asyncio.Semaphore(args.concurrency)
    latencies: list[float] = []
    outcomes = {"success": 0, "error": 0, "timeout": 0}

    async def request() -> None:
        async with semaphore:
            started = perf_counter()
            try:
                await inference_executor.run(
                    nlp_service.analyze_sentiment,
                    "The fictional store service was excellent.",
                    pipeline.sentiment_model,
                    pipeline.sentiment_vectorizer,
                )
            except Exception as exc:
                outcomes["timeout" if getattr(exc, "code", "") == "inference_timeout" else "error"] += 1
            else:
                outcomes["success"] += 1
            finally:
                latencies.append((perf_counter() - started) * 1000)

    wall_started = perf_counter()
    await asyncio.gather(*(request() for _ in range(args.requests)))
    elapsed = perf_counter() - wall_started
    ordered = sorted(latencies)

    def percentile(value: float) -> float:
        index = min(len(ordered) - 1, round((len(ordered) - 1) * value))
        return round(ordered[index], 2)

    print({
        "requests": args.requests,
        "concurrency": args.concurrency,
        "outcomes": outcomes,
        "throughput_per_second": round(args.requests / elapsed, 2),
        "latency_ms": {"p50": percentile(0.50), "p95": percentile(0.95), "p99": percentile(0.99)},
        "peak_rss": {
            "value": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "unit": "bytes" if sys.platform == "darwin" else "kib",
        },
        "executor": inference_executor.snapshot(),
    })


if __name__ == "__main__":
    asyncio.run(main())
