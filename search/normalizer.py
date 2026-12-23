from __future__ import annotations

from dataclasses import dataclass


"""
A SuffixRule osztály reprezentálja a toldalékszabályokat a magyar normalizáláshoz.
A HungarianNormalizer osztály a magyar szavak normalizálásáért felelős, amely a toldalékszabályokat 
és az esetleges rendhagyó alakokat alkalmazza a tokenekre."""

# A toldalékszabályokat reprezentálja
@dataclass(frozen=True)
class SuffixRule:
    suffix: str
    min_stem_len: int = 3
    replacement: str = ""

# A magyar szavak normalizálásáért felelős osztály, amely a toldalékszabályokat és az esetleges
# rendhagyó alakokat alkalmazza a tokenekre.
class HungarianNormalizer:

    # Hosszabb toldalékok előbb, hogy ne maradjon fél-toldalék (pl. -ban -> -n).
    _SUFFIX_RULES: tuple[SuffixRule, ...] = (
        # Kettőzött / összetettebb ragok és névutószerű végződések
        SuffixRule("okat", min_stem_len=3),
        SuffixRule("eket", min_stem_len=3),
        SuffixRule("öket", min_stem_len=3),
        SuffixRule("akat", min_stem_len=3),
        SuffixRule("ban", min_stem_len=3),
        SuffixRule("ben", min_stem_len=3),
        SuffixRule("ból", min_stem_len=3),
        SuffixRule("ből", min_stem_len=3),
        SuffixRule("ról", min_stem_len=3),
        SuffixRule("ről", min_stem_len=3),
        SuffixRule("tól", min_stem_len=3),
        SuffixRule("től", min_stem_len=3),
        SuffixRule("nak", min_stem_len=3),
        SuffixRule("nek", min_stem_len=3),
        SuffixRule("hoz", min_stem_len=3),
        SuffixRule("hez", min_stem_len=3),
        SuffixRule("höz", min_stem_len=3),
        SuffixRule("val", min_stem_len=3),
        SuffixRule("vel", min_stem_len=3),
        SuffixRule("ért", min_stem_len=3),
        SuffixRule("ként", min_stem_len=3),
        SuffixRule("ul", min_stem_len=3),
        SuffixRule("ül", min_stem_len=3),
        SuffixRule("ba", min_stem_len=3),
        SuffixRule("be", min_stem_len=3),
        SuffixRule("ra", min_stem_len=3),
        SuffixRule("re", min_stem_len=3),
        SuffixRule("on", min_stem_len=3),
        SuffixRule("en", min_stem_len=3),
        SuffixRule("ön", min_stem_len=3),
        SuffixRule("ök", min_stem_len=3),
        SuffixRule("ak", min_stem_len=3),
        SuffixRule("ek", min_stem_len=3),
        SuffixRule("ok", min_stem_len=3),
        SuffixRule("at", min_stem_len=3),
        SuffixRule("et", min_stem_len=3),
        SuffixRule("ot", min_stem_len=3),
        SuffixRule("öt", min_stem_len=3),
        SuffixRule("t", min_stem_len=4),
    )

    # A rendhagyó alakokat reprezentálja, amelyek a normalizálás során
    # közvetlenül a tokenekhez kapcsolódnak.
    def __init__(
        self,
        extra_rules: tuple[SuffixRule, ...] = (),
        irregulars: dict[str, str] | None = None,
    ) -> None:
        self._rules = extra_rules + self._SUFFIX_RULES
        self._irregulars = {k.lower(): v.lower() for k, v in (irregulars or {}).items()}

    # A token normalizálása a rendhagyó alakok és a toldalékszabályok alkalmazásával.
    def normalize(self, token: str) -> str:
        lower = token.lower()
        if lower in self._irregulars:
            return self._irregulars[lower]

        current = lower
        for rule in self._rules:
            if current.endswith(rule.suffix):
                stem = current[: -len(rule.suffix)] + rule.replacement
                if len(stem) >= rule.min_stem_len:
                    return stem

        return current