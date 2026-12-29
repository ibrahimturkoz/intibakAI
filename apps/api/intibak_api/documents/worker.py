import asyncio
import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from arq import Retry, func
from arq.connections import RedisSettings

from intibak_api.applications.jobs import process_recommendation
from intibak_api.config import Settings, get_settings
from intibak_api.crypto.fields import configure_field_encryption
from intibak_api.db import make_engine, make_session_factory
from intibak_api.documents.antivirus import ClamdScanner
from intibak_api.documents.extraction import TranscriptExtractor
from intibak_api.documents.pipeline import PipelineDeps, mark_failed, process_document
from intibak_api.documents.queue import (
    DEAD_LETTER_KEY,
    PROCESS_DOCUMENT,
    PROCESS_RAG_INDEX,
    PROCESS_RECOMMEND,
    PROCESS_REPORT,
)
from intibak_api.llm.factory import create_llm_provider
from intibak_api.logging import configure_logging
from intibak_api.rag.jobs import process_rag_index
from intibak_api.reports.jobs import process_report
from intibak_api.runtime import assert_runtime_gates
from intibak_api.storage.factory import create_storage

logger = logging.getLogger("intibak_api.worker")


def apply_resource_limits(settings: Settings) -> None:
    """Cap address space so a hostile file cannot exhaust the host (Linux only)."""
    if sys.platform != "linux":
        return
    import resource

    limit = settings.worker_memory_limit_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def build_deps(settings: Settings) -> PipelineDeps:
    engine = make_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        slow_query_ms=settings.slow_query_ms,
    )
    return PipelineDeps(
        settings=settings,
        session_factory=make_session_factory(engine),
        storage=create_storage(settings),
        scanner=ClamdScanner(
            settings.clamav_host, settings.clamav_port, settings.clamav_timeout_seconds
        ),
        extractor=TranscriptExtractor(create_llm_provider(settings), settings),
    )


async def dead_letter(redis: Any, document_id: str, exc: BaseException, tries: int) -> None:
    entry = {
        "document_id": document_id,
        "error": type(exc).__name__,
        "tries": tries,
        "at": datetime.now(UTC).isoformat(),
    }
    await redis.lpush(DEAD_LETTER_KEY, json.dumps(entry))


async def process_report_job(ctx: dict[str, Any], report_id: str) -> str:
    deps: PipelineDeps = ctx["deps"]
    return await asyncio.to_thread(
        process_report, deps.settings, deps.session_factory, deps.storage, UUID(report_id)
    )


async def process_recommend_job(ctx: dict[str, Any], application_id: str) -> str:
    deps: PipelineDeps = ctx["deps"]
    return await asyncio.to_thread(
        process_recommendation, deps.settings, deps.session_factory, UUID(application_id)
    )


async def process_rag_index_job(ctx: dict[str, Any]) -> str:
    deps: PipelineDeps = ctx["deps"]
    return await asyncio.to_thread(process_rag_index, deps.settings, deps.session_factory)


async def process_document_job(ctx: dict[str, Any], document_id: str) -> str:
    deps: PipelineDeps = ctx["deps"]
    tries = int(ctx.get("job_try", 1))
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(process_document, deps, UUID(document_id)),
            timeout=deps.settings.worker_job_timeout_seconds,
        )
    except Exception as exc:
        if tries >= deps.settings.worker_max_tries:
            logger.error(
                "document_dead_lettered",
                extra={"document_id": document_id, "error": type(exc).__name__},
            )
            await dead_letter(ctx["redis"], document_id, exc, tries)
            await asyncio.to_thread(mark_failed, deps, UUID(document_id))
            return "failed"
        logger.warning(
            "document_retry",
            extra={"document_id": document_id, "error": type(exc).__name__, "try": tries},
        )
        raise Retry(defer=tries * deps.settings.worker_retry_backoff_seconds) from exc


async def startup(ctx: dict[str, Any]) -> None:
    settings = get_settings()
    assert_runtime_gates(settings)
    configure_logging(settings.log_level)
    if settings.field_encryption_key:
        configure_field_encryption(settings.field_encryption_key)
    apply_resource_limits(settings)
    ctx["deps"] = build_deps(settings)


_settings = get_settings()
# The inner wait_for must fire first so a timeout still reaches retry/dead-letter handling.
_JOB_TIMEOUT_GRACE_SECONDS = 30


class WorkerSettings:
    functions = [
        func(
            process_document_job,
            name=PROCESS_DOCUMENT,
            max_tries=_settings.worker_max_tries,
            timeout=_settings.worker_job_timeout_seconds + _JOB_TIMEOUT_GRACE_SECONDS,
        ),
        func(
            process_report_job,
            name=PROCESS_REPORT,
            max_tries=_settings.worker_max_tries,
            timeout=_settings.worker_job_timeout_seconds + _JOB_TIMEOUT_GRACE_SECONDS,
        ),
        func(
            process_recommend_job,
            name=PROCESS_RECOMMEND,
            max_tries=_settings.worker_max_tries,
            # A kept result would block resubmission after undo under the same job id.
            keep_result=0,
            timeout=_settings.worker_job_timeout_seconds + _JOB_TIMEOUT_GRACE_SECONDS,
        ),
        func(
            process_rag_index_job,
            name=PROCESS_RAG_INDEX,
            max_tries=_settings.worker_max_tries,
            keep_result=0,
            timeout=_settings.worker_job_timeout_seconds + _JOB_TIMEOUT_GRACE_SECONDS,
        ),
    ]
    on_startup = startup
    redis_settings = RedisSettings.from_dsn(_settings.redis_url)
    max_jobs = _settings.worker_max_jobs
    job_timeout = _settings.worker_job_timeout_seconds + _JOB_TIMEOUT_GRACE_SECONDS
    keep_result = 3600
