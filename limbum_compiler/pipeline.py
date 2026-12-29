"""Unified CS4110 Limbum Mini-Compiler Pipeline & Whole-Corpus Automated Evaluator."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from limbum_compiler.automata import build_exam_automata_showcase
from limbum_compiler.en_to_limbum import EnglishToLimbumCompiler
from limbum_compiler.grammar import DEFAULT_GRAMMAR, LL1Grammar
from limbum_compiler.lexer import LimbumDFALexer, compute_corpus_token_statistics
from limbum_compiler.parser import TableDrivenLL1Parser
from limbum_compiler.semantic import (
    ATTRIBUTE_GRAMMAR_SPEC,
    AttributeGrammarAnalyzer,
    render_annotated_parse_tree_svg,
)
from limbum_compiler.slr import DEFAULT_SLR1
from limbum_compiler.symbol_table import DEFAULT_DATA_DIR, SymbolTable
from limbum_compiler.translator import SyntaxDirectedTranslator

DEFAULT_CORPUS_PATH = DEFAULT_DATA_DIR / "corpus.json"


@dataclass
class CompilationResult:
    source_limbum: str
    normalized_limbum: str
    accepted: bool
    rejection_stage: str  # "" | "LEXICAL" | "SYNTACTIC" | "SEMANTIC"
    tokens: list[dict[str, Any]]
    symbol_hits: list[dict[str, Any]]
    lexical_errors: list[dict[str, Any]]
    syntax_errors: list[dict[str, Any]]
    semantic_errors: list[dict[str, Any]]
    leftmost_derivation: list[str]
    ll1_stack_trace: list[dict[str, str]]
    annotated_parse_tree: dict[str, Any]
    annotated_tree_svg: str
    ast_ir: dict[str, Any]
    gloss_pairs: list[dict[str, str]]
    interlinear_gloss: str
    english_translation: str
    french_translation: str
    timings_ms: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_limbum": self.source_limbum,
            "normalized_limbum": self.normalized_limbum,
            "accepted": self.accepted,
            "label": "accept" if self.accepted else "reject",
            "rejection_stage": self.rejection_stage,
            "tokens": self.tokens,
            "symbol_hits": self.symbol_hits,
            "lexical_errors": self.lexical_errors,
            "syntax_errors": self.syntax_errors,
            "semantic_errors": self.semantic_errors,
            "leftmost_derivation": self.leftmost_derivation,
            "ll1_stack_trace": self.ll1_stack_trace,
            "annotated_parse_tree": self.annotated_parse_tree,
            "annotated_tree_svg": self.annotated_tree_svg,
            "ast_ir": self.ast_ir,
            "gloss_pairs": self.gloss_pairs,
            "interlinear_gloss": self.interlinear_gloss,
            "english_translation": self.english_translation,
            "french_translation": self.french_translation,
            "timings_ms": self.timings_ms,
        }


class LimbumCompilerPipeline:
    """End-to-end Limbum National-Language Mini-Compiler (Lexical -> LL(1) Syntactic -> Attribute-Grammar Semantic -> Translation)."""

    def __init__(
        self,
        lexicon_path: Path | None = None,
        grammar: LL1Grammar | None = None,
    ) -> None:
        self.symbol_table = SymbolTable(lexicon_path=lexicon_path)
        self.lexer = LimbumDFALexer(symbol_table=self.symbol_table)
        self.grammar = grammar or DEFAULT_GRAMMAR
        self.parser = TableDrivenLL1Parser(grammar=self.grammar)
        self.semantic = AttributeGrammarAnalyzer()
        self.translator = SyntaxDirectedTranslator()
        self.en_compiler = EnglishToLimbumCompiler(symbol_table=self.symbol_table)

    def compile_english(self, english_text: str) -> dict[str, Any]:
        """Compile English -> Limbum (lmp) and round-trip verify the generated Limbum via LL(1)."""
        return self.en_compiler.compile_english(english_text, limbum_verifier=self)

    def compile(self, limbum_text: str) -> CompilationResult:
        t0 = time.perf_counter()

        # Phase 1: UTF-8 Unicode-NFC DFA Lexical Analysis
        lex_res = self.lexer.tokenize(limbum_text)
        t1 = time.perf_counter()

        if not [t for t in lex_res.tokens if t.token_class != "EOF"] and not lex_res.errors:
            return CompilationResult(
                source_limbum=limbum_text,
                normalized_limbum=lex_res.normalized_text,
                accepted=False,
                rejection_stage="SYNTACTIC",
                tokens=[],
                symbol_hits=[],
                lexical_errors=[],
                syntax_errors=[
                    {
                        "stage": "SYNTACTIC",
                        "code": "SYN-EMPTY",
                        "message": "Empty input: enter a Limbum word or sentence.",
                        "line": 1,
                        "column": 1,
                        "expected_tokens": self.grammar.expected_terminals("Utterance"),
                        "recovery_action": "Halted on empty token stream.",
                    }
                ],
                semantic_errors=[],
                leftmost_derivation=[],
                ll1_stack_trace=[],
                annotated_parse_tree={},
                annotated_tree_svg="",
                ast_ir={},
                gloss_pairs=[],
                interlinear_gloss="",
                english_translation="",
                french_translation="",
                timings_ms={"lexer_ms": round((t1 - t0) * 1000, 3), "total_ms": round((t1 - t0) * 1000, 3)},
            )

        # If lexical errors exist, report lexical failure cleanly (still run panic-mode parser if desired, or halt cleanly at LEXICAL)
        if lex_res.errors:
            t_end = time.perf_counter()
            return CompilationResult(
                source_limbum=limbum_text,
                normalized_limbum=lex_res.normalized_text,
                accepted=False,
                rejection_stage="LEXICAL",
                tokens=[t.to_row() for t in lex_res.tokens if t.token_class != "EOF"],
                symbol_hits=lex_res.symbol_hits,
                lexical_errors=[e.to_dict() for e in lex_res.errors],
                syntax_errors=[],
                semantic_errors=[],
                leftmost_derivation=[],
                ll1_stack_trace=[],
                annotated_parse_tree={},
                annotated_tree_svg="",
                ast_ir={},
                gloss_pairs=[],
                interlinear_gloss="",
                english_translation="",
                french_translation="",
                timings_ms={
                    "lexer_ms": round((t1 - t0) * 1000, 3),
                    "parser_ms": 0.0,
                    "semantic_ms": 0.0,
                    "translation_ms": 0.0,
                    "total_ms": round((t_end - t0) * 1000, 3),
                },
            )

        # Phase 2: Table-Driven Predictive LL(1) Syntactic Analysis (with Panic-Mode Recovery)
        parse_res = self.parser.parse(lex_res.tokens)
        t2 = time.perf_counter()

        if not parse_res.accepted:
            svg = render_annotated_parse_tree_svg(parse_res.root)
            t_end = time.perf_counter()
            return CompilationResult(
                source_limbum=limbum_text,
                normalized_limbum=lex_res.normalized_text,
                accepted=False,
                rejection_stage="SYNTACTIC",
                tokens=[t.to_row() for t in lex_res.tokens if t.token_class != "EOF"],
                symbol_hits=lex_res.symbol_hits,
                lexical_errors=[],
                syntax_errors=[e.to_dict() for e in parse_res.errors],
                semantic_errors=[],
                leftmost_derivation=[],
                ll1_stack_trace=parse_res.stack_trace,
                annotated_parse_tree=parse_res.root.to_dict(),
                annotated_tree_svg=svg,
                ast_ir={},
                gloss_pairs=[],
                interlinear_gloss="",
                english_translation="",
                french_translation="",
                timings_ms={
                    "lexer_ms": round((t1 - t0) * 1000, 3),
                    "parser_ms": round((t2 - t1) * 1000, 3),
                    "semantic_ms": 0.0,
                    "translation_ms": 0.0,
                    "total_ms": round((t_end - t0) * 1000, 3),
                },
            )

        # Phase 3: Syntax-Directed Definition (Attribute Grammar) Semantic Analysis
        sem_errors = self.semantic.analyze(parse_res.root)
        svg = render_annotated_parse_tree_svg(parse_res.root)
        t3 = time.perf_counter()

        if sem_errors:
            return CompilationResult(
                source_limbum=limbum_text,
                normalized_limbum=lex_res.normalized_text,
                accepted=False,
                rejection_stage="SEMANTIC",
                tokens=[t.to_row() for t in lex_res.tokens if t.token_class != "EOF"],
                symbol_hits=lex_res.symbol_hits,
                lexical_errors=[],
                syntax_errors=[],
                semantic_errors=[e.to_dict() for e in sem_errors],
                leftmost_derivation=parse_res.leftmost_derivation,
                ll1_stack_trace=parse_res.stack_trace,
                annotated_parse_tree=parse_res.root.to_dict(),
                annotated_tree_svg=svg,
                ast_ir={},
                gloss_pairs=[],
                interlinear_gloss="",
                english_translation="",
                french_translation="",
                timings_ms={
                    "lexer_ms": round((t1 - t0) * 1000, 3),
                    "parser_ms": round((t2 - t1) * 1000, 3),
                    "semantic_ms": round((t3 - t2) * 1000, 3),
                    "translation_ms": 0.0,
                    "total_ms": round((t3 - t0) * 1000, 3),
                },
            )

        # Phase 4: Syntax-Directed Translation (AST IR, Interlinear Gloss, English & French)
        trans_out = self.translator.translate(parse_res.root, lex_res.tokens)
        t4 = time.perf_counter()

        return CompilationResult(
            source_limbum=limbum_text,
            normalized_limbum=lex_res.normalized_text,
            accepted=True,
            rejection_stage="",
            tokens=[t.to_row() for t in lex_res.tokens if t.token_class != "EOF"],
            symbol_hits=lex_res.symbol_hits,
            lexical_errors=[],
            syntax_errors=[],
            semantic_errors=[],
            leftmost_derivation=parse_res.leftmost_derivation,
            ll1_stack_trace=parse_res.stack_trace,
            annotated_parse_tree=parse_res.root.to_dict(),
            annotated_tree_svg=svg,
            ast_ir=trans_out.ast_ir,
            gloss_pairs=trans_out.gloss_pairs,
            interlinear_gloss=trans_out.interlinear_gloss,
            english_translation=trans_out.english_translation,
            french_translation=trans_out.french_translation,
            timings_ms={
                "lexer_ms": round((t1 - t0) * 1000, 3),
                "parser_ms": round((t2 - t1) * 1000, 3),
                "semantic_ms": round((t3 - t2) * 1000, 3),
                "translation_ms": round((t4 - t3) * 1000, 3),
                "total_ms": round((t4 - t0) * 1000, 3),
            },
        )

    def evaluate_corpus(self, corpus_path: Path | None = None) -> dict[str, Any]:
        """Part 6.B: Run the whole corpus and compare every result against expected accept/reject labels."""
        cpath = corpus_path or DEFAULT_CORPUS_PATH
        payload = json.loads(cpath.read_text(encoding="utf-8"))
        sentences: list[dict[str, Any]] = payload["sentences"]

        results: list[dict[str, Any]] = []
        matched = 0
        for row in sentences:
            comp = self.compile(row["limbum"])
            actual_label = "accept" if comp.accepted else "reject"
            expected_label = row["expected_label"]
            expected_stage = row.get("error_stage", "")
            stage_ok = (comp.rejection_stage == expected_stage) if expected_label == "reject" else comp.accepted
            label_ok = actual_label == expected_label and stage_ok
            if label_ok:
                matched += 1

            err_summary = ""
            if comp.lexical_errors:
                err_summary = f"[{comp.lexical_errors[0]['code']}] {comp.lexical_errors[0]['message']}"
            elif comp.syntax_errors:
                err_summary = f"[{comp.syntax_errors[0]['code']}] {comp.syntax_errors[0]['message']}"
            elif comp.semantic_errors:
                err_summary = f"[{comp.semantic_errors[0]['code']}] {comp.semantic_errors[0]['message']}"

            results.append(
                {
                    "id": row["id"],
                    "limbum": row["limbum"],
                    "category": row["category"],
                    "expected_label": expected_label,
                    "actual_label": actual_label,
                    "expected_stage": expected_stage,
                    "actual_stage": comp.rejection_stage,
                    "passed_check": label_ok,
                    "interlinear_gloss": comp.interlinear_gloss,
                    "english_translation": comp.english_translation or row.get("reference_english", ""),
                    "french_translation": comp.french_translation or row.get("reference_french", ""),
                    "error_detail": err_summary,
                }
            )

        token_stats = compute_corpus_token_statistics(sentences, lexer=self.lexer)
        return {
            "total": len(sentences),
            "matched": matched,
            "accuracy_percent": round(matched * 100.0 / max(len(sentences), 1), 2),
            "all_passed": matched == len(sentences),
            "token_statistics": token_stats,
            "results": results,
        }

    def theory_bundle(self) -> dict[str, Any]:
        """Return complete Automata, LL(1), SLR(1), and Attribute Grammar artifacts for Web Studio & Report."""
        return {
            "automata": build_exam_automata_showcase(),
            "ll1_grammar": self.grammar.to_summary_dict(),
            "slr1_subgrammar": DEFAULT_SLR1.to_summary_dict(),
            "attribute_grammar": ATTRIBUTE_GRAMMAR_SPEC,
        }
