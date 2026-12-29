"""Part 2.i: Limbum Input Alphabet Σ, Regular Expressions, Unicode NFC & Syllable DFA Rules."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

# General Alphabet of Cameroon Languages (GACL) inventory for Limbum (lmp)
LIMBUM_VOWELS: frozenset[str] = frozenset({"a", "e", "ɛ", "ə", "i", "o", "ɔ", "u", "ʉ"})
LIMBUM_CONSONANTS: frozenset[str] = frozenset(
    {"b", "c", "d", "f", "g", "h", "j", "k", "l", "m", "n", "ŋ", "p", "r", "s", "t", "v", "w", "y", "z", "ʔ"}
)
PRENASAL_CONSONANTS: frozenset[str] = frozenset({"m", "n", "ŋ"})
GLIDE_CONSONANTS: frozenset[str] = frozenset({"w", "y"})
VALID_CODA_CONSONANTS: frozenset[str] = frozenset({"p", "t", "k", "ʔ", "m", "n", "ŋ", "r", "h", "y"})
NON_LIMBUM_LATIN: frozenset[str] = frozenset({"q", "x"})

# Combining tone marks in NFD inspection (NFC normalizes standard vowels to single codepoints)
COMBINING_TONES: dict[str, str] = {
    "\u0301": "H",   # Acute: High tone (á, í, ɛ́, mú)
    "\u0304": "M",   # Macron: Mid tone (ā, ū, yɛ̄, mbōŋ)
    "\u0300": "L",   # Grave: Low tone (à, mɛ̀, fɔ̀)
    "\u0302": "HL",  # Circumflex: Falling tone (â, tâ)
    "\u030c": "LH",  # Caron: Rising tone (ǎ, rǐn, ndǔ)
}

DIGITS: frozenset[str] = frozenset("0123456789")
PUNCTUATION: dict[str, str] = {
    ".": "DOT",
    "?": "QMARK",
    "!": "BANG",
    ",": "COMMA",
    ";": "SEMI",
    ":": "COLON",
}

# Formal Regular Expression specifications for Part 2.i
TOKEN_REGEX_SPECIFICATIONS: list[dict[str, str]] = [
    {
        "token_class": "SYLLABLE",
        "pattern": r"(m|n|ŋ)?(b|c|d|f|g|h|j|k|l|m|n|ŋ|p|r|s|t|v|w|y|z|ʔ)?(w|y)?V(V)?(p|t|k|ʔ|m|n|ŋ|r|h)?",
        "shorthand": r"(N)?(C)?(G)?V(V)?(K)?",
        "description": "Canonical Limbum syllable structure (optional prenasal N, onset C, glide G, 1-2 vowel nucleus V with optional tone T, optional stop/nasal/trill coda K).",
    },
    {
        "token_class": "WORD",
        "pattern": r"Syllable+",
        "shorthand": r"((N)?(C)?(G)?(V|V_T)(V|V_T)?(K)?)+",
        "description": "Limbum lexical word with or without tone marks (1 or more well-formed Limbum syllables).",
    },
    {
        "token_class": "NUM_DIGIT",
        "pattern": r"([1-9][0-9]*)|0",
        "shorthand": r"(P(Z|P)*)|Z",
        "description": "Non-negative integer numeral without leading zeros (P={1..9}, Z={0}).",
    },
    {
        "token_class": "PARTICLE_NEG_Q",
        "pattern": r"ka|fa|à|ndá|kɛ́ɛ́|fɛ́ɛ́|sànkɛ́|ndǔkɛ́",
        "shorthand": r"ka|fa|à|ndá|kɛ́ɛ́|fɛ́ɛ́",
        "description": "Particles of negation (clause-final 'ka', prohibitive 'fa') and interrogation (polar 'à', Wh-words 'ndá', 'kɛ́ɛ́', 'fɛ́ɛ́', 'sànkɛ́', 'ndǔkɛ́').",
    },
    {
        "token_class": "TAM_MARKER",
        "pattern": r"bā|mú|cí|bí|bē",
        "shorthand": r"bā|mú|cí|bí|bē",
        "description": "Pre-verbal Tense-Aspect-Mood markers (PST1 'bā', PST2 'mú', PROG 'cí', FUT1 'bí', FUT2 'bē').",
    },
    {
        "token_class": "PUNCT",
        "pattern": r"\.|\?|!|,|;|:",
        "shorthand": r"[.?!,;:]",
        "description": "Clause and utterance punctuation delimiters.",
    },
]


@dataclass(frozen=True)
class GraphemeUnit:
    """Single phonological grapheme extracted from Unicode-NFC text."""

    surface: str
    base: str
    tones: tuple[str, ...]
    kind: str  # "V", "C", "NON_LIMBUM", "DIGIT", "PUNCT", "WS", "INVALID"


def normalize_nfc(text: str) -> str:
    """Normalize UTF-8 input string to canonical Unicode NFC (Part 3.i)."""
    return unicodedata.normalize("NFC", text)


def has_tone_mark(word: str) -> bool:
    """Return True if the word carries any explicit Limbum tone diacritic."""
    nfd = unicodedata.normalize("NFD", word)
    return any(ch in COMBINING_TONES for ch in nfd)


def is_valid_alphabet_char(ch: str) -> bool:
    """Check if a single Python character (in NFC or NFD) belongs to Limbum Σ or Latin letters."""
    if ch.isspace() or ch in DIGITS or ch in PUNCTUATION:
        return True
    if ch in COMBINING_TONES:
        return True
    nfd = unicodedata.normalize("NFD", ch)
    base = nfd[0].lower()
    marks = nfd[1:]
    if any(m not in COMBINING_TONES for m in marks):
        return False
    return base in LIMBUM_VOWELS or base in LIMBUM_CONSONANTS or base in NON_LIMBUM_LATIN


def segment_word_graphemes(word_nfc: str) -> list[GraphemeUnit]:
    """Segment an NFC word into phonological grapheme units (attaching combining tones to base)."""
    nfd = unicodedata.normalize("NFD", word_nfc)
    units: list[GraphemeUnit] = []
    i = 0
    while i < len(nfd):
        ch = nfd[i]
        low = ch.lower()
        j = i + 1
        tones: list[str] = []
        invalid_mark = False
        while j < len(nfd) and unicodedata.combining(nfd[j]):
            if nfd[j] in COMBINING_TONES:
                tones.append(COMBINING_TONES[nfd[j]])
            else:
                invalid_mark = True
            j += 1
        surf = unicodedata.normalize("NFC", nfd[i:j])
        if invalid_mark:
            kind = "INVALID"
        elif low in LIMBUM_VOWELS:
            kind = "V"
        elif low in LIMBUM_CONSONANTS:
            kind = "C"
        elif low in NON_LIMBUM_LATIN:
            kind = "NON_LIMBUM"
        elif low in DIGITS:
            kind = "DIGIT"
        elif low in PUNCTUATION:
            kind = "PUNCT"
        else:
            kind = "INVALID"
        units.append(GraphemeUnit(surface=surf, base=low, tones=tuple(tones), kind=kind))
        i = j
    return units


def abstract_syllable_signature(word_nfc: str) -> list[str]:
    """Map a single-syllable word into abstract symbols {N, C, G, V, K, X} for Syllable DFA tracing."""
    units = segment_word_graphemes(word_nfc)
    if not units or any(u.kind not in ("V", "C") for u in units):
        return ["X"]
    v_indices = [idx for idx, u in enumerate(units) if u.kind == "V"]
    if not v_indices:
        return ["C" for _ in units]
    first_v = v_indices[0]
    last_v = v_indices[-1]
    sig: list[str] = []
    onset = units[:first_v]
    for idx, u in enumerate(onset):
        if idx == 0 and len(onset) >= 2 and u.base in PRENASAL_CONSONANTS:
            sig.append("N")
        elif idx == len(onset) - 1 and len(onset) >= 2 and u.base in GLIDE_CONSONANTS:
            sig.append("G")
        else:
            sig.append("C")
    for idx in range(first_v, last_v + 1):
        sig.append("V" if units[idx].kind == "V" else "X")
    coda = units[last_v + 1 :]
    for u in coda:
        if u.base in VALID_CODA_CONSONANTS and len(coda) == 1:
            sig.append("K")
        else:
            sig.append("X")
    return sig


def validate_limbum_syllables(word_nfc: str) -> tuple[bool, str]:
    """Validate whether a candidate word conforms to Limbum syllable rules (N)(C)(G)V(V)(K)."""
    units = segment_word_graphemes(word_nfc)
    if not units:
        return False, "Empty word."

    for u in units:
        if u.kind == "NON_LIMBUM":
            return (
                False,
                f"Letter '{u.surface}' is not part of the Limbum GACL consonant inventory.",
            )
        if u.kind != "V" and u.kind != "C":
            return False, f"Character '{u.surface}' is invalid inside a Limbum word."

    v_positions = [idx for idx, u in enumerate(units) if u.kind == "V"]
    if not v_positions:
        return (
            False,
            f"Word '{word_nfc}' breaks Limbum syllable template (N)(C)(G)V(V)(K): contains no vowel nucleus.",
        )

    # Check word-initial onset length (at most 3 consonants: Prenasal + C + Glide/C2, e.g. ŋgv, nkf, mbz)
    init_onset = units[: v_positions[0]]
    if len(init_onset) > 3:
        cluster = "".join(u.surface for u in init_onset)
        return (
            False,
            f"Word-initial cluster '{cluster}' exceeds maximum Limbum onset (N)(C)(G).",
        )
    if len(init_onset) == 3 and init_onset[0].base not in PRENASAL_CONSONANTS:
        cluster = "".join(u.surface for u in init_onset)
        return (
            False,
            f"3-consonant onset '{cluster}' is illicit in Limbum without an initial nasal (m/n/ŋ).",
        )

    # Check word-final coda: Limbum allows at most ONE coda consonant from {p, t, k, ʔ, m, n, ŋ, r, h}
    final_coda = units[v_positions[-1] + 1 :]
    if len(final_coda) > 1:
        cluster = "".join(u.surface for u in final_coda)
        return (
            False,
            f"Word-final consonant cluster '-{cluster}' violates Limbum single-coda constraint K in {{p,t,k,ʔ,m,n,ŋ,r,h}}.",
        )
    if len(final_coda) == 1 and final_coda[0].base not in VALID_CODA_CONSONANTS:
        c = final_coda[0].surface
        return (
            False,
            f"Word-final consonant '-{c}' is not a valid Limbum syllable coda (allowed: p, t, k, ʔ, m, n, ŋ, r, h).",
        )

    # Check medial consonant clusters between vowels (at most 1 coda + 3 onset = 4, and if >=3 must include nasal/glottal)
    consec_c = 0
    consec_v = 0
    for u in units:
        if u.kind == "C":
            consec_c += 1
            consec_v = 0
            if consec_c > 4:
                return (
                    False,
                    f"Medial consonant sequence in '{word_nfc}' exceeds Limbum syllable boundary rules.",
                )
        else:
            consec_v += 1
            consec_c = 0
            if consec_v > 3:
                return (
                    False,
                    f"Vowel sequence in '{word_nfc}' exceeds maximum Limbum long-vowel/diphthong length VV.",
                )

    return True, "Valid Limbum syllable structure."
