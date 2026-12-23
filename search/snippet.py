from __future__ import annotations

import re

from .normalizer import HungarianNormalizer


class SnippetGenerator:
    _WORD_RE = re.compile(r"[0-9a-záéíóöőúüűA-ZÁÉÍÓÖŐÚÜŰ_]+")

    def __init__(
        self,
        radius: int = 90,
        highlight_start: str = "**",
        highlight_end: str = "**",
        normalizer: HungarianNormalizer | None = None,
    ) -> None:
        self._radius = radius
        self._highlight_start = highlight_start
        self._highlight_end = highlight_end
        self._normalizer = normalizer

    def generate(self, text: str, query_tokens: list[str]) -> str:
        if not text:
            return ""

        raw_query_set = {token.lower() for token in query_tokens if token}
        normalized_query_set = {
            self._normalize(token)
            for token in raw_query_set
        }

        matches = list(self._WORD_RE.finditer(text))
        matched_spans = [
            (m.start(), m.end())
            for m in matches
            if self._is_match(m.group(0), raw_query_set, normalized_query_set)
        ]

        if not matched_spans:
            start, end = self._snap_bounds(text, 0, min(len(text), self._radius * 2))
            prefix = "..." if start > 0 else ""
            suffix = "..." if end < len(text) else ""
            return f"{prefix}{text[start:end].strip()}{suffix}"

        first_start = matched_spans[0][0]
        raw_start = max(0, first_start - self._radius // 2)
        raw_end = min(len(text), first_start + self._radius * 2)

        start, end = self._snap_bounds(text, raw_start, raw_end)
        snippet = text[start:end].strip()

        local_spans = [
            (s - start, e - start)
            for s, e in matched_spans
            if s >= start and e <= end
        ]
        for s, e in reversed(local_spans):
            snippet = (
                f"{snippet[:s]}"
                f"{self._highlight_start}{snippet[s:e]}{self._highlight_end}"
                f"{snippet[e:]}"
            )

        prefix = "..." if start > 0 else ""
        suffix = "..." if end < len(text) else ""
        return f"{prefix}{snippet}{suffix}"

    def _normalize(self, token: str) -> str:
        lower = token.lower()
        if self._normalizer is None:
            return lower
        return self._normalizer.normalize(lower)

    def _is_match(
        self,
        word: str,
        raw_query_set: set[str],
        normalized_query_set: set[str],
    ) -> bool:
        lower = word.lower()
        if lower in raw_query_set:
            return True
        if self._normalizer is None:
            return False
        return self._normalize(lower) in normalized_query_set

    @staticmethod
    def _snap_bounds(text: str, start: int, end: int) -> tuple[int, int]:
        n = len(text)

        if start > 0 and not text[start - 1].isspace() and not text[start].isspace():
            while start < n and not text[start].isspace():
                start += 1
            while start < n and text[start].isspace():
                start += 1

        if end < n and not text[end].isspace() and not text[end - 1].isspace():
            while end > start and not text[end - 1].isspace():
                end -= 1
            while end > start and text[end - 1].isspace():
                end -= 1

        return start, end