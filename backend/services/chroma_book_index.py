"""Persistent local Chroma index for shared novel catalog metadata.

MySQL remains authoritative. This index stores only catalog documents built
from existing metadata; it never stores user preferences or chapter content.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from threading import Lock
from typing import Any, Sequence

from backend.core.config import settings
from backend.services.semantic_embedding import EmbeddingProvider, get_embedding_provider
from backend.services.semantic_recommendation_service import build_book_document


class ChromaBookIndex:
    def __init__(
        self,
        persist_directory: str | Path | None = None,
        *,
        collection_name: str | None = None,
        embedding_provider: EmbeddingProvider | None = None,
        client: Any | None = None,
    ) -> None:
        self.persist_directory = Path(
            persist_directory or settings.chroma_persist_directory
        )
        self.collection_name = collection_name or settings.chroma_collection_name
        self.embedding_provider = embedding_provider
        self._client = client
        self._collection = None
        self._lock = Lock()

    def _get_collection(self):
        if self._collection is None:
            with self._lock:
                if self._collection is None:
                    if self._client is None:
                        # Optional dependency: import and disk initialization are
                        # deferred until an enabled discovery request arrives.
                        import chromadb

                        self.persist_directory.mkdir(parents=True, exist_ok=True)
                        self._client = chromadb.PersistentClient(
                            path=str(self.persist_directory)
                        )
                    self._collection = self._client.get_or_create_collection(
                        name=self.collection_name,
                        metadata={"hnsw:space": "cosine"},
                    )
        return self._collection

    def _provider(self) -> EmbeddingProvider:
        return self.embedding_provider or get_embedding_provider()

    def sync_books(self, books: Sequence[object]) -> int:
        """Upsert new/changed catalog documents and remove deleted book IDs.

        A content digest avoids re-embedding unchanged rows. Chroma IDs are
        MySQL book IDs, so repeated indexing updates the same vector record.
        """
        collection = self._get_collection()
        documents: dict[str, tuple[object, str, str]] = {}
        for book in books:
            document = build_book_document(book)
            if not document.strip():
                continue
            book_id = str(book.id)
            digest = hashlib.sha256(document.encode("utf-8")).hexdigest()
            documents[book_id] = (book, document, digest)

        current = collection.get(include=["metadatas"])
        current_ids = set(current.get("ids") or [])
        current_metadata = current.get("metadatas") or []
        existing_hashes = {
            book_id: metadata.get("document_hash")
            for book_id, metadata in zip(current.get("ids") or [], current_metadata)
            if isinstance(metadata, dict)
        }

        stale_ids = current_ids - set(documents)
        if stale_ids:
            collection.delete(ids=sorted(stale_ids))

        changed = [
            (book_id, item)
            for book_id, item in documents.items()
            if existing_hashes.get(book_id) != item[2]
        ]
        if changed:
            ids = [book_id for book_id, _ in changed]
            docs = [item[1] for _, item in changed]
            vectors = self._provider().embed(
                [f"passage: {document}" for document in docs]
            )
            if len(vectors) != len(ids):
                raise ValueError("Embedding provider returned an unexpected vector count")
            metadatas = [
                {
                    "book_id": int(book_id),
                    "source": str(getattr(item[0], "source", "unknown")),
                    "document_hash": item[2],
                }
                for book_id, item in changed
            ]
            collection.upsert(
                ids=ids,
                embeddings=vectors,
                documents=docs,
                metadatas=metadatas,
            )
        return len(documents)

    def search(
        self,
        query: str,
        eligible_book_ids: Sequence[int],
        limit: int,
    ) -> dict[int, float]:
        """Return MySQL book IDs mapped to cosine similarity, most relevant first."""
        ids = [str(book_id) for book_id in eligible_book_ids]
        if not ids or limit <= 0:
            return {}
        collection = self._get_collection()
        count = min(limit, len(ids))
        query_embedding = self._provider().embed([f"query: {query}"])
        if len(query_embedding) != 1:
            raise ValueError("Embedding provider returned an unexpected query vector")
        result = collection.query(
            query_embeddings=query_embedding,
            n_results=count,
            ids=ids,
            include=["distances"],
        )
        result_ids = (result.get("ids") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        return {
            int(book_id): max(-1.0, min(1.0, 1.0 - float(distance)))
            for book_id, distance in zip(result_ids, distances)
        }


_index: ChromaBookIndex | None = None
_index_lock = Lock()


def get_chroma_book_index() -> ChromaBookIndex:
    """Return the process-local index wrapper; Chroma itself is disk-persistent."""
    global _index
    if _index is None:
        with _index_lock:
            if _index is None:
                _index = ChromaBookIndex()
    return _index
