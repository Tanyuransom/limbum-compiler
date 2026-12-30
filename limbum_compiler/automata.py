"""Part 2.ii-iii: Thompson's NFA, Subset-Construction DFA, Hopcroft Minimisation & Pumping Lemma."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from limbum_compiler.alphabet import abstract_syllable_signature, normalize_nfc

EPSILON = "ε"


# =====================================================================
# 1. REGEX AST FOR THOMPSON'S CONSTRUCTION
# =====================================================================


@dataclass(frozen=True)
class RegexNode:
    pass


@dataclass(frozen=True)
class Sym(RegexNode):
    symbol: str


@dataclass(frozen=True)
class Concat(RegexNode):
    left: RegexNode
    right: RegexNode


@dataclass(frozen=True)
class Union(RegexNode):
    left: RegexNode
    right: RegexNode


@dataclass(frozen=True)
class Star(RegexNode):
    child: RegexNode


@dataclass(frozen=True)
class Plus(RegexNode):
    child: RegexNode


@dataclass(frozen=True)
class OptionalNode(RegexNode):
    child: RegexNode


def seq(*nodes: RegexNode) -> RegexNode:
    cur = nodes[0]
    for nxt in nodes[1:]:
        cur = Concat(cur, nxt)
    return cur


def alt(*nodes: RegexNode) -> RegexNode:
    cur = nodes[0]
    for nxt in nodes[1:]:
        cur = Union(cur, nxt)
    return cur


def word_regex(word: str) -> RegexNode:
    chars = list(normalize_nfc(word))
    return seq(*(Sym(ch) for ch in chars))


# =====================================================================
# 2. THOMPSON'S NFA, SUBSET-CONSTRUCTION DFA & HOPCROFT MINIMISATION
# =====================================================================


@dataclass
class NFA:
    start: int
    accept: int
    states: list[int]
    alphabet: list[str]
    transitions: dict[tuple[int, str], list[int]] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        edges = [
            {"from": f"q{s}", "symbol": sym, "to": [f"q{t}" for t in targets]}
            for (s, sym), targets in sorted(self.transitions.items())
        ]
        return {
            "start": f"q{self.start}",
            "accept": [f"q{self.accept}"],
            "state_count": len(self.states),
            "alphabet": self.alphabet,
            "transitions": edges,
        }

    def to_svg(self, title: str) -> str:
        """Render a clean vector state-transition diagram of Thompson's ε-NFA."""
        n = max(len(self.states), 1)
        cols = min(n, 7)
        rows = (n + cols - 1) // cols
        width = max(580, cols * 108 + 70)
        height = max(180, rows * 105 + 65)

        coords: dict[int, tuple[int, int]] = {}
        for idx, st in enumerate(self.states):
            r = idx // cols
            c = idx % cols
            coords[st] = (65 + c * 105, 72 + r * 100)

        grouped: dict[tuple[int, int], list[str]] = {}
        for (src, sym), targets in sorted(self.transitions.items()):
            for dst in targets:
                grouped.setdefault((src, dst), []).append(sym)

        parts: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="automata-svg">',
            "<defs>",
            '<marker id="nfa-arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>',
            "</marker>",
            "</defs>",
            f'<text x="16" y="22" font-size="12.5" font-weight="700" fill="#0f172a">{title}</text>',
        ]

        sx, sy = coords[self.start]
        parts.append(
            f'<line x1="{sx - 42}" y1="{sy}" x2="{sx - 21}" y2="{sy}" stroke="#0284c7" stroke-width="1.8" marker-end="url(#nfa-arr)"/>'
        )

        for (src, dst), syms in grouped.items():
            lbl = ",".join(syms)
            x1, y1 = coords[src]
            x2, y2 = coords[dst]
            if src == dst:
                parts.append(
                    f'<path d="M {x1 - 8} {y1 - 18} C {x1 - 22} {y1 - 50}, {x1 + 22} {y1 - 50}, {x1 + 8} {y1 - 18}" fill="none" stroke="#64748b" stroke-width="1.4" marker-end="url(#nfa-arr)"/>'
                )
                parts.append(f'<text x="{x1}" y="{y1 - 44}" text-anchor="middle" font-size="10" fill="#334155">{lbl}</text>')
            else:
                dx, dy = x2 - x1, y2 - y1
                dist = max((dx * dx + dy * dy) ** 0.5, 1.0)
                ux, uy = dx / dist, dy / dist
                px1, py1 = x1 + ux * 19, y1 + uy * 19
                px2, py2 = x2 - ux * 21, y2 - uy * 21
                curve = 13 if src < dst else -18
                mx, my = (px1 + px2) / 2 - uy * curve, (py1 + py2) / 2 + ux * curve
                dash = ' stroke-dasharray="3,2"' if lbl == EPSILON else ""
                col = "#94a3b8" if lbl == EPSILON else "#475569"
                parts.append(
                    f'<path d="M {px1:.1f} {py1:.1f} Q {mx:.1f} {my:.1f} {px2:.1f} {py2:.1f}" fill="none" stroke="{col}" stroke-width="1.4"{dash} marker-end="url(#nfa-arr)"/>'
                )
                parts.append(
                    f'<text x="{mx:.1f}" y="{my - 3:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#1e293b">{lbl}</text>'
                )

        for st in self.states:
            cx, cy = coords[st]
            is_acc = st == self.accept
            fill = "#ecfdf5" if is_acc else "#f8fafc"
            stroke = "#059669" if is_acc else "#475569"
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="18" fill="{fill}" stroke="{stroke}" stroke-width="1.7"/>')
            if is_acc:
                parts.append(f'<circle cx="{cx}" cy="{cy}" r="14" fill="none" stroke="{stroke}" stroke-width="1.3"/>')
            parts.append(f'<text x="{cx}" y="{cy + 3.5}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0f172a">q{st}</text>')

        parts.append("</svg>")
        return "\n".join(parts)


