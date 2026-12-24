from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from search import main as search_main
from search.storage import SQLiteDocumentStore


class TestMainPersistence(unittest.TestCase):
    def test_load_documents_seeds_once_and_reuses_sqlite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "test_search.db"

            first_docs = search_main.load_documents(db_path)
            self.assertEqual(len(first_docs), 4)

            with SQLiteDocumentStore(db_path) as store:
                self.assertEqual(store.count(), 4)

            second_docs = search_main.load_documents(db_path)
            self.assertEqual([d.doc_id for d in second_docs], [d.doc_id for d in first_docs])

    def test_main_runs_with_temp_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            db_path = Path(tmp_dir) / "main_search.db"
            buf = io.StringIO()
            with (
                patch.object(search_main, "DEFAULT_DB_PATH", db_path),
                contextlib.redirect_stdout(buf),
            ):
                search_main.main([])
            output = buf.getvalue()
            self.assertIn("Lekérdezés:", output)

    def test_ingest_cli_persists_document_and_searches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            docs_dir = tmp_path / "docs"
            docs_dir.mkdir()
            (docs_dir / "jegyzet.md").write_text(
                "# Speciális automata jegyzet\n\nEgyedi kulcsszó: kwantumgrafikon.",
                encoding="utf-8",
            )
            db_path = tmp_path / "ingest_search.db"

            buf = io.StringIO()
            argv = ["--ingest", str(docs_dir), "--db", str(db_path)]
            with patch.object(search_main, "DEFAULT_DB_PATH", db_path), contextlib.redirect_stdout(buf):
                search_main.main(argv)

            output = buf.getvalue()
            self.assertIn("Beindexelve 1 dokumentum", output)
            self.assertIn("Lekérdezés:", output)

            with SQLiteDocumentStore(db_path) as store:
                docs = store.list_documents()
                titles = {doc.title for doc in docs}
                self.assertIn("Speciális automata jegyzet", titles)

    def test_ingest_prune_removes_deleted_files_and_keeps_seeded_docs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            docs_dir = tmp_path / "docs"
            docs_dir.mkdir()
            db_path = tmp_path / "prune_search.db"

            # Először seedeljük a 4 alapdokumentumot, hogy a prune védelme is tesztelve legyen.
            search_main.load_documents(db_path)

            first_file = docs_dir / "elso.md"
            second_file = docs_dir / "masodik.md"
            first_file.write_text("# Első jegyzet\nTartalom egy.", encoding="utf-8")
            second_file.write_text("# Második jegyzet\nTartalom kettő.", encoding="utf-8")

            buf = io.StringIO()
            with (
                patch.object(search_main, "DEFAULT_DB_PATH", db_path),
                contextlib.redirect_stdout(buf),
            ):
                search_main.main(["--ingest", str(docs_dir), "--db", str(db_path)])

            with SQLiteDocumentStore(db_path) as store:
                self.assertEqual(store.count(), 6)

            second_file.unlink()
            buf = io.StringIO()
            with (
                patch.object(search_main, "DEFAULT_DB_PATH", db_path),
                contextlib.redirect_stdout(buf),
            ):
                search_main.main(["--ingest", str(docs_dir), "--db", str(db_path), "--prune"])

            self.assertIn("prune aktív", buf.getvalue())

            with SQLiteDocumentStore(db_path) as store:
                docs = store.list_documents()
                self.assertEqual(len(docs), 5)
                titles = {doc.title for doc in docs}
                self.assertIn("Fordított index és TF-IDF alapok", titles)
                self.assertIn("Első jegyzet", titles)
                self.assertNotIn("Második jegyzet", titles)


if __name__ == "__main__":
    unittest.main()