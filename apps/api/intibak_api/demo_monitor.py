"""Local, masked demo monitoring: errors, queue depth and demo cost. Nothing leaves the host."""

from __future__ import annotations

import logging
from typing import cast

from fastapi import FastAPI, Request, Response
from sqlalchemy.orm import Session, sessionmaker
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from intibak_api.costs import daily_estimated_usd
from intibak_api.jobs.runtime import queue_depth_sync

logger = logging.getLogger("intibak_api.demo")


def log_demo_status(app: FastAPI) -> dict[str, float | int]:
    factory = cast(sessionmaker[Session], app.state.session_factory)
    with factory() as db:
        cost = daily_estimated_usd(db)
    status: dict[str, float | int] = {
        "queue_depth": queue_depth_sync(app),
        "demo_cost_usd": cost,
    }
    logger.info("demo_status", extra=status)
    return status


class DemoMonitorMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", "unmatched")
        if response.status_code >= 400:
            logger.warning(
                "demo_request_error",
                extra={"method": request.method, "route": route, "status": response.status_code},
            )
        elif request.method != "GET" and route.endswith(("/submit", "/finalize", "/reports")):
            log_demo_status(request.app)
        return response


def install_demo_monitor(app: FastAPI) -> None:
    app.add_middleware(DemoMonitorMiddleware)
    log_demo_status(app)