@dataclass
class DFA:
    start: str
    accept: set[str]
    states: list[str]
    alphabet: list[str]
    transitions: dict[tuple[str, str], str]
    subset_mapping: dict[str, list[str]] = field(default_factory=dict)

    def transition_table(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for st in self.states:
            row: dict[str, Any] = {
                "state": st,
                "is_start": st == self.start,
                "is_accept": st in self.accept,
                "nfa_subset": self.subset_mapping.get(st, []),
                "moves": {sym: self.transitions.get((st, sym), "∅") for sym in self.alphabet},
            }
            rows.append(row)
        return rows

    def trace(self, symbols: list[str], display_input: str) -> dict[str, Any]:
        cur = self.start
        steps: list[dict[str, str]] = []
        rejected_reason = ""
        for idx, sym in enumerate(symbols):
            nxt = self.transitions.get((cur, sym))
            steps.append(
                {
                    "step": str(idx + 1),
                    "from_state": cur,
                    "symbol": sym,
                    "to_state": nxt if nxt is not None else "DEAD",
                }
            )
            if nxt is None:
                rejected_reason = f"No transition from {cur} on symbol '{sym}' at position {idx + 1}."
                cur = "DEAD"
                break
            cur = nxt

        accepted = cur in self.accept and not rejected_reason
        if not accepted and not rejected_reason:
            rejected_reason = f"Halted in non-accepting state {cur} (accepting: {sorted(self.accept)})."
        return {
            "input": display_input,
            "symbols": symbols,
            "accepted": accepted,
            "final_state": cur,
            "reason": "Halted in accepting state." if accepted else rejected_reason,
            "steps": steps,
        }

    def to_svg(self, title: str) -> str:
        """Render a clean vector state-transition diagram for the UI and PDF report."""
        n = max(len(self.states), 1)
        cols = min(n, 5)
        rows = (n + cols - 1) // cols
        width = max(560, cols * 145 + 90)
        height = max(210, rows * 135 + 80)

        coords: dict[str, tuple[int, int]] = {}
        for idx, st in enumerate(self.states):
            r = idx // cols
            c = idx % cols
            x = 85 + c * 145
            y = 85 + r * 125
            coords[st] = (x, y)

        grouped_edges: dict[tuple[str, str], list[str]] = {}
        for (src, sym), dst in sorted(self.transitions.items()):
            grouped_edges.setdefault((src, dst), []).append(sym)

        parts: list[str] = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="automata-svg">',
            "<defs>",
            '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>',
            "</marker>",
            "</defs>",
            f'<text x="18" y="24" font-size="13" font-weight="700" fill="#0f172a">{title}</text>',
        ]

        # Start arrow
        sx, sy = coords[self.start]
        parts.append(
            f'<line x1="{sx - 52}" y1="{sy}" x2="{sx - 26}" y2="{sy}" stroke="#0284c7" stroke-width="2" marker-end="url(#arrow)"/>'
        )

        # Edges
        for (src, dst), syms in grouped_edges.items():
            label = ",".join(syms)
            x1, y1 = coords[src]
            x2, y2 = coords[dst]
            if src == dst:
                parts.append(
                    f'<path d="M {x1 - 10} {y1 - 22} C {x1 - 28} {y1 - 62}, {x1 + 28} {y1 - 62}, {x1 + 10} {y1 - 22}" fill="none" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)"/>'
                )
                parts.append(
                    f'<text x="{x1}" y="{y1 - 56}" text-anchor="middle" font-size="11" fill="#1e293b">{label}</text>'
                )
            else:
                dx = x2 - x1
                dy = y2 - y1
                dist = max((dx * dx + dy * dy) ** 0.5, 1.0)
                ux, uy = dx / dist, dy / dist
                px1 = x1 + ux * 24
                py1 = y1 + uy * 24
                px2 = x2 - ux * 26
                py2 = y2 - uy * 26
                mx = (px1 + px2) / 2 - uy * 16
                my = (py1 + py2) / 2 + ux * 16
                parts.append(
                    f'<path d="M {px1:.1f} {py1:.1f} Q {mx:.1f} {my:.1f} {px2:.1f} {py2:.1f}" fill="none" stroke="#64748b" stroke-width="1.6" marker-end="url(#arrow)"/>'
                )
                parts.append(
                    f'<text x="{mx:.1f}" y="{my - 4:.1f}" text-anchor="middle" font-size="11" font-weight="600" fill="#1e293b">{label}</text>'
                )

        # States
        for st in self.states:
            cx, cy = coords[st]
            is_acc = st in self.accept
            fill = "#ecfdf5" if is_acc else "#f8fafc"
            stroke = "#059669" if is_acc else "#334155"
            parts.append(
                f'<circle cx="{cx}" cy="{cy}" r="23" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
            )
            if is_acc:
                parts.append(
                    f'<circle cx="{cx}" cy="{cy}" r="18" fill="none" stroke="{stroke}" stroke-width="1.5"/>'
                )
            parts.append(
                f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{st}</text>'
            )

        parts.append("</svg>")
        return "\n".join(parts)


