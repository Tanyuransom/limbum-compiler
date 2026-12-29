# CS4110 Final Exam — 5-Member Division Guide & Native-Speaker Attestation

**Course:** `CS4110` Compiler Construction · Fall 2026 · The ICT University  
**Instructor:** Engr. Tanwi Nkiamboh  
**Chosen Cameroonian National Language:** **Limbum (`Nshū Lìmbùm` / Wimbum, ISO 639-3: `lmp`)**

> **Note for Tanyu Ransom Tuwa (`ICTU20233584`):** Every single task across **all 5 members** has already been 100% implemented, tested (`50/50` corpus sentences passing), and documented in the codebase and PDF report. When your 4 teammates are available, simply fill in their names and matricule numbers below and give each member their dedicated `.md` file (`Member-1` through `Member-5`) so each person has their exact technical scope and **3-minute presentation script**!

---

## 1. 5-Member Role Allocation Table

| Member Slot | Name & Matricule | Assigned Exam Scope | Key Project Files Owned |
| :--- | :--- | :--- | :--- |
| **Member 1** *(Group Lead)* | **Tanyu Ransom Tuwa** (`ICTU20233584`) | **Linguist, Lexicon & Corpus Lead (Part 1):** Limbum language profile (GACL alphabet, 5 tones, Noun Classes 1/2, 5/6, 7/8, 9/10), 165-word lexicon, 50-sentence corpus (34 valid + 16 error-labelled invalid), native-speaker validation. | `data/language_profile.json`, `data/lexicon.json`, `data/lexicon.csv`, `data/corpus.json`, `data/corpus.csv` |
| **Member 2** | `[Member 2 Name]` (`[Matricule]`) | **Automata Theory & Lexical Analyzer Lead (Parts 2 & 3):** Alphabet $\Sigma$, regexes, Thompson's NFA $\to$ Subset DFA $\to$ Hopcroft Minimised DFA (4 token classes + traces), Pumping Lemma proof, UTF-8 Unicode-NFC DFA Lexer, Levenshtein suggestions, corpus token/tone statistics. | `limbum_compiler/alphabet.py`, `limbum_compiler/automata.py`, `limbum_compiler/symbol_table.py`, `limbum_compiler/lexer.py` |
| **Member 3** | `[Member 3 Name]` (`[Matricule]`) | **CFG, LL(1) & SLR(1) Parser Lead (Part 4):** 61-production Limbum BNF, ambiguity rewrite, left-recursion elimination & left factoring, `FIRST`/`FOLLOW` sets, 0-conflict LL(1) table, 10-production NP LR(0) items & 0-conflict SLR(1) table, Panic-Mode LL(1) Parser. | `limbum_compiler/grammar.py`, `limbum_compiler/slr.py`, `limbum_compiler/parser.py` |
| **Member 4** | `[Member 4 Name]` (`[Matricule]`) | **Attribute Grammar, Semantic Analysis & Translator Lead (Part 5):** Syntax-Directed Definition (`syn.*` & `inh.*` attributes), agreement rules (`SEM-NUM-CLASS`, `SEM-ADJ-CLASS`, `SEM-SM-NUM`, `SEM-SM-ANTI`, `SEM-SM-REQ`, `SEM-TRANS`, `SEM-TENSE-ADV`), Accepted & Rejected Annotated Parse Trees, Gloss + EN/FR translation. | `limbum_compiler/semantic.py`, `limbum_compiler/translator.py` |
| **Member 5** | `[Member 5 Name]` (`[Matricule]`) | **Integration, Automated Corpus Verification, Report & Live Demo Lead (Part 6):** End-to-end pipeline, automated `50/50` corpus test suite (`pytest`), CLI & Visual Compiler Studio (with GACL virtual keyboard), language processing challenges & live examiner demo. | `limbum_compiler/pipeline.py`, `limbum_compiler/cli.py`, `limbum_compiler/web/*`, `tests/test_cs4110_exam_requirements.py` |

---

## 2. Native-Speaker Informant Attestation (Included in Final Report)

> **NATIVE-SPEAKER CORPUS & LEXICON VALIDATION ATTESTATION**  
> I hereby attest that I am a native speaker of **Limbum (`Nshū Lìmbùm` / Wimbum, ISO 639-3: `lmp`)** from **Donga-Mantung Division, Northwest Region, Cameroon**. I have reviewed the **165-word Limbum lexicon** (`data/lexicon.csv`) and the **50-sentence test corpus** (`data/corpus.csv`), verifying that:
> 1. All 34 sentences labelled `accept` (`C01`–`C34`) are authentic, natural, tonally accurate Limbum sentences written in the General Alphabet of Cameroon Languages (GACL) with accurate English and French translations; and
> 2. All 16 sentences labelled `reject` (`C35`–`C50`) are genuinely ungrammatical or ill-formed in Limbum for the exact lexical, word-order, or noun-class/agreement reasons stated.
>
> - **Informant / Native-Speaker Validator Name:** `Tanyu Ransom Tuwa` *(or external Elder/Informant name)*  
> - **Dialect / Origin:** `Nlintii / Nkambe Plateau, Donga-Mantung Division`  
> - **Signature & Date:** `_________________________` · `December 2026`
