from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from search.engine import SearchEngine
from search.models import Document
from search.normalizer import HungarianNormalizer
from search.tokenizer import RegexTokenizer
from search.snippet import SnippetGenerator

"""
A keresőmotor működését demonstrálja:
- Létrehoz egy mintadokumentumokból álló listát.
- Inicializálja a keresőmotort a magyar normalizálóval.
- Indexeli a dokumentumokat.
- Végrehajt néhány keresési lekérdezést, és kiírja a találatokat a konzolra snippetekkel együtt."""

def main() -> None:
    # Létrehoz néhány mintadokumentumot a keresőmotor teszteléséhez
    sample_docs = [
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

    # Inicializálja a keresőmotort a magyar normalizálóval
    normalizer = HungarianNormalizer()
    tokenizer = RegexTokenizer(normalizer=normalizer)
    snippet_generator = SnippetGenerator(normalizer=normalizer)
    engine = SearchEngine(tokenizer=tokenizer, snippet_generator=snippet_generator)
    # Indexeli a mintadokumentumokat
    engine.index_documents(sample_docs)

    # Végrehajt néhány keresési lekérdezést, és kiírja a találatokat a konzolra snippetekkel együtt.
    for query in ["fordított index", "automaták nyelvek", "rangsorolás"]:
        print(f"\nLekérdezés: '{query}'")
        hits = engine.search(query)
        if not hits:
            print("  Nincs találat.")
            continue
        for rank, hit in enumerate(hits, start=1):
            print(f"  {rank}. [{hit.score:.4f}] {hit.document.title} ({hit.document.url})")
            print(f"     {hit.snippet}")

# Főprogram
if __name__ == "__main__":
    main()