def thompson_nfa(node: RegexNode) -> NFA:
    """Build an ε-NFA from a regular expression AST by McNaughton-Yamada-Thompson's construction."""
    counter = 0
    transitions: dict[tuple[int, str], list[int]] = {}
    alphabet: set[str] = set()

    def new_state() -> int:
        nonlocal counter
        s = counter
        counter += 1
        return s

    def add_edge(u: int, sym: str, v: int) -> None:
        if sym != EPSILON:
            alphabet.add(sym)
        transitions.setdefault((u, sym), []).append(v)

    def build(n: RegexNode) -> tuple[int, int]:
        if isinstance(n, Sym):
            s, f = new_state(), new_state()
            add_edge(s, n.symbol, f)
            return s, f
        if isinstance(n, Concat):
            s1, f1 = build(n.left)
            s2, f2 = build(n.right)
            add_edge(f1, EPSILON, s2)
            return s1, f2
        if isinstance(n, Union):
            s, f = new_state(), new_state()
            s1, f1 = build(n.left)
            s2, f2 = build(n.right)
            add_edge(s, EPSILON, s1)
            add_edge(s, EPSILON, s2)
            add_edge(f1, EPSILON, f)
            add_edge(f2, EPSILON, f)
            return s, f
        if isinstance(n, Star):
            s, f = new_state(), new_state()
            s1, f1 = build(n.child)
            add_edge(s, EPSILON, s1)
            add_edge(s, EPSILON, f)
            add_edge(f1, EPSILON, s1)
            add_edge(f1, EPSILON, f)
            return s, f
        if isinstance(n, Plus):
            s, f = new_state(), new_state()
            s1, f1 = build(n.child)
            add_edge(s, EPSILON, s1)
            add_edge(f1, EPSILON, s1)
            add_edge(f1, EPSILON, f)
            return s, f
        if isinstance(n, OptionalNode):
            s, f = new_state(), new_state()
            s1, f1 = build(n.child)
            add_edge(s, EPSILON, s1)
            add_edge(s, EPSILON, f)
            add_edge(f1, EPSILON, f)
            return s, f
        raise TypeError(f"Unsupported regex AST node: {n!r}")

    start, accept = build(node)
    return NFA(
        start=start,
        accept=accept,
        states=list(range(counter)),
        alphabet=sorted(alphabet),
        transitions=transitions,
    )


