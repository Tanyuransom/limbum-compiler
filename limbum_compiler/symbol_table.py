"""Part 3.i-ii: Symbol Table & Tone-Aware Levenshtein Edit-Distance Suggestion Engine."""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from limbum_compiler.alphabet import normalize_nfc

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DEFAULT_LEXICON_PATH = DEFAULT_DATA_DIR / "lexicon.json"


@dataclass(frozen=True)
class LexiconEntry:
    word: str
    token_class: str
    category: str
    domain: str
    noun_class: str
    number: str
    person: str
    tense: str
    animacy: str
    transitivity: str
    counterpart: str
    gloss: str
    english: str
    french: str
    en_obj: str = ""
    fr_obj: str = ""
    en_past: str = ""
    en_3sg: str = ""
    en_prog: str = ""
    fr_pp: str = ""
    fr_3sg: str = ""
    fr_3pl: str = ""

    def attributes_dict(self) -> dict[str, str]:
        attrs: dict[str, str] = {}
        if self.noun_class:
            attrs["class"] = self.noun_class
        if self.number:
            attrs["number"] = self.number
        if self.person:
            attrs["person"] = self.person
        if self.tense:
            attrs["tense"] = self.tense
        if self.animacy:
            attrs["animacy"] = self.animacy
        if self.transitivity:
            attrs["transitivity"] = self.transitivity
        return attrs

    def to_dict(self) -> dict[str, Any]:
        return {
            "word": self.word,
            "token_class": self.token_class,
            "category": self.category,
            "domain": self.domain,
            "noun_class": self.noun_class,
            "number": self.number,
            "person": self.person,
            "tense": self.tense,
            "animacy": self.animacy,
            "transitivity": self.transitivity,
            "counterpart": self.counterpart,
            "gloss": self.gloss,
            "english": self.english,
            "french": self.french,
        }


def _strip_tones(s: str) -> str:
    nfd = unicodedata.normalize("NFD", s.lower())
    return "".join(ch for ch in nfd if not unicodedata.combining(ch))


def levenshtein_distance(a: str, b: str) -> int:
    """Dynamic-programming Levenshtein edit distance between two strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        cur = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            cur.append(min(cur[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


class SymbolTable:
    """Hash-indexed Limbum Symbol Table loaded from `data/lexicon.json`."""

    def __init__(self, lexicon_path: Path | None = None) -> None:
        self.lexicon_path = lexicon_path or DEFAULT_LEXICON_PATH
        self._by_key: dict[str, LexiconEntry] = {}
        self.entries: list[LexiconEntry] = []
        self.load()

    def load(self) -> None:
        payload = json.loads(self.lexicon_path.read_text(encoding="utf-8"))
        self._by_key.clear()
        self.entries.clear()
        for raw in payload["entries"]:
            entry = LexiconEntry(
                word=normalize_nfc(raw["word"]),
                token_class=raw["token_class"],
                category=raw["category"],
                domain=raw["domain"],
                noun_class=raw.get("noun_class", ""),
                number=raw.get("number", ""),
                person=raw.get("person", ""),
                tense=raw.get("tense", ""),
                animacy=raw.get("animacy", ""),
                transitivity=raw.get("transitivity", ""),
                counterpart=normalize_nfc(raw.get("counterpart", "")),
                gloss=raw["gloss"],
                english=raw["english"],
                french=raw["french"],
                en_obj=raw.get("en_obj", ""),
                fr_obj=raw.get("fr_obj", ""),
                en_past=raw.get("en_past", ""),
                en_3sg=raw.get("en_3sg", ""),
                en_prog=raw.get("en_prog", ""),
                fr_pp=raw.get("fr_pp", ""),
                fr_3sg=raw.get("fr_3sg", ""),
                fr_3pl=raw.get("fr_3pl", ""),
            )
            self.entries.append(entry)
            self._by_key[entry.word.lower()] = entry

    def lookup(self, lexeme_nfc: str) -> LexiconEntry | None:
        return self._by_key.get(normalize_nfc(lexeme_nfc).lower())

    def suggest(self, unknown_word: str, max_suggestions: int = 3) -> list[str]:
        """Rank closest lexicon entries by combined tone-stripped + surface Levenshtein edit distance."""
        q_nfc = normalize_nfc(unknown_word).lower()
        q_base = _strip_tones(q_nfc)
        scored: list[tuple[float, str]] = []
        for entry in self.entries:
            cand = entry.word
            cand_low = cand.lower()
            cand_base = _strip_tones(cand_low)
            d_base = levenshtein_distance(q_base, cand_base)
            d_surf = levenshtein_distance(q_nfc, cand_low)
            # Prioritize words within base edit distance <= 2 (handles tone omissions & typos cleanly)
            if d_base <= 2 or d_surf <= 2:
                score = d_base * 1.0 + d_surf * 0.35 + abs(len(q_base) - len(cand_base)) * 0.1
                scored.append((score, cand))
        scored.sort(key=lambda item: (item[0], item[1]))
        return [w for _, w in scored[:max_suggestions]]
