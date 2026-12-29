"""Comprehensive CS4110 Final Exam Verification Suite covering Parts 1, 2, 3, 4, 5, and 6."""

from __future__ import annotations

import json
import threading
import unicodedata
import urllib.request

import pytest

from limbum_compiler.alphabet import validate_limbum_syllables
from limbum_compiler.automata import build_exam_automata_showcase
from limbum_compiler.cli import main as cli_main
from limbum_compiler.grammar import DEFAULT_GRAMMAR
from limbum_compiler.pipeline import DEFAULT_CORPUS_PATH, LimbumCompilerPipeline
from limbum_compiler.slr import DEFAULT_SLR1
from limbum_compiler.symbol_table import DEFAULT_DATA_DIR
from limbum_compiler.web.server import create_http_server


@pytest.fixture(scope="module")
def pipeline() -> LimbumCompilerPipeline:
    return LimbumCompilerPipeline()


# =====================================================================
# PART 1: LANGUAGE PROFILE, >=80-WORD LEXICON & >=40-SENTENCE CORPUS
# =====================================================================


def test_part1_language_profile_and_lexicon_coverage(pipeline: LimbumCompilerPipeline) -> None:
    profile = json.loads((DEFAULT_DATA_DIR / "language_profile.json").read_text(encoding="utf-8"))
    assert profile["iso_639_3"] == "lmp"
    assert len(pipeline.symbol_table.entries) >= 80  # 165 words
    assert (DEFAULT_DATA_DIR / "lexicon.csv").is_file()
    assert (DEFAULT_DATA_DIR / "corpus.csv").is_file()

    required_domains = {"greetings", "family", "market", "numbers", "food", "transport", "school"}
    actual_domains = {e.domain for e in pipeline.symbol_table.entries}
    assert required_domains <= actual_domains

    # Every word in the lexicon must conform to Limbum syllable structure
    for entry in pipeline.symbol_table.entries:
        ok, msg = validate_limbum_syllables(entry.word)
        assert ok, f"Lexicon word {entry.word!r} failed syllable check: {msg}"


def test_part1_corpus_minimum_sizes() -> None:
    corpus = json.loads(DEFAULT_CORPUS_PATH.read_text(encoding="utf-8"))["sentences"]
    accepted = [s for s in corpus if s["expected_label"] == "accept"]
    rejected = [s for s in corpus if s["expected_label"] == "reject"]
    assert len(corpus) >= 40
    assert len(accepted) >= 30
    assert len(rejected) >= 10


# =====================================================================
# PART 2: AUTOMATA (THOMPSON NFA -> SUBSET DFA -> MIN-DFA & PUMPING LEMMA)
# =====================================================================


def test_part2_thompson_subset_hopcroft_and_traces() -> None:
    showcase = build_exam_automata_showcase()
    classes = showcase["token_classes"]
    assert len(classes) >= 3  # 4 token classes built

    for cls in classes:
        assert cls["nfa"]["state_count"] >= cls["dfa_state_count"] >= cls["min_dfa_state_count"] >= 2
        assert "<svg" in cls["min_dfa_svg"]
        traces = cls["traces"]
        assert len(traces) == 3
        assert traces[0]["accepted"] is True
        assert traces[1]["accepted"] is True
        assert traces[2]["accepted"] is False

    pl = showcase["pumping_lemma"]
    assert pl["witness_counts"]["grammatical"] is True
    assert pl["pumped_counts"]["grammatical"] is False


# =====================================================================
# PART 3: UTF-8 UNICODE-NFC DFA LEXER, LEXICAL ERRORS & TOKEN STATS
# =====================================================================