def _epsilon_closure(nfa: NFA, states: set[int]) -> frozenset[int]:
    stack = list(states)
    closure = set(states)
    while stack:
        u = stack.pop()
        for v in nfa.transitions.get((u, EPSILON), []):
            if v not in closure:
                closure.add(v)
                stack.append(v)
    return frozenset(closure)


def subset_construction(nfa: NFA) -> DFA:
    """Convert a Thompson NFA to an equivalent DFA by Rabin-Scott Subset Construction."""
    start_set = _epsilon_closure(nfa, {nfa.start})
    state_names: dict[frozenset[int], str] = {start_set: "D0"}
    queue: list[frozenset[int]] = [start_set]
    dfa_trans: dict[tuple[str, str], str] = {}

    while queue:
        cur_set = queue.pop(0)
        cur_name = state_names[cur_set]
        for sym in nfa.alphabet:
            moved: set[int] = set()
            for q in cur_set:
                moved.update(nfa.transitions.get((q, sym), []))
            if not moved:
                continue
            target_set = _epsilon_closure(nfa, moved)
            if target_set not in state_names:
                state_names[target_set] = f"D{len(state_names)}"
                queue.append(target_set)
            dfa_trans[(cur_name, sym)] = state_names[target_set]

    ordered_sets = sorted(state_names.items(), key=lambda kv: int(kv[1][1:]))
    states = [name for _, name in ordered_sets]
    accept = {name for nset, name in ordered_sets if nfa.accept in nset}
    subset_map = {name: [f"q{q}" for q in sorted(nset)] for nset, name in ordered_sets}
    return DFA(
        start="D0",
        accept=accept,
        states=states,
        alphabet=list(nfa.alphabet),
        transitions=dfa_trans,
        subset_mapping=subset_map,
    )


