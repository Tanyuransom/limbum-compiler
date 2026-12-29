# Member 5 — Integration, Automated Testing, Report & Live Demo Lead (Part 6 — 8 Marks)

**Presenter:** `[Member 5 Name — Matricule]`  
**Time Limit:** Strict **3 Minutes** + **Live Examiner Sentence Demo**

---

## 1. Technical Summary of Your Owned Work
- **Unified Compiler Pipeline & Corpus Evaluator (`pipeline.py`, `cli.py`):** Integrates DFA Lexer $\to$ Table-Driven Panic-Mode LL(1) Parser $\to$ Attribute-Grammar Semantic Analyzer $\to$ Bilingual Translator, with `--corpus` evaluating all **50 corpus sentences** (`34 accept` + `16 reject`) at **100.0% label & stage accuracy (`50/50`)** in under 50 ms.
- **Automated `pytest` Suite (`tests/test_cs4110_exam_requirements.py`):** Automated tests verifying Unicode NFC vs NFD tone equivalence, syllable conformance of all 165 lexicon words, NFA/DFA/Min-DFA traces, 0 conflicts in LL(1) & SLR(1), panic-mode multi-error recovery, all semantic agreement rules, and 100% corpus agreement.
- **Interactive Visual Compiler Studio (`limbum_compiler/web/`):** Local zero-dependency web app at `http://127.0.0.1:8080` featuring a **clickable Cameroon GACL & Tone Virtual Keyboard** (`ɛ, ɔ, ŋ, ə, ʉ, ʔ` + tones) so any sentence proposed live by examiners can be entered and compiled in real time with instant SVG Annotated Parse Trees, Automata diagrams, LL(1)/SLR(1) tables, and 50-sentence benchmark matrix.
- **Key Computational Challenges of Processing Limbum (Report Section 6.A.v):**
  1. **Unicode Tone Representation:** Combining marks on GACL vowels (`ɛ̀`, `ɔ̄`, `ə̄`, `ʉ̄`) remain multi-codepoint sequences even in Unicode NFC, requiring grapheme-aware DFA segmentation.
  2. **High Tonal Functional Load:** Minimal quartets like `{bàà, baa, bā, bá}` mean tone omission collapses nouns, numerals, TAM markers, and copulas.
  3. **Asymmetric Grassfields Agreement:** Alternating noun-class prefixes (`1/2 Ø-/bìì-`, `5/6 r-/m-`, `7/8 à-/bì-`, `9/10 invariant`) interact with Pronoun Anti-Agreement.
  4. **Dialectal & Spelling Variation:** Northern (*Nlintii*), Central (*Nlila*), and Southern (*Nliyə*) pronunciation differences require standardized WILA/GACL orthography and Levenshtein spell-suggestion.

---

## 2. Word-for-Word 3-Minute Presentation Script

> "Thank you. As **Member 5 (Integration, Verification, and Live Demo Lead)**, I integrated all compiler stages into our CLI, automated test harness, Visual Compiler Studio, and Final Report.
>
> First, our automated `pytest` verification suite and `python -m limbum_compiler --corpus` harness execute all **50 corpus sentences** — 34 valid and 16 error-labelled invalid — achieving **50 out of 50 (100% accuracy)** not only on `accept` versus `reject`, but also matching the exact rejection phase (`LEXICAL`, `SYNTACTIC`, or `SEMANTIC`). Our tests also verify Unicode NFD-to-NFC equivalence, zero LL(1) and SLR(1) conflicts, and panic-mode multi-error recovery.
>
> Second, processing Limbum revealed four fascinating compiler-engineering challenges: (1) GACL vowels like `ɛ̀` and `ɔ̄` have no single precomposed Unicode codepoint even after NFC normalization, requiring a grapheme-cluster phonological layer in our DFA; (2) tones carry heavy grammatical load across minimal sets like `bàà, baa, bā, bá`; (3) invariant Class 9/10 nouns dynamically shift clause agreement to plural `yí` only when modified by numerals $\ge 2$; and (4) speaker tone-omission habits make tone-aware Levenshtein suggestions essential.
>
> Finally, for our **Live Demonstration**, we built **Limbum Visual Compiler Studio** running offline at `127.0.0.1:8080` with an integrated **Cameroon GACL & Tone Keyboard**. Examiners, please propose any Limbum sentence — valid or with deliberate spelling, word-order, or agreement errors — and we will compile it live on screen right now!"