def test_part3_unicode_nfc_equivalence_for_decomposed_tones(pipeline: LimbumCompilerPipeline) -> None:
    nfc_sent = "Njiŋwɛ̀ fɔ̀ à mú nāā bàà."
    nfd_sent = unicodedata.normalize("NFD", nfc_sent)
    assert nfc_sent != nfd_sent  # byte representations differ before NFC normalization

    res_nfc = pipeline.compile(nfc_sent)
    res_nfd = pipeline.compile(nfd_sent)
    assert res_nfc.accepted is True
    assert res_nfd.accepted is True
    assert res_nfc.normalized_limbum == res_nfd.normalized_limbum
    assert res_nfc.english_translation == res_nfd.english_translation


def test_part3_lexical_errors_invalid_char_syllable_and_edit_distance(
    pipeline: LimbumCompilerPipeline,
) -> None:
    # 1. Invalid character outside Σ
    r_char = pipeline.compile("Njiŋwɛ̀ @ à mú yū bàà.")
    assert not r_char.accepted and r_char.rejection_stage == "LEXICAL"
    assert r_char.lexical_errors[0]["code"] == "LEX-CHAR"

    # 2. Syllable-structure violation (no vowel / illegal coda cluster)
    r_syll = pipeline.compile("Nfɔ̄r à mú yɛ̄ bkpt fɔ̀.")
    assert not r_syll.accepted and r_syll.rejection_stage == "LEXICAL"
    assert r_syll.lexical_errors[0]["code"] == "LEX-SYLL"

    # 3. Unknown misspelled word with Levenshtein suggestion
    r_unk = pipeline.compile("Njiŋwɛɛ fɔ̀ à mú nāā bàà.")
    assert not r_unk.accepted and r_unk.rejection_stage == "LEXICAL"
    assert r_unk.lexical_errors[0]["code"] == "LEX-UNKN"
    assert "njiŋwɛ̀" in r_unk.lexical_errors[0]["suggestions"]


def test_part3_tonal_minimal_quartet_disambiguation(pipeline: LimbumCompilerPipeline) -> None:
    # Verify Limbum tonal minimal pairs/quartet: bàà (NOUN fufu), baa (NUM two), bā (TAM PST1), bá (COP be),
    # and mū (NOUN child) vs mú (TAM PST2)
    lex = pipeline.lexer.tokenize("Mū mú bā bá baa bàà")
    classes = [t.token_class for t in lex.tokens if t.token_class != "EOF"]
    assert classes == ["NOUN", "TAM", "TAM", "COP", "NUM", "NOUN"]


# =====================================================================
# PART 4: CONFLICT-FREE LL(1) & SLR(1) TABLES + PANIC-MODE RECOVERY
# =====================================================================


def test_part4_ll1_and_slr1_tables_have_zero_conflicts(pipeline: LimbumCompilerPipeline) -> None:
    assert DEFAULT_GRAMMAR.conflicts == []
    assert len(DEFAULT_SLR1.productions) >= 7  # 10 productions (augmented)
    assert DEFAULT_SLR1.conflicts == []

    # Verify SLR(1) bottom-up shift-reduce parser accepts rich post-nominal Limbum NP
    np_lex = pipeline.lexer.tokenize("bōō yàà mbɔ̀ŋ baa fɔ̀")
    slr_res = DEFAULT_SLR1.parse_np_tokens(np_lex.tokens)
    assert slr_res["accepted"] is True

    # And rejects pre-nominal adjective NP '*mbōŋ ndap'
    bad_np_lex = pipeline.lexer.tokenize("mbōŋ ndap")
    bad_slr = DEFAULT_SLR1.parse_np_tokens(bad_np_lex.tokens)
    assert bad_slr["accepted"] is False


def test_part4_panic_mode_recovery_continues_after_syntax_error(
    pipeline: LimbumCompilerPipeline,
) -> None:
    # Clause 1 has a dangling preposition syntax error before 'kàà', Clause 2 also has pre-nominal 'fɔ̀ mū':
    # Panic-mode synchronizes at 'kàà' and continues parsing Clause 2 to detect BOTH syntax errors!
    res = pipeline.compile("Mūŋwàʔ fɔ̀ à mú dù mbe kàà fɔ̀ mū à mú lī.")
    assert not res.accepted and res.rejection_stage == "SYNTACTIC"
    assert len(res.syntax_errors) >= 2
    assert any("Panic-mode" in e["recovery_action"] for e in res.syntax_errors)