def minimise_dfa(dfa: DFA) -> DFA:
    """Minimise a DFA via Hopcroft's partition-refinement algorithm (with explicit sink removal)."""
    DEAD = "__DEAD__"
    all_states = list(dfa.states) + [DEAD]

    def move(st: str, sym: str) -> str:
        if st == DEAD:
            return DEAD
        return dfa.transitions.get((st, sym), DEAD)

    accepting = set(dfa.accept)
    non_accepting = set(all_states) - accepting
    partitions: list[set[str]] = [p for p in (accepting, non_accepting) if p]

    changed = True
    while changed:
        changed = False
        new_parts: list[set[str]] = []
        state_to_part: dict[str, int] = {}
        for idx, part in enumerate(partitions):
            for st in part:
                state_to_part[st] = idx

        for part in partitions:
            buckets: dict[tuple[int, ...], set[str]] = {}
            for st in part:
                sig = tuple(state_to_part[move(st, sym)] for sym in dfa.alphabet)
                buckets.setdefault(sig, set()).add(st)
            if len(buckets) > 1:
                changed = True
            new_parts.extend(buckets.values())
        partitions = new_parts

    # Remove the dead sink partition and order canonically by BFS from start
    dead_part = next(p for p in partitions if DEAD in p)
    live_parts = [p for p in partitions if p is not dead_part]

    def find_part(st: str) -> frozenset[str]:
        return frozenset(next(p for p in live_parts if st in p))

    start_group = find_part(dfa.start)
    group_names: dict[frozenset[str], str] = {start_group: "M0"}
    bfs: list[frozenset[str]] = [start_group]
    min_trans: dict[tuple[str, str], str] = {}

    while bfs:
        grp = bfs.pop(0)
        gname = group_names[grp]
        rep = sorted(grp)[0]
        for sym in dfa.alphabet:
            dst = move(rep, sym)
            if dst in dead_part:
                continue
            dst_grp = find_part(dst)
            if dst_grp not in group_names:
                group_names[dst_grp] = f"M{len(group_names)}"
                bfs.append(dst_grp)
            min_trans[(gname, sym)] = group_names[dst_grp]

    ordered_groups = sorted(group_names.items(), key=lambda kv: int(kv[1][1:]))
    min_states = [name for _, name in ordered_groups]
    min_accept = {name for grp, name in ordered_groups if grp & dfa.accept}
    merged_map = {name: sorted(grp) for grp, name in ordered_groups}
    return DFA(
        start="M0",
        accept=min_accept,
        states=min_states,
        alphabet=list(dfa.alphabet),
        transitions=min_trans,
        subset_mapping=merged_map,
    )


# =====================================================================
# 3. EXAM SHOWCASE: 4 TOKEN CLASSES + TRACES + PUMPING LEMMA (PART 2)
# =====================================================================


