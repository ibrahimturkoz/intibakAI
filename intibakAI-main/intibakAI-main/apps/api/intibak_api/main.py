from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from intibak_api.auth.base import AuthNotConfiguredError, Principal, Role
from intibak_api.auth.deps import get_current_principal
from intibak_api.auth.factory import create_auth_provider
from intibak_api.config import Settings, get_settings
from intibak_api.crypto.fields import configure_field_encryption
from intibak_api.llm.factory import create_llm_provider
from intibak_api.logging import configure_logging
from intibak_api.observability import (
    CorrelationIdMiddleware,
    MetricsMiddleware,
    metrics_response,
    setup_otel,
    setup_sentry,
)


class MockLoginRequest(BaseModel):
    role: Role = Field(description="student or commission_chair")


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)
    if resolved.field_encryption_key:
        configure_field_encryption(resolved.field_encryption_key)
    setup_sentry(resolved)

    app = FastAPI(title="IntibakAI API", version="0.1.0")
    app.state.settings = resolved
    app.state.auth_provider = create_auth_provider(resolved)
    app.state.llm_provider = create_llm_provider(resolved)

    app.add_middleware(MetricsMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list(),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-ID"],
    )
    setup_otel(app, resolved)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "llm_provider": resolved.llm_provider,
            "auth_mode": resolved.auth_mode,
            "app_env": resolved.app_env,
        }

    @app.get("/metrics")
    def metrics() -> object:
        return metrics_response()

    @app.post("/auth/mock/login")
    def mock_login(body: MockLoginRequest) -> dict[str, str]:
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
        return {
            "access_token": session.access_token,
            "token_type": session.token_type,
            "role": session.principal.role,
        }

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
