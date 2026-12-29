# Member 3 — Context-Free Grammar, LL(1) & SLR(1) Parser Lead (Part 4 — 20 Marks)

**Presenter:** `[Member 3 Name — Matricule]`  
**Time Limit:** Strict **3 Minutes**

---

## 1. Technical Summary of Your Owned Work
- **Limbum BNF Grammar (`grammar.py`):** 61 productions covering greetings, positive imperatives, bipartite prohibitives (`Fa ... ka!`), SVO statements, TAM markers, post-nominal noun phrases (`NOUN PossOpt AdjListOpt NumOpt DetOpt`), prepositional & infinitive phrases, clause-final negation `ka`, polar `à?` & in-situ Wh-questions (`ndá`, `kɛ́ɛ́`, `fɛ́ɛ́`, `ndǔkɛ́`), and **multi-clause sentences joined by conjunctions** (`kàà` "and", `àmà` "but", `ndǔ` "because").
- **Ambiguity & LL(1) Transformations:**
  1. Showed symmetric conjunction `S -> S CONJ S | Clause` is ambiguous on `C1 kàà C2 àmà C3` (two distinct parse trees) and rewrote it unambiguously.
  2. Applied **Left-Recursion Elimination** on `ClauseList` $\to$ `Clause ConjTail` and `AdjSeq` $\to$ `AdjListOpt`.
  3. Applied **Left Factoring** on `PREP` (`PrepOrInfOpt -> PREP PrepTarget`, factoring `mbe/nà + NP` vs `nà + VERB` infinitives).
  4. Computed exact `FIRST` and `FOLLOW` sets and verified **0 LL(1) parsing table conflicts** across all 25 non-terminals!
- **SLR(1) Bottom-Up Sub-Grammar (`slr.py`):** Built a 10-production Noun-Phrase sub-grammar (`NP' -> NP`, keeping left-recursive `ModList -> ModList Mod` and unfactored `NP -> NOUN ModList | NOUN`), computed **11 canonical LR(0) states**, and proved its **SLR(1) ACTION/GOTO table has 0 shift/reduce and 0 reduce/reduce conflicts**, demonstrating why SLR(1) handles left recursion natively without LL(1)'s grammar rewrites.
- **Table-Driven LL(1) Parser with Panic-Mode Recovery (`parser.py`):** Reconstructs exact **leftmost derivations**, reports `(line, column)` and **expected tokens** on syntax errors (`C40`–`C44`), and uses **Dragon-Book Panic-Mode error recovery** ($\text{SYNC}(A) = \text{FOLLOW}(A) \cup \{\texttt{CONJ}, \texttt{DOT}, \texttt{QMARK}, \texttt{BANG}, \texttt{EOF}\}$) to synchronize and detect multiple syntax errors in a single compound sentence!

---

## 2. Word-for-Word 3-Minute Presentation Script

> "Thank you. As **Member 3 (Grammar and Parser Lead)**, I designed and implemented Part 4 across `grammar.py`, `slr.py`, and `parser.py`.
>
> First, we wrote a comprehensive BNF Context-Free Grammar for Limbum covering simple statements, TAM particles, clause-final negation `ka`, prohibitives `fa ... ka`, polar and Wh-questions, head-initial post-nominal noun phrases, and two clauses joined by conjunctions `kàà`, `àmà`, and `ndǔ`.
>
> Second, we proved that a naive symmetric rule `S -> S CONJ S` is ambiguous on three-clause sentences, rewrote it unambiguously, eliminated immediate left recursion into `Clause ConjTail` and `AdjListOpt`, and applied **left factoring** on `PREP` so prepositional phrases (`nà nsɔ̄`) and `nà`-infinitives (`nà zhē bàà`) share a single deterministic prefix `PREP PrepTarget`. Our automated `FIRST`, `FOLLOW`, and predictive table builder verifies mathematically that the resulting **61-production LL(1) table has zero conflicts**.
>
> Third, for bottom-up comparison, we took the **unfactored, left-recursive 10-production Noun-Phrase sub-grammar**, constructed its **canonical collection of 11 LR(0) item sets**, and built the **SLR(1) ACTION and GOTO table** — proving SLR(1) parses `bōō yàà mbɔ̀ŋ baa fɔ̀` with **zero conflicts** without needing left factoring or left-recursion elimination.
>
> Finally, our table-driven LL(1) parser generates full parse trees and leftmost derivations for valid sentences, and implements **Panic-Mode Error Recovery** using `FOLLOW(A)` and clause delimiters: when a compound sentence has a syntax error in Clause 1 before `kàà`, the parser synchronizes at `kàà` and continues parsing Clause 2 to report all syntax errors in one pass. I now hand over to Member 4 for Semantic Analysis and Translation."
