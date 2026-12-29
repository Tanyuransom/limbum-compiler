"""Bidirectional Extension: 5-Stage English -> Limbum (Wimbum, ISO 639-3: lmp) Compiler Engine.

Allows examiners who do not speak Limbum to enter English words, phrases, or full sentences
(statements, negations, imperatives, questions, possessives, numerals, adjectives, infinitives,
and compound conjunctions) and compile them into tonally accurate GACL Limbum with an SVG
Annotated Parse Tree, Token Table, Limbum CodeGen Rules (L1-L5), Gloss, and LL(1) round-trip check.
"""

from __future__ import annotations

import html
import re
import time
from dataclasses import dataclass, field
from typing import Any

from limbum_compiler.symbol_table import SymbolTable, levenshtein_distance

CONTRACTIONS: dict[str, tuple[str, ...]] = {
    "didn't": ("did", "not"),
    "don't": ("do", "not"),
    "doesn't": ("does", "not"),
    "won't": ("will", "not"),
    "isn't": ("is", "not"),
    "aren't": ("are", "not"),
    "wasn't": ("was", "not"),
    "weren't": ("were", "not"),
    "i'm": ("i", "am"),
    "you're": ("you", "are"),
    "he's": ("he", "is"),
    "she's": ("she", "is"),
    "it's": ("it", "is"),
    "we're": ("we", "are"),
    "they're": ("they", "are"),
    "i'll": ("i", "will"),
    "you'll": ("you", "will"),
    "he'll": ("he", "will"),
    "she'll": ("she", "will"),
    "we'll": ("we", "will"),
    "they'll": ("they", "will"),
}

# English surface -> (canonical lexicon key in Limbum, morphological feature tag)
EN_PRONOUNS: dict[str, tuple[str, str, str, str]] = {
    # surface: (limbum_word, person, number, case)
    "i": ("mɛ̀", "1", "SG", "NOM"),
    "me": ("mɛ̀", "1", "SG", "ACC"),
    "you": ("wɛ̀", "2", "SG", "BOTH"),
    "he": ("í", "3", "SG", "NOM"),
    "she": ("í", "3", "SG", "NOM"),
    "it": ("í", "3", "SG", "BOTH"),
    "him": ("í", "3", "SG", "ACC"),
    "her": ("í", "3", "SG", "ACC_OR_POSS"),
    "we": ("wèr", "1", "PL", "NOM"),
    "us": ("wèr", "1", "PL", "ACC"),
    "they": ("wɔ́", "3", "PL", "NOM"),
    "them": ("wɔ́", "3", "PL", "ACC"),
}

EN_POSSESSIVES: dict[str, str] = {
    "my": "yàà",
    "your": "yɔ̀ɔ̀",
    "his": "yìì",
    "her": "yìì",
    "its": "yìì",
    "our": "yɛ̀r",
    "their": "yáp",
}

EN_DETERMINERS: dict[str, tuple[str, str]] = {
    "the": ("fɔ̀", "ANY"),
    "that": ("fɔ̀", "SG"),
    "those": ("fɔ̀", "PL"),
    "this": ("cɛ́", "SG"),
    "these": ("cɛ́", "PL"),
    "a": ("", "SG"),
    "an": ("", "SG"),
}

EN_NUMERALS: dict[str, tuple[str, str]] = {
    "1": ("mɔ̀ʔsir", "SG"),
    "one": ("mɔ̀ʔsir", "SG"),
    "2": ("baa", "PL"),
    "two": ("baa", "PL"),
    "3": ("tār", "PL"),
    "three": ("tār", "PL"),
    "4": ("kjɛ̀ɛ̀", "PL"),
    "four": ("kjɛ̀ɛ̀", "PL"),
    "5": ("tâ", "PL"),
    "five": ("tâ", "PL"),
    "6": ("ntūū", "PL"),
    "six": ("ntūū", "PL"),
    "7": ("sàmbâ", "PL"),
    "seven": ("sàmbâ", "PL"),
    "8": ("wām", "PL"),
    "eight": ("wām", "PL"),
    "9": ("bʉ̀ʉ̀", "PL"),
    "nine": ("bʉ̀ʉ̀", "PL"),
    "10": ("ryūm", "PL"),
    "ten": ("ryūm", "PL"),
}

# English noun (singular or plural surface) -> (limbum_word, explicit_number "SG" | "PL")
EN_NOUN_MAP: dict[str, tuple[str, str]] = {
    "child": ("mū", "SG"),
    "kid": ("mū", "SG"),
    "children": ("bōō", "PL"),
    "kids": ("bōō", "PL"),
    "woman": ("njiŋwɛ̀", "SG"),
    "lady": ("njiŋwɛ̀", "SG"),
    "women": ("bììnjiŋwɛ̀", "PL"),
    "ladies": ("bììnjiŋwɛ̀", "PL"),
    "man": ("ŋwɛ̀mbàŋ", "SG"),
    "men": ("bììmbàŋ", "PL"),
    "father": ("tàà", "SG"),
    "dad": ("tàà", "SG"),
    "fathers": ("bììtàà", "PL"),
    "mother": ("màà", "SG"),
    "mom": ("màà", "SG"),
    "mum": ("màà", "SG"),
    "mothers": ("bììmàà", "PL"),
    "sibling": ("mūmàà", "SG"),
    "brother": ("mūmàà", "SG"),
    "sister": ("mūmàà", "SG"),
    "siblings": ("bōōmàà", "PL"),
    "brothers": ("bōōmàà", "PL"),
    "sisters": ("bōōmàà", "PL"),
    "friend": ("nsɔ̄", "SG"),
    "friends": ("bììnsɔ̄", "PL"),
    "teacher": ("ŋwɛ̀tūū", "SG"),
    "instructor": ("ŋwɛ̀tūū", "SG"),
    "professor": ("ŋwɛ̀tūū", "SG"),
    "teachers": ("bììtūū", "PL"),
    "instructors": ("bììtūū", "PL"),
    "student": ("mūŋwàʔ", "SG"),
    "pupil": ("mūŋwàʔ", "SG"),
    "students": ("bōōŋwàʔ", "PL"),
    "pupils": ("bōōŋwàʔ", "PL"),
    "chief": ("nkfʉ̀", "SG"),
    "king": ("nkfʉ̀", "SG"),
    "farmer": ("ŋwɛ̀nsāā", "SG"),
    "car": ("rkār", "SG"),
    "vehicle": ("rkār", "SG"),
    "cars": ("mkār", "PL"),
    "vehicles": ("mkār", "PL"),
    "stone": ("rtāā", "SG"),
    "rock": ("rtāā", "SG"),
    "stones": ("mtāā", "PL"),
    "rocks": ("mtāā", "PL"),
    "name": ("rǐn", "SG"),
    "names": ("mǐn", "PL"),
    "tree": ("rbī", "SG"),
    "trees": ("mbīī", "PL"),
    "work": ("rfàʔ", "SG"),
    "job": ("rfàʔ", "SG"),
    "year": ("rbɛ̄ɛ̄", "SG"),
    "chair": ("àtɔ̄ʔ", "SG"),
    "seat": ("àtɔ̄ʔ", "SG"),
    "chairs": ("bìtɔ̄ʔ", "PL"),
    "seats": ("bìtɔ̄ʔ", "PL"),
    "hoe": ("àsɔ̄", "SG"),
    "hoes": ("bìsɔ̄", "PL"),
    "song": ("àyɛ̄", "SG"),
    "songs": ("bìyɛ̄", "PL"),
    # Class 9/10 invariant nouns
    "fufu": ("bàà", "SG"),
    "corn-fufu": ("bàà", "SG"),
    "corn": ("ŋgwāsāŋ", "SG"),
    "maize": ("ŋgwāsāŋ", "SG"),
    "bean": ("nkūŋ", "SG"),
    "beans": ("nkūŋ", "SG"),
    "food": ("byēzhē", "SG"),
    "meal": ("byēzhē", "SG"),
    "water": ("mdzə̄", "SG"),
    "meat": ("nyàm", "SG"),
    "beef": ("nyàm", "SG"),
    "fish": ("nsʉ̄", "SG"),
    "fishes": ("nsʉ̄", "PL"),
    "chicken": ("ŋgvʉ̄", "SG"),
    "chickens": ("ŋgvʉ̄", "PL"),
    "goat": ("mbī", "SG"),
    "goats": ("mbī", "PL"),
    "money": ("mbāā", "SG"),
    "market": ("ntàh", "SG"),
    "markets": ("ntàh", "PL"),
    "farm": ("nsāā", "SG"),
    "farms": ("nsāā", "PL"),
    "garden": ("nsāā", "SG"),
    "pot": ("ntɔ̄", "SG"),
    "pots": ("ntɔ̄", "PL"),
    "house": ("ndap", "SG"),
    "home": ("ndap", "SG"),
    "houses": ("ndap", "PL"),
    "school": ("ndapŋwàʔ", "SG"),
    "schools": ("ndapŋwàʔ", "PL"),
    "book": ("ŋwàʔ", "SG"),
    "books": ("ŋwàʔ", "PL"),
    "pen": ("ntīŋwàʔ", "SG"),
    "pens": ("ntīŋwàʔ", "PL"),
    "language": ("nshū", "SG"),
    "languages": ("nshū", "PL"),
    "road": ("njɛ̀", "SG"),
    "roads": ("njɛ̀", "PL"),
    "bicycle": ("bāsìkùr", "SG"),
    "bike": ("bāsìkùr", "SG"),
    "bicycles": ("bāsìkùr", "PL"),
    "bikes": ("bāsìkùr", "PL"),
    "village": ("ntɛ̄", "SG"),
    "villages": ("ntɛ̄", "PL"),
    "morning": ("njɛ́p", "SG"),
    "evening": ("ŋgvʉ̀r", "SG"),
}

