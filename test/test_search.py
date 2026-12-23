from __future__ import annotations

import unittest

from search.engine import SearchEngine
from search.index import InvertedIndex
from search.models import Document
from search.normalizer import HungarianNormalizer
from search.ranker import TfIdfRanker
from search.snippet import SnippetGenerator
from search.tokenizer import RegexTokenizer


class TestHungarianNormalizer(unittest.TestCase):
    def setUp(self) -> None:
        self.normalizer = HungarianNormalizer()

    def test_strips_common_suffixes(self) -> None:
        self.assertEqual(self.normalizer.normalize("nyelvek"), "nyelv")
        self.assertEqual(self.normalizer.normalize("nyelveket"), "nyelv")
        self.assertEqual(self.normalizer.normalize("Pythonban"), "python")
        self.assertEqual(self.normalizer.normalize("indexet"), "index")

    def test_preserves_short_words(self) -> None:
        self.assertEqual(self.normalizer.normalize("el"), "el")
        self.assertEqual(self.normalizer.normalize("és"), "és")
        self.assertEqual(self.normalizer.normalize("ban"), "ban")

    def test_irregular_dictionary_override(self) -> None:
        norm = HungarianNormalizer(irregulars={"automaták": "automata"})
        self.assertEqual(norm.normalize("Automaták"), "automata")


class TestRegexTokenizer(unittest.TestCase):
    def test_tokenize_without_normalizer(self) -> None:
        tokenizer = RegexTokenizer()
        self.assertEqual(
            tokenizer.tokenize("Fordított index, TF-IDF alapok!"),
            ["fordított", "index", "tf", "idf", "alapok"],
        )

    def test_tokenize_with_normalizer(self) -> None:
        tokenizer = RegexTokenizer(normalizer=HungarianNormalizer())
        self.assertEqual(
            tokenizer.tokenize("A formális nyelveket Pythonban elemezzük"),
            ["a", "formális", "nyelv", "python", "elemezzük"],
        )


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


class TestSnippetGenerator(unittest.TestCase):
    def test_highlights_matched_word_and_keeps_boundaries(self) -> None:
        gen = SnippetGenerator(radius=40, highlight_start="**", highlight_end="**")
        text = "A keresőmotorok fordított indexet használnak a gyors kereséshez."
        snippet = gen.generate(text, ["fordított"])
        self.assertIn("**fordított**", snippet)

    def test_empty_text_returns_empty_string(self) -> None:
        gen = SnippetGenerator()
        self.assertEqual(gen.generate("", ["index"]), "")

    def test_no_match_returns_prefix_without_highlight(self) -> None:
        gen = SnippetGenerator(radius=20)
        snippet = gen.generate("Ez egy hosszabb tesztszöveg találat nélkül.", ["ismeretlen"])
        self.assertNotIn("**", snippet)
        self.assertTrue(len(snippet) > 0)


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
        ]
        self.engine = SearchEngine(tokenizer=RegexTokenizer(normalizer=HungarianNormalizer()))
        self.engine.index_documents(self.docs)

    def test_finds_most_relevant_document(self) -> None:
        results = self.engine.search("fordított indexet")
        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0].document.doc_id, "1")

    def test_empty_or_unknown_query_returns_empty_list(self) -> None:
        self.assertEqual(self.engine.search(""), [])
        self.assertEqual(self.engine.search("   "), [])
        self.assertEqual(self.engine.search("nemletezokifejezes"), [])


if __name__ == "__main__":
    unittest.main()