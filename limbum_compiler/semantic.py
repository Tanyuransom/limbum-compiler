"""Part 5.i-ii: Syntax-Directed Definition (Attribute Grammar), Semantic Agreement & Annotated Parse Trees."""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Any

from limbum_compiler.parser import ParseTreeNode


@dataclass(frozen=True)
class SemanticDiagnostic:
    code: str
    rule_name: str
    message: str
    line: int
    column: int
    node_symbol: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": "SEMANTIC",
            "code": self.code,
            "rule_name": self.rule_name,
            "message": self.message,
            "line": self.line,
            "column": self.column,
            "node_symbol": self.node_symbol,
        }


# Formal Attribute Grammar (Syntax-Directed Definition) specification table for Part 5.i & Report
ATTRIBUTE_GRAMMAR_SPEC: list[dict[str, str]] = [
    {
        "production": "NP -> NOUN PossOpt AdjListOpt NumOpt DetOpt",
        "inherited_rules": (
            "PossOpt.inh_class := NOUN.class; "
            "AdjListOpt.inh_ (class, anim, head) := (NOUN.class, NOUN.anim, NOUN.lexeme); "
            "NumOpt.inh_ (class, lex_num, head, pair) := (NOUN.class, NOUN.num, NOUN.lexeme, NOUN.counterpart)"
        ),
        "synthesized_rules": (
            "NP.syn_class := NOUN.class; "
            "NP.syn_num := coalesce(NumOpt.syn_eff_num, NOUN.effective_num); "
            "NP.syn_person := 3; NP.syn_anim := NOUN.anim"
        ),
        "semantic_check": "SEM-NUM-CLASS & SEM-ADJ-CLASS: Enforces Class 1/5/7 (SG) vs Class 2/6/8 (PL) numeral agreement and adjective animacy selection.",
    },
    {
        "production": "Clause -> Subject SMOpt TAMOpt VP ClauseParticleOpt",
        "inherited_rules": (
            "SMOpt.inh_ (kind, person, num, class, text) := Subject.syn_ (kind, person, num, class, text); "
            "VP.inh_ (tense, tam_lex, subj_person, subj_num) := (TAMOpt.syn_tense, TAMOpt.syn_lex, Subject.syn_person, Subject.syn_num)"
        ),
        "synthesized_rules": (
            "Clause.syn_modality := derive_modality(Subject.syn_wh, VP.syn_wh, ClauseParticleOpt.syn_part); "
            "Clause.syn_tense := TAMOpt.syn_tense"
        ),
        "semantic_check": (
            "SEM-SM-ANTI: Pronouns forbid 'à'/'yí'; "
            "SEM-SM-REQ: Lexical nouns require 'à'/'yí'; "
            "SEM-SM-NUM: 'à' requires 3SG, 'yí' requires 3PL."
        ),
    },
    {
        "production": "VP -> VERB ObjOpt PrepOrInfOpt AdvOpt WhAdvOpt",
        "inherited_rules": (
            "ObjOpt.inh_verb_trans := VERB.transitivity; "
            "AdvOpt.inh_ (tense, tam_lex) := (VP.inh_tense, VP.inh_tam_lex)"
        ),
        "synthesized_rules": (
            "VP.syn_trans_ok := check_trans(VERB.transitivity, ObjOpt.syn_present, PrepOrInfOpt.syn_is_inf); "
            "VP.syn_wh := ObjOpt.syn_wh or WhAdvOpt.syn_wh"
        ),
        "semantic_check": (
            "SEM-TRANS: INTRANS verbs reject direct objects; TRANS verbs require an object; "
            "SEM-TENSE-ADV: Past TAM ('mú','bā') forbids future adverb ('àyàŋsè'); Future TAM ('bí','bē') forbids past ('njinkɔ̀r')."
        ),
    },
]


