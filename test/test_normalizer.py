from __future__ import annotations

import unittest

from search.normalizer import HungarianNormalizer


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

    def test_extra_rules_have_priority(self) -> None:
        norm = HungarianNormalizer(irregulars={"grafok": "gráf"})
        self.assertEqual(norm.normalize("grafok"), "gráf")


if __name__ == "__main__":
    unittest.main()