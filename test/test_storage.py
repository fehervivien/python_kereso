from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from search.models import Document
from search.storage import SQLiteDocumentStore


class TestSQLiteDocumentStore(unittest.TestCase):
    def setUp(self) -> None:
        self.store = SQLiteDocumentStore(":memory:")

    def tearDown(self) -> None:
        self.store.close()

    def test_upsert_and_get_document(self) -> None:
        doc = Document(
            doc_id="1",
            title="Fordított index",
            url="https://example.local/index",
            text="A fordított index gyorsítja a keresést.",
        )
        self.store.upsert_document(doc, source="seed")

        loaded = self.store.get_document("1")
        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded.doc_id, "1")
        self.assertEqual(loaded.title, "Fordított index")
        self.assertEqual(loaded.url, "https://example.local/index")
        self.assertEqual(loaded.text, "A fordított index gyorsítja a keresést.")
        self.assertEqual(self.store.count(), 1)

    def test_upsert_overwrites_existing_document(self) -> None:
        original = Document(
            doc_id="1",
            title="Régi cím",
            url="https://example.local/old",
            text="Régi szöveg.",
        )
        updated = Document(
            doc_id="1",
            title="Új cím",
            url="https://example.local/new",
            text="Frissített szöveg.",
        )
        self.store.upsert_document(original)
        self.store.upsert_document(updated)

        self.assertEqual(self.store.count(), 1)
        loaded = self.store.get_document("1")
        assert loaded is not None
        self.assertEqual(loaded.title, "Új cím")
        self.assertEqual(loaded.url, "https://example.local/new")
        self.assertEqual(loaded.text, "Frissített szöveg.")

    def test_upsert_many_and_list_documents_sorted_by_id(self) -> None:
        docs = [
            Document("3", "Harmadik", "https://example.local/3", "Szöveg 3"),
            Document("1", "Első", "https://example.local/1", "Szöveg 1"),
            Document("2", "Második", "https://example.local/2", "Szöveg 2"),
        ]
        self.store.upsert_many(docs, source="batch")

        listed = self.store.list_documents()
        self.assertEqual([d.doc_id for d in listed], ["1", "2", "3"])
        self.assertEqual(self.store.count(), 3)

    def test_delete_document(self) -> None:
        doc = Document("1", "Törlendő", "https://example.local/del", "Tartalom")
        self.store.upsert_document(doc)

        self.assertTrue(self.store.delete_document("1"))
        self.assertFalse(self.store.delete_document("1"))
        self.assertIsNone(self.store.get_document("1"))
        self.assertEqual(self.store.count(), 0)

    def test_persistence_across_connections(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test_search.db"
            doc = Document(
                doc_id="42",
                title="Perzisztencia",
                url="https://example.local/sqlite",
                text="Megmarad újraindítás után is.",
            )

            with SQLiteDocumentStore(db_path) as writer:
                writer.upsert_document(doc, source="file")

            with SQLiteDocumentStore(db_path) as reader:
                loaded = reader.get_document("42")
                self.assertEqual(reader.count(), 1)
                assert loaded is not None
                self.assertEqual(loaded.title, "Perzisztencia")
                self.assertEqual(loaded.url, "https://example.local/sqlite")
                self.assertEqual(loaded.text, "Megmarad újraindítás után is.")

    def test_get_missing_document_returns_none(self) -> None:
        self.assertIsNone(self.store.get_document("nem-letezik"))


if __name__ == "__main__":
    unittest.main()