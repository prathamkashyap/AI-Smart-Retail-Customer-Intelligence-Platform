from __future__ import annotations

from collections import OrderedDict, deque
from time import monotonic

from app.config import settings
from app.errors import ApiError


class PublicInferenceRateLimiter:
    """Bounded in-memory best-effort limiter for a single application process."""

    def __init__(self, max_clients: int = 10_000) -> None:
        self.max_clients = max_clients
        self.requests: OrderedDict[str, deque[float]] = OrderedDict()

    def check(self, client_id: str) -> None:
        now = monotonic()
        cutoff = now - settings.PUBLIC_INFERENCE_RATE_WINDOW_SECONDS
        events = self.requests.setdefault(client_id, deque())
        self.requests.move_to_end(client_id)
        while events and events[0] <= cutoff:
            events.popleft()
        if len(events) >= settings.PUBLIC_INFERENCE_RATE_LIMIT:
            raise ApiError(429, "rate_limited", "Public inference rate limit exceeded.")
        events.append(now)
        while len(self.requests) > self.max_clients:
            self.requests.popitem(last=False)


public_inference_limiter = PublicInferenceRateLimiter()
