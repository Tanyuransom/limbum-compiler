"""Part 5.iii: Syntax-Directed Translation to AST (IR), Word-by-Word Gloss, and English & French."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from limbum_compiler.lexer import Token
from limbum_compiler.parser import ParseTreeNode
from limbum_compiler.symbol_table import LexiconEntry


@dataclass
class TranslationOutput:
    ast_ir: dict[str, Any]
    gloss_pairs: list[dict[str, str]]
    interlinear_gloss: str
    english_translation: str
    french_translation: str


class SyntaxDirectedTranslator:
    """Bottom-up / syntax-directed translator over an annotated Limbum ParseTreeNode."""

    def translate(self, root: ParseTreeNode, tokens: list[Token]) -> TranslationOutput:
        gloss_pairs = self._build_gloss_pairs(tokens)
        interlinear = " ".join(
            f"{g['limbum']}[{g['gloss']}]" if g["gloss"] else g["limbum"]
            for g in gloss_pairs
            if g["token_class"] not in ("DOT", "QMARK", "BANG", "COMMA", "SEMI", "COLON")
        )
        utt = root.child_by_symbol("Utterance")
        if utt is None:
            return TranslationOutput(
                ast_ir={"type": "Empty"},
                gloss_pairs=gloss_pairs,
                interlinear_gloss=interlinear,
                english_translation="",
                french_translation="",
            )

        ast_ir, en, fr = self._translate_utterance(utt)
        return TranslationOutput(
            ast_ir=ast_ir,
            gloss_pairs=gloss_pairs,
            interlinear_gloss=interlinear,
            english_translation=en,
            french_translation=fr,
        )

    def _build_gloss_pairs(self, tokens: list[Token]) -> list[dict[str, str]]:
        content = [t for t in tokens if t.token_class != "EOF"]
        out: list[dict[str, str]] = []
        for idx, tok in enumerate(content):
            gloss = tok.entry.gloss if tok.entry else tok.attributes.get("gloss", "")
            # Contextually refine 'à' gloss: greeting prefix vs clause-final polar Q vs 3SG.SM
            if tok.token_class == "PART_A":
                nxt_cls = content[idx + 1].token_class if idx + 1 < len(content) else "EOF"
                if nxt_cls == "GREET_YEE":
                    gloss = "GREET.PFX"
                elif nxt_cls in ("QMARK", "DOT", "BANG", "CONJ", "EOF"):
                    gloss = "Q"
                else:
                    gloss = "3SG.SM"
            out.append(
                {
                    "limbum": tok.lexeme,
                    "token_class": tok.token_class,
                    "gloss": gloss,
                    "english": tok.entry.english if tok.entry else "",
                    "french": tok.entry.french if tok.entry else "",
                }
            )
        return out

    def _translate_utterance(self, node: ParseTreeNode) -> tuple[dict[str, Any], str, str]:
        punct_node = node.child_by_symbol("EndPunct")
        p_toks = punct_node.leaf_tokens() if punct_node else []
        raw_punct = p_toks[0].lexeme if p_toks else "."

        greet = node.child_by_symbol("Greeting")
        if greet is not None:
            return self._translate_greeting(greet, raw_punct)

        imp = node.child_by_symbol("Imperative")
        if imp is not None:
            return self._translate_imperative(imp, raw_punct)

        comp = node.child_by_symbol("CompoundClause")
        if comp is not None:
            clauses_ast, en_parts, fr_parts, any_q = self._translate_compound(comp)
            end_mark = "?" if (any_q or raw_punct == "?") else ("!" if raw_punct == "!" else ".")
            en_sent = self._cap_first(" ".join(en_parts)) + end_mark
            fr_mark = " ?" if end_mark == "?" else (" !" if end_mark == "!" else ".")
            fr_sent = self._cap_first(" ".join(fr_parts)) + fr_mark
            ir = (
                clauses_ast[0]
                if len(clauses_ast) == 1
                else {"type": "CompoundSentence", "clauses": clauses_ast}
            )
            return ir, en_sent, fr_sent

        return {"type": "Unknown"}, "", ""

    def _translate_greeting(self, node: ParseTreeNode, punct: str) -> tuple[dict[str, Any], str, str]:
        toks = node.leaf_tokens()
        words_low = [t.lexeme.lower() for t in toks]
        tail_noun = node.child_by_symbol("GreetTail")
        n_toks = tail_noun.leaf_tokens() if tail_noun else []
        time_word = n_toks[0].entry.english if (n_toks and n_toks[0].entry) else ""

        if "yɛ̄ɛ̄" in words_low:
            if time_word == "morning":
                en, fr = "Good morning", "Bonjour"
            elif time_word == "evening":
                en, fr = "Good evening", "Bonsoir"
            else:
                en, fr = "Hello", "Salut"
        elif toks and toks[0].entry:
            en = self._cap_first(toks[0].entry.english)
            fr = self._cap_first(toks[0].entry.french)
        else:
            en, fr = "Greetings", "Salutations"

        end = "!" if punct == "!" else "."
        fr_end = " !" if punct == "!" else "."
        return (
            {"type": "GreetingIR", "tokens": [t.lexeme for t in toks]},
            f"{en}{end}",
            f"{fr}{fr_end}",
        )

    def _translate_imperative(self, node: ParseTreeNode, punct: str) -> tuple[dict[str, Any], str, str]:
        is_prohib = node.child_by_symbol("PROHIB") is not None
        v_node = node.child_by_symbol("VERB")
        obj_node = node.child_by_symbol("ObjOpt")
        prep_node = node.child_by_symbol("PrepOrInfOpt")
        adv_node = node.child_by_symbol("AdvOpt")

        v_ent = v_node.token.entry if (v_node and v_node.token) else None
        v_en = v_ent.english if v_ent else "act"
        v_fr = v_ent.fr_3sg if (v_ent and v_ent.fr_3sg) else (v_ent.french if v_ent else "agis")

        obj_ir, obj_en, obj_fr = self._translate_obj_opt(obj_node)
        prep_ir, prep_en, prep_fr = self._translate_prep_or_inf(prep_node)
        adv_ir, adv_en, adv_fr = self._translate_adv_opt(adv_node)

        en_pieces = [f"Do not {v_en}" if is_prohib else self._cap_first(v_en)]
        if obj_en:
            en_pieces.append(obj_en)
        if prep_en:
            en_pieces.append(prep_en)
        if adv_en:
            en_pieces.append(adv_en)

        if is_prohib:
            fr_pieces = [f"Ne {v_fr} pas"]
        else:
            fr_pieces = [self._cap_first(v_fr)]
        if obj_fr:
            fr_pieces.append(obj_fr)
        if prep_fr:
            fr_pieces.append(prep_fr)
        if adv_fr:
            fr_pieces.append(adv_fr)

        end = "!" if punct == "!" else "."
        fr_end = " !" if punct == "!" else "."
        ir = {
            "type": "ImperativeIR",
            "polarity": "NEG" if is_prohib else "POS",
            "verb": v_node.token.lexeme if (v_node and v_node.token) else "",
            "object": obj_ir,
            "modifier": prep_ir,
            "adverb": adv_ir,
        }
        return ir, " ".join(en_pieces) + end, " ".join(fr_pieces) + fr_end

    def _translate_compound(
        self, node: ParseTreeNode
    ) -> tuple[list[dict[str, Any]], list[str], list[str], bool]:
        c1 = node.child_by_symbol("Clause")
        tail = node.child_by_symbol("ConjTail")
        irs: list[dict[str, Any]] = []
        en_parts: list[str] = []
        fr_parts: list[str] = []
        any_q = False

        if c1 is not None:
            ir1, en1, fr1, q1 = self._translate_clause(c1)
            irs.append(ir1)
            en_parts.append(en1)
            fr_parts.append(fr1)
            any_q = any_q or q1

        cur_tail = tail
        while cur_tail is not None:
            conj_n = cur_tail.child_by_symbol("CONJ")
            nxt_c = cur_tail.child_by_symbol("Clause")
            if conj_n is None or nxt_c is None:
                break
            c_ent = conj_n.token.entry if conj_n.token else None
            c_en = c_ent.english if c_ent else "and"
            c_fr = c_ent.french if c_ent else "et"
            ir2, en2, fr2, q2 = self._translate_clause(nxt_c)
            ir2["leading_conjunction"] = conj_n.token.lexeme if conj_n.token else ""
            irs.append(ir2)
            en_parts.append(f"{c_en} {en2}")
            fr_parts.append(f"{c_fr} {fr2}")
            any_q = any_q or q2
            cur_tail = cur_tail.child_by_symbol("ConjTail")

        return irs, en_parts, fr_parts, any_q

    def _translate_clause(self, node: ParseTreeNode) -> tuple[dict[str, Any], str, str, bool]:
        subj_n = node.child_by_symbol("Subject")
        tam_n = node.child_by_symbol("TAMOpt")
        vp_n = node.child_by_symbol("VP")
        part_n = node.child_by_symbol("ClauseParticleOpt")

        assert subj_n is not None and tam_n is not None and vp_n is not None and part_n is not None
        subj_ir, subj_en, subj_fr, person, num, is_wh_subj = self._translate_subject(subj_n)

        tense = tam_n.syn_attrs.get("tense", "PRES")
        polarity = part_n.syn_attrs.get("polarity", "POS")
        is_polar_q = bool(part_n.syn_attrs.get("polar_q"))

        cop_n = vp_n.child_by_symbol("COP")
        if cop_n is not None:
            comp_n = vp_n.child_by_symbol("Complement")
            adv_n = vp_n.child_by_symbol("AdvOpt")
            comp_ir, comp_en, comp_fr, is_wh_comp = self._translate_complement(comp_n, num)
            adv_ir, adv_en, adv_fr = self._translate_adv_opt(adv_n)
            en_cop = self._en_be(person, num, tense)
            fr_cop = self._fr_be(person, num)
            if is_polar_q:
                en = " ".join(p for p in (en_cop, subj_en, comp_en, adv_en) if p)
                fr = " ".join(p for p in ("est-ce que", subj_fr, fr_cop, comp_fr, adv_fr) if p)
            elif polarity == "NEG":
                en = " ".join(p for p in (subj_en, en_cop, "not", comp_en, adv_en) if p)
                fr = " ".join(p for p in (subj_fr, "n'" + fr_cop if fr_cop[0] in "aeé" else "ne " + fr_cop, "pas", comp_fr, adv_fr) if p)
            else:
                en = " ".join(p for p in (subj_en, en_cop, comp_en, adv_en) if p)
                fr = " ".join(p for p in (subj_fr, fr_cop, comp_fr, adv_fr) if p)

            ir = {
                "type": "CopulaClauseIR",
                "tense": tense,
                "polarity": polarity,
                "question": is_polar_q or is_wh_subj or is_wh_comp,
                "subject": subj_ir,
                "complement": comp_ir,
                "adverb": adv_ir,
            }
            return ir, en, fr, (is_polar_q or is_wh_subj or is_wh_comp)

        # Lexical Verb Phrase
        v_node = vp_n.child_by_symbol("VERB")
        obj_n = vp_n.child_by_symbol("ObjOpt")
        prep_n = vp_n.child_by_symbol("PrepOrInfOpt")
        adv_n = vp_n.child_by_symbol("AdvOpt")
        wh_adv_n = vp_n.child_by_symbol("WhAdvOpt")

        v_ent = v_node.token.entry if (v_node and v_node.token) else None
        obj_ir, obj_en, obj_fr = self._translate_obj_opt(obj_n)
        prep_ir, prep_en, prep_fr = self._translate_prep_or_inf(prep_n)
        adv_ir, adv_en, adv_fr = self._translate_adv_opt(adv_n)

        wh_obj_present = bool(obj_n and obj_n.child_by_symbol("WH_OBJ") is not None)
        wh_adv_toks = wh_adv_n.leaf_tokens() if wh_adv_n else []
        wh_adv_ent = wh_adv_toks[0].entry if (wh_adv_toks and wh_adv_toks[0].entry) else None
        is_q = is_polar_q or is_wh_subj or wh_obj_present or (wh_adv_ent is not None)

        en_clause = self._render_english_verbal(
            subj_en, person, num, tense, polarity, is_polar_q, is_wh_subj, wh_obj_present, wh_adv_ent, v_ent, obj_en, prep_en, adv_en
        )
        fr_clause = self._render_french_verbal(
            subj_fr, person, num, tense, polarity, is_polar_q, is_wh_subj, wh_obj_present, wh_adv_ent, v_ent, obj_fr, prep_fr, adv_fr
        )
        ir = {
            "type": "VerbalClauseIR",
            "tense": tense,
            "polarity": polarity,
            "modality": node.syn_attrs.get("modality", "DECLARATIVE"),
            "subject": subj_ir,
            "verb": v_node.token.lexeme if (v_node and v_node.token) else "",
            "object": obj_ir,
            "oblique_or_inf": prep_ir,
            "adverb": adv_ir,
            "wh_adverb": wh_adv_toks[0].lexeme if wh_adv_toks else "",
        }
        return ir, en_clause, fr_clause, is_q

    def _render_english_verbal(
        self,
        subj_en: str,
        person: str,
        num: str,
        tense: str,
        polarity: str,
        is_polar_q: bool,
        is_wh_subj: bool,
        wh_obj: bool,
        wh_adv_ent: LexiconEntry | None,
        v_ent: LexiconEntry | None,
        obj_en: str,
        prep_en: str,
        adv_en: str,
    ) -> str:
        base_v = v_ent.english if v_ent else "do"
        past_v = (v_ent.en_past or f"{base_v}ed") if v_ent else "did"
        pres_3sg = (v_ent.en_3sg or f"{base_v}s") if v_ent else "does"
        prog_v = (v_ent.en_prog or f"{base_v}ing") if v_ent else "doing"

        effective_obj = "" if wh_obj else obj_en
        tails = [p for p in (effective_obj, prep_en, adv_en) if p]

        # Questions with auxiliary inversion ('Did you see...?', 'What did you buy...?', 'Where did the men go?')
        if (is_polar_q or wh_obj or wh_adv_ent is not None) and not is_wh_subj:
            wh_front = "what" if wh_obj else (wh_adv_ent.english if wh_adv_ent else "")
            if tense in ("PST", "NEAR_PST"):
                aux, main_v = "did", base_v
            elif tense in ("FUT", "NEAR_FUT"):
                aux, main_v = "will", base_v
            elif tense == "PROG":
                aux, main_v = self._en_be(person, num, "PRES"), prog_v
            else:
                aux = "does" if (person == "3" and num == "SG") else "do"
                main_v = base_v
            neg = "not" if polarity == "NEG" else ""
            return " ".join(p for p in (wh_front, aux, subj_en, neg, main_v, *tails) if p)

        # Declaratives & Wh-subject questions ('Who brought ten pens?')
        if polarity == "NEG":
            if tense in ("PST", "NEAR_PST"):
                vp_str = f"did not {base_v}"
            elif tense in ("FUT", "NEAR_FUT"):
                vp_str = f"will not {base_v}"
            elif tense == "PROG":
                vp_str = f"{self._en_be(person, num, 'PRES')} not {prog_v}"
            else:
                aux = "does" if (person == "3" and num == "SG") else "do"
                vp_str = f"{aux} not {base_v}"
        else:
            if tense in ("PST", "NEAR_PST"):
                vp_str = past_v
            elif tense in ("FUT", "NEAR_FUT"):
                vp_str = f"will {base_v}"
            elif tense == "PROG":
                vp_str = f"{self._en_be(person, num, 'PRES')} {prog_v}"
            else:
                vp_str = pres_3sg if (person == "3" and num == "SG") else base_v

        return " ".join(p for p in (subj_en, vp_str, *tails) if p)

    def _render_french_verbal(
        self,
        subj_fr: str,
        person: str,
        num: str,
        tense: str,
        polarity: str,
        is_polar_q: bool,
        is_wh_subj: bool,
        wh_obj: bool,
        wh_adv_ent: LexiconEntry | None,
        v_ent: LexiconEntry | None,
        obj_fr: str,
        prep_fr: str,
        adv_fr: str,
    ) -> str:
        inf_v = v_ent.french if v_ent else "faire"
        pp_v = (v_ent.fr_pp or inf_v) if v_ent else "fait"
        pres_v = self._fr_present_verb(v_ent, person, num)

        effective_obj = "" if wh_obj else obj_fr
        tails = [p for p in (effective_obj, prep_fr, adv_fr) if p]

        etre_verbs = {"aller", "venir", "arriver", "rester"}
        use_etre = inf_v in etre_verbs

        if tense in ("PST", "NEAR_PST"):
            aux = self._fr_be(person, num) if use_etre else self._fr_have(person, num)
            if polarity == "NEG":
                neg_aux = f"n'{aux} pas" if aux[0] in "aeé" else f"ne {aux} pas"
                core = f"{subj_fr} {neg_aux} {pp_v}"
            else:
                core = self._fr_join_pron(subj_fr, f"{aux} {pp_v}")
        elif tense in ("FUT", "NEAR_FUT"):
            aller = self._fr_go(person, num)
            if polarity == "NEG":
                core = f"{subj_fr} ne {aller} pas {inf_v}"
            else:
                core = f"{subj_fr} {aller} {inf_v}"
        else:
            if polarity == "NEG":
                neg_v = f"n'{pres_v} pas" if pres_v[0] in "aeé" else f"ne {pres_v} pas"
                core = f"{subj_fr} {neg_v}"
            else:
                core = self._fr_join_pron(subj_fr, pres_v)

        body = " ".join(p for p in (core, *tails) if p)
        if wh_obj:
            return f"qu'est-ce que {body}"
        if wh_adv_ent is not None:
            return f"{wh_adv_ent.french} est-ce que {body}"
        if is_polar_q:
            return f"est-ce que {body}"
        return body

    def _translate_subject(self, node: ParseTreeNode) -> tuple[dict[str, Any], str, str, str, str, bool]:
        np_n = node.child_by_symbol("NP")
        if np_n is not None:
            ir, en, fr, num = self._translate_np(np_n, is_object=False)
            return ir, en, fr, "3", num, False

        pron_n = node.child_by_symbol("PRON")
        if pron_n is not None and pron_n.token and pron_n.token.entry:
            ent = pron_n.token.entry
            return (
                {"type": "PronounIR", "lexeme": pron_n.token.lexeme, "person": ent.person, "number": ent.number},
                ent.english,
                ent.french,
                ent.person or "3",
                ent.number or "SG",
                False,
            )

        return ({"type": "WhSubjectIR", "lexeme": "ndá"}, "who", "qui", "3", "SG", True)

    def _translate_complement(
        self, node: ParseTreeNode | None, subj_num: str
    ) -> tuple[dict[str, Any], str, str, bool]:
        if node is None:
            return {}, "", "", False
        adj_n = node.child_by_symbol("ADJ")
        if adj_n is not None and adj_n.token and adj_n.token.entry:
            deg_n = node.child_by_symbol("DegOpt")
            has_deg = bool(deg_n and deg_n.leaf_tokens())
            a_en = adj_n.token.entry.english
            a_fr = adj_n.token.entry.french
            en = f"very {a_en}" if has_deg else a_en
            fr = f"très {a_fr}" if has_deg else a_fr
            return {"type": "AdjComplementIR", "adj": adj_n.token.lexeme, "intensified": has_deg}, en, fr, False

        np_n = node.child_by_symbol("NP")
        if np_n is not None:
            ir, en, fr, _ = self._translate_np(np_n, is_object=True, predicate_nominal=True)
            return ir, en, fr, False

        toks = node.leaf_tokens()
        w_en = toks[0].entry.english if (toks and toks[0].entry) else "what"
        w_fr = toks[0].entry.french if (toks and toks[0].entry) else "quoi"
        return {"type": "WhComplementIR"}, w_en, w_fr, True

    def _translate_obj_opt(self, node: ParseTreeNode | None) -> tuple[dict[str, Any] | None, str, str]:
        if node is None:
            return None, "", ""
        np_n = node.child_by_symbol("NP")
        if np_n is not None:
            ir, en, fr, _ = self._translate_np(np_n, is_object=True)
            return ir, en, fr

        pron_n = node.child_by_symbol("PRON")
        if pron_n is not None and pron_n.token and pron_n.token.entry:
            ent = pron_n.token.entry
            return (
                {"type": "PronounIR", "lexeme": pron_n.token.lexeme},
                ent.en_obj or ent.english,
                ent.fr_obj or ent.french,
            )

        wh_n = node.child_by_symbol("WH_OBJ")
        if wh_n is not None and wh_n.token:
            return {"type": "WhObjectIR", "lexeme": wh_n.token.lexeme}, "what", "quoi"

        return None, "", ""

    def _translate_prep_or_inf(self, node: ParseTreeNode | None) -> tuple[dict[str, Any] | None, str, str]:
        if node is None:
            return None, "", ""
        prep_n = node.child_by_symbol("PREP")
        target = node.child_by_symbol("PrepTarget")
        if prep_n is None or target is None or prep_n.token is None:
            return None, "", ""

        p_lex = prep_n.token.lexeme.lower()
        np_n = target.child_by_symbol("NP")
        if np_n is not None:
            ir, en_np, fr_np, _ = self._translate_np(np_n, is_object=False, in_pp=True)
            if p_lex == "mbe":
                p_en = "at" if any(w in en_np for w in ("market", "school")) else ("in" if "village" in en_np else "to")
                p_fr = "à"
            else:
                p_en, p_fr = "with", "avec"
            return {"type": "PrepPhraseIR", "prep": p_lex, "target": ir}, f"{p_en} {en_np}", f"{p_fr} {fr_np}"

        pron_n = target.child_by_symbol("PRON")
        if pron_n is not None and pron_n.token and pron_n.token.entry:
            ent = pron_n.token.entry
            p_en = "with" if p_lex == "nà" else "to"
            p_fr = "avec" if p_lex == "nà" else "à"
            return (
                {"type": "PrepPhraseIR", "prep": p_lex, "target": pron_n.token.lexeme},
                f"{p_en} {ent.en_obj or ent.english}",
                f"{p_fr} {ent.french}",
            )

        v_n = target.child_by_symbol("VERB")
        s_obj = target.child_by_symbol("SimpleObjOpt")
        v_ent = v_n.token.entry if (v_n and v_n.token) else None
        obj_ir, obj_en, obj_fr = self._translate_obj_opt(s_obj)
        v_en = v_ent.english if v_ent else "do"
        v_fr = v_ent.french if v_ent else "faire"
        en_inf = " ".join(p for p in ("to", v_en, obj_en) if p)
        fr_inf = " ".join(p for p in (v_fr, obj_fr) if p)
        return {"type": "InfinitiveIR", "verb": v_n.token.lexeme if (v_n and v_n.token) else "", "object": obj_ir}, en_inf, fr_inf

    def _translate_adv_opt(self, node: ParseTreeNode | None) -> tuple[str, str, str]:
        if node is None:
            return "", "", ""
        toks = node.leaf_tokens()
        if not toks or not toks[0].entry:
            return "", "", ""
        return toks[0].lexeme, toks[0].entry.english, toks[0].entry.french

    def _translate_np(
        self,
        node: ParseTreeNode,
        is_object: bool = False,
        predicate_nominal: bool = False,
        in_pp: bool = False,
    ) -> tuple[dict[str, Any], str, str, str]:
        prop = node.child_by_symbol("PROP_NOUN")
        if prop is not None and prop.token and prop.token.entry:
            return (
                {"type": "ProperNounIR", "name": prop.token.lexeme},
                prop.token.entry.english,
                prop.token.entry.french,
                "SG",
            )

        noun_n = node.child_by_symbol("NOUN")
        poss_n = node.child_by_symbol("PossOpt")
        adj_n = node.child_by_symbol("AdjListOpt")
        num_n = node.child_by_symbol("NumOpt")
        det_n = node.child_by_symbol("DetOpt")

        if noun_n is None or noun_n.token is None or noun_n.token.entry is None:
            return {"type": "NounPhraseIR"}, "thing", "chose", "SG"

        n_ent = noun_n.token.entry
        eff_num = node.syn_attrs.get("number", "SG" if n_ent.number == "INV" else (n_ent.number or "SG"))

        poss_toks = poss_n.leaf_tokens() if poss_n else []
        poss_ent = poss_toks[0].entry if (poss_toks and poss_toks[0].entry) else None

        adjs_en: list[str] = []
        adjs_fr: list[str] = []
        adjs_lim: list[str] = []
        cur_a = adj_n
        while cur_a is not None:
            a_leaf = cur_a.child_by_symbol("ADJ")
            d_leaf = cur_a.child_by_symbol("DegOpt")
            if a_leaf and a_leaf.token and a_leaf.token.entry:
                has_d = bool(d_leaf and d_leaf.leaf_tokens())
                adjs_lim.append(a_leaf.token.lexeme)
                adjs_en.append(f"very {a_leaf.token.entry.english}" if has_d else a_leaf.token.entry.english)
                adjs_fr.append(f"très {a_leaf.token.entry.french}" if has_d else a_leaf.token.entry.french)
            cur_a = cur_a.child_by_symbol("AdjListOpt")

        num_toks = num_n.leaf_tokens() if num_n else []
        num_ent = num_toks[0].entry if (num_toks and num_toks[0].entry) else None
        num_en = num_ent.english if num_ent else (num_toks[0].lexeme if num_toks else "")
        num_fr = num_ent.french if num_ent else (num_toks[0].lexeme if num_toks else "")

        det_toks = det_n.leaf_tokens() if det_n else []
        det_lex = det_toks[0].lexeme.lower() if det_toks else ""

        # Pluralize English invariant Class 9/10 countables when eff_num == PL
        mass_en = {"corn-fufu", "maize", "beans", "food", "water", "meat", "money", "fish"}
        noun_en = n_ent.english
        if eff_num == "PL" and n_ent.number == "INV" and noun_en not in mass_en:
            noun_en = f"{noun_en}s"

        # Build natural English NP by reversing Limbum post-nominal [N Poss Adj Num Det] -> [Det/Poss Num Adj N]
        en_lead = ""
        if poss_ent:
            en_lead = poss_ent.english
        elif det_lex == "fɔ̀":
            en_lead = "the"
        elif det_lex == "cɛ́":
            en_lead = "these" if eff_num == "PL" else "this"
        elif not num_en and eff_num == "SG" and noun_en not in mass_en:
            if predicate_nominal or (is_object and noun_en in ("bicycle", "car", "house", "chair", "book", "hoe", "pen")):
                en_lead = "an" if noun_en[0] in "aeiou" else "a"
            elif in_pp and noun_en in ("market", "village"):
                en_lead = "the"

        en_np = " ".join(p for p in (en_lead, num_en, *adjs_en, noun_en) if p)

        # Build natural French NP
        noun_fr = n_ent.french
        if eff_num == "PL" and n_ent.number == "INV" and not noun_fr.endswith("s"):
            noun_fr = f"{noun_fr}s"
        if poss_ent:
            fr_lead = poss_ent.french.split("/")[0 if eff_num == "SG" else -1]
        elif det_lex == "cɛ́":
            fr_lead = "ces" if eff_num == "PL" else "ce"
        elif num_fr:
            fr_lead = "les" if det_lex == "fɔ̀" else ""
        else:
            fr_lead = "les" if eff_num == "PL" else ("l'" if noun_fr[0] in "aeéèêiouh" else "le/la")
        fr_np = (
            f"{fr_lead}{noun_fr}"
            if fr_lead == "l'"
            else " ".join(p for p in (fr_lead, num_fr, noun_fr, *adjs_fr) if p)
        )

        ir = {
            "type": "NounPhraseIR",
            "head": noun_n.token.lexeme,
            "noun_class": n_ent.noun_class,
            "number": eff_num,
            "possessive": poss_toks[0].lexeme if poss_toks else "",
            "adjectives": adjs_lim,
            "numeral": num_toks[0].lexeme if num_toks else "",
            "determiner": det_lex,
        }
        return ir, en_np, fr_np, eff_num

    def _en_be(self, person: str, num: str, tense: str) -> str:
        if tense in ("PST", "NEAR_PST"):
            return "were" if (num == "PL" or person == "2") else "was"
        if person == "1" and num == "SG":
            return "am"
        if num == "PL" or person == "2":
            return "are"
        return "is"

    def _fr_be(self, person: str, num: str) -> str:
        return {("1", "SG"): "suis", ("2", "SG"): "es", ("3", "SG"): "est", ("1", "PL"): "sommes", ("2", "PL"): "êtes", ("3", "PL"): "sont"}.get((person, num), "est")

    def _fr_have(self, person: str, num: str) -> str:
        return {("1", "SG"): "ai", ("2", "SG"): "as", ("3", "SG"): "a", ("1", "PL"): "avons", ("2", "PL"): "avez", ("3", "PL"): "ont"}.get((person, num), "a")

    def _fr_go(self, person: str, num: str) -> str:
        return {("1", "SG"): "vais", ("2", "SG"): "vas", ("3", "SG"): "va", ("1", "PL"): "allons", ("2", "PL"): "allez", ("3", "PL"): "vont"}.get((person, num), "va")

    def _fr_present_verb(self, v_ent: LexiconEntry | None, person: str, num: str) -> str:
        if v_ent is None:
            return "fait"
        if num == "PL" and person == "3" and v_ent.fr_3pl:
            return v_ent.fr_3pl
        if v_ent.fr_3sg:
            return v_ent.fr_3sg
        return v_ent.french

    def _fr_join_pron(self, subj: str, vp: str) -> str:
        if subj == "je" and vp and vp[0] in "aeéèêiou":
            return f"j'{vp}"
        return f"{subj} {vp}"

    def _cap_first(self, s: str) -> str:
        s = s.strip()
        return (s[0].upper() + s[1:]) if s else ""