# =====================================================================
# PART 5: ATTRIBUTE GRAMMAR SEMANTIC CHECKS, ANNOTATED TREES & TRANSLATION
# =====================================================================


@pytest.mark.parametrize(
    ("bad_sentence", "expected_code"),
    [
        ("Mū mbɔ̀ŋ baa fɔ̀ à mú vʉ̄.", "SEM-NUM-CLASS"),
        ("Tàà yàà à mú yū mkār fɛ́ mɔ̀ʔsir.", "SEM-NUM-CLASS"),
        ("Bōō fɔ̀ à mú zhē bàà.", "SEM-SM-NUM"),
        ("Mɛ̀ à mú dù mbe ntàh fɔ̀.", "SEM-SM-ANTI"),
        ("Njiŋwɛ̀ fɔ̀ mú nāā bàà.", "SEM-SM-REQ"),
        ("Nfɔ̄r à mú dù mbe Nkàmbɛ̀ àyàŋsè.", "SEM-TENSE-ADV"),
        ("Mū fɔ̀ à mú līī bàà.", "SEM-TRANS"),
        ("Ndap njī fɔ̀ à bá mbōŋ.", "SEM-ADJ-CLASS"),
    ],
)
def test_part5_syntactically_valid_but_semantically_wrong_sentences_rejected(
    pipeline: LimbumCompilerPipeline,
    bad_sentence: str,
    expected_code: str,
) -> None:
    res = pipeline.compile(bad_sentence)
    assert res.accepted is False
    assert res.rejection_stage == "SEMANTIC"
    codes = {e["code"] for e in res.semantic_errors}
    assert expected_code in codes
    # Must still generate an Annotated Parse Tree SVG highlighting the semantic violation!
    assert "<svg" in res.annotated_tree_svg
    assert expected_code in res.annotated_tree_svg


def test_part5_gloss_and_bilingual_translation_on_accepted_sentence(
    pipeline: LimbumCompilerPipeline,
) -> None:
    res = pipeline.compile("Njiŋwɛ̀ fɔ̀ à mú yɛ̄ bōō mbɔ̀ŋ baa fɔ̀ njinkɔ̀r.")
    assert res.accepted is True
    assert "woman(cl.1)" in res.interlinear_gloss
    assert "children(cl.2)" in res.interlinear_gloss
    assert res.english_translation == "The woman saw the two good children yesterday."
    assert "femme" in res.french_translation.lower()
    assert "enfants" in res.french_translation.lower()
    assert "<svg" in res.annotated_tree_svg


# =====================================================================
# PART 6.B: AUTOMATED WHOLE-CORPUS ACCEPT/REJECT VERIFICATION + CLI/WEB
# =====================================================================


def test_part6_whole_corpus_matches_expected_accept_reject_labels(
    pipeline: LimbumCompilerPipeline,
) -> None:
    report = pipeline.evaluate_corpus()
    mismatches = [r for r in report["results"] if not r["passed_check"]]
    assert mismatches == [], f"Corpus mismatches: {mismatches}"
    assert report["all_passed"] is True
    assert report["accuracy_percent"] == 100.0
    assert report["token_statistics"]["tone_marked_percentage"] > 50.0


