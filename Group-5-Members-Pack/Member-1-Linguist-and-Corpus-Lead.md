# Member 1 — Linguist, Lexicon & Corpus Lead (Part 1 — 8 Marks)

**Presenter:** Tanyu Ransom Tuwa (`ICTU20233584`)  
**Time Limit:** Strict **3 Minutes**

---

## 1. Technical Summary of Your Owned Work
- **Chosen Language:** **Limbum (`Nshū Lìmbùm` / Wimbum, ISO 639-3: `lmp`)**, an Eastern Grassfields Bantu language spoken by ~150,000 people across Nkambe, Ndu, Wat, and Tabenken in Donga-Mantung Division, NW Cameroon.
- **Alphabet & Tones (GACL):** 9 vowels (`a, e, ɛ, ə, i, o, ɔ, u, ʉ`), 21 consonants (including `ŋ` and glottal stop `ʔ`), and 5 surface tone contours: High (`´`), Mid (`¯`), Low (`` ` ``), Falling (`ˆ`), Rising (`ˇ`).
- **Tonal Minimal Quartet Showcase:** `bàà` (NOUN "corn-fufu"), `baa` (NUM "two"), `bā` (TAM "recent past"), `bá` (COP "is/are"), plus `mū` (NOUN "child", Class 1) vs `mú` (TAM "general past").
- **Morphosyntax:** Strictly SVO clause order (`Subject + SM + TAM + Verb + Object + PP + Adverb + Particle`), strictly **head-initial post-nominal Noun Phrases** (`Noun + Possessive + Adjective + Numeral + Determiner fɔ̀/cɛ́`), Grassfields Noun Classes (`1/2` human `mū/bōō`, `5/6` `r-/m-` `rkār/mkār`, `7/8` `à-/bì-` `àtɔ̄ʔ/bìtɔ̄ʔ`, `9/10` invariant `ndap, mbī`), clause-final negation `ka` (`Fa ... ka!` in prohibitives), and clause-final polar question `à?`.
- **Dataset Delivered:**
  - **165-word verified lexicon** (`data/lexicon.json` & `data/lexicon.csv`) covering all 7 required domains: *greetings, family, market, numbers (1–10), food, transport, and school*.
  - **50-sentence test corpus** (`data/corpus.json` & `data/corpus.csv`): **34 valid sentences** (`C01`–`C34`) and **16 deliberately invalid sentences** (`C35`–`C50`) labelled by exact error stage (`LEXICAL`, `SYNTACTIC`, `SEMANTIC`).

---

## 2. Word-for-Word 3-Minute Presentation Script

> "Good evening Engr. Tanwi Nkiamboh and fellow examiners. Our group designed and built a complete mini-compiler for **Limbum — Nshū Lìmbùm (ISO `lmp`)**, an Eastern Grassfields Bantu language spoken by over 150,000 speakers in Donga-Mantung Division, Northwest Cameroon.
>
> As **Member 1 (Linguist and Corpus Lead)**, I established the formal linguistic foundation in Part 1. First, Limbum uses the **General Alphabet of Cameroon Languages**, featuring special vowels `ɛ, ɔ, ə, ʉ`, consonants `ŋ` and glottal stop `ʔ`, and lexical/grammatical tone marks. Tone is never decorative in Limbum: in our lexicon, the four words **`bàà`** (low tone, 'corn-fufu'), **`baa`** ('two'), **`bā`** (mid tone, 'recent past'), and **`bá`** (high tone, 'copula be'), as well as **`mū`** ('child') versus **`mú`** ('past tense'), are distinct tokens distinguished solely by tone and vowel length.
>
> Second, Limbum is SVO at the clause level, but inside Noun Phrases it is **strictly head-initial post-nominal**: the head noun comes first, followed by possessive, adjective, numeral, and determiner `fɔ̀` — for example, `bōō yàà mbɔ̀ŋ baa fɔ̀` literally orders as *children + my + good + two + the*. Nouns divide into paired Grassfields classes: **Class 1/2** for humans (`mū / bōō`, `njiŋwɛ̀ / bììnjiŋwɛ̀`), **Class 5/6** `r-/m-` (`rkār / mkār` 'car/cars'), **Class 7/8** `à-/bì-` (`àtɔ̄ʔ / bìtɔ̄ʔ` 'chair/chairs'), and **Class 9/10** invariant nouns (`ndap`, `mbī`). Lexical subjects require pre-verbal subject markers **`à`** for singular and **`yí`** for plural, whereas personal pronouns like `mɛ̀` ('I') obey **Pronoun Anti-Agreement** and forbid `à` or `yí`. Negation stands clause-finally as **`ka`**, and yes/no questions end in low-tone **`à?`**.
>
> Third, we compiled a **165-word Unicode-NFC lexicon** in JSON and CSV — more than double the 80-word requirement — covering greetings, family, market, numbers, food, transport, and school, alongside a **50-sentence validated corpus** of **34 grammatical sentences** and **16 error-labelled ungrammatical sentences** spanning spelling, syllable, word-order, and noun-class agreement errors. I now hand over to Member 2 for Automata Theory and Lexical Analysis."
