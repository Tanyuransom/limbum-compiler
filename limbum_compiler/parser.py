"""Part 4.v: Table-Driven Predictive LL(1) Parser with Expected-Token Diagnostics & Panic-Mode Recovery."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from limbum_compiler.grammar import DEFAULT_GRAMMAR, EOF_SYM, EPS, LL1Grammar, Production
from limbum_compiler.lexer import Token


@dataclass
class ParseTreeNode:
    symbol: str
    token: Token | None = None
    production: Production | None = None
    children: list[ParseTreeNode] = field(default_factory=list)
    inh_attrs: dict[str, Any] = field(default_factory=dict)
    syn_attrs: dict[str, Any] = field(default_factory=dict)
    semantic_error: str = ""
    is_error_node: bool = False

    def is_epsilon(self) -> bool:
        return self.symbol == EPS

    def child_by_symbol(self, sym: str) -> ParseTreeNode | None:
        for c in self.children:
            if c.symbol == sym:
                return c
        return None

    def leaf_tokens(self) -> list[Token]:
        if self.token is not None:
            return [self.token]
        out: list[Token] = []
        for c in self.children:
            out.extend(c.leaf_tokens())
        return out

    def first_span(self) -> tuple[int, int]:
        toks = self.leaf_tokens()
        if toks:
            return toks[0].line, toks[0].column
        return 1, 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "lexeme": self.token.lexeme if self.token else "",
            "token_class": self.token.token_class if self.token else "",
            "production": self.production.format_bnf() if self.production else "",
            "inh_attrs": self.inh_attrs,
            "syn_attrs": self.syn_attrs,
            "semantic_error": self.semantic_error,
            "is_error_node": self.is_error_node,
            "children": [c.to_dict() for c in self.children],
        }


@dataclass(frozen=True)
class SyntaxDiagnostic:
    code: str
    message: str
    line: int
    column: int
    found_lexeme: str
    found_token_class: str
    expected_tokens: list[str]
    recovery_action: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": "SYNTACTIC",
            "code": self.code,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "found_lexeme": self.found_lexeme,
            "found_token_class": self.found_token_class,
            "expected_tokens": self.expected_tokens,
            "recovery_action": self.recovery_action,
        }


@dataclass
class ParseResult:
    accepted: bool
    root: ParseTreeNode
    errors: list[SyntaxDiagnostic]
    leftmost_derivation: list[str]
    stack_trace: list[dict[str, str]]


GLOBAL_SYNC_TOKENS: frozenset[str] = frozenset({"CONJ", "DOT", "QMARK", "BANG", EOF_SYM})


class TableDrivenLL1Parser:
    """Table-driven predictive LL(1) parser with Dragon-Book Panic-Mode error recovery."""

    def __init__(self, grammar: LL1Grammar | None = None) -> None:
        self.grammar = grammar or DEFAULT_GRAMMAR

    def parse(self, tokens: list[Token]) -> ParseResult:
        root = ParseTreeNode(symbol=self.grammar.start_symbol)
        eof_node = ParseTreeNode(symbol=EOF_SYM)
        # Stack stores ParseTreeNodes to populate children top-down in leftmost order
        stack: list[ParseTreeNode] = [eof_node, root]

        errors: list[SyntaxDiagnostic] = []
        trace: list[dict[str, str]] = []
        applied_prods: list[Production] = []

        pos = 0
        max_steps = max(len(tokens) * 30, 200)
        steps = 0

        while stack and steps < max_steps:
            steps += 1
            top = stack[-1]
            look = tokens[min(pos, len(tokens) - 1)]

            stack_repr = " ".join(n.symbol for n in reversed(stack))
            rem_repr = " ".join(t.lexeme for t in tokens[pos : min(pos + 6, len(tokens))])

            # Case 1: Top of stack is a Terminal (or EOF)
            if not self.grammar.is_nonterminal(top.symbol):
                if top.symbol == look.token_class:
                    stack.pop()
                    top.token = look
                    trace.append(
                        {
                            "stack": stack_repr,
                            "input": rem_repr,
                            "action": f"Match '{look.lexeme}' ({look.token_class})",
                        }
                    )
                    if look.token_class != EOF_SYM:
                        pos += 1
                else:
                    # Panic-mode terminal mismatch: report expected terminal and pop missing terminal
                    stack.pop()
                    top.is_error_node = True
                    rec = f"Panic-mode: inserted missing terminal '{top.symbol}' and continued."
                    errors.append(
                        SyntaxDiagnostic(
                            code="SYN-ERR",
                            message=(
                                f"Syntax error at line {look.line}, col {look.column}: "
                                f"expected '{top.symbol}', but found '{look.lexeme}' ({look.token_class})."
                            ),
                            line=look.line,
                            column=look.column,
                            found_lexeme=look.lexeme,
                            found_token_class=look.token_class,
                            expected_tokens=[top.symbol],
                            recovery_action=rec,
                        )
                    )
                    trace.append({"stack": stack_repr, "input": rem_repr, "action": f"ERROR -> {rec}"})
                continue

            # Case 2: Top of stack is a Nonterminal A
            prod = self.grammar.table.get((top.symbol, look.token_class))
            if prod is not None:
                stack.pop()
                top.production = prod
                applied_prods.append(prod)
                trace.append(
                    {
                        "stack": stack_repr,
                        "input": rem_repr,
                        "action": prod.format_bnf(),
                    }
                )
                if not prod.rhs:
                    top.children.append(ParseTreeNode(symbol=EPS))
                else:
                    child_nodes = [ParseTreeNode(symbol=sym) for sym in prod.rhs]
                    top.children.extend(child_nodes)
                    for child in reversed(child_nodes):
                        stack.append(child)
                continue

            # Case 3: Empty LL(1) table cell M[A, a] -> Panic-Mode Error Recovery!
            expected = self.grammar.expected_terminals(top.symbol)
            sync_set = set(self.grammar.follow[top.symbol]) | set(GLOBAL_SYNC_TOKENS)
            first_set = set(self.grammar.first[top.symbol]) - {EPS}

            if look.token_class in sync_set:
                stack.pop()
                err_child = ParseTreeNode(symbol=f"<sync:{top.symbol}>", is_error_node=True)
                top.children.append(err_child)
                top.is_error_node = True
                rec = f"Panic-mode: '{look.token_class}' ∈ SYNC({top.symbol}); popped '{top.symbol}' to synchronize."
                errors.append(
                    SyntaxDiagnostic(
                        code="SYN-ERR",
                        message=(
                            f"Syntax error at line {look.line}, col {look.column} on '{look.lexeme}' "
                            f"({look.token_class}): expected one of {expected}."
                        ),
                        line=look.line,
                        column=look.column,
                        found_lexeme=look.lexeme,
                        found_token_class=look.token_class,
                        expected_tokens=expected,
                        recovery_action=rec,
                    )
                )
                trace.append({"stack": stack_repr, "input": rem_repr, "action": f"ERROR -> {rec}"})
            else:
                skipped: list[str] = []
                err_line, err_col = look.line, look.column
                err_lex, err_cls = look.lexeme, look.token_class
                while pos < len(tokens) - 1:
                    cur_tok = tokens[pos]
                    if cur_tok.token_class in first_set or cur_tok.token_class in sync_set:
                        break
                    skipped.append(cur_tok.lexeme)
                    pos += 1
                resumed = tokens[min(pos, len(tokens) - 1)]
                rec = (
                    f"Panic-mode: skipped [{', '.join(skipped)}] and synchronized at "
                    f"'{resumed.lexeme}' ({resumed.token_class})."
                )
                errors.append(
                    SyntaxDiagnostic(
                        code="SYN-ERR",
                        message=(
                            f"Syntax error at line {err_line}, col {err_col}: unexpected '{err_lex}' "
                            f"({err_cls}); expected one of {expected}."
                        ),
                        line=err_line,
                        column=err_col,
                        found_lexeme=err_lex,
                        found_token_class=err_cls,
                        expected_tokens=expected,
                        recovery_action=rec,
                    )
                )
                trace.append({"stack": stack_repr, "input": rem_repr, "action": f"ERROR -> {rec}"})

        # Any trailing unconsumed input tokens before EOF after stack empties
        while pos < len(tokens) - 1:
            extra = tokens[pos]
            errors.append(
                SyntaxDiagnostic(
                    code="SYN-ERR",
                    message=(
                        f"Syntax error at line {extra.line}, col {extra.column}: unexpected trailing "
                        f"token '{extra.lexeme}' ({extra.token_class}); expected end of sentence."
                    ),
                    line=extra.line,
                    column=extra.column,
                    found_lexeme=extra.lexeme,
                    found_token_class=extra.token_class,
                    expected_tokens=[EOF_SYM],
                    recovery_action=f"Panic-mode: discarded trailing token '{extra.lexeme}'.",
                )
            )
            pos += 1

        derivation = self._build_leftmost_derivation(applied_prods) if not errors else []
        return ParseResult(
            accepted=len(errors) == 0,
            root=root,
            errors=errors,
            leftmost_derivation=derivation,
            stack_trace=trace,
        )

    def _build_leftmost_derivation(self, prods: list[Production]) -> list[str]:
        """Part 4.ii: Reconstruct exact step-by-step leftmost derivation S => ... => w."""
        sentential = [self.grammar.start_symbol]
        steps = [" ".join(sentential)]
        for p in prods:
            for idx, sym in enumerate(sentential):
                if self.grammar.is_nonterminal(sym):
                    if sym != p.lhs:
                        break
                    sentential = sentential[:idx] + list(p.rhs) + sentential[idx + 1 :]
                    steps.append(" ".join(sentential) if sentential else EPS)
                    break
        return steps
