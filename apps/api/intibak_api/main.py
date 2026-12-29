from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from redis import Redis
from sqlalchemy import text

from intibak_api.applications.commission_routes import router as commission_router
from intibak_api.applications.portal_routes import admin_portal_router
from intibak_api.applications.portal_routes import router as portal_router
from intibak_api.applications.routes import router as applications_router
from intibak_api.auth.base import AuthNotConfiguredError, Principal
from intibak_api.auth.deps import ACCESS_COOKIE, get_current_principal
from intibak_api.auth.factory import create_auth_provider
from intibak_api.auth.mock import MockRole
from intibak_api.auth.routes import admin_router
from intibak_api.auth.routes import router as auth_router
from intibak_api.auth.service import AuthFlowError, build_auth_service
from intibak_api.cache import create_response_cache
from intibak_api.catalog_routes import router as catalog_router
from intibak_api.config import Settings, get_settings
from intibak_api.crypto.fields import configure_field_encryption
from intibak_api.db import make_engine, make_session_factory
from intibak_api.demo_monitor import install_demo_monitor
from intibak_api.dev_bootstrap import bootstrap_development
from intibak_api.documents.queue import ArqJobQueue, MemoryJobQueue, ResilientJobQueue
from intibak_api.documents.routes import router as documents_router
from intibak_api.jobs.runtime import drain_memory_jobs, recover_queued_jobs, start_drain_thread
from intibak_api.limits import install_limits
from intibak_api.llm.factory import create_llm_provider
from intibak_api.logging import configure_logging
from intibak_api.observability import (
    CorrelationIdMiddleware,
    MetricsMiddleware,
    metrics_response,
    setup_otel,
    setup_sentry,
)
from intibak_api.rag.embeddings import create_embedding_provider
from intibak_api.rag.routes import router as rag_router
from intibak_api.reports.routes import public_router as report_public_router
from intibak_api.reports.routes import router as reports_router
from intibak_api.runtime import assert_runtime_gates
from intibak_api.security import install_security
from intibak_api.storage.factory import create_storage


class MockLoginRequest(BaseModel):
    role: MockRole = Field(description="pilot demo role")


