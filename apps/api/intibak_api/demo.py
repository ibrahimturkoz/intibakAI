"""Presentation demo: a dedicated SQLite database filled with synthetic applications."""

from __future__ import annotations

import argparse
import base64
import io
import shutil
import sys
import tarfile
import tempfile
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
        report_copy_retention_days=None,
        security_log_retention_days=None,
        institutional_esign_enabled=False,
        openai_api_key="",
        gemini_api_key="",
        local_llm_base_url="",
        hibp_enabled=False,
        ocr_page_cost_usd=0.0,
        llm_token_cost_usd=0.0,
        llm_daily_cost_limit=0.0,
        sentry_institutional_approved=False,
        log_level="INFO",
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


def backup_demo(root: Path = DEMO_DIR) -> str:
    """Return the synthetic demo directory as a base64 tar.gz. Run while the demo is stopped."""
    if not (root / "demo.db").is_file():
        raise FileNotFoundError("demo.db not found")
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for item in sorted(root.iterdir()):
            tar.add(item, arcname=item.name)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def restore_demo(payload: str, root: Path = DEMO_DIR) -> None:
    """Replace the synthetic demo directory with a backup produced by backup_demo."""
    buffer = io.BytesIO(base64.b64decode("".join(payload.split()), validate=True))
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as staging:
        staged = Path(staging)
        with tarfile.open(fileobj=buffer, mode="r:gz") as tar:
            tar.extractall(staged, filter="data")
        if not (staged / "demo.db").is_file():
            raise ValueError("archive does not contain demo.db")
        shutil.rmtree(root, ignore_errors=True)
        shutil.copytree(staged, root)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="IntibakAI synthetic demo")
    parser.add_argument("command", choices=["serve", "reset", "backup", "restore"])
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--container",
        action="store_true",
        help="listen on all container interfaces; publish only on the host loopback",
    )
    args = parser.parse_args(argv)
    # Text on stdin/stdout keeps backups portable across shells and containers.
    if args.command == "backup":
        print(backup_demo())
        return
    if args.command == "restore":
        restore_demo(sys.stdin.read())
        print("Demo yedegi geri yuklendi.")
        return
    if args.command == "reset":
        count = reset_demo()
        print(f"Demo sifirlandi: {count} sentetik basvuru.")
        return
    import uvicorn

    from intibak_api.main import create_app

    uvicorn.run(
        create_app(demo_settings()),
        host="0.0.0.0" if args.container else "127.0.0.1",
        port=args.port,
        # Route server logs through the masked JSON formatter; skip raw access lines.
        log_config=None,
        access_log=False,
        server_header=False,
    )


if __name__ == "__main__":
    main()
