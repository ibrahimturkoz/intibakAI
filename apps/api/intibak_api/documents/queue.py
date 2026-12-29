from typing import Protocol
from uuid import UUID

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

PROCESS_DOCUMENT = "process_document"
PROCESS_REPORT = "process_report"
DEAD_LETTER_KEY = "intibak:documents:dead-letter"


def document_job_id(document_id: UUID) -> str:
    return f"{PROCESS_DOCUMENT}:{document_id}"


def report_job_id(report_id: UUID) -> str:
    return f"{PROCESS_REPORT}:{report_id}"


class JobQueue(Protocol):
    async def enqueue_document(self, document_id: UUID) -> None: ...

    async def enqueue_report(self, report_id: UUID) -> None: ...


class ArqJobQueue:
    def __init__(self, redis_url: str) -> None:
        self._settings = RedisSettings.from_dsn(redis_url)
        self._pool: ArqRedis | None = None

    async def _redis(self) -> ArqRedis:
        if self._pool is None:
            self._pool = await create_pool(self._settings)
        return self._pool

    async def enqueue_document(self, document_id: UUID) -> None:
        pool = await self._redis()
        # A fixed job id makes double-submits a no-op while the job is pending or running.
        await pool.enqueue_job(
            PROCESS_DOCUMENT, str(document_id), _job_id=document_job_id(document_id)
        )

    async def enqueue_report(self, report_id: UUID) -> None:
        pool = await self._redis()
        await pool.enqueue_job(PROCESS_REPORT, str(report_id), _job_id=report_job_id(report_id))
