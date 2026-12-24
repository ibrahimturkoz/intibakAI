from typing import Protocol
from uuid import UUID

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

PROCESS_DOCUMENT = "process_document"
DEAD_LETTER_KEY = "intibak:documents:dead-letter"


def document_job_id(document_id: UUID) -> str:
    return f"{PROCESS_DOCUMENT}:{document_id}"


class JobQueue(Protocol):
    async def enqueue_document(self, document_id: UUID) -> None: ...


class ArqJobQueue:
    def __init__(self, redis_url: str) -> None:
        self._settings = RedisSettings.from_dsn(redis_url)
        self._pool: ArqRedis | None = None

    async def enqueue_document(self, document_id: UUID) -> None:
        if self._pool is None:
            self._pool = await create_pool(self._settings)
        # A fixed job id makes double-submits a no-op while the job is pending or running.
        await self._pool.enqueue_job(
            PROCESS_DOCUMENT, str(document_id), _job_id=document_job_id(document_id)
        )