def test_cli_and_http_studio_endpoints(pipeline: LimbumCompilerPipeline) -> None:
    assert cli_main(["--corpus"]) == 0
    assert cli_main(["Njiŋwɛ̀ fɔ̀ à mú nāā bàà."]) == 0
    assert cli_main(["Bōō fɔ̀ à mú zhē bàà."]) == 1

    server = create_http_server(host="127.0.0.1", port=0, pipeline=pipeline)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=5) as r:
            health = json.loads(r.read().decode("utf-8"))
            assert health["status"] == "ok"
            assert health["ll1_conflict_free"] is True

        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/compile",
            data=json.dumps({"text": "Wɛ̀ mú yɛ̄ ŋwɛ̀tūū fɔ̀ à?"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r2:
            comp = json.loads(r2.read().decode("utf-8"))
            assert comp["accepted"] is True
            assert comp["english_translation"] == "Did you see the teacher?"
    finally:
        server.shutdown()
        server.server_close()


# =====================================================================
# BIDIRECTIONAL EXTENSION: ENGLISH -> LIMBUM COMPILER & ROUND-TRIP LL(1)
# =====================================================================


@pytest.mark.parametrize(
    ("english_input", "expected_limbum"),
    [
        ("The woman saw the two good children yesterday.", "Njiŋwɛ̀ fɔ̀ à mú yɛ̄ bōō mbɔ̀ŋ baa fɔ̀ njinkɔ̀r."),
        ("The woman bought three goats at the market.", "Njiŋwɛ̀ fɔ̀ à mú yū mbī tār mbe ntàh fɔ̀."),
        ("Did you see the teacher?", "Wɛ̀ mú yɛ̄ ŋwɛ̀tūū fɔ̀ à?"),
        ("What did you buy at the market?", "Wɛ̀ mú yū kɛ́ɛ́ mbe ntàh fɔ̀?"),
        ("Where did the men go?", "Bììmbàŋ fɔ̀ yí mú dù fɛ́ɛ́?"),
        ("Who brought ten pens?", "Ndá à mú rɛ̄ɛ̄ ntīŋwàʔ ryūm?"),
        ("I want to eat hot fufu.", "Mɛ̀ kɔ̄ŋ nà zhē bàà lūŋ."),
        ("My father is a teacher.", "Tàà yàà à bá ŋwɛ̀tūū."),
        ("The house is very big.", "Ndap fɔ̀ à bá mbōŋ ngáŋ."),
        ("He didn't come yesterday.", "Í mú vʉ̄ njinkɔ̀r ka."),
        ("Do not drink the bad water!", "Fa nō mdzə̄ bɛbɛp fɔ̀ ka!"),
        (
            "My mother cooked fufu and my father brought meat.",
            "Màà yàà à mú nāā bàà kàà tàà yàà à mú rɛ̄ɛ̄ nyàm.",
        ),
        ("Our friends will come tomorrow.", "Bììnsɔ̄ yɛ̀r yí bē vʉ̄ àyàŋsè."),
    ],
)
def test_bidirectional_english_to_limbum_and_ll1_roundtrip(
    pipeline: LimbumCompilerPipeline,
    english_input: str,
    expected_limbum: str,
) -> None:
    res = pipeline.compile_english(english_input)
    assert res["accepted"] is True
    assert res["limbum_translation"] == expected_limbum
    assert res["roundtrip_ll1_verified"] is True
    assert "<svg" in res["annotated_tree_svg"]


def test_bidirectional_english_phrases_and_error_diagnostics(
    pipeline: LimbumCompilerPipeline,
) -> None:
    # Standalone phrase
    p_res = pipeline.compile_english("the two good children")
    assert p_res["accepted"] is True
    assert p_res["limbum_translation"] == "Bōō mbɔ̀ŋ baa fɔ̀"

    # Misspelled English word -> edit-distance suggestion
    e_lex = pipeline.compile_english("The womann cooked fufu.")
    assert e_lex["accepted"] is False
    assert e_lex["rejection_stage"] == "LEXICAL"
    assert "woman" in e_lex["lexical_errors"][0]["suggestions"]

    # English number disagreement -> SEM-NUM-CLASS
    e_sem = pipeline.compile_english("Two child came yesterday.")
    assert e_sem["accepted"] is False
    assert e_sem["rejection_stage"] == "SEMANTIC"
    assert e_sem["semantic_errors"][0]["code"] == "SEM-NUM-CLASS"

    # CLI --en flag
    assert cli_main(["--en", "The woman bought three goats at the market."]) == 0
