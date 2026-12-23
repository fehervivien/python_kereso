from __future__ import annotations

from .index import InvertedIndex
from .models import Document, SearchResult
from .ranker import TfIdfRanker
from .snippet import SnippetGenerator
from .tokenizer import RegexTokenizer

"""
A projekt keresési folyamatának összefogó osztálya: összeköti a tokenizálót,
a fordított indexet, a TF‑IDF rangsorolót és a snippetkészítőt. 

Ha nem adsz meg saját komponenseket, alapértelmezett példányokat hoz létre; 
a testreszabott tokenizáló átadható neki, ahogy a main.py is teszi a magyar 
normalizálással."""

class SearchEngine:
    # A keresőmotor inicializálása:
    # a tokenizáló, a fordított index, a TF‑IDF rangsoroló és a snippetkészítő példányait hozza létre.
    def __init__(
        self,
        tokenizer: RegexTokenizer | None = None,
        index: InvertedIndex | None = None,
        ranker: TfIdfRanker | None = None,
        snippet_generator: SnippetGenerator | None = None,
    ) -> None:
        self._tokenizer = tokenizer or RegexTokenizer()
        self._index = index or InvertedIndex(self._tokenizer)
        self._ranker = ranker or TfIdfRanker()
        self._snippets = snippet_generator or SnippetGenerator()

    # A dokumentumok indexelése:
    # a fordított indexet felépíti, majd a TF‑IDF rangsorolót betanítja az indexelt dokumentumokra.
    def index_documents(self, documents: list[Document]) -> None:
        self._index.build(documents)
        self._ranker.fit(self._index)

    # A keresési lekérdezés feldolgozása:
    # a lekérdezést tokenizálja, a dokumentumokat pontozza, majd a legjobb találatokat visszaadja
    # a snippetkészítővel együtt.
    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        query_tokens = self._tokenizer.tokenize(query)
        scores = self._ranker.score_documents(self._index, query_tokens)

        results = [
            SearchResult(
                document=self._index.docs[doc_id],
                score=score,
                snippet=self._snippets.generate(self._index.docs[doc_id].text, query_tokens),
            )
            for doc_id, score in scores.items()
        ]
        results.sort(key=lambda item: item.score, reverse=True)
        return results[:top_k]