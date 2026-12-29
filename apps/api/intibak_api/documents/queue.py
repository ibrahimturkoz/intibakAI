from collections import deque
from threading import Lock
from typing import Protocol
from uuid import UUID

from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

PROCESS_DOCUMENT = "process_document"
PROCESS_REPORT = "process_report"
PROCESS_RECOMMEND = "process_recommend"
PROCESS_RAG_INDEX = "process_rag_index"
DEAD_LETTER_KEY = "intibak:documents:dead-letter"


def document_job_id(document_id: UUID) -> str:
    return f"{PROCESS_DOCUMENT}:{document_id}"


def report_job_id(report_id: UUID) -> str:
    return f"{PROCESS_REPORT}:{report_id}"


def recommend_job_id(application_id: UUID) -> str:
    return f"{PROCESS_RECOMMEND}:{application_id}"


def rag_index_job_id() -> str:
    return f"{PROCESS_RAG_INDEX}:catalog"


class JobQueue(Protocol):
    async def enqueue_document(self, document_id: UUID) -> None: ...

    async def enqueue_report(self, report_id: UUID) -> None: ...

    async def enqueue_recommend(self, application_id: UUID) -> None: ...

    async def enqueue_rag_index(self) -> None: ...

    async def depth(self) -> int: ...


class MemoryJobQueue:
    """In-process queue for development and tests. Production uses Arq."""

    def __init__(self) -> None:
        self.pending: deque[tuple[str, str]] = deque()
        self._lock = Lock()

    async def enqueue_document(self, document_id: UUID) -> None:
        with self._lock:
            self.pending.append((PROCESS_DOCUMENT, str(document_id)))

    async def enqueue_report(self, report_id: UUID) -> None:
        with self._lock:
            self.pending.append((PROCESS_REPORT, str(report_id)))

    async def enqueue_recommend(self, application_id: UUID) -> None:
        with self._lock:
            self.pending.append((PROCESS_RECOMMEND, str(application_id)))

    async def enqueue_rag_index(self) -> None:
        with self._lock:
            self.pending.append((PROCESS_RAG_INDEX, "catalog"))

    async def depth(self) -> int:
        with self._lock:
            return len(self.pending)

    def pop(self) -> tuple[str, str] | None:
        with self._lock:
            if not self.pending:
                return None
            return self.pending.popleft()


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

    async def enqueue_recommend(self, application_id: UUID) -> None:
        pool = await self._redis()
        await pool.enqueue_job(
            PROCESS_RECOMMEND, str(application_id), _job_id=recommend_job_id(application_id)
        )

    async def enqueue_rag_index(self) -> None:
        pool = await self._redis()
        await pool.enqueue_job(PROCESS_RAG_INDEX, _job_id=rag_index_job_id())

    async def depth(self) -> int:
        pool = await self._redis()
        # Arq keeps pending jobs in a sorted set.
        queued = await pool.zcard(pool.default_queue_name)
        return int(queued)


class ResilientJobQueue:
    """Enqueue to the primary backend; on failure keep the DB row queued for recovery."""

    def __init__(self, primary: JobQueue, fallback: MemoryJobQueue | None = None) -> None:
        self._primary = primary
        self._fallback = fallback
        self.last_enqueue_ok = True

    async def enqueue_document(self, document_id: UUID) -> None:
        await self._enqueue("enqueue_document", document_id)

    async def enqueue_report(self, report_id: UUID) -> None:
        await self._enqueue("enqueue_report", report_id)

    async def enqueue_recommend(self, application_id: UUID) -> None:
        await self._enqueue("enqueue_recommend", application_id)

    async def enqueue_rag_index(self) -> None:
        try:
            await self._primary.enqueue_rag_index()
            self.last_enqueue_ok = True
        except Exception:
            self.last_enqueue_ok = False
            if self._fallback is not None:
                await self._fallback.enqueue_rag_index()

    async def depth(self) -> int:
        try:
            return await self._primary.depth()
        except Exception:
            if self._fallback is not None:
                return await self._fallback.depth()
            return 0

    async def _enqueue(self, method: str, resource_id: UUID) -> None:
        try:
            await getattr(self._primary, method)(resource_id)
            self.last_enqueue_ok = True
        except Exception:
            self.last_enqueue_ok = False
            if self._fallback is not None:
                await getattr(self._fallback, method)(resource_id)
