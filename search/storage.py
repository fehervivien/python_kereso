from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from search.models import Document

"""
SQLiteDocumentStore osztály, amely a dokumentumok tárolására szolgál SQLite adatbázisban. 
A dokumentumok a következő mezőkkel rendelkeznek:
- doc_id: Egyedi azonosító a dokumentumhoz.
- title: A dokumentum címe.
- url: A dokumentum URL-je.
- text: A dokumentum szöveges tartalma.

Az osztály CRUD műveleteket biztosít a dokumentumok kezelésére, beleértve az upsert (beszúrás/frissítés), 
lekérdezés, listázás és törlés funkciókat. Az osztály automatikusan létrehozza a szükséges táblát az adatbázisban, 
ha az még nem létezik.
"""

class SQLiteDocumentStore:
    def __init__(
        self,
        db_path: str | Path = "search.db",
        *,
        check_same_thread: bool = True,
    ) -> None:
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path, check_same_thread=check_same_thread)
        self._conn.row_factory = sqlite3.Row
        self.init_schema()

    def init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL DEFAULT '',
                    text TEXT NOT NULL,
                    source TEXT,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def upsert_document(self, doc: Document, source: str | None = None) -> None:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO documents (doc_id, title, url, text, source, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(doc_id) DO UPDATE SET
                    title = excluded.title,
                    url = excluded.url,
                    text = excluded.text,
                    source = COALESCE(excluded.source, documents.source),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (doc.doc_id, doc.title, doc.url, doc.text, source),
            )

    def upsert_many(self, docs: Iterable[Document], source: str | None = None) -> None:
        rows = [(doc.doc_id, doc.title, doc.url, doc.text, source) for doc in docs]
        if not rows:
            return
        with self._conn:
            self._conn.executemany(
                """
                INSERT INTO documents (doc_id, title, url, text, source, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(doc_id) DO UPDATE SET
                    title = excluded.title,
                    url = excluded.url,
                    text = excluded.text,
                    source = COALESCE(excluded.source, documents.source),
                    updated_at = CURRENT_TIMESTAMP
                """,
                rows,
            )

    def get_document(self, doc_id: str) -> Document | None:
        row = self._conn.execute(
            "SELECT doc_id, title, url, text FROM documents WHERE doc_id = ?",
            (doc_id,),
        ).fetchone()
        if row is None:
            return None
        return Document(
            doc_id=row["doc_id"],
            title=row["title"],
            url=row["url"],
            text=row["text"],
        )

    def list_documents(self) -> list[Document]:
        rows = self._conn.execute(
            "SELECT doc_id, title, url, text FROM documents ORDER BY doc_id"
        ).fetchall()
        return [
            Document(
                doc_id=row["doc_id"],
                title=row["title"],
                url=row["url"],
                text=row["text"],
            )
            for row in rows
        ]

    def delete_document(self, doc_id: str) -> bool:
        with self._conn:
            cur = self._conn.execute(
                "DELETE FROM documents WHERE doc_id = ?",
                (doc_id,),
            )
        return cur.rowcount > 0

    def prune_missing_documents(
            self,
            keep_doc_ids: Iterable[str],
            *,
            exclude_sources: Iterable[str] = ("seed",),
            only_file_urls: bool = True,
    ) -> int:
        keep_set = set(keep_doc_ids)
        excluded = [s for s in exclude_sources if s is not None]

        conditions: list[str] = []
        params: list[object] = []

        if excluded:
            placeholders = ", ".join("?" for _ in excluded)
            conditions.append(f"(source IS NULL OR source NOT IN ({placeholders}))")
            params.extend(excluded)

        if only_file_urls:
            conditions.append("url LIKE 'file://%'")

        if keep_set:
            keep_placeholders = ", ".join("?" for _ in keep_set)
            conditions.append(f"doc_id NOT IN ({keep_placeholders})")
            params.extend(sorted(keep_set))

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._conn:
            cur = self._conn.execute(f"DELETE FROM documents {where_clause}", params)
        return cur.rowcount

    def count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS cnt FROM documents").fetchone()
        return int(row["cnt"]) if row is not None else 0

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> SQLiteDocumentStore:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()