def build_exam_automata_showcase() -> dict[str, Any]:
    """Build Thompson NFA -> Subset DFA -> Minimised DFA + 3 word traces for 4 Limbum token classes."""
    # Class 1: Limbum Syllable Structure (N)?(C)?(G)?V(V)?(K)?
    syll_ast = seq(
        OptionalNode(Sym("N")),
        OptionalNode(Sym("C")),
        OptionalNode(Sym("G")),
        Sym("V"),
        OptionalNode(Sym("V")),
        OptionalNode(Sym("K")),
    )
    syll_nfa = thompson_nfa(syll_ast)
    syll_dfa = subset_construction(syll_nfa)
    syll_min = minimise_dfa(syll_dfa)
    syll_traces = [
        syll_min.trace(abstract_syllable_signature("ndap"), "ndap ('house' -> N C V K)"),
        syll_min.trace(abstract_syllable_signature("fyɛ́p"), "fyɛ́p ('cold' -> C G V K)"),
        syll_min.trace(abstract_syllable_signature("bkpt"), "*bkpt (rejected -> C C C C, no vowel)"),
    ]

    # Class 2: Numeral Literals ([1-9][0-9]*)|0 over abstract digit classes P={1..9}, Z={0}
    num_ast = alt(seq(Sym("P"), Star(alt(Sym("Z"), Sym("P")))), Sym("Z"))
    num_nfa = thompson_nfa(num_ast)
    num_dfa = subset_construction(num_nfa)
    num_min = minimise_dfa(num_dfa)

    def digit_sig(s: str) -> list[str]:
        return ["Z" if c == "0" else ("P" if c.isdigit() else "X") for c in s]

    num_traces = [
        num_min.trace(digit_sig("25"), "25 (accepted -> P P)"),
        num_min.trace(digit_sig("0"), "0 (accepted -> Z)"),
        num_min.trace(digit_sig("05"), "*05 (rejected leading-zero -> Z P)"),
    ]

    # Class 3: Negation & Polar/Wh Question Particles (ka | fa | à | ndá)
    part_ast = alt(word_regex("ka"), word_regex("fa"), word_regex("à"), word_regex("ndá"))
    part_nfa = thompson_nfa(part_ast)
    part_dfa = subset_construction(part_nfa)
    part_min = minimise_dfa(part_dfa)
    part_traces = [
        part_min.trace(list(normalize_nfc("ka")), "ka ('not', NEG)"),
        part_min.trace(list(normalize_nfc("ndá")), "ndá ('who', WH_SUBJ)"),
        part_min.trace(list(normalize_nfc("kàz")), "*kàz (rejected non-particle)"),
    ]

    # Class 4: Pre-Verbal TAM Markers (bā | mú | cí | bí | bē)
    tam_ast = alt(
        word_regex("bā"),
        word_regex("mú"),
        word_regex("cí"),
        word_regex("bí"),
        word_regex("bē"),
    )
    tam_nfa = thompson_nfa(tam_ast)
    tam_dfa = subset_construction(tam_nfa)
    tam_min = minimise_dfa(tam_dfa)
    tam_traces = [
        tam_min.trace(list(normalize_nfc("mú")), "mú (general past PST2)"),
        tam_min.trace(list(normalize_nfc("cí")), "cí (progressive PROG)"),
        tam_min.trace(list(normalize_nfc("múp")), "*múp (rejected invalid TAM)"),
    ]

    classes = [
        {
            "id": "syllable_word",
            "name": "1. Limbum Syllable Word Template",
            "regex": "(N)?(C)?(G)?V(V)?(K)?",
            "nfa": syll_nfa.to_dict(),
            "nfa_svg": syll_nfa.to_svg("Thompson ε-NFA — Limbum Syllable (N)?(C)?(G)?V(V)?(K)?"),
            "dfa_state_count": len(syll_dfa.states),
            "dfa_table": syll_dfa.transition_table(),
            "dfa_svg": syll_dfa.to_svg("Subset-Construction DFA — Limbum Syllable"),
            "min_dfa_state_count": len(syll_min.states),
            "min_dfa_table": syll_min.transition_table(),
            "min_dfa_svg": syll_min.to_svg("Minimised DFA — Limbum Syllable (N)?(C)?(G)?V(V)?(K)?"),
            "traces": syll_traces,
        },
        {
            "id": "numeral_literal",
            "name": "2. Numeral Literal (No Leading Zeros)",
            "regex": "(P(Z|P)*)|Z   where P={1..9}, Z={0}",
            "nfa": num_nfa.to_dict(),
            "nfa_svg": num_nfa.to_svg("Thompson ε-NFA — Numeral Literal (P(Z|P)*)|Z"),
            "dfa_state_count": len(num_dfa.states),
            "dfa_table": num_dfa.transition_table(),
            "dfa_svg": num_dfa.to_svg("Subset-Construction DFA — Numeral Literal"),
            "min_dfa_state_count": len(num_min.states),
            "min_dfa_table": num_min.transition_table(),
            "min_dfa_svg": num_min.to_svg("Minimised DFA — Numeral Literal (P(Z|P)*)|Z"),
            "traces": num_traces,
        },
        {
            "id": "neg_q_particles",
            "name": "3. Negation & Question Particles",
            "regex": "ka | fa | à | ndá",
            "nfa": part_nfa.to_dict(),
            "nfa_svg": part_nfa.to_svg("Thompson ε-NFA — Negation & Question Particles"),
            "dfa_state_count": len(part_dfa.states),
            "dfa_table": part_dfa.transition_table(),
            "dfa_svg": part_dfa.to_svg("Subset-Construction DFA — Negation & Question Particles"),
            "min_dfa_state_count": len(part_min.states),
            "min_dfa_table": part_min.transition_table(),
            "min_dfa_svg": part_min.to_svg("Minimised DFA — Negation & Question Particles"),
            "traces": part_traces,
        },
        {
            "id": "tam_particles",
            "name": "4. Tense-Aspect-Mood (TAM) Markers",
            "regex": "bā | mú | cí | bí | bē",
            "nfa": tam_nfa.to_dict(),
            "nfa_svg": tam_nfa.to_svg("Thompson ε-NFA — Pre-Verbal TAM Markers"),
            "dfa_state_count": len(tam_dfa.states),
            "dfa_table": tam_dfa.transition_table(),
            "dfa_svg": tam_dfa.to_svg("Subset-Construction DFA — Pre-Verbal TAM Markers"),
            "min_dfa_state_count": len(tam_min.states),
            "min_dfa_table": tam_min.transition_table(),
            "min_dfa_svg": tam_min.to_svg("Minimised DFA — Pre-Verbal TAM Markers"),
            "traces": tam_traces,
        },
    ]

    return {
        "token_classes": classes,
        "pumping_lemma": pumping_lemma_demonstration(),
    }


