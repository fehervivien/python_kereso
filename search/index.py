from __future__ import annotations

from collections import Counter, defaultdict

from .models import Document
from .tokenizer import RegexTokenizer


"""
A fordított index osztálya:
a dokumentumok tokenjeit tárolja, és lehetővé teszi a keresést a tokenek alapján."""

class InvertedIndex:
    # A fordított index inicializálása:
    # a tokenizáló példányát és a cím súlyát adja meg.
    def __init__(self, tokenizer: RegexTokenizer, title_weight: int = 2) -> None:
        self._tokenizer = tokenizer
        self._title_weight = title_weight
        self.docs: dict[str, Document] = {}
        # kifejezés → {dokumentumazonosító: előfordulások száma}, term -> {doc_id: tf},
        # pl.:  { "doc-1": 2, "doc-3": 1 }
        self.postings: dict[str, dict[str, int]] = defaultdict(dict)
        self.doc_lengths: dict[str, int] = {}

    # A fordított index törlése:
    # a dokumentumok, a kifejezések és a dokumentumhosszok tárolására szolgáló
    # adattárolók kiürítése.
    def clear(self) -> None:
        self.docs.clear()
        self.postings.clear()
        self.doc_lengths.clear()

    # A dokumentum hozzáadása a fordított indexhez:
    # a dokumentumot hozzáadja a docs szótárhoz, és frissíti a kifejezések és dokumentumhosszok tárolását.
    def add_document(self, doc: Document) -> None:
        self.docs[doc.doc_id] = doc
        title_part = " ".join([doc.title] * self._title_weight)
        tokens = self._tokenizer.tokenize(f"{title_part} {doc.text}")
        self.doc_lengths[doc.doc_id] = len(tokens)

        for term, count in Counter(tokens).items():
            self.postings[term][doc.doc_id] = count

    # A dokumentumok indexelése:
    # a meglévő index törlése után minden dokumentumot hozzáad a fordított indexhez.
    def build(self, documents: list[Document]) -> None:
        self.clear()
        for doc in documents:
            self.add_document(doc)

    # A dokumentumok számának lekérdezése:
    # visszaadja a fordított indexben található dokumentumok számát.
    @property
    def total_docs(self) -> int:
        return len(self.docs)

    # A kifejezés előfordulásainak lekérdezése:
    # visszaadja a kifejezéshez tartozó dokumentumazonosítókat és előfordulások számát a postings szótárból.
    def get_postings(self, term: str) -> dict[str, int]:
        return self.postings.get(term, {})