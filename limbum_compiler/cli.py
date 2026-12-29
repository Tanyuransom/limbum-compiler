"""Command-Line Interface (CLI) for the CS4110 Limbum National-Language Mini-Compiler."""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from collections.abc import Sequence

from limbum_compiler.pipeline import CompilationResult, LimbumCompilerPipeline
from limbum_compiler.web.server import create_http_server


def _configure_utf8() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")


def format_compilation_report(res: CompilationResult) -> str:
    lines: list[str] = [
        "=" * 78,
        " CS4110 LIMBUM (WIMBUM, ISO 639-3: lmp) MINI-COMPILER TRACE",
        "=" * 78,
        f"  Input (Limbum NFC) : {res.normalized_limbum}",
        f"  Verdict            : {'ACCEPTED' if res.accepted else f'REJECTED ({res.rejection_stage} ERROR)'}",
        "-" * 78,
        "  1. TOKEN TABLE (DFA Lexical Analysis):",
    ]
    for tok in res.tokens:
        attrs = ", ".join(f"{k}={v}" for k, v in tok["attributes"].items()) or "-"
        lines.append(
            f"     ({tok['line']}:{tok['column']:02d}) {tok['lexeme']:<12} | {tok['token_class']:<10} | {tok['category']:<11} | {attrs}"
        )

    if res.lexical_errors:
        lines.append("  [LEXICAL ERRORS]:")
        for err in res.lexical_errors:
            lines.append(f"     * [{err['code']}] (line {err['line']}, col {err['column']}) {err['message']}")
        lines.append("=" * 78)
        return "\n".join(lines)

    if res.syntax_errors:
        lines.append("  2. SYNTACTIC ANALYSIS (Table-Driven LL(1) + Panic-Mode Recovery): REJECTED")
        for err in res.syntax_errors:
            lines.append(f"     * [{err['code']}] {err['message']}")
            lines.append(f"       Recovery: {err['recovery_action']}")
        lines.append("=" * 78)
        return "\n".join(lines)

    lines.append(
        f"  2. SYNTACTIC ANALYSIS (LL(1)) : ACCEPTED ({len(res.leftmost_derivation)} derivation steps)"
    )

    if res.semantic_errors:
        lines.append("  3. SEMANTIC ANALYSIS (Attribute Grammar): REJECTED")
        for err in res.semantic_errors:
            lines.append(f"     * [{err['code']} - {err['rule_name']}] {err['message']}")
        lines.append("=" * 78)
        return "\n".join(lines)

    lines.append("  3. SEMANTIC ANALYSIS          : ACCEPTED (All class, number, SM, transitivity & tense rules passed)")
    lines.append("-" * 78)
    lines.append(f"  Word-by-Word Gloss : {res.interlinear_gloss}")
    lines.append(f"  English Translation: {res.english_translation}")
    lines.append(f"  French Translation : {res.french_translation}")
    lines.append(f"  Compile Latency    : {res.timings_ms.get('total_ms', 0.0):.2f} ms")
    lines.append("=" * 78)
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    _configure_utf8()
    ap = argparse.ArgumentParser(
        prog="limbum_compiler",
        description="CS4110 Final Exam: Limbum (Wimbum, ISO 639-3: lmp) National-Language Mini-Compiler",
    )
    ap.add_argument("sentence", nargs="?", help="Limbum sentence to analyze and translate")
    ap.add_argument("--en", metavar="ENGLISH", help="Compile an English phrase or sentence into Limbum (lmp)")
    ap.add_argument("--corpus", action="store_true", help="Run automated evaluation on the full 50-sentence corpus")
    ap.add_argument("--stats", action="store_true", help="Print whole-corpus lexical token & tone statistics")
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")
    ap.add_argument("--repl", action="store_true", help="Interactive Limbum terminal loop")
    ap.add_argument("--serve", action="store_true", help="Launch Visual Compiler Studio web app")
    ap.add_argument("--host", default="127.0.0.1", help="Host for --serve (default: 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8080, help="Port for --serve (default: 8080)")
    ap.add_argument("--open-browser", action="store_true", help="Open browser automatically with --serve")
    args = ap.parse_args(argv)

    pipeline = LimbumCompilerPipeline()

    if args.serve:
        httpd = create_http_server(host=args.host, port=args.port, pipeline=pipeline)
        url = f"http://{args.host}:{args.port}"
        print(f"CS4110 Limbum Visual Compiler Studio running at {url}")
        if args.open_browser:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server.")
        finally:
            httpd.server_close()
        return 0

    if args.corpus or args.stats:
        report = pipeline.evaluate_corpus()
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            stats = report["token_statistics"]
            print("=" * 78)
            print(
                f" CORPUS VERIFICATION: {report['matched']}/{report['total']} MATCHED EXPECTED LABELS ({report['accuracy_percent']}%)"
            )
            print("=" * 78)
            if args.corpus:
                for r in report["results"]:
                    mark = "PASS" if r["passed_check"] else "FAIL"
                    extra = r["english_translation"] if r["actual_label"] == "accept" else r["error_detail"]
                    print(
                        f"  [{mark}] {r['id']} ({r['expected_label']:<6} -> {r['actual_label']:<6}) {r['limbum']}  ==>  {extra}"
                    )
                print("-" * 78)
            print(
                f"  Token Stats: {stats['total_tokens_excluding_eof']} total tokens | "
                f"{stats['total_word_tokens']} words | "
                f"{stats['toned_word_tokens']} tone-marked ({stats['tone_marked_percentage']}%)"
            )
            top_w = ", ".join(f"{x['word']}({x['count']})" for x in stats["most_frequent_words"][:8])
            print(f"  Top Words  : {top_w}")
            print("=" * 78)
        return 0 if report["all_passed"] else 1

    if args.repl:
        print("CS4110 Limbum Mini-Compiler REPL (type 'exit' to quit):")
        while True:
            try:
                line = input("limbum> ").strip()
            except EOFError:
                break
            if not line or line.lower() in ("exit", "quit"):
                break
            print(format_compilation_report(pipeline.compile(line)))
        return 0

    if args.en:
        en_res = pipeline.compile_english(args.en)
        if args.json:
            print(json.dumps(en_res, ensure_ascii=False, indent=2))
        else:
            print("=" * 78)
            print(" BIDIRECTIONAL ENGLISH -> LIMBUM (WIMBUM, lmp) COMPILER TRACE")
            print("=" * 78)
            print(f"  Input (English)    : {en_res['source_english']}")
            print(f"  Verdict            : {'ACCEPTED' if en_res['accepted'] else 'REJECTED (' + en_res['rejection_stage'] + ')'}")
            if en_res["accepted"]:
                print(f"  Limbum Output      : {en_res['limbum_translation']}")
                print(f"  Round-Trip LL(1)   : {'VERIFIED' if en_res['roundtrip_ll1_verified'] else 'PHRASE'}")
                print(f"  Word-by-Word Gloss : {en_res['interlinear_gloss']}")
                print(f"  French Translation : {en_res['french_translation']}")
                print(f"  Limbum Rules       : {', '.join(en_res['applied_rules'])}")
            else:
                for e in (*en_res["lexical_errors"], *en_res["syntax_errors"], *en_res["semantic_errors"]):
                    print(f"  * [{e['code']}] {e['message']}")
            print("=" * 78)
        return 0 if en_res["accepted"] else 1

    if args.sentence:
        res = pipeline.compile(args.sentence)
        if args.json:
            print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(format_compilation_report(res))
        return 0 if res.accepted else 1

    ap.print_help()
    return 0