class AttributeGrammarAnalyzer:
    """Evaluates inherited and synthesized attributes on a Concrete Parse Tree and checks Limbum agreement."""

    def analyze(self, root: ParseTreeNode) -> list[SemanticDiagnostic]:
        errors: list[SemanticDiagnostic] = []
        self._eval_program(root, errors)
        return errors

    def _eval_program(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        utt = node.child_by_symbol("Utterance")
        if utt is not None:
            self._eval_utterance(utt, errors)
            node.syn_attrs = dict(utt.syn_attrs)

    def _eval_utterance(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        punct_node = node.child_by_symbol("EndPunct")
        punct_tok = self._first_token(punct_node)
        punct_cls = punct_tok.token_class if punct_tok else ""

        greet = node.child_by_symbol("Greeting")
        if greet is not None:
            greet.syn_attrs = {"utterance_type": "GREETING"}
            node.syn_attrs = {"utterance_type": "GREETING", "punct": punct_cls}
            return

        imp = node.child_by_symbol("Imperative")
        if imp is not None:
            self._eval_imperative(imp, errors)
            node.syn_attrs = {"utterance_type": imp.syn_attrs.get("modality", "IMPERATIVE"), "punct": punct_cls}
            return

        comp = node.child_by_symbol("CompoundClause")
        if comp is not None:
            comp.inh_attrs["end_punct"] = punct_cls
            self._eval_compound_clause(comp, errors)
            node.syn_attrs = {"utterance_type": "COMPOUND_OR_CLAUSE", "clauses": comp.syn_attrs.get("clause_count", 1)}

    def _eval_imperative(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        is_prohib = node.child_by_symbol("PROHIB") is not None
        verb_node = node.child_by_symbol("VERB")
        obj_node = node.child_by_symbol("ObjOpt")
        prep_node = node.child_by_symbol("PrepOrInfOpt")
        adv_node = node.child_by_symbol("AdvOpt")

        if obj_node:
            self._eval_obj_opt(obj_node, errors)
        if prep_node:
            self._eval_prep_or_inf(prep_node, errors)
        if adv_node:
            adv_node.inh_attrs = {"clause_tense": "IMPERATIVE", "tam_lexeme": "fa" if is_prohib else "Ø"}
            self._eval_adv_opt(adv_node, errors)

        if verb_node and verb_node.token and verb_node.token.entry:
            v_tok = verb_node.token
            v_entry = v_tok.entry
            assert v_entry is not None
            verb_node.syn_attrs = {"lemma": v_tok.lexeme, "trans": v_entry.transitivity}
            has_obj = bool(obj_node and obj_node.syn_attrs.get("present"))
            is_inf = bool(prep_node and prep_node.syn_attrs.get("kind") == "INFINITIVE")
            self._check_verb_transitivity(verb_node, v_tok.lexeme, v_entry.english, v_entry.transitivity, has_obj, is_inf, errors)

        node.syn_attrs = {"modality": "PROHIBITIVE" if is_prohib else "IMPERATIVE", "polarity": "NEG" if is_prohib else "POS"}

    def _eval_compound_clause(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        clause = node.child_by_symbol("Clause")
        tail = node.child_by_symbol("ConjTail")
        count = 0
        if clause is not None:
            self._eval_clause(clause, errors)
            count += 1
        if tail is not None:
            count += self._eval_conj_tail(tail, errors)
        node.syn_attrs = {"clause_count": count}

    def _eval_conj_tail(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> int:
        conj = node.child_by_symbol("CONJ")
        clause = node.child_by_symbol("Clause")
        nxt_tail = node.child_by_symbol("ConjTail")
        if conj is None or clause is None:
            node.syn_attrs = {"empty": True}
            return 0
        if conj.token:
            conj.syn_attrs = {"conj": conj.token.lexeme}
        self._eval_clause(clause, errors)
        more = self._eval_conj_tail(nxt_tail, errors) if nxt_tail else 0
        node.syn_attrs = {"conj": conj.token.lexeme if conj.token else "", "clauses_after": 1 + more}
        return 1 + more

    def _eval_clause(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        subj = node.child_by_symbol("Subject")
        sm_opt = node.child_by_symbol("SMOpt")
        tam_opt = node.child_by_symbol("TAMOpt")
        vp = node.child_by_symbol("VP")
        part_opt = node.child_by_symbol("ClauseParticleOpt")

        assert subj is not None and sm_opt is not None and tam_opt is not None and vp is not None and part_opt is not None

        # 1. Evaluate Subject (synthesized attributes)
        self._eval_subject(subj, errors)

        # 2. Pass Subject attributes as INHERITED attributes into SMOpt and check agreement!
        sm_opt.inh_attrs = {
            "subj_kind": subj.syn_attrs["kind"],
            "subj_person": subj.syn_attrs["person"],
            "subj_num": subj.syn_attrs["number"],
            "subj_class": subj.syn_attrs["noun_class"],
            "subj_anim": subj.syn_attrs["animacy"],
            "subj_text": subj.syn_attrs["surface"],
        }
        self._eval_sm_opt(sm_opt, errors)

        # 3. Evaluate TAMOpt
        self._eval_tam_opt(tam_opt)

        # 4. Pass Subject + TAM attributes as INHERITED attributes into VP
        vp.inh_attrs = {
            "tense": tam_opt.syn_attrs["tense"],
            "tam_lexeme": tam_opt.syn_attrs["lexeme"],
            "subj_anim": subj.syn_attrs["animacy"],
            "subj_class": subj.syn_attrs["noun_class"],
            "subj_num": subj.syn_attrs["number"],
            "subj_text": subj.syn_attrs["surface"],
        }
        self._eval_vp(vp, errors)

        # 5. Evaluate ClauseParticleOpt ('ka' NEG or 'à' Q)
        part_tok = self._first_token(part_opt)
        if part_tok is None:
            part_opt.syn_attrs = {"particle": "Ø", "polarity": "POS", "polar_q": False}
        elif part_tok.token_class == "NEG":
            part_opt.syn_attrs = {"particle": part_tok.lexeme, "polarity": "NEG", "polar_q": False}
        else:
            part_opt.syn_attrs = {"particle": part_tok.lexeme, "polarity": "POS", "polar_q": True}

        is_wh = bool(subj.syn_attrs.get("is_wh") or vp.syn_attrs.get("is_wh"))
        is_polar_q = bool(part_opt.syn_attrs.get("polar_q"))
        modality = "WH_QUESTION" if is_wh else ("POLAR_QUESTION" if is_polar_q else "DECLARATIVE")

        node.syn_attrs = {
            "tense": tam_opt.syn_attrs["tense"],
            "polarity": part_opt.syn_attrs["polarity"],
            "modality": modality,
            "subj_agree": sm_opt.syn_attrs.get("agreement", "OK"),
        }

    def _eval_subject(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        np_node = node.child_by_symbol("NP")
        if np_node is not None:
            self._eval_np(np_node, errors)
            node.syn_attrs = {
                "kind": "NP",
                "person": "3",
                "number": np_node.syn_attrs["number"],
                "noun_class": np_node.syn_attrs["noun_class"],
                "animacy": np_node.syn_attrs["animacy"],
                "surface": np_node.syn_attrs["surface"],
                "is_wh": False,
            }
            return

        pron_node = node.child_by_symbol("PRON")
        if pron_node is not None and pron_node.token and pron_node.token.entry:
            tok = pron_node.token
            ent = tok.entry
            assert ent is not None
            pron_node.syn_attrs = {"person": ent.person, "number": ent.number}
            node.syn_attrs = {
                "kind": "PRON",
                "person": ent.person or "3",
                "number": ent.number or "SG",
                "noun_class": "PRON",
                "animacy": "HUM",
                "surface": tok.lexeme,
                "is_wh": False,
            }
            return

        wh_node = node.child_by_symbol("WH_SUBJ")
        wh_tok = wh_node.token if wh_node else None
        node.syn_attrs = {
            "kind": "WH_SUBJ",
            "person": "3",
            "number": "SG",
            "noun_class": "1",
            "animacy": "HUM",
            "surface": wh_tok.lexeme if wh_tok else "ndá",
            "is_wh": True,
        }

    def _eval_sm_opt(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        sm_tok = self._first_token(node)
        kind = node.inh_attrs["subj_kind"]
        person = node.inh_attrs["subj_person"]
        num = node.inh_attrs["subj_num"]
        nclass = node.inh_attrs["subj_class"]
        subj_text = node.inh_attrs["subj_text"]

        if kind == "PRON":
            if sm_tok is not None:
                msg = (
                    f"Pronoun anti-agreement error: {person}{num} personal pronoun '{subj_text}' "
                    f"cannot take overt subject marker '{sm_tok.lexeme}' in Limbum."
                )
                node.semantic_error = f"SEM-SM-ANTI: {msg}"
                node.syn_attrs = {"sm": sm_tok.lexeme, "agreement": "FAIL (SEM-SM-ANTI)"}
                errors.append(
                    SemanticDiagnostic(
                        code="SEM-SM-ANTI",
                        rule_name="Pronoun Anti-Agreement",
                        message=msg,
                        line=sm_tok.line,
                        column=sm_tok.column,
                        node_symbol="SMOpt",
                    )
                )
            else:
                node.syn_attrs = {"sm": "Ø", "agreement": "OK (Pronoun Ø)"}
            return

        # Lexical NP or WH_SUBJ ('ndá')
        expected_sm = "yí" if num == "PL" else "à"
        if sm_tok is None:
            line, col = node.first_span()
            msg = (
                f"Missing subject marker after Class {nclass} ({num}) subject '{subj_text}': "
                f"expected pre-verbal '{expected_sm}'."
            )
            node.semantic_error = f"SEM-SM-REQ: {msg}"
            node.syn_attrs = {"sm": "Ø", "agreement": "FAIL (SEM-SM-REQ)"}
            errors.append(
                SemanticDiagnostic(
                    code="SEM-SM-REQ",
                    rule_name="Obligatory Lexical Subject Marker",
                    message=msg,
                    line=line,
                    column=col,
                    node_symbol="SMOpt",
                )
            )
            return

        actual_num = "PL" if sm_tok.token_class == "SM_PL" else "SG"
        if actual_num != num:
            sm_cls_desc = "Class 2/PL ('yí')" if actual_num == "PL" else "Class 1/SG ('à')"
            msg = (
                f"Subject-verb agreement error: subject '{subj_text}' is Class {nclass} ({num}), "
                f"but subject marker is {sm_cls_desc}; expected '{expected_sm}'."
            )
            node.semantic_error = f"SEM-SM-NUM: {msg}"
            node.syn_attrs = {"sm": sm_tok.lexeme, "agreement": "FAIL (SEM-SM-NUM)"}
            errors.append(
                SemanticDiagnostic(
                    code="SEM-SM-NUM",
                    rule_name="Subject-Marker Class & Number Agreement",
                    message=msg,
                    line=sm_tok.line,
                    column=sm_tok.column,
                    node_symbol="SMOpt",
                )
            )
        else:
            node.syn_attrs = {"sm": sm_tok.lexeme, "agreement": f"OK (3{num})"}

    def _eval_tam_opt(self, node: ParseTreeNode) -> None:
        tok = self._first_token(node)
        if tok is not None and tok.entry is not None:
            node.syn_attrs = {"lexeme": tok.lexeme, "tense": tok.entry.tense or "PRES"}
        else:
            node.syn_attrs = {"lexeme": "Ø", "tense": "PRES"}

    def _eval_vp(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        verb_node = node.child_by_symbol("VERB")
        cop_node = node.child_by_symbol("COP")
        obj_node = node.child_by_symbol("ObjOpt")
        comp_node = node.child_by_symbol("Complement")
        prep_node = node.child_by_symbol("PrepOrInfOpt")
        adv_node = node.child_by_symbol("AdvOpt")
        wh_adv_node = node.child_by_symbol("WhAdvOpt")

        is_wh = False
        if wh_adv_node and self._first_token(wh_adv_node) is not None:
            wh_tok = self._first_token(wh_adv_node)
            assert wh_tok is not None
            wh_adv_node.syn_attrs = {"wh_adv": wh_tok.lexeme}
            is_wh = True

        if adv_node is not None:
            adv_node.inh_attrs = {
                "clause_tense": node.inh_attrs["tense"],
                "tam_lexeme": node.inh_attrs["tam_lexeme"],
            }
            self._eval_adv_opt(adv_node, errors)

        if verb_node is not None:
            if obj_node is not None:
                self._eval_obj_opt(obj_node, errors)
                is_wh = is_wh or bool(obj_node.syn_attrs.get("is_wh"))
            if prep_node is not None:
                self._eval_prep_or_inf(prep_node, errors)
                is_wh = is_wh or bool(prep_node.syn_attrs.get("is_wh"))

            if verb_node.token and verb_node.token.entry:
                v_tok = verb_node.token
                v_ent = v_tok.entry
                assert v_ent is not None
                verb_node.syn_attrs = {"lemma": v_tok.lexeme, "trans": v_ent.transitivity}
                has_obj = bool(obj_node and obj_node.syn_attrs.get("present"))
                is_inf = bool(prep_node and prep_node.syn_attrs.get("kind") == "INFINITIVE")
                self._check_verb_transitivity(
                    verb_node, v_tok.lexeme, v_ent.english, v_ent.transitivity, has_obj, is_inf, errors
                )
            node.syn_attrs = {"vp_kind": "LEXICAL_VERB", "is_wh": is_wh}
            return

        if cop_node is not None and comp_node is not None:
            comp_node.inh_attrs = {
                "subj_anim": node.inh_attrs["subj_anim"],
                "subj_class": node.inh_attrs["subj_class"],
                "subj_text": node.inh_attrs["subj_text"],
            }
            self._eval_complement(comp_node, errors)
            is_wh = is_wh or bool(comp_node.syn_attrs.get("is_wh"))
            node.syn_attrs = {"vp_kind": "COPULA", "is_wh": is_wh}

    def _eval_complement(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        adj_node = node.child_by_symbol("ADJ")
        if adj_node is not None and adj_node.token and adj_node.token.entry:
            a_tok = adj_node.token
            a_ent = a_tok.entry
            assert a_ent is not None
            self._check_adj_animacy(
                adj_node,
                a_tok,
                a_ent.animacy,
                a_ent.english,
                node.inh_attrs["subj_anim"],
                node.inh_attrs["subj_class"],
                node.inh_attrs["subj_text"],
                errors,
            )
            node.syn_attrs = {"comp_kind": "ADJ", "is_wh": False}
            return

        np_node = node.child_by_symbol("NP")
        if np_node is not None:
            self._eval_np(np_node, errors)
            node.syn_attrs = {"comp_kind": "NP", "is_wh": False}
            return

        node.syn_attrs = {"comp_kind": "WH", "is_wh": True}

    def _eval_obj_opt(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        np_node = node.child_by_symbol("NP")
        if np_node is not None:
            self._eval_np(np_node, errors)
            node.syn_attrs = {"present": True, "kind": "NP", "is_wh": False}
            return
        pron_node = node.child_by_symbol("PRON")
        if pron_node is not None:
            node.syn_attrs = {"present": True, "kind": "PRON", "is_wh": False}
            return
        wh_node = node.child_by_symbol("WH_OBJ")
        if wh_node is not None:
            node.syn_attrs = {"present": True, "kind": "WH_OBJ", "is_wh": True}
            return
        node.syn_attrs = {"present": False, "kind": "NONE", "is_wh": False}

    def _eval_prep_or_inf(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        prep = node.child_by_symbol("PREP")
        target = node.child_by_symbol("PrepTarget")
        if prep is None or target is None:
            node.syn_attrs = {"kind": "NONE", "is_wh": False}
            return

        np_node = target.child_by_symbol("NP")
        if np_node is not None:
            self._eval_np(np_node, errors)
            node.syn_attrs = {"kind": "PP", "prep": prep.token.lexeme if prep.token else "", "is_wh": False}
            return

        pron_node = target.child_by_symbol("PRON")
        if pron_node is not None:
            node.syn_attrs = {"kind": "PP", "prep": prep.token.lexeme if prep.token else "", "is_wh": False}
            return

        verb_node = target.child_by_symbol("VERB")
        simple_obj = target.child_by_symbol("SimpleObjOpt")
        is_wh = False
        has_obj = False
        if simple_obj is not None:
            self._eval_obj_opt(simple_obj, errors)
            has_obj = bool(simple_obj.syn_attrs.get("present"))
            is_wh = bool(simple_obj.syn_attrs.get("is_wh"))

        # Check Limbum infinitive complementizer must be 'nà' (not 'mbe')
        if prep.token and prep.token.lexeme.lower() != "nà":
            msg = f"Infinitive verb complement requires particle 'nà', not locative preposition '{prep.token.lexeme}'."
            prep.semantic_error = f"SEM-INF-PREP: {msg}"
            errors.append(
                SemanticDiagnostic(
                    code="SEM-INF-PREP",
                    rule_name="Infinitive Complementizer Selection",
                    message=msg,
                    line=prep.token.line,
                    column=prep.token.column,
                    node_symbol="PREP",
                )
            )

        if verb_node and verb_node.token and verb_node.token.entry:
            v_tok = verb_node.token
            v_ent = v_tok.entry
            assert v_ent is not None
            self._check_verb_transitivity(
                verb_node, v_tok.lexeme, v_ent.english, v_ent.transitivity, has_obj, False, errors
            )
        node.syn_attrs = {"kind": "INFINITIVE", "is_wh": is_wh}

    def _eval_adv_opt(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        tok = self._first_token(node)
        if tok is None or tok.entry is None:
            node.syn_attrs = {"adv": "Ø"}
            return
        adv_tense = tok.entry.tense
        clause_tense = node.inh_attrs.get("clause_tense", "PRES")
        tam_lex = node.inh_attrs.get("tam_lexeme", "Ø")
        node.syn_attrs = {"adv": tok.lexeme, "adv_tense": adv_tense}

        conflict = False
        if clause_tense in ("PST", "NEAR_PST") and adv_tense in ("FUT", "PRES"):
            if not (clause_tense == "NEAR_PST" and adv_tense == "ANY"):
                conflict = True
        elif clause_tense in ("FUT", "NEAR_FUT") and adv_tense == "PST":
            conflict = True
        elif clause_tense == "PROG" and adv_tense in ("PST", "FUT"):
            conflict = True

        if conflict:
            msg = (
                f"Tense consistency error: pre-verbal TAM '{tam_lex}' ({clause_tense}) "
                f"conflicts with temporal adverb '{tok.lexeme}' ('{tok.entry.english}', {adv_tense})."
            )
            node.semantic_error = f"SEM-TENSE-ADV: {msg}"
            errors.append(
                SemanticDiagnostic(
                    code="SEM-TENSE-ADV",
                    rule_name="Tense-Adverb Temporal Coherence",
                    message=msg,
                    line=tok.line,
                    column=tok.column,
                    node_symbol="AdvOpt",
                )
            )

    def _eval_np(self, node: ParseTreeNode, errors: list[SemanticDiagnostic]) -> None:
        prop = node.child_by_symbol("PROP_NOUN")
        if prop is not None and prop.token and prop.token.entry:
            tok = prop.token
            ent = tok.entry
            assert ent is not None
            prop.syn_attrs = {"class": ent.noun_class, "num": "SG", "anim": ent.animacy}
            node.syn_attrs = {
                "noun_class": ent.noun_class or "1",
                "number": "SG",
                "animacy": ent.animacy or "HUM",
                "surface": tok.lexeme,
            }
            return

        noun_node = node.child_by_symbol("NOUN")
        poss_opt = node.child_by_symbol("PossOpt")
        adj_list = node.child_by_symbol("AdjListOpt")
        num_opt = node.child_by_symbol("NumOpt")
        det_opt = node.child_by_symbol("DetOpt")

        if noun_node is None or noun_node.token is None or noun_node.token.entry is None:
            node.syn_attrs = {"noun_class": "9/10", "number": "SG", "animacy": "INAN", "surface": "?"}
            return

        n_tok = noun_node.token
        n_ent = n_tok.entry
        assert n_ent is not None
        lex_num = n_ent.number or "SG"  # "SG", "PL", or "INV"
        n_class = n_ent.noun_class or "9/10"
        n_anim = n_ent.animacy or "INAN"
        noun_node.syn_attrs = {"class": n_class, "lex_num": lex_num, "anim": n_anim}

        # Pass Head Noun features as INHERITED attributes down to modifiers!
        if poss_opt is not None:
            poss_opt.inh_attrs = {"head_class": n_class, "head_word": n_tok.lexeme}
            p_tok = self._first_token(poss_opt)
            poss_opt.syn_attrs = {"poss": p_tok.lexeme if p_tok else "Ø"}

        if adj_list is not None:
            self._eval_adj_list(adj_list, n_tok.lexeme, n_class, n_anim, errors)

        eff_num = "SG" if lex_num == "INV" else lex_num
        if num_opt is not None:
            num_opt.inh_attrs = {
                "head_word": n_tok.lexeme,
                "head_class": n_class,
                "head_lex_num": lex_num,
                "counterpart": n_ent.counterpart,
            }
            num_tok = self._first_token(num_opt)
            if num_tok is not None:
                num_req = num_tok.attributes.get("number", "PL")
                num_opt.syn_attrs = {"numeral": num_tok.lexeme, "num_feature": num_req}
                if lex_num == "SG" and num_req == "PL":
                    hint = f"; use plural form '{n_ent.counterpart}'" if n_ent.counterpart else ""
                    msg = (
                        f"Noun-class/numeral agreement error: plural numeral '{num_tok.lexeme}' (PL) "
                        f"cannot modify singular Class {n_class} noun '{n_tok.lexeme}' ('{n_ent.english}', SG){hint}."
                    )
                    num_opt.semantic_error = f"SEM-NUM-CLASS: {msg}"
                    errors.append(
                        SemanticDiagnostic(
                            code="SEM-NUM-CLASS",
                            rule_name="Noun-Class & Numeral Number Agreement",
                            message=msg,
                            line=num_tok.line,
                            column=num_tok.column,
                            node_symbol="NumOpt",
                        )
                    )
                elif lex_num == "PL" and num_req == "SG":
                    hint = f"; use singular form '{n_ent.counterpart}'" if n_ent.counterpart else ""
                    msg = (
                        f"Noun-class/numeral agreement error: singular numeral '{num_tok.lexeme}' (SG) "
                        f"cannot modify plural Class {n_class} noun '{n_tok.lexeme}' ('{n_ent.english}', PL){hint}."
                    )
                    num_opt.semantic_error = f"SEM-NUM-CLASS: {msg}"
                    errors.append(
                        SemanticDiagnostic(
                            code="SEM-NUM-CLASS",
                            rule_name="Noun-Class & Numeral Number Agreement",
                            message=msg,
                            line=num_tok.line,
                            column=num_tok.column,
                            node_symbol="NumOpt",
                        )
                    )
                else:
                    eff_num = num_req
            else:
                num_opt.syn_attrs = {"numeral": "Ø"}

        if det_opt is not None:
            det_opt.inh_attrs = {"head_class": n_class, "eff_num": eff_num}
            d_tok = self._first_token(det_opt)
            det_opt.syn_attrs = {"det": d_tok.lexeme if d_tok else "Ø"}

        surf = " ".join(t.lexeme for t in node.leaf_tokens())
        node.syn_attrs = {
            "noun_class": n_class,
            "number": eff_num,
            "animacy": n_anim,
            "surface": surf,
        }

    def _eval_adj_list(
        self,
        node: ParseTreeNode,
        head_word: str,
        head_class: str,
        head_anim: str,
        errors: list[SemanticDiagnostic],
    ) -> None:
        node.inh_attrs = {"head_word": head_word, "head_class": head_class, "head_anim": head_anim}
        adj_node = node.child_by_symbol("ADJ")
        if adj_node is None:
            node.syn_attrs = {"adj": "Ø"}
            return
        if adj_node.token and adj_node.token.entry:
            a_tok = adj_node.token
            a_ent = a_tok.entry
            assert a_ent is not None
            adj_node.syn_attrs = {"adj": a_tok.lexeme, "req_anim": a_ent.animacy or "ANY"}
            self._check_adj_animacy(
                adj_node, a_tok, a_ent.animacy, a_ent.english, head_anim, head_class, head_word, errors
            )
        nxt = node.child_by_symbol("AdjListOpt")
        if nxt is not None:
            self._eval_adj_list(nxt, head_word, head_class, head_anim, errors)
        node.syn_attrs = {"checked": True}

    def _check_adj_animacy(
        self,
        adj_node: ParseTreeNode,
        a_tok: Any,
        req_anim: str,
        adj_en: str,
        noun_anim: str,
        noun_class: str,
        noun_text: str,
        errors: list[SemanticDiagnostic],
    ) -> None:
        ok = True
        if req_anim == "HUM" and noun_anim != "HUM":
            ok = False
        elif req_anim == "ANIM" and noun_anim not in ("HUM", "ANIM"):
            ok = False
        if not ok:
            msg = (
                f"Adjective selection error: adjective '{a_tok.lexeme}' ('{adj_en}', requires [+{req_anim}]) "
                f"is incompatible with Class {noun_class} [{noun_anim}] nominal '{noun_text}'."
            )
            adj_node.semantic_error = f"SEM-ADJ-CLASS: {msg}"
            errors.append(
                SemanticDiagnostic(
                    code="SEM-ADJ-CLASS",
                    rule_name="Adjective Animacy & Class Agreement",
                    message=msg,
                    line=a_tok.line,
                    column=a_tok.column,
                    node_symbol="ADJ",
                )
            )

    def _check_verb_transitivity(
        self,
        verb_node: ParseTreeNode,
        verb_lex: str,
        verb_en: str,
        trans: str,
        has_obj: bool,
        has_inf: bool,
        errors: list[SemanticDiagnostic],
    ) -> None:
        line, col = verb_node.first_span()
        if trans == "INTRANS" and has_obj:
            msg = (
                f"Transitivity error: intransitive verb '{verb_lex}' ('{verb_en}', INTRANS) "
                f"cannot take a direct object."
            )
            verb_node.semantic_error = f"SEM-TRANS: {msg}"
            errors.append(
                SemanticDiagnostic(
                    code="SEM-TRANS",
                    rule_name="Verb Transitivity Subcategorization",
                    message=msg,
                    line=line,
                    column=col,
                    node_symbol="VERB",
                )
            )
        elif trans == "TRANS" and not has_obj and not has_inf:
            msg = (
                f"Transitivity error: strictly transitive verb '{verb_lex}' ('{verb_en}', TRANS) "
                f"requires a direct object."
            )
            verb_node.semantic_error = f"SEM-TRANS: {msg}"
            errors.append(
                SemanticDiagnostic(
                    code="SEM-TRANS",
                    rule_name="Verb Transitivity Subcategorization",
                    message=msg,
                    line=line,
                    column=col,
                    node_symbol="VERB",
                )
            )

    def _first_token(self, node: ParseTreeNode | None) -> Any:
        if node is None:
            return None
        toks = node.leaf_tokens()
        return toks[0] if toks else None


# =====================================================================
# 2. VECTOR SVG ANNOTATED PARSE TREE RENDERER (FOR WEB UI & PDF REPORT)
# =====================================================================


def _prune_display_tree(node: ParseTreeNode) -> dict[str, Any] | None:
    """Prune trivial empty optional ε-branches while preserving meaningful SMOpt/TAMOpt & error nodes."""
    keep_nullable = {"SMOpt", "TAMOpt"}
    if node.is_epsilon():
        return None
    child_dicts = []
    for c in node.children:
        if c.is_epsilon():
            if node.symbol in keep_nullable or node.semantic_error:
                child_dicts.append(
                    {
                        "title": "ε (Ø)",
                        "subtitle": "",
                        "attr_line": "",
                        "error": "",
                        "is_leaf": True,
                        "children": [],
                    }
                )
            continue
        pruned = _prune_display_tree(c)
        if pruned is not None:
            child_dicts.append(pruned)

    if not child_dicts and node.token is None and not node.semantic_error and not node.is_error_node:
        return None

    # Concise attribute badge summary (synthesized + inherited)
    badges: list[str] = []
    for k in ("noun_class", "class", "number", "person", "tense", "sm", "modality", "polarity", "agreement"):
        if k in node.syn_attrs and str(node.syn_attrs[k]) not in ("", "NONE", "Ø"):
            short_k = {"noun_class": "cl", "number": "num", "person": "p", "modality": "mod", "polarity": "pol", "agreement": "agr"}.get(k, k)
            badges.append(f"syn.{short_k}={node.syn_attrs[k]}")
    for k in ("head_class", "subj_num", "subj_class", "clause_tense"):
        if k in node.inh_attrs and str(node.inh_attrs[k]):
            short_k = {"head_class": "cl", "subj_num": "num", "subj_class": "cl", "clause_tense": "tense"}.get(k, k)
            badges.append(f"inh.{short_k}={node.inh_attrs[k]}")

    title = f"{node.symbol}: '{node.token.lexeme}'" if node.token else node.symbol
    subtitle = node.token.entry.gloss if (node.token and node.token.entry) else ""
    err_code = node.semantic_error.split(":")[0] if node.semantic_error else ("SYN-ERR" if node.is_error_node else "")

    return {
        "title": title,
        "subtitle": subtitle,
        "attr_line": " · ".join(badges[:3]),
        "error": err_code,
        "is_leaf": node.token is not None,
        "children": child_dicts,
    }


def render_annotated_parse_tree_svg(root: ParseTreeNode) -> str:
    """Render an annotated parse tree (with syn/inh attributes & error highlights) to clean vector SVG."""
    tree = _prune_display_tree(root)
    if tree is None:
        return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 80"><text x="20" y="45">Empty Parse Tree</text></svg>'

    leaf_x = 0
    X_GAP = 162
    Y_GAP = 94

    def assign_coords(n: dict[str, Any], depth: int) -> tuple[float, int]:
        nonlocal leaf_x
        n["y"] = 48 + depth * Y_GAP
        children = n["children"]
        if not children:
            x = 95.0 + leaf_x * X_GAP
            leaf_x += 1
            n["x"] = x
            return x, depth
        xs: list[float] = []
        max_d = depth
        for c in children:
            cx, cd = assign_coords(c, depth + 1)
            xs.append(cx)
            max_d = max(max_d, cd)
        n["x"] = (xs[0] + xs[-1]) / 2.0
        return n["x"], max_d

    _, max_depth = assign_coords(tree, 0)
    width = max(560, leaf_x * X_GAP + 60)
    height = max(220, (max_depth + 1) * Y_GAP + 45)

    edges: list[str] = []
    boxes: list[str] = []

    def emit(n: dict[str, Any]) -> None:
        x, y = n["x"], n["y"]
        for c in n["children"]:
            cx, cy = c["x"], c["y"]
            mid_y = (y + 24 + cy - 24) / 2.0
            stroke = "#dc2626" if c["error"] else "#94a3b8"
            edges.append(
                f'<path d="M {x:.1f} {y + 23:.1f} C {x:.1f} {mid_y:.1f}, {cx:.1f} {mid_y:.1f}, {cx:.1f} {cy - 25:.1f}" '
                f'fill="none" stroke="{stroke}" stroke-width="1.8"/>'
            )
            emit(c)

        has_err = bool(n["error"])
        is_leaf = bool(n["is_leaf"])
        if has_err:
            fill, border, title_col = "#fef2f2", "#dc2626", "#991b1b"
        elif is_leaf:
            fill, border, title_col = "#ecfdf5", "#059669", "#065f46"
        else:
            fill, border, title_col = "#f8fafc", "#334155", "#0f172a"

        bw, bh = 148, 50
        bx, by = x - bw / 2.0, y - bh / 2.0
        boxes.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}" rx="8" fill="{fill}" stroke="{border}" stroke-width="1.8"/>'
        )
        t_str = html.escape(n["title"][:22])
        boxes.append(
            f'<text x="{x:.1f}" y="{y - 6:.1f}" text-anchor="middle" font-size="11" font-weight="700" fill="{title_col}">{t_str}</text>'
        )
        sub = n["error"] if has_err else (n["attr_line"] or n["subtitle"])
        sub_col = "#b91c1c" if has_err else "#475569"
        if sub:
            s_str = html.escape(sub[:25])
            boxes.append(
                f'<text x="{x:.1f}" y="{y + 12:.1f}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{sub_col}">{s_str}</text>'
            )

    emit(tree)
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" class="parse-tree-svg">',
            *edges,
            *boxes,
            "</svg>",
        ]
    )