EN_PROPER_NOUNS: dict[str, str] = {
    "nfor": "Nfɔ̄r",
    "shey": "Shēy",
    "tanyu": "Tànyù",
    "nkambe": "Nkàmbɛ̀",
    "ndu": "Ndʉ̀",
    "wat": "Wàt",
    "bamenda": "Bàmɛ̄ndà",
}

EN_ADJECTIVES: dict[str, str] = {
    "good": "mbɔ̀ŋ",
    "fine": "mbɔ̀ŋ",
    "nice": "mbɔ̀ŋ",
    "well": "mbɔ̀ŋ",
    "big": "mbōŋ",
    "large": "mbōŋ",
    "great": "mbōŋ",
    "small": "nkɛ̀",
    "little": "nkɛ̀",
    "young": "nkɛ̀",
    "new": "fɛ́",
    "fresh": "fɛ́",
    "old": "ndɔ̄ŋ",
    "bad": "bɛbɛp",
    "spoiled": "bɛbɛp",
    "red": "bàŋ",
    "black": "fīī",
    "dark": "fīī",
    "clean": "fʉ́",
    "white": "fʉ́",
    "cold": "fyɛ́p",
    "cool": "fyɛ́p",
    "hot": "lūŋ",
    "warm": "lūŋ",
    "fast": "ŋgʉ̄",
    "quick": "ŋgʉ̄",
    "strong": "ŋgʉ̄",
    "hungry": "njī",
    "happy": "nsɛ̄ntī",
    "glad": "nsɛ̄ntī",
}

# surface -> (limbum_verb, inflection_tense: "BASE" | "PST" | "PROG" | "3SG")
EN_VERBS: dict[str, tuple[str, str]] = {
    "eat": ("zhē", "BASE"), "eats": ("zhē", "3SG"), "ate": ("zhē", "PST"), "eaten": ("zhē", "PST"), "eating": ("zhē", "PROG"),
    "drink": ("nō", "BASE"), "drinks": ("nō", "3SG"), "drank": ("nō", "PST"), "drunk": ("nō", "PST"), "drinking": ("nō", "PROG"),
    "cook": ("nāā", "BASE"), "cooks": ("nāā", "3SG"), "cooked": ("nāā", "PST"), "cooking": ("nāā", "PROG"),
    "buy": ("yū", "BASE"), "buys": ("yū", "3SG"), "bought": ("yū", "PST"), "buying": ("yū", "PROG"),
    "sell": ("kōr", "BASE"), "sells": ("kōr", "3SG"), "sold": ("kōr", "PST"), "selling": ("kōr", "PROG"),
    "pay": ("līp", "BASE"), "pays": ("līp", "3SG"), "paid": ("līp", "PST"), "paying": ("līp", "PROG"),
    "see": ("yɛ̄", "BASE"), "sees": ("yɛ̄", "3SG"), "saw": ("yɛ̄", "PST"), "seen": ("yɛ̄", "PST"), "seeing": ("yɛ̄", "PROG"),
    "give": ("fā", "BASE"), "gives": ("fā", "3SG"), "gave": ("fā", "PST"), "given": ("fā", "PST"), "giving": ("fā", "PROG"),
    "bring": ("rɛ̄ɛ̄", "BASE"), "brings": ("rɛ̄ɛ̄", "3SG"), "brought": ("rɛ̄ɛ̄", "PST"), "bringing": ("rɛ̄ɛ̄", "PROG"),
    "carry": ("bɛ̄ɛ̄", "BASE"), "carries": ("bɛ̄ɛ̄", "3SG"), "carried": ("bɛ̄ɛ̄", "PST"), "carrying": ("bɛ̄ɛ̄", "PROG"),
    "take": ("lɔ̄", "BASE"), "takes": ("lɔ̄", "3SG"), "took": ("lɔ̄", "PST"), "taken": ("lɔ̄", "PST"), "taking": ("lɔ̄", "PROG"),
    "read": ("tāŋ", "BASE"), "reads": ("tāŋ", "3SG"), "reading": ("tāŋ", "PROG"),
    "count": ("tāŋ", "BASE"), "counts": ("tāŋ", "3SG"), "counted": ("tāŋ", "PST"), "counting": ("tāŋ", "PROG"),
    "write": ("ŋwàʔrì", "BASE"), "writes": ("ŋwàʔrì", "3SG"), "wrote": ("ŋwàʔrì", "PST"), "written": ("ŋwàʔrì", "PST"), "writing": ("ŋwàʔrì", "PROG"),
    "teach": ("tūū", "BASE"), "teaches": ("tūū", "3SG"), "taught": ("tūū", "PST"), "teaching": ("tūū", "PROG"),
    "learn": ("yɛ̄ʔ", "BASE"), "learns": ("yɛ̄ʔ", "3SG"), "learned": ("yɛ̄ʔ", "PST"), "learnt": ("yɛ̄ʔ", "PST"), "learning": ("yɛ̄ʔ", "PROG"),
    "study": ("yɛ̄ʔ", "BASE"), "studies": ("yɛ̄ʔ", "3SG"), "studied": ("yɛ̄ʔ", "PST"), "studying": ("yɛ̄ʔ", "PROG"),
    "have": ("ghɔ̄", "BASE"), "has": ("ghɔ̄", "3SG"), "had": ("ghɔ̄", "PST"), "having": ("ghɔ̄", "PROG"),
    "want": ("kɔ̄ŋ", "BASE"), "wants": ("kɔ̄ŋ", "3SG"), "wanted": ("kɔ̄ŋ", "PST"), "wanting": ("kɔ̄ŋ", "PROG"),
    "love": ("kɔ̄ŋ", "BASE"), "loves": ("kɔ̄ŋ", "3SG"), "loved": ("kɔ̄ŋ", "PST"),
    "like": ("kɔ̄ŋ", "BASE"), "likes": ("kɔ̄ŋ", "3SG"), "liked": ("kɔ̄ŋ", "PST"),
    "help": ("kām", "BASE"), "helps": ("kām", "3SG"), "helped": ("kām", "PST"), "helping": ("kām", "PROG"),
    "build": ("bōm", "BASE"), "builds": ("bōm", "3SG"), "built": ("bōm", "PST"), "building": ("bōm", "PROG"),
    "wash": ("sūū", "BASE"), "washes": ("sūū", "3SG"), "washed": ("sūū", "PST"), "washing": ("sūū", "PROG"),
    "speak": ("lāā", "BASE"), "speaks": ("lāā", "3SG"), "spoke": ("lāā", "PST"), "spoken": ("lāā", "PST"), "speaking": ("lāā", "PROG"),
    "talk": ("lāā", "BASE"), "talks": ("lāā", "3SG"), "talked": ("lāā", "PST"), "talking": ("lāā", "PROG"),
    "come": ("vʉ̄", "BASE"), "comes": ("vʉ̄", "3SG"), "came": ("vʉ̄", "PST"), "coming": ("vʉ̄", "PROG"),
    "go": ("dù", "BASE"), "goes": ("dù", "3SG"), "went": ("dù", "PST"), "gone": ("dù", "PST"), "going": ("dù", "PROG"),
    "arrive": ("kúú", "BASE"), "arrives": ("kúú", "3SG"), "arrived": ("kúú", "PST"), "arriving": ("kúú", "PROG"),
    "walk": ("njɛ̀rì", "BASE"), "walks": ("njɛ̀rì", "3SG"), "walked": ("njɛ̀rì", "PST"), "walking": ("njɛ̀rì", "PROG"),
    "run": ("tīŋ", "BASE"), "runs": ("tīŋ", "3SG"), "ran": ("tīŋ", "PST"), "running": ("tīŋ", "PROG"),
    "sleep": ("līī", "BASE"), "sleeps": ("līī", "3SG"), "slept": ("līī", "PST"), "sleeping": ("līī", "PROG"),
    "cry": ("lī", "BASE"), "cries": ("lī", "3SG"), "cried": ("lī", "PST"), "crying": ("lī", "PROG"),
    "stay": ("cī", "BASE"), "stays": ("cī", "3SG"), "stayed": ("cī", "PST"), "staying": ("cī", "PROG"),
    "sit": ("cī", "BASE"), "sits": ("cī", "3SG"), "sat": ("cī", "PST"), "sitting": ("cī", "PROG"),
    "live": ("cī", "BASE"), "lives": ("cī", "3SG"), "lived": ("cī", "PST"), "living": ("cī", "PROG"),
    "work": ("fàʔ", "BASE"), "works": ("fàʔ", "3SG"), "worked": ("fàʔ", "PST"), "working": ("fàʔ", "PROG"),
}

