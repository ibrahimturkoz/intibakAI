"""Qdrant collection lifecycle for syllabus chunks."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient
from qdrant_client.http import models

from intibak_api.config import Settings
from intibak_api.rag.chunking import CHUNKER_VERSION, Chunk
from intibak_api.rag.embeddings import Embedding, EmbeddingProvider

DENSE_VECTOR = "dense"
SPARSE_VECTOR = "sparse"
PAYLOAD_INDEXES: tuple[tuple[str, models.PayloadSchemaType], ...] = (
    ("institution_id", models.PayloadSchemaType.KEYWORD),
    ("department_id", models.PayloadSchemaType.KEYWORD),
    ("year", models.PayloadSchemaType.INTEGER),
    ("lang", models.PayloadSchemaType.KEYWORD),
    ("document_id", models.PayloadSchemaType.KEYWORD),
    ("course_code", models.PayloadSchemaType.KEYWORD),
)


def create_qdrant_client(settings: Settings) -> QdrantClient:
    if settings.qdrant_url == ":memory:":
        return QdrantClient(":memory:")
    api_key = settings.qdrant_api_key or None
    return QdrantClient(url=settings.qdrant_url, api_key=api_key)


def collection_name(provider: EmbeddingProvider) -> str:
    model = provider.model.replace("/", "_").replace("-", "_").replace(".", "_")
    revision = (provider.revision or "unpinned")[:12]
    chunker = CHUNKER_VERSION.replace("-", "_")
    return f"syllabus_{model}_{revision}_{chunker}"


def point_id(document_id: str, chunk_index: int) -> str:
    return str(uuid5(NAMESPACE_URL, f"syllabus:{document_id}:{chunk_index}"))


class SyllabusStore:
    def __init__(
        self,
        client: QdrantClient,
        provider: EmbeddingProvider,
        alias: str,
    ) -> None:
        self.client = client
        self.provider = provider
        self.alias = alias
        self.collection = collection_name(provider)

    def ensure_collection(self, *, attach_alias: bool = True) -> str:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config={
                    DENSE_VECTOR: models.VectorParams(
                        size=self.provider.dimension,
                        distance=models.Distance.COSINE,
                    )
                },
                sparse_vectors_config={SPARSE_VECTOR: models.SparseVectorParams()},
                metadata={
                    "embedding_model": self.provider.model,
                    "embedding_revision": self.provider.revision,
                    "chunker_version": CHUNKER_VERSION,
                    "dimension": self.provider.dimension,
                },
            )
            for field_name, schema in PAYLOAD_INDEXES:
                self.client.create_payload_index(
                    collection_name=self.collection,
                    field_name=field_name,
                    field_schema=schema,
                )
        if attach_alias:
            self._ensure_alias(self.collection)
        return self.collection

    def active_collection(self) -> str:
        aliases = {
            item.alias_name: item.collection_name for item in self.client.get_aliases().aliases
        }
        return aliases.get(self.alias, self.collection)

    def swap_alias(self, collection: str | None = None) -> None:
        target = collection or self.collection
        operations: list[models.AliasOperations] = []
        current = {
            item.alias_name: item.collection_name for item in self.client.get_aliases().aliases
        }
        if self.alias in current:
            operations.append(
                models.DeleteAliasOperation(delete_alias=models.DeleteAlias(alias_name=self.alias))
            )
        operations.append(
            models.CreateAliasOperation(
                create_alias=models.CreateAlias(collection_name=target, alias_name=self.alias)
            )
        )
        self.client.update_collection_aliases(operations)

    def delete_document(self, document_id: str, collection: str | None = None) -> None:
        self.client.delete(
            collection_name=collection or self.active_collection(),
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(value=document_id),
                        )
                    ]
                )
            ),
        )

    def upsert_chunks(
        self,
        chunks: Sequence[Chunk],
        embeddings: Sequence[Embedding],
        collection: str | None = None,
    ) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings length mismatch")
        target = collection or self.collection
        points: list[models.PointStruct] = []
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            payload: dict[str, Any] = dict(chunk.payload)
            payload["text"] = chunk.text
            payload["content_hash"] = chunk.content_hash
            payload["embedding_model"] = self.provider.model
            payload["embedding_revision"] = self.provider.revision
            points.append(
                models.PointStruct(
                    id=point_id(str(chunk.payload["document_id"]), chunk.index),
                    vector={
                        DENSE_VECTOR: embedding.dense,
                        SPARSE_VECTOR: models.SparseVector(
                            indices=embedding.sparse.indices,
                            values=embedding.sparse.values,
                        ),
                    },
                    payload=payload,
                )
            )
        if points:
            self.client.upsert(collection_name=target, points=points)
        return len(points)

    def _ensure_alias(self, collection: str) -> None:
        current = {
            item.alias_name: item.collection_name for item in self.client.get_aliases().aliases
        }
        if current.get(self.alias) == collection:
            return
        if self.alias not in current:
            self.client.update_collection_aliases(
                [
                    models.CreateAliasOperation(
                        create_alias=models.CreateAlias(
                            collection_name=collection, alias_name=self.alias
                        )
                    )
                ]
            )
