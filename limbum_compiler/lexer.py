"""Part 3.i-iii: Hand-Coded UTF-8 Unicode-NFC DFA Lexical Analyzer & Corpus Token Statistics."""

from __future__ import annotations

import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from limbum_compiler.alphabet import (
    COMBINING_TONES,
    DIGITS,
    LIMBUM_CONSONANTS,
    LIMBUM_VOWELS,
    NON_LIMBUM_LATIN,
    PUNCTUATION,
    has_tone_mark,
    normalize_nfc,
    validate_limbum_syllables,
)
from limbum_compiler.symbol_table import LexiconEntry, SymbolTable


@dataclass(frozen=True)
class Token:
    lexeme: str
    token_class: str
    category: str
    attributes: dict[str, str]
    line: int
    column: int
    has_tone: bool
    entry: LexiconEntry | None = None

    def to_row(self) -> dict[str, Any]:
        return {
            "lexeme": self.lexeme,
            "token_class": self.token_class,
            "category": self.category,
            "attributes": self.attributes,
            "line": self.line,
            "column": self.column,
            "has_tone": self.has_tone,
            "gloss": self.entry.gloss if self.entry else self.attributes.get("gloss", ""),
        }


@dataclass(frozen=True)
class LexicalError:
    code: str  # "LEX-CHAR" | "LEX-SYLL" | "LEX-UNKN"
    lexeme: str
    message: str
    line: int
    column: int
    suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": "LEXICAL",
            "code": self.code,
            "lexeme": self.lexeme,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "suggestions": self.suggestions,
        }


@dataclass
class LexerResult:
    normalized_text: str
    tokens: list[Token]
    errors: list[LexicalError]
    symbol_hits: list[dict[str, Any]]


def _is_word_codepoint(ch: str) -> bool:
    if ch in COMBINING_TONES:
        return True
    nfd = unicodedata.normalize("NFD", ch)
    base = nfd[0].lower()
    marks = nfd[1:]
    if any(m not in COMBINING_TONES for m in marks):
        return False
    return base in LIMBUM_VOWELS or base in LIMBUM_CONSONANTS or base in NON_LIMBUM_LATIN


