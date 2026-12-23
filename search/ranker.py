from __future__ import annotations

import math
from collections import Counter, defaultdict

from .index import InvertedIndex


"""
A TfIdfRanker osztály a TF-IDF (Term Frequency-Inverse Document Frequency) algoritmus alapján 
rangsorolja a dokumentumokat a keresési lekérdezésekhez."""

class TfIdfRanker:
    def __init__(self) -> None:
        self.idf: dict[str, float] = {}
        self.doc_norms: dict[str, float] = {}

    # A rangsorolási modell betanítása az indexelt dokumentumok alapján, amely
    # kiszámítja az IDF értékeket és a dokumentum normákat.
    def fit(self, index: InvertedIndex) -> None:
        self.idf.clear()
        self.doc_norms.clear()

        total_docs = index.total_docs
        if total_docs == 0:
            return

        doc_squares: dict[str, float] = defaultdict(float)

        for term, postings in index.postings.items():
            df = len(postings)
            idf = math.log((total_docs + 1) / (df + 1)) + 1.0
            self.idf[term] = idf

            for doc_id, tf in postings.items():
                weight = self._tf_weight(tf) * idf
                doc_squares[doc_id] += weight * weight

        for doc_id, sq_sum in doc_squares.items():
            self.doc_norms[doc_id] = math.sqrt(sq_sum)

    # A dokumentumok rangsorolása a lekérdezés tokenjei alapján, amely
    # kiszámítja a dot product értékeket és normalizálja azokat a dokumentum normákkal
    # és a lekérdezés normájával.
    def score_documents(
        self,
        index: InvertedIndex,
        query_tokens: list[str],
    ) -> dict[str, float]:
        if not query_tokens or not self.idf:
            return {}

        q_weights: dict[str, float] = {}
        for term, tf in Counter(query_tokens).items():
            idf = self.idf.get(term)
            if idf is not None:
                q_weights[term] = self._tf_weight(tf) * idf

        if not q_weights:
            return {}

        q_norm = math.sqrt(sum(w * w for w in q_weights.values()))
        if q_norm == 0.0:
            return {}

        dot_products: dict[str, float] = defaultdict(float)
        for term, q_weight in q_weights.items():
            idf = self.idf[term]
            for doc_id, tf in index.get_postings(term).items():
                d_weight = self._tf_weight(tf) * idf
                dot_products[doc_id] += q_weight * d_weight

        scores: dict[str, float] = {}
        for doc_id, dot in dot_products.items():
            denom = self.doc_norms.get(doc_id, 0.0) * q_norm
            scores[doc_id] = dot / denom if denom > 0.0 else 0.0

        return scores

    # A TF súly kiszámítása a dokumentumban vagy lekérdezésben előforduló
    # tokenek gyakorisága alapján.
    @staticmethod
    def _tf_weight(tf: int) -> float:
        return 1.0 + math.log(tf)