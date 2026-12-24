from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from search.models import Document
from search.storage import SQLiteDocumentStore

DEFAULT_EXTENSIONS = frozenset({".txt", ".md"})
DEFAULT_EXCLUDED_DIRS = frozenset({".git", ".venv", "venv", "__pycache__", ".idea", "node_modules"})


@dataclass(frozen=True)
class LoadedDocument:
    document: Document
    source: str


def _make_doc_id(path: Path, root: Path) -> str:
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = path.resolve().as_posix()
    return hashlib.sha256(rel.encode("utf-8")).hexdigest()[:16]


def _extract_title_and_text(raw_text: str, fallback_title: str, suffix: str) -> tuple[str, str]:
    lines = raw_text.splitlines()
    title = fallback_title

    if suffix.lower() == ".md":
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#"):
                candidate = re.sub(r"^#+\s*", "", stripped).strip()
                if candidate:
                    title = candidate
                    break
        cleaned = re.sub(r"```.*?```", " ", raw_text, flags=re.DOTALL)
        cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
        cleaned = re.sub(r"^#+\s*", "", cleaned, flags=re.MULTILINE)
        text = re.sub(r"\s+", " ", cleaned).strip()
    else:
        for line in lines:
            if line.strip():
                title = line.strip()[:80]
                break
        text = re.sub(r"\s+", " ", raw_text).strip()

    return title, text


def load_documents_from_directory(
    directory: str | Path,
    *,
    recursive: bool = True,
    extensions: frozenset[str] = DEFAULT_EXTENSIONS,
    excluded_dirs: frozenset[str] = DEFAULT_EXCLUDED_DIRS,
    max_bytes: int = 1_000_000,
) -> list[LoadedDocument]:
    root = Path(directory)
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"A megadott mappa nem létezik: {root}")

    ext_lower = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in extensions}
    candidates = root.rglob("*") if recursive else root.iterdir()

    loaded: list[LoadedDocument] = []
    for path in sorted(candidates):
        if not path.is_file():
            continue
        if any(part in excluded_dirs for part in path.parts):
            continue
        if path.suffix.lower() not in ext_lower:
            continue
        if path.stat().st_size > max_bytes:
            continue

        raw_text = path.read_text(encoding="utf-8-sig", errors="replace")
        if not raw_text.strip():
            continue

        title, text = _extract_title_and_text(raw_text, path.stem, path.suffix)
        doc_id = _make_doc_id(path, root)
        doc = Document(
            doc_id=doc_id,
            title=title,
            url=path.resolve().as_uri(),
            text=text,
        )

        try:
            source = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            source = path.resolve().as_posix()

        loaded.append(LoadedDocument(document=doc, source=source))

    return loaded


def ingest_directory(
    directory: str | Path,
    db_path: str | Path = "search.db",
    *,
    prune: bool = False,
) -> int:
    items = load_documents_from_directory(directory)
    keep_ids = [item.document.doc_id for item in items]
    with SQLiteDocumentStore(db_path) as store:
        for item in items:
            store.upsert_document(item.document, source=item.source)
        if prune:
            store.prune_missing_documents(keep_ids)
    return len(items)

