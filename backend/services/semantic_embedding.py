"""Optional, lazily loaded CPU embedding provider for semantic novel search."""

from __future__ import annotations

from threading import Lock
from typing import Protocol, Sequence

from backend.core.config import settings


MODEL_NAME = "BAAI/bge-small-en-v1.5"


class EmbeddingProvider(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        """Encode input texts into vectors in the same order."""


class FastEmbedProvider:
    """Create one FastEmbed CPU model on first use and reuse it per process."""

    def __init__(self) -> None:
        self._model = None
        self._lock = Lock()

    @property
    def model_name(self) -> str:
        return MODEL_NAME

    def _get_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    # Optional dependency: importing this module never imports
                    # FastEmbed and never downloads a model.
                    from fastembed import TextEmbedding

                    self._model = TextEmbedding(
                        model_name=MODEL_NAME,
                        cache_dir=settings.semantic_model_cache_dir,
                        providers=["CPUExecutionProvider"],
                    )
        return self._model

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._get_model().embed(list(texts))
        return [
            vector.tolist() if hasattr(vector, "tolist") else list(vector)
            for vector in vectors
        ]


_provider: FastEmbedProvider | None = None
_provider_lock = Lock()


def get_embedding_provider() -> FastEmbedProvider:
    """Return the shared provider; the model itself remains lazy-loaded."""
    global _provider
    if _provider is None:
        with _provider_lock:
            if _provider is None:
                _provider = FastEmbedProvider()
    return _provider