class LimbumDFALexer:
    """Hand-coded Deterministic Finite Automaton (DFA) scanner for UTF-8 Limbum text."""

    def __init__(self, symbol_table: SymbolTable | None = None) -> None:
        self.symbol_table = symbol_table or SymbolTable()

    def tokenize(self, raw_text: str) -> LexerResult:
        # Part 3.i: Unicode NFC normalization so decomposed and precomposed tones match identically
        text = normalize_nfc(raw_text)
        tokens: list[Token] = []
        errors: list[LexicalError] = []
        seen_symbols: dict[str, dict[str, Any]] = {}

        n = len(text)
        i = 0
        line = 1
        col = 1

        while i < n:
            ch = text[i]

            # DFA State 0: Whitespace skipping
            if ch == "\n":
                line += 1
                col = 1
                i += 1
                continue
            if ch in (" ", "\t", "\r"):
                col += 1
                i += 1
                continue

            # DFA Branch 1: Punctuation single-character accept state
            if ch in PUNCTUATION:
                tok_cls = PUNCTUATION[ch]
                tokens.append(
                    Token(
                        lexeme=ch,
                        token_class=tok_cls,
                        category="punctuation",
                        attributes={},
                        line=line,
                        column=col,
                        has_tone=False,
                    )
                )
                i += 1
                col += 1
                continue

            # DFA Branch 2: Digit Numeral DFA ([1-9][0-9]* | 0)
            if ch in DIGITS:
                start_col = col
                j = i
                while j < n and text[j] in DIGITS:
                    j += 1
                num_lex = text[i:j]
                if len(num_lex) > 1 and num_lex.startswith("0"):
                    errors.append(
                        LexicalError(
                            code="LEX-NUM",
                            lexeme=num_lex,
                            message=f"Malformed numeral '{num_lex}': leading zeros violate Numeral DFA ([1-9][0-9]*|0).",
                            line=line,
                            column=start_col,
                            suggestions=[num_lex.lstrip("0") or "0"],
                        )
                    )
                val = int(num_lex)
                num_attr = "SG" if val == 1 else "PL"
                tokens.append(
                    Token(
                        lexeme=num_lex,
                        token_class="NUM",
                        category="numeral",
                        attributes={"number": num_attr, "value": str(val), "gloss": str(val)},
                        line=line,
                        column=start_col,
                        has_tone=False,
                    )
                )
                col += j - i
                i = j
                continue

            # DFA Branch 3: Limbum Word / Particle State
            if _is_word_codepoint(ch) and not unicodedata.combining(ch):
                start_col = col
                j = i + 1
                while j < n and _is_word_codepoint(text[j]):
                    j += 1
                lexeme = normalize_nfc(text[i:j])
                # Advance visual column by non-combining grapheme count
                grapheme_len = sum(1 for c in lexeme if not unicodedata.combining(c))
                toned = has_tone_mark(lexeme)

                # Step A: Check Limbum Syllable Structure DFA (Part 2.i & 3.ii)
                syll_ok, syll_msg = validate_limbum_syllables(lexeme)
                entry = self.symbol_table.lookup(lexeme)

                if not syll_ok:
                    suggestions = self.symbol_table.suggest(lexeme)
                    hint = f" Suggested lexicon word: '{suggestions[0]}'." if suggestions else ""
                    errors.append(
                        LexicalError(
                            code="LEX-SYLL",
                            lexeme=lexeme,
                            message=f"Syllable structure error on '{lexeme}': {syll_msg}{hint}",
                            line=line,
                            column=start_col,
                            suggestions=suggestions,
                        )
                    )
                    tokens.append(
                        Token(
                            lexeme=lexeme,
                            token_class="UNKNOWN",
                            category="invalid_syllable",
                            attributes={"error": "LEX-SYLL"},
                            line=line,
                            column=start_col,
                            has_tone=toned,
                        )
                    )
                elif entry is None:
                    # Step B: Valid syllable structure, but word not in lexicon Symbol Table
                    suggestions = self.symbol_table.suggest(lexeme)
                    hint = (
                        f" Did you mean: {', '.join(repr(s) for s in suggestions)}?"
                        if suggestions
                        else " No close match in lexicon."
                    )
                    errors.append(
                        LexicalError(
                            code="LEX-UNKN",
                            lexeme=lexeme,
                            message=f"Unknown Limbum word '{lexeme}' not found in Symbol Table.{hint}",
                            line=line,
                            column=start_col,
                            suggestions=suggestions,
                        )
                    )
                    tokens.append(
                        Token(
                            lexeme=lexeme,
                            token_class="UNKNOWN",
                            category="unknown",
                            attributes={"error": "LEX-UNKN"},
                            line=line,
                            column=start_col,
                            has_tone=toned,
                        )
                    )
                else:
                    tokens.append(
                        Token(
                            lexeme=lexeme,
                            token_class=entry.token_class,
                            category=entry.category,
                            attributes=entry.attributes_dict(),
                            line=line,
                            column=start_col,
                            has_tone=toned,
                            entry=entry,
                        )
                    )
                    seen_symbols.setdefault(entry.word.lower(), entry.to_dict())

                col += max(grapheme_len, 1)
                i = j
                continue

            # DFA Branch 4: Invalid Character Trap State (outside Limbum Σ)
            errors.append(
                LexicalError(
                    code="LEX-CHAR",
                    lexeme=ch,
                    message=f"Invalid character '{ch}' (U+{ord(ch):04X}) is outside the Limbum GACL alphabet Σ.",
                    line=line,
                    column=col,
                    suggestions=[],
                )
            )
            i += 1
            col += 1

        tokens.append(
            Token(
                lexeme="$",
                token_class="EOF",
                category="eof",
                attributes={},
                line=line,
                column=col,
                has_tone=False,
            )
        )
        return LexerResult(
            normalized_text=text,
            tokens=tokens,
            errors=errors,
            symbol_hits=list(seen_symbols.values()),
        )


def compute_corpus_token_statistics(
    sentences: list[dict[str, Any]],
    lexer: LimbumDFALexer | None = None,
) -> dict[str, Any]:
    """Part 3.iii: Run the lexical analyzer on the whole corpus and compute token statistics."""
    lx = lexer or LimbumDFALexer()
    class_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()
    word_counts: Counter[str] = Counter()
    total_tokens = 0
    total_words = 0
    toned_words = 0
    lexical_errors_found = 0

    for item in sentences:
        res = lx.tokenize(item["limbum"])
        lexical_errors_found += len(res.errors)
        for tok in res.tokens:
            if tok.token_class == "EOF":
                continue
            total_tokens += 1
            class_counts[tok.token_class] += 1
            category_counts[tok.category] += 1
            if tok.category not in ("punctuation", "eof"):
                total_words += 1
                word_counts[tok.lexeme.lower()] += 1
                if tok.has_tone:
                    toned_words += 1

    tone_proportion = (toned_words / total_words) if total_words else 0.0
    return {
        "corpus_sentence_count": len(sentences),
        "total_tokens_excluding_eof": total_tokens,
        "total_word_tokens": total_words,
        "toned_word_tokens": toned_words,
        "untoned_word_tokens": total_words - toned_words,
        "tone_marked_proportion": round(tone_proportion, 4),
        "tone_marked_percentage": round(tone_proportion * 100.0, 2),
        "lexical_errors_across_corpus": lexical_errors_found,
        "token_class_frequencies": [
            {
                "token_class": cls,
                "count": cnt,
                "percentage": round(cnt * 100.0 / max(total_tokens, 1), 2),
            }
            for cls, cnt in class_counts.most_common()
        ],
        "category_frequencies": [
            {"category": cat, "count": cnt} for cat, cnt in category_counts.most_common()
        ],
        "most_frequent_words": [
            {"word": w, "count": cnt} for w, cnt in word_counts.most_common(15)
        ],
    }
