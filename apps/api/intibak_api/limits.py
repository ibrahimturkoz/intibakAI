"""Pilot rate limit, submit quota signal, and queue backpressure."""

from __future__ import annotations

from typing import cast

from fastapi import FastAPI, HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp

from intibak_api.auth.ratelimit import RateLimiter, create_rate_limiter
from intibak_api.config import Settings
from intibak_api.jobs.runtime import queue_depth_sync

_SKIP = frozenset({"/health", "/ready", "/metrics"})


class PilotLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, settings: Settings, limiter: RateLimiter) -> None:
        super().__init__(app)
        self._settings = settings
        self._limiter = limiter

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in _SKIP:
            return await call_next(request)
        if self._settings.app_env == "development":
            return await call_next(request)
        ip = request.client.host if request.client else "unknown"
        if not self._limiter.hit(
            f"ip:{ip}",
            self._settings.api_rate_limit_per_ip,
            self._settings.api_rate_window_seconds,
        ):
            return JSONResponse(
                {"detail": "rate_limited"},
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(self._settings.api_rate_window_seconds)},
            )
        auth = request.headers.get("authorization", "")
        if auth:
            if not self._limiter.hit(
                f"user:{auth[-24:]}",
                self._settings.api_rate_limit_per_user,
                self._settings.api_rate_window_seconds,
            ):
                return JSONResponse(
                    {"detail": "rate_limited"},
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    headers={"Retry-After": str(self._settings.api_rate_window_seconds)},
                )
        return await call_next(request)


def assert_queue_capacity(request: Request) -> None:
    settings = cast(Settings, request.app.state.settings)
    try:
        depth = queue_depth_sync(request.app)
    except Exception:
        return
    if depth >= settings.queue_max_depth:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="queue_saturated",
            headers={"Retry-After": "15"},
        )


def install_limits(app: FastAPI, settings: Settings) -> None:
    limiter = create_rate_limiter(settings)
    app.add_middleware(PilotLimitMiddleware, settings=settings, limiter=limiter)
