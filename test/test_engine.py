from __future__ import annotations

import unittest

from search.engine import SearchEngine
from search.models import Document
from search.normalizer import HungarianNormalizer
from search.tokenizer import RegexTokenizer


class TestSearchEngineIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.docs = [
            Document(
                "1",
                "Fordított index és TF-IDF alapok",
                "https://example.local/inverted-index",
                "A keresőmotorok fordított indexet használnak a kulcsszavakra.",
            ),
            Document(
                "2",
                "Automataelmélet és reguláris nyelvek",
                "https://example.local/automata",
                "A determinisztikus véges automaták a formális nyelvek alapjai.",
            ),
            Document(
                "3",
                "Index karbantartás",
                "https://example.local/index-maint",
                "Az index frissítése ritkábban történik, mint a keresés.",
            ),
        ]
        self.engine = SearchEngine(tokenizer=RegexTokenizer(normalizer=HungarianNormalizer()))
        self.engine.index_documents(self.docs)

    def test_finds_most_relevant_document(self) -> None:
        results = self.engine.search("fordított indexet")
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0].document.doc_id, "1")

    def test_ranking_prefers_stronger_match_over_weaker_match(self) -> None:
        results = self.engine.search("fordított index")
        self.assertGreaterEqual(len(results), 2)
        self.assertEqual(results[0].document.doc_id, "1")
        self.assertGreater(results[0].score, results[1].score)

    def test_top_k_limits_results(self) -> None:
        results = self.engine.search("index", top_k=1)
        self.assertEqual(len(results), 1)

    def test_reindexing_replaces_old_corpus(self) -> None:
        new_docs = [
            Document("10", "Kvantumalgoritmusok", "https://ex/10", "Szuperpozíció és interferencia."),
        ]
        self.engine.index_documents(new_docs)

        self.assertEqual(self.engine.search("fordított"), [])
        results = self.engine.search("kvantumalgoritmusok")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].document.doc_id, "10")

    def test_empty_documents_list(self) -> None:
        self.engine.index_documents([])
        self.assertEqual(self.engine.search("index"), [])

    def test_empty_or_unknown_query_returns_empty_list(self) -> None:
        self.assertEqual(self.engine.search(""), [])
        self.assertEqual(self.engine.search("   "), [])
        self.assertEqual(self.engine.search("nemletezokifejezes"), [])


if __name__ == "__main__":
    unittest.main()