EN_ADVERBS: dict[str, tuple[str, str]] = {
    "yesterday": ("njinkɔ̀r", "PST"),
    "tomorrow": ("àyàŋsè", "FUT"),
    "today": ("tātā", "ANY"),
    "now": ("cɛ́cɛ́", "PRES"),
    "here": ("cɛ̄ɛ̄", "LOC"),
    "there": ("fɔ̄ɔ̄", "LOC"),
}

EN_PREPOSITIONS: dict[str, str] = {
    "to": "mbe",
    "in": "mbe",
    "at": "mbe",
    "into": "mbe",
    "from": "mbe",
    "on": "mbe",
    "with": "nà",
}

EN_CONJUNCTIONS: dict[str, str] = {
    "and": "kàà",
    "but": "àmà",
    "because": "ndǔ",
}

EN_WH: dict[str, tuple[str, str]] = {
    "who": ("ndá", "WH_SUBJ"),
    "whom": ("ndá", "WH_OBJ"),
    "what": ("kɛ́ɛ́", "WH_OBJ"),
    "where": ("fɛ́ɛ́", "WH_ADV"),
    "when": ("sànkɛ́", "WH_ADV"),
    "why": ("ndǔkɛ́", "WH_ADV"),
}

EN_AUX: dict[str, str] = {
    "do": "DO_PRES",
    "does": "DO_3SG",
    "did": "DO_PST",
    "will": "FUT",
    "shall": "FUT",
    "am": "BE_1SG",
    "is": "BE_3SG",
    "are": "BE_PL",
    "was": "BE_PST_SG",
    "were": "BE_PST_PL",
}

EN_GREETINGS_SINGLE: dict[str, str] = {
    "hello": "À yɛ̄ɛ̄!",
    "hi": "À yɛ̄ɛ̄!",
    "welcome": "M̀bɔ̀ɔ̀!",
    "thanks": "Bɛ̀rɛ̀!",
    "yes": "Ɛ̀ɛ̄!",
    "no": "Gàā!",
}

ALL_KNOWN_ENGLISH: tuple[str, ...] = tuple(
    sorted(
        set(CONTRACTIONS)
        | set(EN_PRONOUNS)
        | set(EN_POSSESSIVES)
        | set(EN_DETERMINERS)
        | set(EN_NUMERALS)
        | set(EN_NOUN_MAP)
        | set(EN_PROPER_NOUNS)
        | set(EN_ADJECTIVES)
        | set(EN_VERBS)
        | set(EN_ADVERBS)
        | set(EN_PREPOSITIONS)
        | set(EN_CONJUNCTIONS)
        | set(EN_WH)
        | set(EN_AUX)
        | set(EN_GREETINGS_SINGLE)
        | {"not", "very", "thank"}
    )
)


@dataclass
class EnToken:
    surface: str
    low: str
    kind: str
    limbum: str
    line: int
    column: int
    attrs: dict[str, str] = field(default_factory=dict)


@dataclass
class EnTreeNode:
    label: str
    sub: str = ""
    error: str = ""
    is_leaf: bool = False
    children: list[EnTreeNode] = field(default_factory=list)


def _render_en_tree_svg(root: EnTreeNode) -> str:
    leaf_x = 0
    X_GAP = 158
    Y_GAP = 88

    def layout(n: EnTreeNode, depth: int) -> tuple[float, int, list[tuple[EnTreeNode, float, int]]]:
        nonlocal leaf_x
        y = 46 + depth * Y_GAP
        if not n.children:
            x = 92.0 + leaf_x * X_GAP
            leaf_x += 1
            return x, depth, [(n, x, y)]
        xs: list[float] = []
        max_d = depth
        placed: list[tuple[EnTreeNode, float, int]] = []
        for c in n.children:
            cx, cd, c_placed = layout(c, depth + 1)
            xs.append(cx)
            max_d = max(max_d, cd)
            placed.extend(c_placed)
        x = (xs[0] + xs[-1]) / 2.0
        placed.append((n, x, y))
        return x, max_d, placed

    _, max_d, placed = layout(root, 0)
    coords = {id(n): (x, y) for n, x, y in placed}
    width = max(560, leaf_x * X_GAP + 60)
    height = max(210, (max_d + 1) * Y_GAP + 45)

    edges: list[str] = []
    boxes: list[str] = []

    def draw(n: EnTreeNode) -> None:
        x, y = coords[id(n)]
        for c in n.children:
            cx, cy = coords[id(c)]
            mid_y = (y + 22 + cy - 22) / 2.0
            stroke = "#dc2626" if c.error else "#94a3b8"
            edges.append(
                f'<path d="M {x:.1f} {y + 22:.1f} C {x:.1f} {mid_y:.1f}, {cx:.1f} {mid_y:.1f}, {cx:.1f} {cy - 24:.1f}" '
                f'fill="none" stroke="{stroke}" stroke-width="1.8"/>'
            )
            draw(c)
        if n.error:
            fill, border, tcol = "#fef2f2", "#dc2626", "#991b1b"
        elif n.is_leaf:
            fill, border, tcol = "#eff6ff", "#2563eb", "#1e3a8a"
        else:
            fill, border, tcol = "#f8fafc", "#334155", "#0f172a"
        bw, bh = 146, 48
        boxes.append(
            f'<rect x="{x - bw / 2:.1f}" y="{y - bh / 2:.1f}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{border}" stroke-width="1.8"/>'
        )
        boxes.append(
            f'<text x="{x:.1f}" y="{y - 5:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{tcol}">{html.escape(n.label[:22])}</text>'
        )
        sub = n.error or n.sub
        if sub:
            scol = "#b91b1b" if n.error else "#475569"
            boxes.append(
                f'<text x="{x:.1f}" y="{y + 12:.1f}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{scol}">{html.escape(sub[:24])}</text>'
            )

    draw(root)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="parse-tree-svg">',
            *edges,
            *boxes,
            "</svg>",
        ]
    )


