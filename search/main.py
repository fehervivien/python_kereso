from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from search.engine import SearchEngine
from search.loader import ingest_directory
from search.models import Document
from search.normalizer import HungarianNormalizer
from search.snippet import SnippetGenerator
from search.storage import SQLiteDocumentStore
from search.tokenizer import RegexTokenizer

DEFAULT_DB_PATH = ROOT_DIR / "search.db"

"""
A keresőmotor működését demonstrálja:
- Opcionálisan beindexel egy mappát (--ingest) az SQLite adatbázisba.
- Betölti vagy inicializálja a dokumentumokat SQLite-ból.
- Inicializálja a keresőmotort a magyar normalizálóval.
- Indexeli a dokumentumokat.
- Végrehajt néhány keresési lekérdezést, és kiírja a találatokat a konzolra snippetekkel együtt.
"""


def get_sample_documents() -> list[Document]:
    return [
        Document(
            doc_id="1",
            title="Fordított index és TF-IDF alapok",
            url="https://example.local/inverted-index",
            text="A keresőmotorok fordított indexet használnak, hogy gyorsan megtalálják a kulcsszavakat tartalmazó oldalakat.",
        ),
        Document(
            doc_id="2",
            title="Automataelmélet és reguláris nyelvek",
            url="https://example.local/automata",
            text="A determinisztikus véges automaták és a kontextusfüggetlen nyelvek a formális nyelvek elméletének alapjai.",
        ),
        Document(
            doc_id="3",
            title="Kereső rangsorolás és PageRank",
            url="https://example.local/pagerank",
            text="A hivatkozási gráf struktúrája és a koszinusz-hasonlóság segít eldönteni, melyik találat kerül előre.",
        ),
        Document(
            doc_id="4",
            title="Python szövegfeldolgozás",
            url="https://example.local/python-nlp",
            text="Tokenizálás, normalizálás és szótárak segítségével egyszerű keresőmotor is felépíthető Pythonban.",
        ),
    ]


def load_documents(db_path: Path = DEFAULT_DB_PATH) -> list[Document]:
    with SQLiteDocumentStore(db_path) as store:
        if store.count() == 0:
            store.upsert_many(get_sample_documents(), source="seed")
        return store.list_documents()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Python Kereső CLI")
    parser.add_argument(
        "--ingest",
        type=Path,
        default=None,
        help="Mappa elérési útja (.txt és .md fájlok beolvasása az SQLite adatbázisba).",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=None,
        help="SQLite adatbázisfájl elérési útja (alapértelmezett: search.db).",
    )
    parser.add_argument(
        "--prune",
        action="store_true",
        help="A --ingest során hiányzó fájlokhoz tartozó SQLite dokumentumok törlése.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    db_path = args.db if args.db is not None else DEFAULT_DB_PATH

    if args.ingest is not None:
        count = ingest_directory(args.ingest, db_path=db_path, prune=args.prune)
        prune_info = " (prune aktív)" if args.prune else ""
        print(f"Beindexelve {count} dokumentum a(z) '{args.ingest}' mappából ({db_path}){prune_info}.")
    elif args.prune:
        print("Figyelem: a --prune kapcsoló csak --ingest mellett aktív, törlés nem történt.")

    docs = load_documents(db_path)

    normalizer = HungarianNormalizer()
    tokenizer = RegexTokenizer(normalizer=normalizer)
    snippet_generator = SnippetGenerator(normalizer=normalizer)
    engine = SearchEngine(tokenizer=tokenizer, snippet_generator=snippet_generator)
    engine.index_documents(docs)

    for query in ["fordított index", "automaták nyelvek", "rangsorolás"]:
        print(f"\nLekérdezés: '{query}'")
        hits = engine.search(query)
        if not hits:
            print("  Nincs találat.")
            continue
        for rank, hit in enumerate(hits, start=1):
            print(f"  {rank}. [{hit.score:.4f}] {hit.document.title} ({hit.document.url})")
            print(f"     {hit.snippet}")


if __name__ == "__main__":
    main()