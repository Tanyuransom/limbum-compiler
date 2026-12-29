# Member 2 — Automata Theory & Lexical Analyzer Lead (Parts 2 & 3 — 22 Marks)

**Presenter:** `[Member 2 Name — Matricule]`  
**Time Limit:** Strict **3 Minutes**

---

## 1. Technical Summary of Your Owned Work
- **Input Alphabet $\Sigma$ (`alphabet.py`):** Formal union $\Sigma_C \cup \Sigma_V \cup \Sigma_T \cup \Sigma_D \cup \Sigma_P$, normalized first via **Unicode NFC** (`unicodedata.normalize("NFC", text)`) so precomposed and decomposed tone sequences produce identical codepoint streams.
- **Limbum Syllable Structure Regex:** `(N)?(C)?(G)?V(V)?(K)?` where $N \in \{m,n,ŋ\}$, $G \in \{w,y\}$, $V$ is a toned/plain GACL vowel, and $K \in \{p,t,k,ʔ,m,n,ŋ,r,h,y\}$ is the restricted Limbum coda set.
- **Automata Construction Pipeline (`automata.py`):** Implemented **McNaughton-Yamada-Thompson's NFA**, **Rabin-Scott Subset Construction DFA**, and **Hopcroft's Partition-Refinement DFA Minimisation** across **4 token classes** (Syllable Words, Numerals `[1-9][0-9]*|0`, Negation/Question Particles, and TAM Markers), with vector SVG state diagrams and 3 traced words per class (2 accepted, 1 rejected — e.g. `ndap` ✓, `fyɛ́p` ✓, `*bkpt` ✗).
- **Pumping Lemma Proof (`pumping_lemma_demonstration`):** Proves centre-embedded Limbum relative clauses (`(NP cí)^n NP (SM VP)^{n+1}`) are non-regular because pumping $y$ inside the first $p$ tokens creates more subjects than predicates.
- **Hand-Coded DFA Lexer (`lexer.py` & `symbol_table.py`):** Emits full Token Table (`lexeme`, `token_class`, `category`, `attributes`, `line`, `column`), catches `LEX-CHAR` (`@`), `LEX-SYLL` (`bkpt`, `ndapkt`), and `LEX-UNKN` (`njiŋwɛɛ` $\to$ suggests `'njiŋwɛ̀'` via tone-aware Levenshtein edit distance), and computes whole-corpus token statistics (**over 92.08% of corpus words carry explicit tone marks**).

---

## 2. Word-for-Word 3-Minute Presentation Script

> "Thank you. As **Member 2 (Automata and Lexical Analyzer Lead)**, I implemented Parts 2 and 3 in `alphabet.py`, `automata.py`, `symbol_table.py`, and `lexer.py`.
>
> First, we formalized Limbum's input alphabet $\Sigma$ and regular expressions for words, numerals, punctuation, TAM particles, negation/question particles, and Limbum's phonological syllable structure **`(N)?(C)?(G)?V(V)?(K)?`**, where codas $K$ are strictly restricted to stops `p, t, k, ʔ`, nasals `m, n, ŋ`, `r`, `h`, and glide `y`.
>
> Second, for **four token classes** — exceeding the three-class requirement — our engine constructs the $\varepsilon$-NFA via **Thompson's construction**, converts it to a deterministic automaton via **Subset Construction**, and reduces state count via **Hopcroft's Minimisation**. For example, on our syllable DFA, `ndap` (`N-C-V-K`) and `fyɛ́p` (`C-G-V-K`) halt in accepting states, whereas `*bkpt` is rejected immediately for lacking a vowel nucleus. Next, using the **Pumping Lemma**, we proved that Limbum centre-embedded relative clauses marked by `cí` require matching $n+1$ subjects with $n+1$ predicates in nested order — proving Limbum is non-regular and requires a Context-Free Grammar.
>
> Third, our hand-coded UTF-8 DFA Lexer applies **Unicode NFC normalization** at entry — verified by unit tests proving NFD-typed tones and NFC-typed tones produce identical token tables. Every word is validated against our syllable rules and looked up in an $O(1)$ Symbol Table. The lexer distinguishes three exact error classes with line and column numbers: **`LEX-CHAR`** for illegal characters like `@`, **`LEX-SYLL`** for phonotactic violations like `ndapkt`, and **`LEX-UNKN`** for unknown words like `njiŋwɛɛ`, using dynamic-programming **Levenshtein edit distance** to suggest `'njiŋwɛ̀'`. Running across all 50 corpus sentences, over **92.08% of word tokens carry explicit tone marks**. I now pass to Member 3 for Grammar and Parsing."