class EnglishToLimbumCompiler:
    """5-Stage Deterministic English -> Limbum (lmp) Compiler with Round-Trip LL(1) Verification."""

    def __init__(self, symbol_table: SymbolTable | None = None) -> None:
        self.symbol_table = symbol_table or SymbolTable()

    def _suggest_english(self, bad: str) -> list[str]:
        q = bad.lower()
        scored: list[tuple[int, str]] = []
        for cand in ALL_KNOWN_ENGLISH:
            d = levenshtein_distance(q, cand)
            if d <= 2:
                scored.append((d, cand))
        scored.sort()
        return [w for _, w in scored[:3]]

    def tokenize_english(self, text: str) -> tuple[list[EnToken], list[dict[str, Any]]]:
        tokens: list[EnToken] = []
        errors: list[dict[str, Any]] = []
        pattern = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*|\d+|[.?!,;:]|\S")

        for m in pattern.finditer(text):
            surf = m.group(0)
            col = m.start() + 1
            low = surf.lower()

            if surf in ".?!,;:":
                pmap = {".": "DOT", "?": "QMARK", "!": "BANG", ",": "COMMA", ";": "SEMI", ":": "COLON"}
                tokens.append(EnToken(surf, low, pmap[surf], surf, 1, col))
                continue

            if low in CONTRACTIONS:
                words = list(CONTRACTIONS[low])
            else:
                words = [low]

            for w in words:
                tok = self._classify_word(surf if len(words) == 1 else w, w, col)
                if tok is None:
                    if not w[0].isalnum():
                        errors.append(
                            {
                                "stage": "LEXICAL",
                                "code": "EN-LEX-CHAR",
                                "lexeme": surf,
                                "message": f"Invalid character '{surf}' in English input.",
                                "line": 1,
                                "column": col,
                                "suggestions": [],
                            }
                        )
                    else:
                        sugg = self._suggest_english(w)
                        hint = f" Did you mean: {', '.join(repr(s) for s in sugg)}?" if sugg else ""
                        errors.append(
                            {
                                "stage": "LEXICAL",
                                "code": "EN-LEX-UNKN",
                                "lexeme": surf,
                                "message": f"Unknown English word '{surf}' outside supported Limbum lexicon.{hint}",
                                "line": 1,
                                "column": col,
                                "suggestions": sugg,
                            }
                        )
                else:
                    tokens.append(tok)

        return tokens, errors

    def _classify_word(self, surf: str, low: str, col: int) -> EnToken | None:
        if low == "not":
            return EnToken(surf, low, "NOT", "ka", 1, col)
        if low == "very":
            return EnToken(surf, low, "DEG", "ngáŋ", 1, col)
        if low == "thank":
            return EnToken(surf, low, "THANK_PART", "bɛ̀rɛ̀", 1, col)
        if low in EN_GREETINGS_SINGLE:
            return EnToken(surf, low, "GREET", EN_GREETINGS_SINGLE[low], 1, col)
        if low in EN_AUX:
            return EnToken(surf, low, "AUX", EN_AUX[low], 1, col, {"aux": EN_AUX[low]})
        if low in EN_WH:
            lim, wh_k = EN_WH[low]
            return EnToken(surf, low, wh_k, lim, 1, col)
        if low in EN_CONJUNCTIONS:
            return EnToken(surf, low, "CONJ", EN_CONJUNCTIONS[low], 1, col)
        if low in EN_PRONOUNS:
            lim, pers, num, case = EN_PRONOUNS[low]
            return EnToken(surf, low, "PRON", lim, 1, col, {"person": pers, "number": num, "case": case})
        if low in EN_POSSESSIVES:
            return EnToken(surf, low, "POSS", EN_POSSESSIVES[low], 1, col)
        if low in EN_DETERMINERS:
            lim, dnum = EN_DETERMINERS[low]
            return EnToken(surf, low, "DET", lim, 1, col, {"number": dnum})
        if low in EN_NUMERALS or low.isdigit():
            if low in EN_NUMERALS:
                lim, nnum = EN_NUMERALS[low]
            else:
                lim, nnum = low, ("SG" if int(low) == 1 else "PL")
            return EnToken(surf, low, "NUM", lim, 1, col, {"number": nnum})
        if low in EN_PROPER_NOUNS:
            return EnToken(surf, low, "PROP_NOUN", EN_PROPER_NOUNS[low], 1, col, {"number": "SG"})
        if low in EN_ADVERBS:
            lim, t = EN_ADVERBS[low]
            return EnToken(surf, low, "ADV", lim, 1, col, {"tense": t})
        if low in EN_PREPOSITIONS:
            return EnToken(surf, low, "PREP", EN_PREPOSITIONS[low], 1, col)
        # Note: words like 'work' or 'water' can be NOUN or VERB — mark homograph capability in attrs
        if low in EN_NOUN_MAP:
            lim_n, nnum = EN_NOUN_MAP[low]
            attrs = {"number": nnum}
            if low in EN_VERBS:
                attrs["also_verb_lim"] = EN_VERBS[low][0]
                attrs["also_verb_infl"] = EN_VERBS[low][1]
            return EnToken(surf, low, "NOUN", lim_n, 1, col, attrs)
        if low in EN_ADJECTIVES:
            return EnToken(surf, low, "ADJ", EN_ADJECTIVES[low], 1, col)
        if low in EN_VERBS:
            lim_v, infl = EN_VERBS[low]
            return EnToken(surf, low, "VERB", lim_v, 1, col, {"infl": infl})
        return None

    def compile_english(self, english_text: str, limbum_verifier: Any = None) -> dict[str, Any]:
        t0 = time.perf_counter()
        raw = english_text.strip()
        if not raw:
            return self._error_response(
                english_text,
                "SYNTACTIC",
                [],
                [{"stage": "SYNTACTIC", "code": "EN-EMPTY", "message": "Enter an English word, phrase, or sentence.", "line": 1, "column": 1}],
                [],
                None,
                t0,
            )

        toks, lex_errs = self.tokenize_english(raw)
        if lex_errs:
            return self._error_response(english_text, "LEXICAL", toks, [], [], None, t0, lex_errs=lex_errs)

        # Separate trailing end punctuation
        end_punct = "."
        content = [t for t in toks if t.kind != "COMMA"]
        if content and content[-1].kind in ("DOT", "QMARK", "BANG"):
            end_punct = content[-1].surface
            content = content[:-1]

        if not content:
            return self._error_response(
                english_text,
                "SYNTACTIC",
                toks,
                [{"stage": "SYNTACTIC", "code": "EN-EMPTY", "message": "No words found to compile.", "line": 1, "column": 1}],
                [],
                None,
                t0,
            )

        rules_applied: list[str] = []
        sem_errs: list[dict[str, Any]] = []
        syn_errs: list[dict[str, Any]] = []

        # 1. Check greetings & standalone courtesy phrases ("good morning", "thank you", "hello", "welcome")
        lows = [t.low for t in content]
        if lows in (["good", "morning"], ["good", "evening"], ["thank", "you"]) or (
            len(content) == 1 and content[0].kind == "GREET"
        ):
            if lows == ["good", "morning"]:
                lim_out = "À yɛ̄ɛ̄ njɛ́p!"
            elif lows == ["good", "evening"]:
                lim_out = "À yɛ̄ɛ̄ ŋgvʉ̀r!"
            elif lows == ["thank", "you"]:
                lim_out = "Bɛ̀rɛ̀!"
            else:
                lim_out = content[0].limbum
            tree = EnTreeNode(
                "Greeting",
                sub="Courtesy Formula",
                children=[EnTreeNode(f"{t.kind}: '{t.surface}'", sub=f"→ {t.limbum}", is_leaf=True) for t in content],
            )
            return self._finalize_success(english_text, toks, lim_out, tree, ["Greeting Formula Mapping"], {"type": "GreetingIR", "english": raw}, limbum_verifier, t0)

        # 2. Check standalone single word or standalone phrase (NP, AdjP, PP) if no finite verb/aux is present
        has_verbal = any(
            t.kind in ("VERB", "AUX") or (t.kind == "NOUN" and "also_verb_lim" in t.attrs and idx > 0 and content[idx - 1].kind in ("PRON", "AUX", "NOT"))
            for idx, t in enumerate(content)
        )
        if not has_verbal:
            phrase_lim, phrase_tree = self._try_standalone_phrase(content, rules_applied, sem_errs, syn_errs)
            if sem_errs:
                return self._error_response(english_text, "SEMANTIC", toks, [], sem_errs, phrase_tree, t0)
            if syn_errs or not phrase_lim or phrase_tree is None:
                return self._error_response(english_text, "SYNTACTIC", toks, syn_errs or [{"stage": "SYNTACTIC", "code": "EN-SYN", "message": "Could not parse English phrase.", "line": 1, "column": 1}], [], phrase_tree, t0)
            return self._finalize_success(
                english_text, toks, phrase_lim, phrase_tree, rules_applied, {"type": "PhraseIR", "limbum": phrase_lim}, limbum_verifier, t0, is_phrase=True
            )

        # 3. Split compound clauses on CONJ ('and' -> 'kàà', 'but' -> 'àmà', 'because' -> 'ndǔ')
        clause_slices: list[tuple[str | None, list[EnToken]]] = []
        cur_slice: list[EnToken] = []
        pending_conj: str | None = None
        for tok in content:
            if tok.kind == "CONJ":
                if not cur_slice:
                    syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": f"Unexpected leading conjunction '{tok.surface}'.", "line": 1, "column": tok.column})
                    return self._error_response(english_text, "SYNTACTIC", toks, syn_errs, [], None, t0)
                clause_slices.append((pending_conj, cur_slice))
                pending_conj = tok.limbum
                cur_slice = []
            else:
                cur_slice.append(tok)
        if not cur_slice:
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": "Missing clause after conjunction.", "line": 1, "column": 1})
            return self._error_response(english_text, "SYNTACTIC", toks, syn_errs, [], None, t0)
        clause_slices.append((pending_conj, cur_slice))

        limbum_clauses: list[str] = []
        clause_nodes: list[EnTreeNode] = []
        clause_irs: list[dict[str, Any]] = []
        is_question = end_punct == "?"
        is_imperative = False

        for conj_lim, c_toks in clause_slices:
            c_res = self._compile_single_clause(c_toks, rules_applied, sem_errs, syn_errs)
            if c_res is None:
                return self._error_response(
                    english_text,
                    "SEMANTIC" if sem_errs else "SYNTACTIC",
                    toks,
                    syn_errs,
                    sem_errs,
                    EnTreeNode("Utterance (Error)", children=clause_nodes) if clause_nodes else None,
                    t0,
                )
            c_lim, c_node, c_ir, c_is_q, c_is_imp = c_res
            is_question = is_question or c_is_q
            is_imperative = is_imperative or c_is_imp
            if conj_lim:
                limbum_clauses.append(f"{conj_lim} {c_lim}")
                clause_nodes.append(EnTreeNode(f"CONJ: '{conj_lim}'", is_leaf=True))
                rules_applied.append(f"Clause Coordination ('{conj_lim}')")
            else:
                limbum_clauses.append(c_lim)
            clause_nodes.append(c_node)
            clause_irs.append(c_ir)

        root_node = (
            clause_nodes[0]
            if len(clause_nodes) == 1
            else EnTreeNode("CompoundSentence", sub=f"{len(clause_irs)} Clauses", children=clause_nodes)
        )

        if sem_errs:
            return self._error_response(english_text, "SEMANTIC", toks, [], sem_errs, root_node, t0)
        if syn_errs:
            return self._error_response(english_text, "SYNTACTIC", toks, syn_errs, [], root_node, t0)

        final_punct = "?" if is_question else ("!" if (is_imperative or end_punct == "!") else ".")
        body = " ".join(limbum_clauses).strip()
        if body:
            body = body[0].upper() + body[1:]
        final_limbum = f"{body}{final_punct}"

        return self._finalize_success(
            english_text,
            toks,
            final_limbum,
            root_node,
            list(dict.fromkeys(rules_applied)),
            {"type": "EnglishToLimbumIR", "clauses": clause_irs},
            limbum_verifier,
            t0,
        )

    def _try_standalone_phrase(
        self,
        toks: list[EnToken],
        rules: list[str],
        sem_errs: list[dict[str, Any]],
        syn_errs: list[dict[str, Any]],
    ) -> tuple[str, EnTreeNode | None]:
        # Single word
        if len(toks) == 1:
            t = toks[0]
            out = t.limbum or "Ø"
            out = out[0].upper() + out[1:] if out else out
            node = EnTreeNode("SingleWord", sub=t.kind, children=[EnTreeNode(f"{t.kind}: '{t.surface}'", sub=f"→ {out}", is_leaf=True)])
            return out, node

        # Prepositional phrase ("in the market")
        if toks[0].kind == "PREP":
            np_lim, np_node, _, _, end_i = self._parse_en_np(toks, 1, rules, sem_errs, syn_errs)
            if end_i == len(toks) and np_lim:
                out = f"{toks[0].limbum.capitalize()} {np_lim}"
                return out, EnTreeNode("PrepPhrase", sub=f"→ {out}", children=[EnTreeNode(f"PREP: '{toks[0].surface}'", sub=toks[0].limbum, is_leaf=True), np_node])

        # Intensified adjective ("very big")
        if len(toks) == 2 and toks[0].kind == "DEG" and toks[1].kind == "ADJ":
            out = f"{toks[1].limbum.capitalize()} ngáŋ"
            rules.append("Rule L1: Post-Adjectival Intensifier ('ngáŋ')")
            return out, EnTreeNode("AdjPhrase", sub=f"→ {out}", children=[EnTreeNode(f"ADJ: '{toks[1].surface}'", is_leaf=True), EnTreeNode("DEG: 'very' → ngáŋ", is_leaf=True)])

        # Standalone Noun Phrase ("the two good children")
        np_lim, np_node, _, _, end_i = self._parse_en_np(toks, 0, rules, sem_errs, syn_errs)
        if end_i == len(toks) and np_lim:
            out = np_lim[0].upper() + np_lim[1:]
            return out, np_node

        syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": f"Incomplete or unrecognized English phrase around '{toks[min(end_i, len(toks)-1)].surface}'.", "line": 1, "column": 1})
        return "", np_node

    def _compile_single_clause(
        self,
        toks: list[EnToken],
        rules: list[str],
        sem_errs: list[dict[str, Any]],
        syn_errs: list[dict[str, Any]],
    ) -> tuple[str, EnTreeNode, dict[str, Any], bool, bool] | None:
        i = 0
        n = len(toks)

        # Case A: Prohibitive ("Do not drink the bad water!") or Positive Imperative ("Read your book!")
        if toks[0].low == "do" and n >= 3 and toks[1].kind == "NOT" and (toks[2].kind == "VERB" or "also_verb_lim" in toks[2].attrs):
            v_lim = toks[2].limbum if toks[2].kind == "VERB" else toks[2].attrs["also_verb_lim"]
            vp_lim, vp_children, _ = self._parse_post_verb(toks, 3, v_lim, "IMPERATIVE", rules, sem_errs, syn_errs)
            if syn_errs:
                return None
            rules.append("Rule L5: Bipartite Prohibitive Frame ('Fa ... ka!')")
            lim = " ".join(p for p in ("fa", v_lim, vp_lim, "ka") if p)
            node = EnTreeNode("Imperative (NEG)", sub="Fa ... ka!", children=[EnTreeNode(f"VERB: '{toks[2].surface}'", sub=f"→ {v_lim}", is_leaf=True), *vp_children])
            return lim, node, {"type": "Prohibitive", "limbum": lim}, False, True

        if toks[0].kind == "VERB" and toks[0].attrs.get("infl") == "BASE":
            v_lim = toks[0].limbum
            vp_lim, vp_children, _ = self._parse_post_verb(toks, 1, v_lim, "IMPERATIVE", rules, sem_errs, syn_errs)
            if syn_errs:
                return None
            lim = " ".join(p for p in (v_lim, vp_lim) if p)
            node = EnTreeNode("Imperative (POS)", sub="Command", children=[EnTreeNode(f"VERB: '{toks[0].surface}'", sub=f"→ {v_lim}", is_leaf=True), *vp_children])
            return lim, node, {"type": "Imperative", "limbum": lim}, False, True

        # Case B: Leading Wh-word or Polar Auxiliary Inversion!
        fronted_wh_obj = ""
        fronted_wh_adv = ""
        polar_q = False
        aux_tense = ""

        if toks[i].kind in ("WH_OBJ", "WH_ADV"):
            if toks[i].kind == "WH_OBJ":
                fronted_wh_obj = toks[i].limbum
            else:
                fronted_wh_adv = toks[i].limbum
            rules.append(f"Rule L5: In-Situ Wh-Placement ('{toks[i].limbum}')")
            i += 1
            if i < n and toks[i].kind == "AUX":
                aux_tense = self._aux_to_tense(toks[i].attrs["aux"])
                i += 1
            else:
                syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN-Q", "message": "Expected auxiliary ('did', 'do', 'does', 'will', 'is', 'are') after Wh-word.", "line": 1, "column": toks[0].column})
                return None
        elif toks[i].kind == "WH_SUBJ":
            # "Who brought ten pens?" -> Wh-subject stays in subject position!
            pass
        elif toks[i].kind == "AUX":
            polar_q = True
            first_aux = toks[i].attrs["aux"]
            aux_tense = self._aux_to_tense(first_aux)
            rules.append("Rule L5: Clause-Final Polar Question Particle ('à?')")
            i += 1

        # Parse Subject
        if i >= n:
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": "Missing subject in English clause.", "line": 1, "column": 1})
            return None

        subj_lim, subj_node, subj_is_pron, subj_num, subj_anim, i = self._parse_subject(toks, i, rules, sem_errs, syn_errs)
        if not subj_lim:
            return None

        # Determine Subject Marker ('à' SG, 'yí' PL, or '' for personal pronouns!)
        if subj_is_pron:
            sm = ""
            rules.append("Rule L2: Pronoun Anti-Agreement (Ø Subject Marker)")
        else:
            sm = "yí" if subj_num == "PL" else "à"
            rules.append(f"Rule L2: Pre-Verbal Subject Marker ('{sm}', 3{subj_num})")

        # Parse Auxiliary / Negation / Copula / Main Verb
        polarity = "POS"
        tense = aux_tense or "PRES"

        # Polar copula question like "Is the house big?" -> first token was BE_* and there is no main verb!
        if polar_q and toks[0].attrs.get("aux", "").startswith("BE_"):
            if i < n and toks[i].kind == "NOT":
                polarity = "NEG"
                i += 1
            if i < n and not (toks[i].kind == "VERB" and toks[i].attrs.get("infl") == "PROG"):
                return self._finish_copula(toks, i, subj_lim, subj_node, sm, tense, polarity, True, subj_anim, rules, sem_errs, syn_errs)
            tense = "PROG"

        if i < n and toks[i].kind == "AUX":
            ax = toks[i].attrs["aux"]
            i += 1
            if i < n and toks[i].kind == "NOT":
                polarity = "NEG"
                i += 1
            # Check "am/is/are going to <verb>" near-future!
            if ax.startswith("BE_") and i + 2 < n and toks[i].low == "going" and toks[i + 1].low == "to" and (toks[i + 2].kind == "VERB" or "also_verb_lim" in toks[i + 2].attrs):
                tense = "NEAR_FUT"
                i += 2
            elif ax.startswith("BE_") and i < n and toks[i].kind == "VERB" and toks[i].attrs.get("infl") == "PROG":
                tense = "PROG"
            elif ax.startswith("BE_"):
                c_tense = "PST" if "PST" in ax else "PRES"
                return self._finish_copula(toks, i, subj_lim, subj_node, sm, c_tense, polarity, polar_q, subj_anim, rules, sem_errs, syn_errs)
            else:
                tense = self._aux_to_tense(ax)
        elif i < n and toks[i].kind == "NOT":
            polarity = "NEG"
            i += 1

        if i >= n:
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": "Missing main verb in English clause.", "line": 1, "column": toks[-1].column})
            return None

        # Main Verb (or noun-verb homograph like 'work' or 'water')
        v_tok = toks[i]
        if v_tok.kind == "VERB":
            v_lim = v_tok.limbum
            infl = v_tok.attrs.get("infl", "BASE")
        elif v_tok.kind == "NOUN" and "also_verb_lim" in v_tok.attrs:
            v_lim = v_tok.attrs["also_verb_lim"]
            infl = v_tok.attrs["also_verb_infl"]
        else:
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": f"Expected verb, found '{v_tok.surface}' ({v_tok.kind}).", "line": 1, "column": v_tok.column})
            return None
        i += 1

        if not aux_tense and tense == "PRES":
            if infl == "PST":
                tense = "PST"
            elif infl == "PROG":
                tense = "PROG"

        tam_map = {"PST": "mú", "NEAR_PST": "bā", "PROG": "cí", "NEAR_FUT": "bí", "FUT": "bē", "PRES": ""}
        tam = tam_map.get(tense, "")
        if tam:
            rules.append(f"Rule L3: Pre-Verbal TAM Particle ('{tam}' = {tense})")

        vp_lim, vp_children, adv_tense = self._parse_post_verb(
            toks, i, v_lim, tense, rules, sem_errs, syn_errs, fronted_wh_obj=fronted_wh_obj, fronted_wh_adv=fronted_wh_adv
        )

        end_part = ""
        if polarity == "NEG":
            end_part = "ka"
            rules.append("Rule L5: Clause-Final Negation ('ka')")
        elif polar_q:
            end_part = "à"

        is_q = polar_q or bool(fronted_wh_obj) or bool(fronted_wh_adv) or subj_lim == "ndá"
        lim_clause = " ".join(p for p in (subj_lim, sm, tam, v_lim, vp_lim, end_part) if p)

        vp_node = EnTreeNode(
            "VerbPhrase",
            sub=f"TAM={tam or 'Ø'}, pol={polarity}",
            children=[EnTreeNode(f"VERB: '{v_tok.surface}'", sub=f"→ {v_lim}", is_leaf=True), *vp_children],
        )
        c_node = EnTreeNode("Clause", sub="QUESTION" if is_q else "DECLARATIVE", children=[subj_node, vp_node])
        return lim_clause, c_node, {"type": "Clause", "limbum": lim_clause, "tense": tense}, is_q, False

    def _finish_copula(
        self,
        toks: list[EnToken],
        i: int,
        subj_lim: str,
        subj_node: EnTreeNode,
        sm: str,
        tense: str,
        polarity: str,
        polar_q: bool,
        subj_anim: str,
        rules: list[str],
        sem_errs: list[dict[str, Any]],
        syn_errs: list[dict[str, Any]],
    ) -> tuple[str, EnTreeNode, dict[str, Any], bool, bool] | None:
        n = len(toks)
        if i >= n:
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN", "message": "Missing complement after 'be'.", "line": 1, "column": toks[-1].column})
            return None

        tam = "mú" if tense == "PST" else ""
        # Locative copula: "is in the market" -> 'cī mbe ntàh fɔ̀'
        if toks[i].kind == "PREP":
            prep_tok = toks[i]
            np_lim, np_node, _, _, i = self._parse_en_np(toks, i + 1, rules, sem_errs, syn_errs)
            adv_lim = ""
            if i < n and toks[i].kind == "ADV":
                adv_lim = toks[i].limbum
                i += 1
            end_part = "ka" if polarity == "NEG" else ("à" if polar_q else "")
            lim = " ".join(p for p in (subj_lim, sm, tam, "cī", prep_tok.limbum, np_lim, adv_lim, end_part) if p)
            node = EnTreeNode("LocativeClause", sub="cī + mbe", children=[subj_node, np_node])
            return lim, node, {"type": "LocativeCopula", "limbum": lim}, polar_q, False

        # Attributive adjective complement ("is [very] big")
        has_deg = False
        if toks[i].kind == "DEG":
            has_deg = True
            i += 1
        if i < n and toks[i].kind == "ADJ":
            a_tok = toks[i]
            i += 1
            a_ent = self.symbol_table.lookup(a_tok.limbum)
            if a_ent and a_ent.animacy == "HUM" and subj_anim != "HUM":
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-ADJ-CLASS", "message": f"Adjective '{a_tok.surface}' requires [+HUM] subject.", "line": 1, "column": a_tok.column})
            elif a_ent and a_ent.animacy == "ANIM" and subj_anim == "INAN":
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-ADJ-CLASS", "message": f"Adjective '{a_tok.surface}' ('{a_tok.limbum}') cannot describe an inanimate subject.", "line": 1, "column": a_tok.column})
            deg_str = "ngáŋ" if has_deg else ""
            end_part = "ka" if polarity == "NEG" else ("à" if polar_q else "")
            lim = " ".join(p for p in (subj_lim, sm, "bá", a_tok.limbum, deg_str, end_part) if p)
            a_node = EnTreeNode(f"ADJ: '{a_tok.surface}'", sub=f"→ {a_tok.limbum} {deg_str}".strip(), error="SEM-ADJ-CLASS" if sem_errs else "", is_leaf=True)
            node = EnTreeNode("CopulaClause", sub="bá (COP)", children=[subj_node, a_node])
            return lim, node, {"type": "AdjCopula", "limbum": lim}, polar_q, False

        # Nominal copula ("My father is a teacher.")
        np_lim, np_node, _, _, i = self._parse_en_np(toks, i, rules, sem_errs, syn_errs)
        if not np_lim:
            return None
        end_part = "ka" if polarity == "NEG" else ("à" if polar_q else "")
        lim = " ".join(p for p in (subj_lim, sm, "bá", np_lim, end_part) if p)
        node = EnTreeNode("CopulaClause", sub="bá (COP)", children=[subj_node, np_node])
        return lim, node, {"type": "NominalCopula", "limbum": lim}, polar_q, False

    def _parse_subject(
        self,
        toks: list[EnToken],
        i: int,
        rules: list[str],
        sem_errs: list[dict[str, Any]],
        syn_errs: list[dict[str, Any]],
    ) -> tuple[str, EnTreeNode, bool, str, str, int]:
        tok = toks[i]
        if tok.kind == "WH_SUBJ":
            return "ndá", EnTreeNode("Subject: 'who'", sub="→ ndá (WH_SUBJ)", is_leaf=True), False, "SG", "HUM", i + 1
        if tok.kind == "PRON" and not (tok.low == "her" and i + 1 < len(toks) and toks[i + 1].kind in ("NOUN", "ADJ", "NUM")):
            if tok.attrs.get("case") == "ACC":
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-PRON-CASE", "message": f"Accusative pronoun '{tok.surface}' cannot stand in subject position.", "line": 1, "column": tok.column})
            return (
                tok.limbum,
                EnTreeNode(f"Subject: '{tok.surface}'", sub=f"→ {tok.limbum} ({tok.attrs['person']}{tok.attrs['number']})", error="SEM-PRON-CASE" if sem_errs else "", is_leaf=True),
                True,
                tok.attrs["number"],
                "HUM",
                i + 1,
            )

        np_lim, np_node, eff_num, anim, nxt_i = self._parse_en_np(toks, i, rules, sem_errs, syn_errs)
        return np_lim, np_node, False, eff_num, anim, nxt_i

    def _parse_post_verb(
        self,
        toks: list[EnToken],
        i: int,
        v_lim: str,
        clause_tense: str,
        rules: list[str],
        sem_errs: list[dict[str, Any]],
        syn_errs: list[dict[str, Any]],
        fronted_wh_obj: str = "",
        fronted_wh_adv: str = "",
    ) -> tuple[str, list[EnTreeNode], str]:
        n = len(toks)
        children: list[EnTreeNode] = []
        parts: list[str] = []
        has_obj = bool(fronted_wh_obj)
        has_inf = False
        adv_tense = ""

        # Infinitive complement: "to eat [hot fufu]" -> 'nà zhē ...'
        if i + 1 < n and toks[i].low == "to" and (toks[i + 1].kind == "VERB" or "also_verb_lim" in toks[i + 1].attrs):
            inf_v_tok = toks[i + 1]
            inf_v_lim = inf_v_tok.limbum if inf_v_tok.kind == "VERB" else inf_v_tok.attrs["also_verb_lim"]
            i += 2
            has_inf = True
            rules.append("Rule L4: Infinitive Complementizer ('nà + VERB')")
            inf_obj_lim = ""
            inf_children = [EnTreeNode(f"INF_V: '{inf_v_tok.surface}'", sub=f"→ nà {inf_v_lim}", is_leaf=True)]
            if i < n and toks[i].kind in ("DET", "POSS", "NUM", "ADJ", "NOUN", "PROP_NOUN", "PRON"):
                if toks[i].kind == "PRON" and not (toks[i].low == "her" and i + 1 < n and toks[i + 1].kind in ("NOUN", "ADJ", "NUM")):
                    inf_obj_lim = toks[i].limbum
                    inf_children.append(EnTreeNode(f"OBJ: '{toks[i].surface}'", sub=f"→ {inf_obj_lim}", is_leaf=True))
                    i += 1
                else:
                    inf_obj_lim, np_node, _, _, i = self._parse_en_np(toks, i, rules, sem_errs, syn_errs)
                    inf_children.append(np_node)
            parts.append(" ".join(p for p in ("nà", inf_v_lim, inf_obj_lim) if p))
            children.append(EnTreeNode("InfinitiveClause", sub="nà + VP", children=inf_children))
        elif i < n and toks[i].kind in ("DET", "POSS", "NUM", "ADJ", "DEG", "NOUN", "PROP_NOUN", "PRON"):
            # Direct Object
            has_obj = True
            if toks[i].kind == "PRON" and not (toks[i].low == "her" and i + 1 < n and toks[i + 1].kind in ("NOUN", "ADJ", "NUM")):
                p_tok = toks[i]
                parts.append(p_tok.limbum)
                children.append(EnTreeNode(f"Object: '{p_tok.surface}'", sub=f"→ {p_tok.limbum}", is_leaf=True))
                i += 1
            else:
                obj_lim, obj_node, _, _, i = self._parse_en_np(toks, i, rules, sem_errs, syn_errs)
                if obj_lim:
                    parts.append(obj_lim)
                    children.append(obj_node)

        if fronted_wh_obj:
            parts.append(fronted_wh_obj)
            children.append(EnTreeNode("WhObject (in-situ)", sub=f"→ {fronted_wh_obj}", is_leaf=True))

        # Check verb transitivity against Limbum lexicon entry
        v_ent = self.symbol_table.lookup(v_lim)
        if v_ent:
            if v_ent.transitivity == "INTRANS" and has_obj:
                msg = f"Intransitive verb '{v_ent.english}' ('{v_lim}') cannot take a direct object."
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-TRANS", "message": msg, "line": 1, "column": 1})
                if children:
                    children[0].error = "SEM-TRANS"
            elif v_ent.transitivity == "TRANS" and not has_obj and not has_inf:
                msg = f"Strictly transitive verb '{v_ent.english}' ('{v_lim}') requires a direct object."
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-TRANS", "message": msg, "line": 1, "column": 1})

        # Prepositional phrase ("at the market", "to Nkambe", "with my friend")
        if i < n and toks[i].kind == "PREP":
            p_tok = toks[i]
            i += 1
            if i >= n:
                syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN-PP", "message": f"Missing noun phrase after preposition '{p_tok.surface}'.", "line": 1, "column": p_tok.column})
                return "", children, ""
            if toks[i].kind == "PRON" and not (toks[i].low == "her" and i + 1 < n and toks[i + 1].kind in ("NOUN", "ADJ", "NUM")):
                pr_tok = toks[i]
                i += 1
                pp_str = f"{p_tok.limbum} {pr_tok.limbum}"
                parts.append(pp_str)
                children.append(EnTreeNode(f"PrepPhrase ('{p_tok.surface}')", sub=f"→ {pp_str}", is_leaf=True))
            else:
                pp_np, pp_node, _, _, i = self._parse_en_np(toks, i, rules, sem_errs, syn_errs)
                pp_str = f"{p_tok.limbum} {pp_np}"
                parts.append(pp_str)
                children.append(EnTreeNode(f"PrepPhrase ('{p_tok.surface}')", sub=f"→ {p_tok.limbum}", children=[pp_node]))

        # Temporal / Locative Adverb ("yesterday", "tomorrow", "now", "here", "there")
        if i < n and toks[i].kind == "ADV":
            adv_tok = toks[i]
            adv_tense = adv_tok.attrs.get("tense", "")
            i += 1
            err_tag = ""
            if (clause_tense in ("PST", "NEAR_PST") and adv_tense in ("FUT", "PRES")) or (
                clause_tense in ("FUT", "NEAR_FUT") and adv_tense == "PST"
            ) or (clause_tense == "PROG" and adv_tense in ("PST", "FUT")):
                msg = f"Tense consistency error: {clause_tense} verb conflicts with temporal adverb '{adv_tok.surface}' ('{adv_tok.limbum}', {adv_tense})."
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-TENSE-ADV", "message": msg, "line": 1, "column": adv_tok.column})
                err_tag = "SEM-TENSE-ADV"
            parts.append(adv_tok.limbum)
            children.append(EnTreeNode(f"ADV: '{adv_tok.surface}'", sub=f"→ {adv_tok.limbum}", error=err_tag, is_leaf=True))

        if fronted_wh_adv:
            parts.append(fronted_wh_adv)
            children.append(EnTreeNode("WhAdverb (in-situ)", sub=f"→ {fronted_wh_adv}", is_leaf=True))

        if i < n:
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN-TRAIL", "message": f"Unexpected token '{toks[i].surface}' in verb phrase.", "line": 1, "column": toks[i].column})

        return " ".join(p for p in parts if p), children, adv_tense

    def _parse_en_np(
        self,
        toks: list[EnToken],
        i: int,
        rules: list[str],
        sem_errs: list[dict[str, Any]],
        syn_errs: list[dict[str, Any]],
    ) -> tuple[str, EnTreeNode, str, str, int]:
        """Parse English pre-nominal NP [Det? Poss? Num? (Deg? Adj)* Noun] and emit post-nominal Limbum!"""
        n = len(toks)
        if i < n and toks[i].kind == "PROP_NOUN":
            t = toks[i]
            ent = self.symbol_table.lookup(t.limbum)
            anim = ent.animacy if ent else "HUM"
            return (
                t.limbum,
                EnTreeNode(f"NP: '{t.surface}'", sub=f"→ {t.limbum}", is_leaf=True),
                "SG",
                anim,
                i + 1,
            )

        det_lim = ""
        det_num = "ANY"
        poss_lim = ""
        num_lim = ""
        num_req = ""
        adjs: list[tuple[EnToken, bool]] = []

        if i < n and toks[i].kind == "DET":
            det_lim = toks[i].limbum
            det_num = toks[i].attrs.get("number", "ANY")
            i += 1

        if i < n and (toks[i].kind == "POSS" or toks[i].low == "her"):
            poss_lim = EN_POSSESSIVES[toks[i].low]
            i += 1

        if i < n and toks[i].kind == "NUM":
            num_lim = toks[i].limbum
            num_req = toks[i].attrs.get("number", "PL")
            i += 1

        while i < n and toks[i].kind in ("DEG", "ADJ"):
            has_deg = False
            if toks[i].kind == "DEG":
                has_deg = True
                i += 1
            if i < n and toks[i].kind == "ADJ":
                adjs.append((toks[i], has_deg))
                i += 1
            else:
                break

        if i >= n or toks[i].kind != "NOUN":
            found = toks[i].surface if i < n else "end of input"
            col = toks[i].column if i < n else 1
            syn_errs.append({"stage": "SYNTACTIC", "code": "EN-SYN-NP", "message": f"Expected head noun in English noun phrase, found '{found}'.", "line": 1, "column": col})
            return "", EnTreeNode("NP (Error)", error="EN-SYN-NP", is_leaf=True), "SG", "INAN", i

        n_tok = toks[i]
        i += 1
        surf_num = n_tok.attrs.get("number", "SG")
        n_lim = n_tok.limbum
        n_ent = self.symbol_table.lookup(n_lim)
        n_class = n_ent.noun_class if n_ent else "9/10"
        n_anim = n_ent.animacy if n_ent else "INAN"

        # Check English number agreement ("*two child", "*one cars", "*these child")
        np_err = ""
        if num_req and num_req != surf_num:
            msg = f"Number agreement error in Noun Phrase: numeral '{num_lim}' ({num_req}) disagrees with noun '{n_tok.surface}' ({surf_num})."
            sem_errs.append({"stage": "SEMANTIC", "code": "SEM-NUM-CLASS", "message": msg, "line": 1, "column": n_tok.column})
            np_err = "SEM-NUM-CLASS"
        elif det_num in ("SG", "PL") and det_num != surf_num:
            msg = f"Determiner-noun number error: '{det_num}' determiner disagrees with '{n_tok.surface}' ({surf_num})."
            sem_errs.append({"stage": "SEMANTIC", "code": "SEM-DET-NUM", "message": msg, "line": 1, "column": n_tok.column})
            np_err = "SEM-DET-NUM"

        adj_strs: list[str] = []
        for a_tok, has_d in adjs:
            a_ent = self.symbol_table.lookup(a_tok.limbum)
            if a_ent and ((a_ent.animacy == "HUM" and n_anim != "HUM") or (a_ent.animacy == "ANIM" and n_anim == "INAN")):
                sem_errs.append({"stage": "SEMANTIC", "code": "SEM-ADJ-CLASS", "message": f"Adjective '{a_tok.surface}' ('{a_tok.limbum}') is incompatible with inanimate noun '{n_tok.surface}'.", "line": 1, "column": a_tok.column})
                np_err = "SEM-ADJ-CLASS"
            adj_strs.append(f"{a_tok.limbum} ngáŋ" if has_d else a_tok.limbum)

        eff_num = num_req or surf_num

        # Rule L1: Mirror flip English pre-nominal [Det Poss Num Adj Noun] -> Limbum [Noun Poss Adj Num Det]
        if poss_lim or adj_strs or num_lim or det_lim:
            rules.append("Rule L1: Post-Nominal NP Flip (Noun + Poss + Adj + Num + Det)")

        lim_np = " ".join(p for p in (n_lim, poss_lim, *adj_strs, num_lim, det_lim) if p)
        np_children = [EnTreeNode(f"NOUN: '{n_tok.surface}'", sub=f"→ {n_lim} (cl.{n_class})", is_leaf=True)]
        if poss_lim:
            np_children.append(EnTreeNode("POSS", sub=f"→ {poss_lim}", is_leaf=True))
        for a_str in adj_strs:
            np_children.append(EnTreeNode("ADJ", sub=f"→ {a_str}", is_leaf=True))
        if num_lim:
            np_children.append(EnTreeNode("NUM", sub=f"→ {num_lim}", error=np_err if np_err == "SEM-NUM-CLASS" else "", is_leaf=True))
        if det_lim:
            np_children.append(EnTreeNode("DET", sub=f"→ {det_lim}", is_leaf=True))

        return lim_np, EnTreeNode("NounPhrase (Flipped)", sub=f"cl.{n_class} · {eff_num}", error=np_err, children=np_children), eff_num, n_anim, i

    def _aux_to_tense(self, aux_code: str) -> str:
        if aux_code == "DO_PST" or "PST" in aux_code:
            return "PST"
        if aux_code == "FUT":
            return "FUT"
        return "PRES"

    def _finalize_success(
        self,
        source_en: str,
        en_tokens: list[EnToken],
        limbum_out: str,
        tree: EnTreeNode,
        rules: list[str],
        ir: dict[str, Any],
        limbum_verifier: Any,
        t0: float,
        is_phrase: bool = False,
    ) -> dict[str, Any]:
        svg = _render_en_tree_svg(tree)
        # Run round-trip check through our CS4110 Limbum LL(1) + Attribute-Grammar Compiler!
        roundtrip_ok = False
        french_out = ""
        gloss_pairs: list[dict[str, str]] = []
        interlinear = ""
        ll1_trace: list[dict[str, str]] = []

        if limbum_verifier is not None:
            if not is_phrase:
                rt = limbum_verifier.compile(limbum_out)
                roundtrip_ok = bool(rt.accepted)
                french_out = rt.french_translation
                gloss_pairs = rt.gloss_pairs
                interlinear = rt.interlinear_gloss
                ll1_trace = rt.ll1_stack_trace
            else:
                lx = limbum_verifier.lexer.tokenize(limbum_out)
                roundtrip_ok = len(lx.errors) == 0
                gloss_pairs = [
                    {
                        "limbum": t.lexeme,
                        "token_class": t.token_class,
                        "gloss": t.entry.gloss if t.entry else "",
                        "english": t.entry.english if t.entry else "",
                        "french": t.entry.french if t.entry else "",
                    }
                    for t in lx.tokens
                    if t.token_class != "EOF"
                ]
                interlinear = " ".join(f"{g['limbum']}[{g['gloss']}]" for g in gloss_pairs)
                french_out = " ".join(g["french"] for g in gloss_pairs if g["french"])

        elapsed = round((time.perf_counter() - t0) * 1000, 3)
        return {
            "direction": "en_to_lmp",
            "source_english": source_en,
            "source_limbum": limbum_out,
            "normalized_limbum": limbum_out,
            "accepted": True,
            "label": "accept",
            "rejection_stage": "",
            "roundtrip_ll1_verified": roundtrip_ok,
            "applied_rules": rules,
            "tokens": [
                {
                    "lexeme": t.surface,
                    "token_class": t.kind,
                    "category": "english_token",
                    "attributes": {"limbum_target": t.limbum, **t.attrs},
                    "line": t.line,
                    "column": t.column,
                    "has_tone": False,
                    "gloss": f"→ {t.limbum}" if t.limbum else "Ø",
                }
                for t in en_tokens
            ],
            "lexical_errors": [],
            "syntax_errors": [],
            "semantic_errors": [],
            "leftmost_derivation": [f"Rule Applied: {r}" for r in rules],
            "ll1_stack_trace": ll1_trace,
            "annotated_parse_tree": {"direction": "en_to_lmp", "rules": rules},
            "annotated_tree_svg": svg,
            "ast_ir": ir,
            "gloss_pairs": gloss_pairs,
            "interlinear_gloss": interlinear,
            "limbum_translation": limbum_out,
            "english_translation": source_en.strip(),
            "french_translation": french_out,
            "timings_ms": {"total_ms": elapsed},
        }

    def _error_response(
        self,
        source_en: str,
        stage: str,
        en_tokens: list[EnToken],
        syn_errs: list[dict[str, Any]],
        sem_errs: list[dict[str, Any]],
        tree: EnTreeNode | None,
        t0: float,
        lex_errs: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        svg = _render_en_tree_svg(tree) if tree else ""
        elapsed = round((time.perf_counter() - t0) * 1000, 3)
        return {
            "direction": "en_to_lmp",
            "source_english": source_en,
            "source_limbum": "",
            "normalized_limbum": "",
            "accepted": False,
            "label": "reject",
            "rejection_stage": stage,
            "roundtrip_ll1_verified": False,
            "applied_rules": [],
            "tokens": [
                {
                    "lexeme": t.surface,
                    "token_class": t.kind,
                    "category": "english_token",
                    "attributes": {"limbum_target": t.limbum, **t.attrs},
                    "line": t.line,
                    "column": t.column,
                    "has_tone": False,
                    "gloss": f"→ {t.limbum}" if t.limbum else "Ø",
                }
                for t in en_tokens
            ],
            "lexical_errors": lex_errs or [],
            "syntax_errors": syn_errs,
            "semantic_errors": sem_errs,
            "leftmost_derivation": [],
            "ll1_stack_trace": [],
            "annotated_parse_tree": {},
            "annotated_tree_svg": svg,
            "ast_ir": {},
            "gloss_pairs": [],
            "interlinear_gloss": "",
            "limbum_translation": "",
            "english_translation": "",
            "french_translation": "",
            "timings_ms": {"total_ms": elapsed},
        }