def pumping_lemma_demonstration(p: int = 3) -> dict[str, Any]:
    """Part 2.iii: Formal Pumping Lemma proof showing centre-embedded Limbum relative clauses are non-regular."""
    # In Limbum, a subject NP can be modified by a centre-embedded relative clause introduced by 'cí':
    #   [NP_1  cí [NP_2  cí ... [NP_{p+1} SM_{p+1} VP_{p+1}] ... SM_2 VP_2] SM_1 VP_1]
    # Let A = "mū fɔ̀ cí" ("the child [cl.1] who...") and B = "à mú lī" ("3SG.SM PST2 cry").
    # Intersecting Limbum with the regular language (mū fɔ̀ cí)* (mū fɔ̀) (à mú lī)* yields:
    #   L_rel = { A^n  (mū fɔ̀)  B^{n+1}  |  n >= 0 }
    a_unit = "mū fɔ̀ cí"
    core_np = "mū fɔ̀"
    b_unit = "à mú lī"
    valid_w = " ".join([a_unit] * p + [core_np] + [b_unit] * (p + 1))
    pumped_w = " ".join([a_unit] * (p + 1) + [core_np] + [b_unit] * (p + 1))
    return {
        "feature": "Centre-Embedded Relative Clauses with Obligatory Subject-Predicate Pairing ('cí')",
        "abstract_projection": "L' = L_Limbum ∩ R = { (NP cí)^n · NP · (SM VP)^{n+1} | n ≥ 0 } ≅ { a^n c b^{n+1} | n ≥ 0 }",
        "pumping_length_p": p,
        "witness_sentence_w": valid_w,
        "witness_counts": {"subjects": p + 1, "predicates": p + 1, "grammatical": True},
        "pumped_i_2_sentence": pumped_w,
        "pumped_counts": {
            "subjects": p + 2,
            "predicates": p + 1,
            "grammatical": False,
            "contradiction": "Since |xy| ≤ p and |y| ≥ 1, y lies strictly inside the prefix of (NP cí)^p blocks. Pumping i = 2 creates (p + 1 + k) opened subject NPs (k ≥ 1) with only (p + 1) closing predicates (SM VP), leaving an unpredicated hanging subject NP — ungrammatical in Limbum. By closure of regular languages under intersection/homomorphism, Limbum is NOT regular and requires a Context-Free Grammar (CFG).",
        },
    }
