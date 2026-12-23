from __future__ import annotations

import unittest

from search.index import InvertedIndex
from search.models import Document
from search.normalizer import HungarianNormalizer
from search.ranker import TfIdfRanker
from search.tokenizer import RegexTokenizer


class TestInvertedIndexAndRanker(unittest.TestCase):
    def setUp(self) -> None:
        self.tokenizer = RegexTokenizer(normalizer=HungarianNormalizer())
        self.index = InvertedIndex(self.tokenizer, title_weight=2)
        self.docs = [
            Document("1", "Fordított index", "https://ex/1", "A keresőmotorok fordított indexet használnak."),
            Document("2", "Automataelmélet", "https://ex/2", "A véges automaták és nyelvek elmélete."),
        ]
        self.index.build(self.docs)

    def test_index_counts_and_postings(self) -> None:
        self.assertEqual(self.index.total_docs, 2)
        postings = self.index.get_postings("index")
        # 2x a címben (title_weight=2) + 1x a szövegben ("indexet" -> "index") = 3
        self.assertEqual(postings.get("1"), 3)
        self.assertNotIn("2", postings)

    def test_ranker_scores_range_and_order(self) -> None:
        ranker = TfIdfRanker()
        ranker.fit(self.index)
        scores = ranker.score_documents(self.index, self.tokenizer.tokenize("fordított index"))

        self.assertIn("1", scores)
        self.assertNotIn("2", scores)
        self.assertGreater(scores["1"], 0.0)
        self.assertLessEqual(scores["1"], 1.0001)

    def test_empty_index_does_not_crash(self) -> None:
        empty_index = InvertedIndex(self.tokenizer)
        empty_index.build([])
        ranker = TfIdfRanker()
        ranker.fit(empty_index)

        self.assertEqual(empty_index.total_docs, 0)
        self.assertEqual(ranker.score_documents(empty_index, ["index"]), {})


if __name__ == "__main__":
    unittest.main()