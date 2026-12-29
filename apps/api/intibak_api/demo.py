"""Presentation demo: a dedicated SQLite database filled with synthetic applications."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from intibak_api.applications.schemas import DraftPatch
from intibak_api.applications.service import (
    create_application,
    finish_recommendation,
    patch_draft,
    submit_application,
)
from intibak_api.applications.synthetic import synthetic_payload
from intibak_api.auth.mock import MOCK_USERS
from intibak_api.config import Settings
from intibak_api.db import make_engine, make_session_factory
from intibak_api.dev_bootstrap import bootstrap_development
from intibak_api.models.base import Base
from intibak_api.models.entities import Application
from intibak_api.runtime import assert_runtime_gates

DEMO_DIR = Path(__file__).resolve().parents[1] / "data" / "demo"
DEMO_CASES = (
    "synth-muafiyet-ok",
    "synth-dgs-ok",
    "synth-yatay-ok",
    "synth-ambiguous",
    "synth-missing-tr",
)


def demo_settings(root: Path = DEMO_DIR) -> Settings:
    """Fixed settings that ignore any local .env file."""
    base = root.resolve()
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        app_env="development",
        demo_mode=True,
        database_url=f"sqlite:///{(base / 'demo.db').as_posix()}",
        storage_backend="local",
        storage_path=str(base / "uploads"),
        auth_mode="mock",
        llm_provider="mock",
        llm_model="mock-local",
        llm_model_fast="mock-local",
        llm_external_enabled=False,
        embedding_provider="mock",
        reranker_enabled=False,
        real_pilot_data=False,
        job_backend="memory",
        rate_limit_backend="memory",
        mail_backend="outbox",
        sentry_dsn="",
        otel_enabled=False,
        field_encryption_key="",
        report_signing_key="",
        rules_path="",
        retention_days=None,
        cors_origins="http://localhost:3000",
        web_base_url="http://localhost:3000",
        access_token_ttl_minutes=60,
        api_rate_limit_per_ip=1200,
        api_rate_limit_per_user=600,
        quota_max_submits_per_user_day=200,
    )


def seed_demo(settings: Settings, factory: sessionmaker[Session]) -> int:
    """Create the demo applications once. No commission decisions are seeded."""
    student = MOCK_USERS["student"]
    with factory() as db:
        if db.scalar(select(Application.id).limit(1)) is not None:
            return 0
        for case_id in DEMO_CASES:
            kind = str(synthetic_payload(case_id)["application_type"])
            application = create_application(db, student, kind)
            patch_draft(db, student, application, DraftPatch(synthetic_case_id=case_id))
            submit_application(db, student, application, settings, None)
            finish_recommendation(db, application, settings)
        create_application(db, student, "muafiyet")
    return len(DEMO_CASES) + 1


def reset_demo(root: Path = DEMO_DIR) -> int:
    settings = demo_settings(root)
    assert_runtime_gates(settings)
    root.mkdir(parents=True, exist_ok=True)
    engine = make_engine(settings.database_url)
    try:
        Base.metadata.drop_all(engine)
        shutil.rmtree(settings.storage_path, ignore_errors=True)
        factory = make_session_factory(engine)
        bootstrap_development(settings, factory)
        return seed_demo(settings, factory)
    finally:
        engine.dispose()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="IntibakAI synthetic demo")
    parser.add_argument("command", choices=["serve", "reset"])
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    if args.command == "reset":
        count = reset_demo()
        print(f"Demo sifirlandi: {count} sentetik basvuru.")
        return
    import uvicorn

    from intibak_api.main import create_app

    uvicorn.run(create_app(demo_settings()), host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
