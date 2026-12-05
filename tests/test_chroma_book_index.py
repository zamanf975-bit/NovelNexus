from datetime import datetime
from types import SimpleNamespace

import pytest

from backend.services.chroma_book_index import ChromaBookIndex


class FakeEmbedder:
    def __init__(self):
        self.calls = []

    def embed(self, texts):
        self.calls.append(list(texts))
        return [[1.0, 0.0] for _ in texts]


class FakeCollection:
    def __init__(self):
        self.records = {}

    def get(self, include=None):
        ids = list(self.records)
        return {"ids": ids, "metadatas": [self.records[key][1] for key in ids]}

    def upsert(self, ids, embeddings, documents, metadatas):
        for book_id, embedding, document, metadata in zip(
            ids, embeddings, documents, metadatas
        ):
            self.records[book_id] = (embedding, metadata, document)

    def delete(self, ids):
        for book_id in ids:
            self.records.pop(book_id, None)

    def query(self, query_embeddings, n_results, ids, include):
        selected = [book_id for book_id in ids if book_id in self.records][:n_results]
        return {"ids": [selected], "distances": [[0.1 for _ in selected]]}

    def count(self):
        return len(self.records)


class FakeClient:
    def __init__(self):
        self.collection = FakeCollection()

    def get_or_create_collection(self, name, metadata):
        return self.collection


def book(book_id, title="Dragon Academy", description="A magic school story"):
    return SimpleNamespace(
        id=book_id,
        title=title,
        author="A. Author",
        description=description,
        source="manual",
        genres=[],
        themes=[],
        tags=[],
        tone=None,
        pacing=None,
        length_category=None,
    )


def test_index_upserts_changes_without_duplicate_ids_and_removes_deleted_books(tmp_path):
    client = FakeClient()
    embedder = FakeEmbedder()
    index = ChromaBookIndex(tmp_path, client=client, embedding_provider=embedder)
    first = book(1)

    assert index.sync_books([first]) == 1
    assert client.collection.count() == 1
    assert index.sync_books([first]) == 1
    assert len(embedder.calls) == 1
    assert client.collection.count() == 1

    changed = book(1, description="An updated magical academy tale")
    index.sync_books([changed])
    assert len(embedder.calls) == 2
    assert client.collection.count() == 1
    assert "updated" in client.collection.records["1"][2]

    index.sync_books([])
    assert client.collection.count() == 0


def test_search_returns_only_allowed_book_ids_and_cosine_similarities(tmp_path):
    client = FakeClient()
    index = ChromaBookIndex(
        tmp_path, client=client, embedding_provider=FakeEmbedder()
    )
    index.sync_books([book(1), book(2, "Village"), book(3, "Another book")])

    result = index.search("magic school", [2, 3], 10)

    assert result == {2: pytest.approx(0.9), 3: pytest.approx(0.9)}
    assert index.search("magic school", [], 10) == {}


def test_persistent_chroma_index_survives_a_new_wrapper(tmp_path):
    chromadb = pytest.importorskip("chromadb")
    persist_directory = tmp_path / "chroma"
    first = ChromaBookIndex(
        persist_directory,
        collection_name="test_books",
        embedding_provider=FakeEmbedder(),
    )
    first.sync_books([book(17)])

    # A separate client/wrapper verifies that collection state came from disk.
    second = ChromaBookIndex(
        persist_directory,
        collection_name="test_books",
        embedding_provider=FakeEmbedder(),
        client=chromadb.PersistentClient(path=str(persist_directory)),
    )
    assert second.search("magic school", [17], 1) == {17: pytest.approx(1.0)}