def _build_queue(settings: Settings) -> tuple[object, MemoryJobQueue]:
    memory = MemoryJobQueue()
    if settings.job_backend == "arq":
        fallback = memory if settings.app_env == "development" else None
        return ResilientJobQueue(ArqJobQueue(settings.redis_url), fallback), memory
    return memory, memory


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)
    if resolved.field_encryption_key:
        configure_field_encryption(resolved.field_encryption_key)
    setup_sentry(resolved)

    if resolved.auth_mode == "local" and not resolved.field_encryption_key:
        raise ValueError("AUTH_MODE=local requires FIELD_ENCRYPTION_KEY for TOTP secrets")
    if resolved.app_env == "production":
        create_embedding_provider(resolved)
        if not resolved.report_signing_key:
            raise ValueError("REPORT_SIGNING_KEY is required in production")
        if resolved.institutional_esign_enabled:
            raise ValueError("Institutional e-sign is not configured; md. 54 is still open")

    assert_runtime_gates(resolved)
    docs_url = None if resolved.app_env in {"staging", "production"} else "/docs"
    redoc_url = None if resolved.app_env in {"staging", "production"} else "/redoc"
    openapi_url = None if resolved.app_env in {"staging", "production"} else "/openapi.json"

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            await recover_queued_jobs(app)
        except Exception:
            pass
        if resolved.app_env == "development" or resolved.job_backend == "memory":
            drain_memory_jobs(app)
            start_drain_thread(app)
        yield

    app = FastAPI(
        title="IntibakAI API",
        version="0.1.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        debug=False,
        lifespan=lifespan,
    )
    app.state.settings = resolved
    app.state.session_factory = make_session_factory(
        make_engine(
            resolved.database_url,
            pool_size=resolved.db_pool_size,
            max_overflow=resolved.db_max_overflow,
            slow_query_ms=resolved.slow_query_ms,
        )
    )
    app.state.auth_service = (
        build_auth_service(resolved, app.state.session_factory)
        if resolved.auth_mode == "local"
        else None
    )
    app.state.auth_provider = create_auth_provider(resolved, app.state.auth_service)
    app.state.llm_provider = create_llm_provider(resolved)
    app.state.storage = create_storage(resolved)
    queue, memory_jobs = _build_queue(resolved)
    app.state.job_queue = queue
    app.state.memory_jobs = memory_jobs
    app.state.response_cache = create_response_cache(resolved)
    app.state.rag = None
    bootstrap_development(resolved, app.state.session_factory)
    if resolved.demo_mode:
        from intibak_api.demo import seed_demo

        seed_demo(resolved, app.state.session_factory)
    install_security(app, resolved)
    install_limits(app, resolved)
    if resolved.demo_mode:
        install_demo_monitor(app)

    @app.exception_handler(AuthFlowError)
    def auth_flow_error(_: Request, exc: AuthFlowError) -> JSONResponse:
        headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after else None
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=headers)

    if resolved.auth_mode == "local":
        app.include_router(auth_router)
    app.include_router(admin_router)
    app.include_router(admin_portal_router)
    app.include_router(documents_router)
    app.include_router(applications_router)
    app.include_router(commission_router)
    app.include_router(portal_router)
    app.include_router(rag_router)
    app.include_router(reports_router)
    app.include_router(report_public_router)
    app.include_router(catalog_router)

    app.add_middleware(MetricsMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Correlation-ID",
            "If-None-Match",
        ],
    )
    setup_otel(app, resolved)

    @app.get("/health")
    def health() -> dict[str, str]:
        if resolved.app_env in {"staging", "production"}:
            return {"status": "ok"}
        return {
            "status": "ok",
            "llm_provider": resolved.llm_provider,
            "auth_mode": resolved.auth_mode,
            "app_env": resolved.app_env,
        }

    @app.get("/ready")
    def ready() -> JSONResponse:
        checks: dict[str, str] = {"database": "ok", "redis": "ok", "qdrant": "ok"}
        try:
            with app.state.session_factory() as db:
                db.execute(text("SELECT 1"))
        except Exception:
            checks["database"] = "down"
        try:
            Redis.from_url(
                resolved.redis_url, socket_connect_timeout=0.2, socket_timeout=0.2
            ).ping()
        except Exception:
            checks["redis"] = "degraded"
        try:
            import httpx

            httpx.get(f"{resolved.qdrant_url.rstrip('/')}/readyz", timeout=1.0)
        except Exception:
            checks["qdrant"] = "degraded"
        status_value = "ok" if checks["database"] == "ok" else "down"
        code = 200 if status_value == "ok" else 503
        return JSONResponse({"status": status_value, "checks": checks}, status_code=code)

    @app.get("/metrics")
    def metrics() -> object:
        return metrics_response()

    @app.post("/auth/mock/login")
    def mock_login(body: MockLoginRequest, response: Response) -> dict[str, str]:
        if resolved.auth_mode != "mock":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mock login is disabled",
            )
        try:
            session = app.state.auth_provider.login(body.role)
        except AuthNotConfiguredError as exc:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail=str(exc),
            ) from exc
        response.set_cookie(
            ACCESS_COOKIE,
            session.access_token,
            max_age=resolved.access_token_ttl_minutes * 60,
            httponly=True,
            secure=resolved.cookie_secure,
            samesite="strict",
            path="/",
        )
        return {
            "access_token": session.access_token,
            "token_type": session.token_type,
            "role": session.principal.role,
        }

    @app.post("/auth/mock/logout", status_code=status.HTTP_204_NO_CONTENT)
    def mock_logout(request: Request, response: Response) -> None:
        if resolved.auth_mode != "mock":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        token = request.cookies.get(ACCESS_COOKIE)
        header = request.headers.get("Authorization", "")
        scheme, _, bearer = header.partition(" ")
        if scheme.lower() == "bearer" and bearer:
            token = bearer
        provider = app.state.auth_provider
        if token and hasattr(provider, "logout"):
            provider.logout(token)
        response.delete_cookie(
            ACCESS_COOKIE,
            path="/",
            secure=resolved.cookie_secure,
            httponly=True,
            samesite="strict",
        )

    @app.get("/auth/me")
    def auth_me(
        principal: Annotated[Principal, Depends(get_current_principal)],
    ) -> dict[str, str]:
        return {
            "subject": principal.subject,
            "role": principal.role,
            "display_name": principal.display_name,
        }

    return app


app = create_app()
