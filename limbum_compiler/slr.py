"""Part 4.iv: LR(0) Canonical Collection & SLR(1) Parsing Table on Limbum Noun-Phrase Sub-Grammar."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from limbum_compiler.grammar import EOF_SYM, Production
from limbum_compiler.lexer import Token

# 9-production Limbum Noun-Phrase sub-grammar (>= 6 required by Part 4.iv).
# Notice it intentionally retains natural Left Recursion (ModList -> ModList Mod) and common prefix
# (NP -> NOUN ModList | NOUN) to contrast SLR(1)'s bottom-up power with LL(1)'s rewriting requirement!
NP_SUBGRAMMAR_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("NP'", ("NP",)),             # 0: Augmented start production
    ("NP", ("NOUN", "ModList")),  # 1: Head noun with post-nominal modifiers
    ("NP", ("NOUN",)),            # 2: Bare head noun
    ("NP", ("PROP_NOUN",)),       # 3: Proper noun
    ("ModList", ("ModList", "Mod")),  # 4: Left-recursive modifier chain
    ("ModList", ("Mod",)),        # 5: Single modifier
    ("Mod", ("POSS",)),           # 6: Possessive
    ("Mod", ("ADJ",)),            # 7: Adjective
    ("Mod", ("NUM",)),            # 8: Numeral
    ("Mod", ("DET",)),            # 9: Definite/demonstrative determiner
]


@dataclass(frozen=True)
class LR0Item:
    prod_index: int
    lhs: str
    rhs: tuple[str, ...]
    dot: int

    def next_symbol(self) -> str | None:
        return self.rhs[self.dot] if self.dot < len(self.rhs) else None

    def advance(self) -> LR0Item:
        return LR0Item(self.prod_index, self.lhs, self.rhs, self.dot + 1)

    def format_item(self) -> str:
        before = " ".join(self.rhs[: self.dot])
        after = " ".join(self.rhs[self.dot :])
        mid = " • ".join(p for p in (before, after) if p)
        if not before and after:
            rhs_str = f"• {after}"
        elif before and not after:
            rhs_str = f"{before} •"
        elif not before and not after:
            rhs_str = "•"
        else:
            rhs_str = mid
        return f"{self.lhs} -> {rhs_str}"


class SLR1Builder:
    """Builds the Canonical Collection of LR(0) Items, SLR(1) ACTION/GOTO tables, and traces NP tokens."""

    def __init__(self) -> None:
        self.productions: list[Production] = [
            Production(index=i, lhs=lhs, rhs=rhs) for i, (lhs, rhs) in enumerate(NP_SUBGRAMMAR_RULES)
        ]
        self.nonterminals: list[str] = ["NP'", "NP", "ModList", "Mod"]
        self.nt_set: frozenset[str] = frozenset(self.nonterminals)
        self.terminals: list[str] = ["NOUN", "PROP_NOUN", "POSS", "ADJ", "NUM", "DET", EOF_SYM]

        self.first: dict[str, set[str]] = self._compute_first()
        self.follow: dict[str, set[str]] = self._compute_follow()
        self.states, self.transitions = self._build_lr0_collection()
        self.action, self.goto_table, self.conflicts = self._build_slr1_table()

    def _compute_first(self) -> dict[str, set[str]]:
        first: dict[str, set[str]] = {nt: set() for nt in self.nonterminals}
        for t in self.terminals:
            first[t] = {t}
        changed = True
        while changed:
            changed = False
            for p in self.productions:
                sym = p.rhs[0]
                before = len(first[p.lhs])
                first[p.lhs].update(first[sym])
                if len(first[p.lhs]) > before:
                    changed = True
        return first

    def _compute_follow(self) -> dict[str, set[str]]:
        follow: dict[str, set[str]] = {nt: set() for nt in self.nonterminals}
        follow["NP'"].add(EOF_SYM)
        follow["NP"].add(EOF_SYM)
        changed = True
        while changed:
            changed = False
            for p in self.productions:
                for idx, sym in enumerate(p.rhs):
                    if sym not in self.nt_set:
                        continue
                    before = len(follow[sym])
                    if idx + 1 < len(p.rhs):
                        nxt = p.rhs[idx + 1]
                        follow[sym].update(self.first[nxt])
                    else:
                        follow[sym].update(follow[p.lhs])
                    if len(follow[sym]) > before:
                        changed = True
        return follow

    def closure(self, items: set[LR0Item]) -> frozenset[LR0Item]:
        closed = set(items)
        changed = True
        while changed:
            changed = False
            for item in list(closed):
                nxt = item.next_symbol()
                if nxt is not None and nxt in self.nt_set:
                    for p in self.productions:
                        if p.lhs == nxt:
                            cand = LR0Item(p.index, p.lhs, p.rhs, 0)
                            if cand not in closed:
                                closed.add(cand)
                                changed = True
        return frozenset(closed)

    def goto(self, state: frozenset[LR0Item], symbol: str) -> frozenset[LR0Item]:
        kernel = {item.advance() for item in state if item.next_symbol() == symbol}
        return self.closure(kernel) if kernel else frozenset()

    def _build_lr0_collection(
        self,
    ) -> tuple[list[frozenset[LR0Item]], dict[tuple[int, str], int]]:
        p0 = self.productions[0]
        i0 = self.closure({LR0Item(p0.index, p0.lhs, p0.rhs, 0)})
        states: list[frozenset[LR0Item]] = [i0]
        state_index: dict[frozenset[LR0Item], int] = {i0: 0}
        transitions: dict[tuple[int, str], int] = {}
        all_syms = [nt for nt in self.nonterminals if nt != "NP'"] + [
            t for t in self.terminals if t != EOF_SYM
        ]

        idx = 0
        while idx < len(states):
            st = states[idx]
            for sym in all_syms:
                target = self.goto(st, sym)
                if not target:
                    continue
                if target not in state_index:
                    state_index[target] = len(states)
                    states.append(target)
                transitions[(idx, sym)] = state_index[target]
            idx += 1
        return states, transitions

    def _build_slr1_table(
        self,
    ) -> tuple[dict[tuple[int, str], str], dict[tuple[int, str], int], list[str]]:
        action: dict[tuple[int, str], str] = {}
        goto_tbl: dict[tuple[int, str], int] = {}
        conflicts: list[str] = []

        def set_action(state_id: int, term: str, act: str) -> None:
            key = (state_id, term)
            if key in action and action[key] != act:
                conflicts.append(
                    f"SLR(1) conflict in I{state_id} on '{term}': {action[key]} vs {act}"
                )
            else:
                action[key] = act

        for sid, st in enumerate(self.states):
            for item in st:
                nxt = item.next_symbol()
                if nxt is not None and nxt not in self.nt_set:
                    target = self.transitions[(sid, nxt)]
                    set_action(sid, nxt, f"s{target}")
                elif nxt is None:
                    if item.lhs == "NP'":
                        set_action(sid, EOF_SYM, "acc")
                    else:
                        for f_term in sorted(self.follow[item.lhs]):
                            set_action(sid, f_term, f"r{item.prod_index}")

            for nt in ("NP", "ModList", "Mod"):
                if (sid, nt) in self.transitions:
                    goto_tbl[(sid, nt)] = self.transitions[(sid, nt)]

        return action, goto_tbl, conflicts

    def parse_np_tokens(self, tokens: list[Token]) -> dict[str, Any]:
        """Run the table-driven Shift-Reduce SLR(1) parser on a Limbum Noun Phrase token slice."""
        stream = [t for t in tokens if t.token_class != EOF_SYM] + [
            Token("$", EOF_SYM, "eof", {}, 1, 1, False)
        ]
        stack: list[int] = [0]
        sym_stack: list[str] = []
        steps: list[dict[str, str]] = []
        pos = 0
        accepted = False
        error_msg = ""

        while True:
            cur_state = stack[-1]
            look = stream[pos]
            act = self.action.get((cur_state, look.token_class), "")
            steps.append(
                {
                    "states": " ".join(f"I{s}" for s in stack),
                    "symbols": " ".join(sym_stack) or "ε",
                    "lookahead": f"{look.lexeme} ({look.token_class})",
                    "action": act or "ERROR",
                }
            )
            if not act:
                error_msg = f"SLR(1) syntax error in state I{cur_state} on '{look.lexeme}' ({look.token_class})."
                break
            if act == "acc":
                accepted = True
                break
            if act.startswith("s"):
                nxt_state = int(act[1:])
                stack.append(nxt_state)
                sym_stack.append(f"{look.token_class}({look.lexeme})")
                pos += 1
            elif act.startswith("r"):
                p_idx = int(act[1:])
                prod = self.productions[p_idx]
                k = len(prod.rhs)
                if k:
                    del stack[-k:]
                    del sym_stack[-k:]
                goto_state = self.goto_table[(stack[-1], prod.lhs)]
                stack.append(goto_state)
                sym_stack.append(prod.lhs)

        return {
            "accepted": accepted,
            "error": error_msg,
            "steps": steps,
        }

    def to_summary_dict(self) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        for sid in range(len(self.states)):
            rows.append(
                {
                    "state": f"I{sid}",
                    "items": sorted(item.format_item() for item in self.states[sid]),
                    "action": {t: self.action.get((sid, t), "") for t in self.terminals},
                    "goto": {
                        nt: (f"I{self.goto_table[(sid, nt)]}" if (sid, nt) in self.goto_table else "")
                        for nt in ("NP", "ModList", "Mod")
                    },
                }
            )
        return {
            "productions": [
                {"index": p.index, "bnf": p.format_bnf()} for p in self.productions
            ],
            "state_count": len(self.states),
            "is_slr1_conflict_free": len(self.conflicts) == 0,
            "conflicts": self.conflicts,
            "follow_sets": {nt: sorted(self.follow[nt]) for nt in ("NP", "ModList", "Mod")},
            "states_and_table": rows,
            "ll1_vs_slr1_comparison": [
                "LL(1) predicts productions top-down before reading RHS tokens, so 'NP -> NOUN ModList | NOUN' causes a FIRST/FIRST conflict on NOUN (requiring left factoring) and 'ModList -> ModList Mod | Mod' causes infinite left recursion (requiring right-recursive rewriting).",
                "SLR(1) delays reduction decisions bottom-up until the entire RHS handle sits on the stack and checks FOLLOW(LHS), handling both the common NOUN prefix (State I2 shifts modifiers or reduces on '$') and left-recursive ModList (State I4 shifts further modifiers or reduces) natively with ZERO conflicts across 11 LR(0) states.",
                "Trade-off: LL(1) has a simpler stack, straightforward inherited-attribute propagation during top-down traversal, and intuitive expected-token messages for panic-mode recovery, whereas SLR(1) accepts a strictly broader class of grammars without grammar-distorting rewrites.",
            ],
        }


DEFAULT_SLR1 = SLR1Builder()
