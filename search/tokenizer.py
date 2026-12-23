from __future__ import annotations

import re

from .normalizer import HungarianNormalizer

"""
A RegexTokenizer osztály felelős a szöveg tokenizálásáért reguláris kifejezések segítségével. 
A tokenizálás során a szöveget kisebb egységekre, úgynevezett tokenekre bontja, amelyek lehetnek szavak 
számok vagy más releváns karakterláncok. 
A tokenizálás során a szöveget a megadott reguláris kifejezés alapján elemzi és a találatokat 
listaként adja vissza."""

class RegexTokenizer:
    def __init__(
        self,
        pattern: str = r"[0-9a-záéíóöőúüűA-ZÁÉÍÓÖŐÚÜŰ_]+",
        normalizer: HungarianNormalizer | None = None,
    ) -> None:
        self._pattern = re.compile(pattern)
        self._normalizer = normalizer

    # A tokenize metódus felelős a szöveg tokenizálásáért a megadott reguláris kifejezés alapján.
    def tokenize(self, text: str) -> list[str]:
        tokens = [match.group(0).lower() for match in self._pattern.finditer(text)]
        if self._normalizer is None:
            return tokens
        return [self._normalizer.normalize(token) for token in tokens]