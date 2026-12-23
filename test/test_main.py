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
            with patch.object(search_main, "DEFAULT_DB_PATH", db_path), contextlib.redirect_stdout(buf):
                search_main.main()
            output = buf.getvalue()
            self.assertIn("Lekérdezés:", output)


if __name__ == "__main__":
    unittest.main()