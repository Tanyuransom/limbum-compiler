# Member 4 — Attribute Grammar, Semantic Analysis & Translator Lead (Part 5 — 12 Marks)

**Presenter:** `[Member 4 Name — Matricule]`  
**Time Limit:** Strict **3 Minutes**

---

## 1. Technical Summary of Your Owned Work
- **Syntax-Directed Definition / Attribute Grammar (`semantic.py`):** Combines **synthesized attributes** (`syn.noun_class`, `syn.number`, `syn.person`, `syn.animacy`, `syn.tense`, `syn.modality`) and **inherited attributes** (`inh.head_class`, `inh.head_lex_num`, `inh.subj_num`, `inh.subj_kind`, `inh.clause_tense`) evaluated over the LL(1) parse tree.
- **Implemented Limbum Semantic Agreement Rules:**
  1. **`SEM-NUM-CLASS`:** Head Noun class/number inherited into `NumOpt` — rejects singular Class 1/5/7 nouns with plural numerals (`*Mū mbɔ̀ŋ baa fɔ̀` $\to$ suggests Class 2 `'bōō'`) and plural Class 2/6/8 nouns with singular `mɔ̀ʔsir` (`*mkār fɛ́ mɔ̀ʔsir` $\to$ suggests Class 5 `'rkār'`).
  2. **`SEM-ADJ-CLASS`:** Head Noun animacy inherited into `AdjListOpt` / `Complement` — rejects `[+ANIM]`/`[+HUM]` adjectives like `njī` ("hungry") on inanimate nouns like `ndap` ("house").
  3. **`SEM-SM-NUM` & `SEM-SM-REQ`:** Subject class/number inherited into `SMOpt` — enforces singular `'à'` vs plural `'yí'` (`*Bōō fɔ̀ à mú zhē bàà` rejected because Class 2 `bōō` requires `'yí'`).
  4. **`SEM-SM-ANTI`:** Enforces Limbum **Pronoun Anti-Agreement** (`*Mɛ̀ à mú dù...` rejected because personal pronoun `mɛ̀` forbids `'à'`).
  5. **`SEM-TRANS`:** Checks verb transitivity (`INTRANS` verbs like `līī` "sleep" reject direct objects like `bàà`; `TRANS` verbs like `yū` "buy" require objects).
  6. **`SEM-TENSE-ADV`:** Clause TAM tense inherited into `AdvOpt` — rejects temporal contradictions like past `'mú'` with future `'àyàŋsè'` ("tomorrow").
- **Annotated Parse Trees & Bilingual Translation (`translator.py`):** Generates vector SVG **Annotated Parse Trees** displaying `syn.*`/`inh.*` attributes for accepted sentences AND highlighting the exact red violation node on rejected sentences, plus **AST IR**, **Leipzig Word-by-Word Interlinear Gloss**, and **natural English & French translations** (reversing Limbum post-nominal NPs into English/French order and conjugating tense/negation/questions).

---

## 2. Word-for-Word 3-Minute Presentation Script

> "Thank you. As **Member 4 (Semantics and Translation Lead)**, I implemented Part 5 in `semantic.py` and `translator.py`.
>
> A sentence can obey Limbum word order yet still be meaningless or ungrammatical in Limbum agreement. We formalized a **Syntax-Directed Definition (Attribute Grammar)** using both **synthesized** and **inherited** attributes. Inside a Noun Phrase, the head `NOUN` synthesizes its Grassfields noun class, lexical number, and animacy, and passes them **top-down as inherited attributes** to `AdjListOpt` and `NumOpt`. Thus, `*Mū mbɔ̀ŋ baa fɔ̀` parses syntactically as `NOUN ADJ NUM DET`, but `NumOpt` inherits Class 1 Singular from `mū` ('child') and rejects plural `baa` ('two') with **`SEM-NUM-CLASS`**, recommending Class 2 plural `'bōō'`.
>
> At the clause level, `Subject` synthesizes person, number, and class, which `SMOpt` inherits to enforce three Limbum agreement laws: Class 2/6/8 plural subjects require **`yí`** rather than **`à`** (`SEM-SM-NUM`), lexical nouns cannot omit their subject marker (`SEM-SM-REQ`), and personal pronouns like `mɛ̀` forbid `à` under **Pronoun Anti-Agreement** (`SEM-SM-ANTI`). Meanwhile, `VP` and `AdvOpt` inherit the TAM marker's tense feature to reject contradictions such as past **`mú`** paired with **`àyàŋsè`** ('tomorrow', `SEM-TENSE-ADV`), as well as intransitive verbs taking objects like `*Mū fɔ̀ à mú līī bàà` ('*The child slept fufu', `SEM-TRANS`).
>
> For every accepted sentence, syntax-directed translation emits a structured **AST**, an aligned **Leipzig word-by-word gloss**, and **both English and French translations** — automatically inverting Limbum's post-nominal modifiers into natural English and French word order. I now pass to Member 5 for Testing, Integration, and our Live Demonstration."
