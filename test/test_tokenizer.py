from __future__ import annotations

import unittest

from search.normalizer import HungarianNormalizer
from search.tokenizer import RegexTokenizer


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

    def test_empty_and_punctuation_only_text(self) -> None:
        tokenizer = RegexTokenizer()
        self.assertEqual(tokenizer.tokenize(""), [])
        self.assertEqual(tokenizer.tokenize("... --- !?"), [])


if __name__ == "__main__":
    unittest.main()