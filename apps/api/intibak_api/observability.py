from __future__ import annotations

import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from intibak_api.config import Settings
from intibak_api.logging import correlation_id_var

logger = logging.getLogger("intibak_api")
_OTEL_INSTRUMENTED = False

REQUEST_COUNT = Counter(
    "intibak_http_requests_total",
    "HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "intibak_http_request_duration_seconds",
    "HTTP request duration",
    ["method", "path"],
)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        incoming = request.headers.get("X-Correlation-ID", "").strip()
        correlation_id = incoming or request.headers.get("X-Request-ID", "").strip()
        if not correlation_id:
            correlation_id = str(uuid4())
        token = correlation_id_var.set(correlation_id)
        try:
            response = await call_next(request)
        finally:
            correlation_id_var.reset(token)
        response.headers["X-Correlation-ID"] = correlation_id
        return response


def _route_template(request: Request) -> str:
    # Raw paths carry IDs: unbounded label cardinality and PII in metrics.
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path if isinstance(path, str) else "unmatched"


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        method = request.method
        start = time.perf_counter()
        response = await call_next(request)
        path = _route_template(request)
        REQUEST_LATENCY.labels(method=method, path=path).observe(time.perf_counter() - start)
        REQUEST_COUNT.labels(method=method, path=path, status=str(response.status_code)).inc()
        return response


def setup_sentry(settings: Settings) -> None:
    if not settings.sentry_dsn or not settings.sentry_institutional_approved:
        logger.info("sentry_disabled")
        return
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.starlette import StarletteIntegration

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.app_env,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        data_collection={"user_info": False},
        integrations=[StarletteIntegration(), FastApiIntegration()],
    )


def setup_otel(app: FastAPI, settings: Settings) -> None:
    global _OTEL_INSTRUMENTED
    if not settings.otel_enabled:
        logger.info("otel_disabled")
        return
    from opentelemetry import trace
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider

    if _OTEL_INSTRUMENTED:
        FastAPIInstrumentor.instrument_app(app)
        return
    provider = TracerProvider(
        resource=Resource.create(
            {
                "service.name": "intibak-api",
                "deployment.environment": settings.app_env,
            }
        )
    )
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    _OTEL_INSTRUMENTED = True


def metrics_response() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
