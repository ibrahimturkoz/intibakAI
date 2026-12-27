"""Embedding providers. Production uses local BAAI/bge-m3; tests use a hashed mock."""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from intibak_api.config import Settings

EMBEDDING_DIM = 1024
_TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ÿĞÜŞİÖÇğüşıöç]+", re.UNICODE)


class EmbeddingNotConfiguredError(RuntimeError):
    """Raised when the local BGE-M3 extra or pinned revision is missing."""


@dataclass(frozen=True)
class SparseEmbedding:
    indices: list[int]
    values: list[float]


@dataclass(frozen=True)
class Embedding:
    dense: list[float]
    sparse: SparseEmbedding


class EmbeddingProvider(Protocol):
    name: str
    model: str
    revision: str
    dimension: int

    def embed(self, texts: Sequence[str]) -> list[Embedding]:
        """Return one dense+sparse embedding per input text."""


def _tokens(text: str) -> list[str]:
    return [token.casefold() for token in _TOKEN_RE.findall(text)]


def _stable_bucket(token: str, modulus: int) -> int:
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return int(digest, 16) % modulus


def _l2_normalize(values: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in values)) or 1.0
    return [value / norm for value in values]


def sparse_from_lexical(weights: Mapping[str, float] | Mapping[int, float]) -> SparseEmbedding:
    merged: dict[int, float] = {}
    for key, value in weights.items():
        index = int(key)
        weight = float(value)
        if weight == 0.0:
            continue
        merged[index] = merged.get(index, 0.0) + weight
    if not merged:
        return SparseEmbedding(indices=[0], values=[1e-6])
    indices = sorted(merged)
    return SparseEmbedding(indices=indices, values=[merged[index] for index in indices])


class MockEmbeddingProvider:
    """Deterministic hashed bag-of-words vectors for tests and local development."""

    name = "mock"
    dimension = EMBEDDING_DIM

    def __init__(self, model: str = "mock-embed", revision: str = "mock-v1") -> None:
        self.model = model
        self.revision = revision

    def embed(self, texts: Sequence[str]) -> list[Embedding]:
        return [self._embed_one(text) for text in texts]

    def _embed_one(self, text: str) -> Embedding:
        dense = [0.0] * self.dimension
        sparse_weights: dict[int, float] = {}
        for token in _tokens(text):
            dense[_stable_bucket(token, self.dimension)] += 1.0
            sparse_index = _stable_bucket(token, 2**20)
            sparse_weights[sparse_index] = sparse_weights.get(sparse_index, 0.0) + 1.0
        return Embedding(dense=_l2_normalize(dense), sparse=sparse_from_lexical(sparse_weights))


class BgeM3EmbeddingProvider:
    """Local BAAI/bge-m3 dense + lexical sparse embeddings. Model stays on BARU hosts."""

    name = "bge_m3"
    dimension = EMBEDDING_DIM

    def __init__(self, settings: Settings) -> None:
        if not settings.embedding_model_revision:
            raise EmbeddingNotConfiguredError("EMBEDDING_MODEL_REVISION is required for bge_m3")
        self.model = settings.embedding_model
        self.revision = settings.embedding_model_revision
        self._settings = settings
        self._model: Any = None

    def embed(self, texts: Sequence[str]) -> list[Embedding]:
        if not texts:
            return []
        model = self._load()
        encoded = model.encode(
            list(texts),
            batch_size=self._settings.embedding_batch_size,
            max_length=self._settings.embedding_max_length,
            return_dense=True,
            return_sparse=True,
            return_colbert_vecs=False,
        )
        dense_rows = encoded["dense_vecs"]
        lexical_rows = encoded["lexical_weights"]
        results: list[Embedding] = []
        for dense_row, lexical in zip(dense_rows, lexical_rows, strict=True):
            dense = [float(value) for value in list(dense_row)]
            results.append(Embedding(dense=dense, sparse=sparse_from_lexical(lexical)))
        return results

    def _load(self) -> Any:
        if self._model is not None:
            return self._model
        try:
            from FlagEmbedding import BGEM3FlagModel
            from huggingface_hub import snapshot_download
        except ImportError as exc:
            raise EmbeddingNotConfiguredError(
                "BGE-M3 requires the api extra 'ml' (FlagEmbedding + CPU torch)"
            ) from exc
        model_path = snapshot_download(repo_id=self.model, revision=self.revision)
        self._model = BGEM3FlagModel(
            model_path,
            use_fp16=False,
            devices=self._settings.embedding_device,
            batch_size=self._settings.embedding_batch_size,
            passage_max_length=self._settings.embedding_max_length,
            return_dense=True,
            return_sparse=True,
            return_colbert_vecs=False,
        )
        return self._model


def create_embedding_provider(settings: Settings) -> EmbeddingProvider:
    if settings.app_env == "production":
        if settings.embedding_provider == "mock":
            raise EmbeddingNotConfiguredError(
                "EMBEDDING_PROVIDER=mock is not allowed in production"
            )
        if not settings.embedding_model_revision:
            raise EmbeddingNotConfiguredError("EMBEDDING_MODEL_REVISION is required in production")
    if settings.embedding_provider == "mock":
        return MockEmbeddingProvider()
    if settings.embedding_provider == "bge_m3":
        return BgeM3EmbeddingProvider(settings)
    raise EmbeddingNotConfiguredError(
        f"Unsupported EMBEDDING_PROVIDER: {settings.embedding_provider}"
    )
