from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from search.loader import ingest_directory, load_documents_from_directory
from search.storage import SQLiteDocumentStore


class TestLoader(unittest.TestCase):
    def test_load_txt_and_md_recursive_and_extract_titles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            (root / "notes.txt").write_text(
                "Első sor címnek\nMásodik sor a tartalomban.",
                encoding="utf-8",
            )
            sub = root / "guides"
            sub.mkdir()
            (sub / "index.md").write_text(
                "# Fordított index\n\nSzöveg `token` és kódblokk előtt.\n\n```python\nx = 1\n```\n",
                encoding="utf-8",
            )

            recursive_docs = load_documents_from_directory(root, recursive=True)
            self.assertEqual(len(recursive_docs), 2)

            by_source = {item.source: item.document for item in recursive_docs}
            self.assertIn("notes.txt", by_source)
            self.assertIn("guides/index.md", by_source)

            self.assertEqual(by_source["notes.txt"].title, "Első sor címnek")
            self.assertEqual(by_source["guides/index.md"].title, "Fordított index")
            self.assertIn("token", by_source["guides/index.md"].text)
            self.assertNotIn("x = 1", by_source["guides/index.md"].text)

            flat_docs = load_documents_from_directory(root, recursive=False)
            self.assertEqual([item.source for item in flat_docs], ["notes.txt"])

    def test_skips_empty_files_and_excluded_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            (root / "empty.txt").write_text("   \n\t  ", encoding="utf-8")
            (root / "valid.txt").write_text("Érvényes tartalom", encoding="utf-8")

            pycache = root / "__pycache__"
            pycache.mkdir()
            (pycache / "ignored.md").write_text("# Nem kellene bekerülnie", encoding="utf-8")

            docs = load_documents_from_directory(root)
            self.assertEqual([item.source for item in docs], ["valid.txt"])

    def test_deterministic_doc_id_across_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            (root / "doc.md").write_text("# Cím\nSzöveg", encoding="utf-8")

            first = load_documents_from_directory(root)
            second = load_documents_from_directory(root)
            self.assertEqual(first[0].document.doc_id, second[0].document.doc_id)

    def test_missing_directory_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = Path(tmp_dir) / "nem_letezo_mappa"
            with self.assertRaises(FileNotFoundError):
                load_documents_from_directory(missing)

    def test_ingest_directory_persists_and_updates_without_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            docs_dir = base / "docs"
            docs_dir.mkdir()
            db_path = base / "ingest_test.db"

            md_file = docs_dir / "automata.md"
            md_file.write_text("# Automata\nEredeti szöveg.", encoding="utf-8")

            count_first = ingest_directory(docs_dir, db_path=db_path)
            self.assertEqual(count_first, 1)

            md_file.write_text("# Automata\nFrissített szöveg.", encoding="utf-8")
            count_second = ingest_directory(docs_dir, db_path=db_path)
            self.assertEqual(count_second, 1)

            with SQLiteDocumentStore(db_path) as store:
                self.assertEqual(store.count(), 1)
                stored = store.list_documents()
                self.assertEqual(len(stored), 1)
                self.assertIn("Frissített szöveg.", stored[0].text)

    def test_loads_utf8_bom_txt_without_leading_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            sample = root / "bom_jegyzet.txt"
            sample.write_text(
                "Fordított index és automaták alapjai.\nMásodik sor.",
                encoding="utf-8-sig",
            )

            docs = load_documents_from_directory(root)

            self.assertEqual(len(docs), 1)
            doc = docs[0].document
            self.assertFalse(doc.title.startswith("\ufeff"))
            self.assertFalse(doc.text.startswith("\ufeff"))
            self.assertEqual(doc.title, "Fordított index és automaták alapjai.")
            self.assertIn("Második sor.", doc.text)


if __name__ == "__main__":
    unittest.main()