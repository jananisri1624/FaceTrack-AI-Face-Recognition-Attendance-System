"""In-memory sliding-window rate limiter for sensitive API endpoints."""

import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Thread-safe per-client IP sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait before retrying.",
                )
            q.append(now)


login_rate_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60)
recognition_rate_limiter = SlidingWindowRateLimiter(max_requests=120, window_seconds=60)


def rate_limit_login(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    login_rate_limiter.check(f"login:{client_ip}")


def rate_limit_recognition(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    recognition_rate_limiter.check(f"recognize:{client_ip}")
