"""Part 4.i-iii: Limbum Context-Free Grammar (BNF), Ambiguity Rewrite, Left-Recursion/Factoring, FIRST/FOLLOW & Conflict-Free LL(1) Table."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

EPS = "ε"
EOF_SYM = "EOF"


@dataclass(frozen=True)
class Production:
    index: int
    lhs: str
    rhs: tuple[str, ...]  # empty tuple () represents ε

    def format_bnf(self) -> str:
        rhs_str = " ".join(self.rhs) if self.rhs else EPS
        return f"{self.lhs} -> {rhs_str}"


# =====================================================================
# 1. ORIGINAL REFERENCE BNF & TRANSFORMATIONS (PART 4.i, 4.ii, 4.iii)
# =====================================================================

ORIGINAL_REFERENCE_BNF: list[str] = [
    # Ambiguous multi-clause rule before disambiguation + left-recursion elimination:
    "<CompoundBeforeRewrite> ::= <CompoundBeforeRewrite> CONJ <CompoundBeforeRewrite> | <Clause>",
    # Unambiguous left-recursive BNF before top-down LL(1) elimination:
    "<ClauseSeq_LR>          ::= <ClauseSeq_LR> CONJ <Clause> | <Clause>",
    "<AdjList_LR>            ::= <AdjList_LR> ADJ <DegOpt> | ADJ <DegOpt>",
    # Pre-factored PP / Infinitive rule before left factoring on PREP ('mbe' / 'nà'):
    "<PostObj_Unfactored>    ::= PREP <NP> | PREP PRON | PREP VERB <SimpleObjOpt> | ε",
]

GRAMMAR_TRANSFORMATION_NOTES: dict[str, Any] = {
    "ambiguity_analysis": {
        "ambiguous_rule": "S -> S CONJ S | Clause",
        "witness": "C1 kàà C2 àmà C3",
        "explanation": (
            "With symmetric recursion 'S -> S CONJ S', a 3-clause Limbum sentence 'C1 kàà C2 àmà C3' "
            "admits two distinct leftmost derivations and two parse trees: ((C1 kàà C2) àmà C3) vs "
            "(C1 kàà (C2 àmà C3)). We rewrite it unambiguously as left-associative 'ClauseList -> ClauseList CONJ Clause | Clause'."
        ),
    },
    "left_recursion_elimination": [
        {
            "before": "ClauseList -> ClauseList CONJ Clause | Clause",
            "after": ["CompoundClause -> Clause ConjTail", "ConjTail -> CONJ Clause ConjTail | ε"],
        },
        {
            "before": "AdjSeq -> AdjSeq ADJ DegOpt | ADJ DegOpt",
            "after": ["AdjListOpt -> ADJ DegOpt AdjListOpt | ε"],
        },
    ],
    "left_factoring": [
        {
            "before": "PrepOrInfOpt -> PREP NP | PREP PRON | PREP VERB SimpleObjOpt | ε",
            "conflict": "FIRST(PREP NP) ∩ FIRST(PREP PRON) ∩ FIRST(PREP VERB SimpleObjOpt) = {PREP}",
            "after": [
                "PrepOrInfOpt -> PREP PrepTarget | ε",
                "PrepTarget -> NP | PRON | VERB SimpleObjOpt",
            ],
        }
    ],
}


# =====================================================================
# 2. FINAL CONFLICT-FREE LL(1) GRAMMAR FOR LIMBUM (PART 4.i & 4.iii)
# =====================================================================

RAW_LL1_RULES: list[tuple[str, tuple[str, ...]]] = [
    # Start symbol
    ("Program", ("Utterance",)),
    # Utterance types: Greetings, Imperatives/Prohibitives, Declaratives/Questions/Conjunctions
    ("Utterance", ("Greeting", "EndPunct")),
    ("Utterance", ("Imperative", "EndPunct")),
    ("Utterance", ("CompoundClause", "EndPunct")),
    # Greetings: 'M̀bɔ̀ɔ̀!', 'Bɛ̀rɛ̀!', 'À yɛ̄ɛ̄!', 'À yɛ̄ɛ̄ njɛ́p!'
    ("Greeting", ("GREET", "GreetTail")),
    ("Greeting", ("PART_A", "GREET_YEE", "GreetTail")),
    ("GreetTail", ("NOUN",)),
    ("GreetTail", ()),
    # Positive Imperative ('Tāŋ ŋwàʔ yɔ̀ɔ̀ cɛ́!') & Negative Prohibitive ('Fa nō mdzə̄ bɛbɛp fɔ̀ ka!')
    ("Imperative", ("VERB", "ObjOpt", "PrepOrInfOpt", "AdvOpt")),
    ("Imperative", ("PROHIB", "VERB", "ObjOpt", "PrepOrInfOpt", "AdvOpt", "NEG")),
    # Clauses & Conjunctions ('kàà', 'àmà', 'ndǔ') after left-recursion elimination
    ("CompoundClause", ("Clause", "ConjTail")),
    ("ConjTail", ("CONJ", "Clause", "ConjTail")),
    ("ConjTail", ()),
    # Core Limbum SVO Clause
    ("Clause", ("Subject", "SMOpt", "TAMOpt", "VP", "ClauseParticleOpt")),
    ("Subject", ("NP",)),
    ("Subject", ("PRON",)),
    ("Subject", ("WH_SUBJ",)),
    # Pre-verbal Subject Markers: 'à' (3SG) or 'yí' (3PL) or Ø (for pronouns)
    ("SMOpt", ("PART_A",)),
    ("SMOpt", ("SM_PL",)),
    ("SMOpt", ()),
    # Pre-verbal Tense-Aspect-Mood markers: 'bā', 'mú', 'cí', 'bí', 'bē', or Ø (present/habitual)
    ("TAMOpt", ("TAM",)),
    ("TAMOpt", ()),
    # Verb Phrase: Lexical Verb or Equative/Attributive Copula 'bá'
    ("VP", ("VERB", "ObjOpt", "PrepOrInfOpt", "AdvOpt", "WhAdvOpt")),
    ("VP", ("COP", "Complement", "AdvOpt", "WhAdvOpt")),
    ("Complement", ("ADJ", "DegOpt")),
    ("Complement", ("NP",)),
    ("Complement", ("WH_SUBJ",)),
    ("Complement", ("WH_OBJ",)),
    # Direct Object
    ("ObjOpt", ("NP",)),
    ("ObjOpt", ("PRON",)),
    ("ObjOpt", ("WH_OBJ",)),
    ("ObjOpt", ()),
    # Left-factored Prepositional Phrase ('mbe ntàh fɔ̀', 'nà í') & Infinitive ('nà zhē bàà')
    ("PrepOrInfOpt", ("PREP", "PrepTarget")),
    ("PrepOrInfOpt", ()),
    ("PrepTarget", ("NP",)),
    ("PrepTarget", ("PRON",)),
    ("PrepTarget", ("VERB", "SimpleObjOpt")),
    ("SimpleObjOpt", ("NP",)),
    ("SimpleObjOpt", ("PRON",)),
    ("SimpleObjOpt", ("WH_OBJ",)),
    ("SimpleObjOpt", ()),
    # Temporal/Locative Adverbs, In-Situ Wh-Adverbs & Clause-Final Negation ('ka') / Polar Question ('à')
    ("AdvOpt", ("ADV_TIME",)),
    ("AdvOpt", ("ADV_LOC",)),
    ("AdvOpt", ()),
    ("WhAdvOpt", ("WH_ADV",)),
    ("WhAdvOpt", ()),
    ("ClauseParticleOpt", ("NEG",)),
    ("ClauseParticleOpt", ("PART_A",)),
    ("ClauseParticleOpt", ()),
    # Strictly Head-Initial Post-Nominal Limbum Noun Phrase:
    # Noun + (Possessive) + (Adjective [ngáŋ])* + (Numeral) + (Determiner fɔ̀/cɛ́)
    ("NP", ("PROP_NOUN",)),
    ("NP", ("NOUN", "PossOpt", "AdjListOpt", "NumOpt", "DetOpt")),
    ("PossOpt", ("POSS",)),
    ("PossOpt", ()),
    ("AdjListOpt", ("ADJ", "DegOpt", "AdjListOpt")),
    ("AdjListOpt", ()),
    ("DegOpt", ("DEG",)),
    ("DegOpt", ()),
    ("NumOpt", ("NUM",)),
    ("NumOpt", ()),
    ("DetOpt", ("DET",)),
    ("DetOpt", ()),
    # Sentence-final punctuation (nullable so interactive bare input also parses cleanly)
    ("EndPunct", ("DOT",)),
    ("EndPunct", ("QMARK",)),
    ("EndPunct", ("BANG",)),
    ("EndPunct", ()),
]


class LL1Grammar:
    """Computes FIRST sets, FOLLOW sets, and the Predictive LL(1) Parsing Table."""

    def __init__(self, raw_rules: list[tuple[str, tuple[str, ...]]] | None = None) -> None:
        rules = raw_rules or RAW_LL1_RULES
        self.productions: list[Production] = [
            Production(index=idx + 1, lhs=lhs, rhs=rhs) for idx, (lhs, rhs) in enumerate(rules)
        ]
        self.start_symbol: str = self.productions[0].lhs
        self.nonterminals: list[str] = []
        seen_nt: set[str] = set()
        for p in self.productions:
            if p.lhs not in seen_nt:
                seen_nt.add(p.lhs)
                self.nonterminals.append(p.lhs)
        self.nt_set: frozenset[str] = frozenset(self.nonterminals)

        terms: set[str] = {EOF_SYM}
        for p in self.productions:
            for sym in p.rhs:
                if sym not in self.nt_set:
                    terms.add(sym)
        self.terminals: list[str] = sorted(terms)

        self.first: dict[str, set[str]] = self._compute_first()
        self.follow: dict[str, set[str]] = self._compute_follow()
        self.table, self.conflicts = self._build_ll1_table()

    def is_nonterminal(self, sym: str) -> bool:
        return sym in self.nt_set

    def first_of_sequence(self, seq: tuple[str, ...]) -> set[str]:
        if not seq:
            return {EPS}
        result: set[str] = set()
        all_nullable = True
        for sym in seq:
            if sym not in self.nt_set:
                result.add(sym)
                all_nullable = False
                break
            sym_first = self.first[sym]
            result.update(sym_first - {EPS})
            if EPS not in sym_first:
                all_nullable = False
                break
        if all_nullable:
            result.add(EPS)
        return result

    def _compute_first(self) -> dict[str, set[str]]:
        first: dict[str, set[str]] = {nt: set() for nt in self.nonterminals}
        for t in self.terminals:
            first[t] = {t}

        changed = True
        while changed:
            changed = False
            for p in self.productions:
                before = len(first[p.lhs])
                if not p.rhs:
                    first[p.lhs].add(EPS)
                else:
                    all_null = True
                    for sym in p.rhs:
                        sym_f = first[sym] if sym in self.nt_set else {sym}
                        first[p.lhs].update(sym_f - {EPS})
                        if EPS not in sym_f:
                            all_null = False
                            break
                    if all_null:
                        first[p.lhs].add(EPS)
                if len(first[p.lhs]) > before:
                    changed = True
        return first

    def _compute_follow(self) -> dict[str, set[str]]:
        follow: dict[str, set[str]] = {nt: set() for nt in self.nonterminals}
        follow[self.start_symbol].add(EOF_SYM)

        changed = True
        while changed:
            changed = False
            for p in self.productions:
                for idx, sym in enumerate(p.rhs):
                    if sym not in self.nt_set:
                        continue
                    beta = p.rhs[idx + 1 :]
                    first_beta = self.first_of_sequence(beta)
                    before = len(follow[sym])
                    follow[sym].update(first_beta - {EPS})
                    if EPS in first_beta:
                        follow[sym].update(follow[p.lhs])
                    if len(follow[sym]) > before:
                        changed = True
        return follow

    def _build_ll1_table(
        self,
    ) -> tuple[dict[tuple[str, str], Production], list[dict[str, Any]]]:
        table: dict[tuple[str, str], Production] = {}
        conflicts: list[dict[str, Any]] = []

        for p in self.productions:
            first_alpha = self.first_of_sequence(p.rhs)
            predict_terms = set(first_alpha - {EPS})
            if EPS in first_alpha:
                predict_terms.update(self.follow[p.lhs])

            for term in sorted(predict_terms):
                key = (p.lhs, term)
                if key in table and table[key] != p:
                    conflicts.append(
                        {
                            "nonterminal": p.lhs,
                            "terminal": term,
                            "existing": table[key].format_bnf(),
                            "incoming": p.format_bnf(),
                        }
                    )
                else:
                    table[key] = p
        return table, conflicts

    def expected_terminals(self, nonterminal: str) -> list[str]:
        return sorted(term for (nt, term) in self.table if nt == nonterminal)

    def to_summary_dict(self) -> dict[str, Any]:
        return {
            "start_symbol": self.start_symbol,
            "production_count": len(self.productions),
            "nonterminal_count": len(self.nonterminals),
            "terminal_count": len(self.terminals),
            "is_ll1_conflict_free": len(self.conflicts) == 0,
            "conflicts": self.conflicts,
            "productions": [
                {"index": p.index, "lhs": p.lhs, "rhs": list(p.rhs), "bnf": p.format_bnf()}
                for p in self.productions
            ],
            "first_sets": {nt: sorted(self.first[nt]) for nt in self.nonterminals},
            "follow_sets": {nt: sorted(self.follow[nt]) for nt in self.nonterminals},
            "ll1_table_entries": [
                {
                    "nonterminal": nt,
                    "terminal": term,
                    "production_index": prod.index,
                    "production": prod.format_bnf(),
                }
                for (nt, term), prod in sorted(self.table.items())
            ],
            "transformations": GRAMMAR_TRANSFORMATION_NOTES,
            "original_reference_bnf": ORIGINAL_REFERENCE_BNF,
        }


DEFAULT_GRAMMAR = LL1Grammar()
