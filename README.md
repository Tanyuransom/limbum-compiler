# Limbum Compiler — A Mini-Compiler for Limbum (`lmp`, Wimbum)

[![CS4110 Limbum Compiler CI](https://github.com/Tanyuransom/limbum-compiler/actions/workflows/ci.yml/badge.svg)](https://github.com/Tanyuransom/limbum-compiler/actions/workflows/ci.yml)

**Course:** `CS4110` Compiler Construction (Final Examination, Fall 2026)  
**Institution:** Faculty of Information and Communication Technologies, The ICT University  
**Instructor:** Engr. Tanwi Nkiamboh  
**Chosen Cameroonian National Language:** **Limbum (`Nshū Lìmbùm` / Wimbum, ISO 639-3: `lmp`)** — Eastern Grassfields Bantu, Donga-Mantung Division, Northwest Region, Cameroon.

---

## Key Submission Deliverables in This Repository

| Exam Deliverable | File / Location | Summary |
| :--- | :--- | :--- |
| **Final Report (PDF, $\le 30$ pages)** | [`CS4110-Limbum-Compiler-Final-Report.pdf`](./CS4110-Limbum-Compiler-Final-Report.pdf) | **28-page academic report** containing the official ICT-U cover page, rubric traceability matrix, language profile, signed attestation, Thompson NFA + Subset DFA + Hopcroft Min-DFA diagrams & traces, Pumping Lemma proof, 65-rule BNF, `FIRST`/`FOLLOW`, LL(1) & SLR(1) tables, Attribute Grammar, vector Annotated Parse Trees, live UI screenshots, challenges discussion, and 366-word Lexicon Appendix. |
| **Lexicon ($\ge 80$ words)** | [`data/lexicon.csv`](./data/lexicon.csv) · [`data/lexicon.json`](./data/lexicon.json) | **366 verified Unicode-NFC Limbum entries** covering *greetings, family, market, numbers (1–10), food, transport, and school*. |
| **Sentence Corpus ($\ge 40$ sentences)** | [`data/corpus.csv`](./data/corpus.csv) · [`data/corpus.json`](./data/corpus.json) | **50 labelled Limbum sentences**: **34 grammatical (`accept`)** + **16 deliberately ungrammatical (`reject`)** labelled with exact lexical, syntactic, and semantic error codes (`50/50 = 100.0%` automated match). |
| **Language Profile** | [`data/language_profile.json`](./data/language_profile.json) | Formal GACL alphabet (`ɛ, ɔ, ŋ, ə, ʉ, ʔ`), 5 tones, Grassfields Noun Classes (`1/2`, `5/6`, `7/8`, `9/10`), TAM, negation & question profile. |
| **Automated Test Suite** | [`tests/test_cs4110_exam_requirements.py`](./tests/test_cs4110_exam_requirements.py) | **33 `pytest` tests** verifying every exam rubric requirement (`100%` corpus accuracy, NFC equivalence, 0 LL(1) & 0 SLR(1) conflicts, panic-mode recovery, semantic rejections & bidirectional round-trip). |
| **Group Roles & 3-Min Scripts** | [`Group-5-Members-Pack/`](./Group-5-Members-Pack/) | Role allocation, native-speaker attestation, and 3-minute presentation scripts. |

---

## Mapping to CS4110 Exam Components (Parts 1–6)

1. **Part 1 — Language Study & Corpus (`data/`):**
   - Strictly SVO clause structure with strictly **head-initial post-nominal Noun Phrases** (`Noun + Possessive + Adjective + Numeral + Determiner fɔ̀/cɛ́`).
   - Captures tonal minimal quartets such as `bàà` (NOUN *corn-fufu*), `baa` (NUM *two*), `bā` (TAM *recent past*), and `bá` (COP *be*), plus `mū` (NOUN *child*, cl.1) vs `mú` (TAM *general past*).
2. **Part 2 — Automata Theory (`limbum_compiler/alphabet.py`, `limbum_compiler/automata.py`):**
   - Formal input alphabet $\Sigma$, syllable structure `(N)?(C)?(G)?V(V)?(K)?`, and token regexes.
   - Programmatic **Thompson's NFA $\to$ Rabin-Scott Subset DFA $\to$ Hopcroft Minimised DFA** across **4 token classes**, with SVG transition diagrams, state tables, and 3 traced words per class (2 accepted, 1 rejected).
   - **Pumping Lemma proof** demonstrating centre-embedded Limbum relative clauses (`cí`) are non-regular.
3. **Part 3 — Hand-Coded UTF-8 NFC DFA Lexical Analyzer (`limbum_compiler/lexer.py`, `limbum_compiler/symbol_table.py`):**
   - Applies **Unicode NFC** normalization (`unicodedata.normalize("NFC", text)`), checks syllable structure, looks up lexemes in an $O(1)$ Symbol Table, emits the full Token Table, reports `LEX-CHAR`, `LEX-SYLL`, and `LEX-UNKN` with **Levenshtein edit-distance suggestions**, and computes whole-corpus token statistics (`92.08%` tone-marked words).
4. **Part 4 — Context-Free Grammar, LL(1) & SLR(1) Parsing (`limbum_compiler/grammar.py`, `limbum_compiler/slr.py`, `limbum_compiler/parser.py`):**
   - 65-production unambiguous Limbum BNF after ambiguity rewrite, left-recursion elimination, and left factoring (**0 LL(1) conflicts**).
   - 10-production Noun-Phrase sub-grammar **Canonical LR(0) collection (11 states) & conflict-free SLR(1) table (0 conflicts)**.
   - Table-driven predictive LL(1) parser with leftmost derivations, expected-token diagnostics, and **Panic-Mode error recovery**.
5. **Part 5 — Attribute Grammar Semantic Analysis & Translation (`limbum_compiler/semantic.py`, `limbum_compiler/translator.py`):**
   - Synthesized (`syn.*`) and inherited (`inh.*`) attributes enforcing Noun-Class/Numeral agreement (`SEM-NUM-CLASS`), Adjective animacy (`SEM-ADJ-CLASS`), Subject-Marker agreement (`SEM-SM-NUM`, `SEM-SM-REQ`) & Pronoun Anti-Agreement (`SEM-SM-ANTI`), Verb transitivity (`SEM-TRANS`), and Tense-Adverb coherence (`SEM-TENSE-ADV`).
   - Renders vector **SVG Annotated Parse Trees** for both accepted and rejected sentences, plus **AST IR**, **Word-by-Word Leipzig Gloss**, and **English + French translations** (plus bidirectional `English -> Limbum` synthesis in `limbum_compiler/en_to_limbum.py` for live examiner demos).

---

## Environment Setup & Running Instructions

### 1. Create Virtual Environment & Install
```powershell
git clone https://github.com/Tanyuransom/limbum-compiler.git
cd limbum-compiler
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

### 2. Run Whole-Corpus Verification & Automated Tests
```powershell
# Run all 50 corpus sentences against expected accept/reject labels + token statistics:
python -m limbum_compiler --corpus

# Run full pytest verification suite, strict typecheck, and linter:
pytest -v
mypy --strict limbum_compiler tests
ruff check .
```

### 3. Launch as a Standalone Windows Desktop App (or from CLI)
```powershell
# Double-click the native Windows Desktop App (zero black CMD console window):
.\Limbum-Compiler-Studio.exe

# Or install Desktop & Windows Start Menu shortcuts ("Limbum Compiler Studio"):
powershell -ExecutionPolicy Bypass -File .\desktop_app\Install-Desktop-App.ps1

# Analyze & translate a Limbum sentence from CLI:
python -m limbum_compiler "Njiŋwɛ̀ fɔ̀ à mú yɛ̄ bōō mbɔ̀ŋ baa fɔ̀ njinkɔ̀r."

# Compile an English sentence into GACL Limbum (with LL(1) round-trip verification):
python -m limbum_compiler --en "The woman bought three goats at the market."

# Launch Interactive Bidirectional Visual Compiler Studio at http://127.0.0.1:8080:
python -m limbum_compiler --serve --port 8080
```
