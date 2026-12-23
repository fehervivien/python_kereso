from __future__ import annotations

from dataclasses import dataclass

"""
A Document osztály reprezentálja a keresőmotor által indexelt dokumentumokat.
A SearchResult osztály a keresési találatokat reprezentálja, amelyek tartalmazzák 
a dokumentumot, a relevancia pontszámot és egy snippetet a találatból.
"""
@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    url: str
    text: str

# A keresési találatokat reprezentálja
@dataclass(frozen=True)
class SearchResult:
    document: Document
    score: float
    snippet: str