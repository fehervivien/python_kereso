from __future__ import annotations

import unittest

from search.normalizer import HungarianNormalizer
from search.snippet import SnippetGenerator


class TestSnippetGenerator(unittest.TestCase):
    def test_highlights_matched_word_and_keeps_boundaries(self) -> None:
        gen = SnippetGenerator(radius=40, highlight_start="**", highlight_end="**")
        text = "A keresőmotorok fordított indexet használnak a gyors kereséshez."
        snippet = gen.generate(text, ["fordított"])
        self.assertIn("**fordított**", snippet)

    def test_highlights_inflected_word_with_normalizer(self) -> None:
        normalizer = HungarianNormalizer()
        gen = SnippetGenerator(
            radius=90,
            highlight_start="**",
            highlight_end="**",
            normalizer=normalizer,
        )
        text = "A keresőmotorok fordított indexet használnak a gyors kereséshez."
        snippet = gen.generate(text, ["index"])
        self.assertIn("**indexet**", snippet)
        self.assertNotIn("i**ndexet **", snippet)

    def test_highlights_multiple_occurrences_in_snippet(self) -> None:
        gen = SnippetGenerator(radius=120, highlight_start="**", highlight_end="**")
        text = "Az index segít, ha az index gyorsan elérhető a keresés során."
        snippet = gen.generate(text, ["index"])
        self.assertEqual(snippet.count("**index**"), 2)

    def test_long_text_adds_ellipses_and_avoids_mid_word_cut(self) -> None:
        gen = SnippetGenerator(radius=25, highlight_start="**", highlight_end="**")
        text = (
            "Bevezető mondat a formális nyelvekről és az automatákról, "
            "amely csak kitölti a teret a tényleges találat előtt. "
            "A fordított index kulcsszó itt jelenik meg középen. "
            "Záró mondat a végén, hogy a jobb oldali vágás is tesztelve legyen."
        )
        snippet = gen.generate(text, ["index"])
        self.assertIn("**index**", snippet)
        self.assertTrue(snippet.startswith("..."))
        self.assertTrue(snippet.endswith("..."))
        after_prefix = snippet[3:]
        before_suffix = snippet[:-3]
        self.assertFalse(after_prefix.startswith("ndex"))
        self.assertFalse(before_suffix.endswith("kulcssz"))

    def test_empty_text_returns_empty_string(self) -> None:
        gen = SnippetGenerator()
        self.assertEqual(gen.generate("", ["index"]), "")

    def test_no_match_returns_prefix_without_highlight(self) -> None:
        gen = SnippetGenerator(radius=20)
        snippet = gen.generate("Ez egy hosszabb tesztszöveg találat nélkül.", ["ismeretlen"])
        self.assertNotIn("**", snippet)
        self.assertTrue(len(snippet) > 0)


if __name__ == "__main__":
    unittest.main()