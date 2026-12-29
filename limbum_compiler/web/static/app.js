(function () {
  "use strict";

  let BOOT = null;
  let LAST_SVG = "";
  let ACTIVE_DIRECTION = "lmp_to_en"; // "lmp_to_en" | "en_to_lmp"
  let ACTIVE_SAMPLE_GROUP = "valid_core";

  const TEACHER_ENGLISH_SAMPLES = [
    { id: "EN1", text: "The woman bought three goats at the market." },
    { id: "EN2", text: "Did you see the teacher?" },
    { id: "EN3", text: "I want to eat hot fufu." },
    { id: "EN4", text: "My father is a teacher." },
    { id: "EN5", text: "My mother cooked fufu and my father brought meat." },
    { id: "EN6", text: "Do not drink the bad water!" },
    { id: "EN7", text: "Where did the men go?" },
    { id: "EN8", text: "Our friends will come tomorrow." },
    { id: "EN9", text: "the two good children" },
    { id: "EN-ERR", text: "Two child came yesterday." },
  ];

  const elLimbumInput = document.getElementById("limbum-input");
  const elEnglishInput = document.getElementById("english-input");
  const elCardLimbum = document.getElementById("card-limbum");
  const elCardEnglish = document.getElementById("card-english");
  const elTagLimbum = document.getElementById("tag-limbum-role");
  const elTagEnglish = document.getElementById("tag-english-role");
  const elBtnModeLmp = document.getElementById("btn-mode-lmp");
  const elBtnModeEn = document.getElementById("btn-mode-en");
  const elBtnSwap = document.getElementById("btn-swap-dir");
  const elDirHint = document.getElementById("dir-status-hint");
  const elModeBadge = document.getElementById("active-mode-badge");
  const elRoundtripBar = document.getElementById("roundtrip-bar");
  const elRoundtripBadge = document.getElementById("roundtrip-badge");
  const elRulesBox = document.getElementById("rules-box");

  const elVerdictBanner = document.getElementById("verdict-banner");
  const elVerdictTitle = document.getElementById("verdict-title");
  const elVerdictSub = document.getElementById("verdict-sub");
  const elDiagBox = document.getElementById("diagnostics-box");
  const elGlossWrapper = document.getElementById("gloss-wrapper");
  const elFrench = document.getElementById("out-french");
  const elGloss = document.getElementById("gloss-ribbon");
  const elLatency = document.getElementById("compile-latency");
  const elTreeSvg = document.getElementById("tree-svg-container");
  const elTokenBody = document.getElementById("token-tbody");
  const elDerivList = document.getElementById("derivation-list");
  const elStackBody = document.getElementById("stack-tbody");
  const elAstJson = document.getElementById("ast-json");

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function setDirectionUI(dir) {
    ACTIVE_DIRECTION = dir;
    if (dir === "lmp_to_en") {
      elBtnModeLmp.className = "dir-btn active";
      elBtnModeEn.className = "dir-btn";
      elCardLimbum.className = "card lang-card active-source";
      elCardEnglish.className = "card lang-card";
      elTagLimbum.className = "role-tag source-tag";
      elTagLimbum.textContent = "ACTIVE INPUT (LIMBUM)";
      elTagEnglish.className = "role-tag target-tag";
      elTagEnglish.textContent = "COMPILED OUTPUT (OR CLICK TO TYPE ENGLISH)";
      elModeBadge.className = "dir-mode-chip";
      elModeBadge.textContent = "Mode: Limbum → English";
      elDirHint.innerHTML =
        "Active Source: <strong>Limbum (lmp)</strong> &mdash; compiles Limbum into English &amp; French (or type directly in the English box to reverse!).";
      elRoundtripBar.classList.add("hidden");
    } else {
      elBtnModeLmp.className = "dir-btn";
      elBtnModeEn.className = "dir-btn active-en";
      elCardLimbum.className = "card lang-card";
      elCardEnglish.className = "card lang-card active-source-en";
      elTagLimbum.className = "role-tag target-tag";
      elTagLimbum.textContent = "COMPILED LIMBUM OUTPUT (OR CLICK TO TYPE LIMBUM)";
      elTagEnglish.className = "role-tag source-en-tag";
      elTagEnglish.textContent = "ACTIVE INPUT (ENGLISH → LIMBUM)";
      elModeBadge.className = "dir-mode-chip en-mode";
      elModeBadge.textContent = "Mode: English → Limbum";
      elDirHint.innerHTML =
        "Active Source: <strong>English</strong> &mdash; type any English phrase or sentence in the right box to compile into GACL Limbum!";
    }
  }

  // Primary navigation tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.tab).classList.add("active");
    });
  });

  // Inspector sub-tabs
  document.querySelectorAll(".sub-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".sub-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".sub-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(btn.dataset.sub).classList.add("active");
    });
  });

  // Direction switcher & Swap button
  elBtnModeLmp.addEventListener("click", () => {
    setDirectionUI("lmp_to_en");
    elLimbumInput.focus();
    compileCurrent();
  });

  elBtnModeEn.addEventListener("click", () => {
    setDirectionUI("en_to_lmp");
    elEnglishInput.focus();
    compileCurrent();
  });

  elBtnSwap.addEventListener("click", () => {
    if (ACTIVE_DIRECTION === "lmp_to_en") {
      setDirectionUI("en_to_lmp");
      elEnglishInput.focus();
    } else {
      setDirectionUI("lmp_to_en");
      elLimbumInput.focus();
    }
    compileCurrent();
  });

  document.getElementById("btn-verify-in-ll1").addEventListener("click", () => {
    setDirectionUI("lmp_to_en");
    compileCurrent();
  });

  // Clickable GACL & Tone Keyboard insertion into Limbum input
  document.querySelectorAll(".kb-key").forEach((key) => {
    key.addEventListener("click", () => {
      setDirectionUI("lmp_to_en");
      const ch = key.dataset.ch;
      const start = elLimbumInput.selectionStart ?? elLimbumInput.value.length;
      const end = elLimbumInput.selectionEnd ?? elLimbumInput.value.length;
      elLimbumInput.value = elLimbumInput.value.slice(0, start) + ch + elLimbumInput.value.slice(end);
      elLimbumInput.focus();
      elLimbumInput.setSelectionRange(start + ch.length, start + ch.length);
      compileCurrent();
    });
  });

  document.getElementById("btn-compile-lmp").addEventListener("click", () => {
    setDirectionUI("lmp_to_en");
    compileCurrent();
  });
  document.getElementById("btn-compile-en").addEventListener("click", () => {
    setDirectionUI("en_to_lmp");
    compileCurrent();
  });

  document.getElementById("btn-clear-lmp").addEventListener("click", () => {
    setDirectionUI("lmp_to_en");
    elLimbumInput.value = "";
    elLimbumInput.focus();
  });
  document.getElementById("btn-clear-en").addEventListener("click", () => {
    setDirectionUI("en_to_lmp");
    elEnglishInput.value = "";
    elEnglishInput.focus();
  });

  let debounceTimer = null;
  elLimbumInput.addEventListener("input", () => {
    setDirectionUI("lmp_to_en");
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(compileCurrent, 180);
  });

  elEnglishInput.addEventListener("input", () => {
    setDirectionUI("en_to_lmp");
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(compileCurrent, 180);
  });

  document.getElementById("btn-export-svg").addEventListener("click", () => {
    if (!LAST_SVG) return;
    const blob = new Blob([LAST_SVG], { type: "image/svg+xml;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "limbum-annotated-parse-tree.svg";
    a.click();
  });

  async function compileCurrent() {
    const text = ACTIVE_DIRECTION === "en_to_lmp" ? elEnglishInput.value : elLimbumInput.value;
    const resp = await fetch("/api/compile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, direction: ACTIVE_DIRECTION }),
    });
    const res = await resp.json();
    renderCompilation(res);
  }

  function renderCompilation(res) {
    const isEnToLmp = res.direction === "en_to_lmp";
    elLatency.textContent = `${(res.timings_ms?.total_ms ?? 0).toFixed(2)} ms`;
    LAST_SVG = res.annotated_tree_svg || "";
    elTreeSvg.innerHTML = LAST_SVG || "<p>No parse tree generated (halted during lexical analysis).</p>";

    if (res.accepted) {
      elVerdictBanner.className = "verdict-banner accepted";
      if (isEnToLmp) {
        elLimbumInput.value = res.limbum_translation || "";
        elVerdictTitle.textContent = "ACCEPTED (Compiled English → Limbum)";
        elVerdictSub.textContent = "Compiled English input through 5-stage synthesis into GACL Limbum.";
        elRoundtripBar.classList.remove("hidden");
        elRoundtripBadge.textContent = res.roundtrip_ll1_verified
          ? "✓ Round-Trip Verified by Limbum LL(1) + Attribute-Grammar Compiler"
          : "✓ Valid Standalone Limbum Phrase / Expression";
        if (res.applied_rules && res.applied_rules.length) {
          elRulesBox.classList.remove("hidden");
          elRulesBox.innerHTML = `<strong>Active Limbum Synthesis Rules:</strong> ${res.applied_rules.map(esc).join(" · ")}`;
        } else {
          elRulesBox.classList.add("hidden");
        }
      } else {
        elEnglishInput.value = res.english_translation || "";
        elVerdictTitle.textContent = "ACCEPTED (Valid Limbum Sentence)";
        elVerdictSub.textContent = "Passed UTF-8 NFC DFA Lexical Analysis, Table-Driven LL(1) Parsing, and Attribute-Grammar Semantic Checks.";
        elRoundtripBar.classList.add("hidden");
        elRulesBox.classList.add("hidden");
      }

      elDiagBox.classList.add("hidden");
      elGlossWrapper.classList.remove("hidden");
      elFrench.textContent = res.french_translation || "—";
      elGloss.innerHTML = (res.gloss_pairs || [])
        .map(
          (g) => `<div class="gloss-item">
            <div class="gloss-lim">${esc(g.limbum)}</div>
            <div class="gloss-tag">${esc(g.gloss || "—")}</div>
            <div class="gloss-pos">${esc(g.token_class)}</div>
          </div>`
        )
        .join("");
    } else {
      elVerdictBanner.className = "verdict-banner rejected";
      elVerdictTitle.textContent = `REJECTED — ${res.rejection_stage} ERROR (${isEnToLmp ? "English → Limbum" : "Limbum → English"})`;
      elVerdictSub.textContent =
        res.rejection_stage === "SEMANTIC"
          ? "Syntactically well-formed input rejected by Semantic Agreement Rules (inspect red locus in Annotated Parse Tree below)."
          : `Input rejected during ${res.rejection_stage} phase.`;
      elGlossWrapper.classList.add("hidden");
      elRoundtripBar.classList.add("hidden");
      elRulesBox.classList.add("hidden");
      elDiagBox.classList.remove("hidden");
      elFrench.textContent = "—";

      const items = [];
      (res.lexical_errors || []).forEach((e) => {
        const fixes = (e.suggestions || [])
          .map((s) => `<button class="fix-btn" data-bad="${esc(e.lexeme)}" data-good="${esc(s)}">Replace with '${esc(s)}'</button>`)
          .join("");
        items.push(`<div><strong>[${esc(e.code)}]</strong> (Line ${e.line}, Col ${e.column}) ${esc(e.message)} ${fixes}</div>`);
      });
      (res.syntax_errors || []).forEach((e) => {
        const rec = e.recovery_action ? `<br/><small><em>${esc(e.recovery_action)}</em></small>` : "";
        items.push(`<div><strong>[${esc(e.code)}]</strong> ${esc(e.message)}${rec}</div>`);
      });
      (res.semantic_errors || []).forEach((e) => {
        const rname = e.rule_name ? ` · ${esc(e.rule_name)}` : "";
        items.push(`<div><strong>[${esc(e.code)}${rname}]</strong> (Line ${e.line}, Col ${e.column}) ${esc(e.message)}</div>`);
      });
      elDiagBox.innerHTML = items.join("<hr/>");

      elDiagBox.querySelectorAll(".fix-btn").forEach((b) => {
        b.addEventListener("click", () => {
          const targetBox = isEnToLmp ? elEnglishInput : elLimbumInput;
          targetBox.value = targetBox.value.replace(b.dataset.bad, b.dataset.good);
          compileCurrent();
        });
      });
    }

    // Token table
    elTokenBody.innerHTML = (res.tokens || [])
      .map((t) => {
        const attrs = Object.entries(t.attributes || {})
          .map(([k, v]) => `${k}=${v}`)
          .join(", ") || "—";
        return `<tr>
          <td>${t.line}:${t.column}</td>
          <td><strong>${esc(t.lexeme)}</strong></td>
          <td><code>${esc(t.token_class)}</code></td>
          <td>${esc(t.category)}</td>
          <td>${esc(t.gloss)}</td>
          <td>${t.has_tone ? "Yes" : "No"}</td>
          <td>${esc(attrs)}</td>
        </tr>`;
      })
      .join("");

    // Leftmost derivation / transformation steps & LL(1) stack trace
    elDerivList.innerHTML = (res.leftmost_derivation || []).length
      ? res.leftmost_derivation.map((s) => `<li>${esc(s)}</li>`).join("")
      : "<li>(Derivation unavailable on rejected syntax)</li>";

    elStackBody.innerHTML = (res.ll1_stack_trace || [])
      .map(
        (st, idx) => `<tr>
          <td>${idx + 1}</td>
          <td><code>${esc(st.stack)}</code></td>
          <td><code>${esc(st.input)}</code></td>
          <td>${esc(st.action)}</td>
        </tr>`
      )
      .join("");

    elAstJson.textContent = JSON.stringify(
      res.accepted ? res.ast_ir : res.annotated_parse_tree,
      null,
      2
    );
  }

  function renderSampleChips() {
    if (!BOOT) return;
    const box = document.getElementById("sample-chips");

    if (ACTIVE_SAMPLE_GROUP === "en_teacher") {
      box.innerHTML = TEACHER_ENGLISH_SAMPLES
        .map(
          (s) => `<button class="sample-chip" data-dir="en_to_lmp" data-sent="${esc(s.text)}"><strong>${esc(s.id)}:</strong> ${esc(s.text)}</button>`
        )
        .join("");
    } else {
      const all = BOOT.corpus_samples || [];
      const groups = {
        valid_core: all.filter((s) => s.expected_label === "accept" && ["greeting", "statement", "statement_tam", "statement_school", "statement_transport", "statement_market", "possessive", "possessive_copula"].includes(s.category)).slice(0, 7),
        valid_neg_q: all.filter((s) => s.expected_label === "accept" && (s.category.startsWith("negation") || s.category.startsWith("question") || s.category === "imperative")),
        valid_conj: all.filter((s) => s.expected_label === "accept" && (s.category === "conjunction" || s.category.startsWith("numeral") || s.category.startsWith("adjective") || s.category.startsWith("infinitive"))).slice(0, 8),
        err_lex: all.filter((s) => s.error_stage === "LEXICAL"),
        err_syn: all.filter((s) => s.error_stage === "SYNTACTIC"),
        err_sem: all.filter((s) => s.error_stage === "SEMANTIC"),
      };
      box.innerHTML = (groups[ACTIVE_SAMPLE_GROUP] || [])
        .map((s) => `<button class="sample-chip" data-dir="lmp_to_en" data-sent="${esc(s.limbum)}"><strong>${esc(s.id)}:</strong> ${esc(s.limbum)}</button>`)
        .join("");
    }

    box.querySelectorAll(".sample-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        const dir = btn.dataset.dir;
        setDirectionUI(dir);
        if (dir === "en_to_lmp") {
          elEnglishInput.value = btn.dataset.sent;
        } else {
          elLimbumInput.value = btn.dataset.sent;
        }
        compileCurrent();
      });
    });
  }

  document.querySelectorAll(".chip-cat").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".chip-cat").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      ACTIVE_SAMPLE_GROUP = btn.dataset.group;
      renderSampleChips();
    });
  });

  function renderAutomataTab() {
    const auto = BOOT.theory.automata;
    const sel = document.getElementById("automata-selector");
    const detail = document.getElementById("automata-detail");

    function showClass(idx) {
      sel.querySelectorAll("button").forEach((b, i) => b.classList.toggle("active", i === idx));
      const c = auto.token_classes[idx];
      const syms = c.min_dfa_table[0] ? Object.keys(c.min_dfa_table[0].moves) : [];
      const minRows = c.min_dfa_table
        .map(
          (r) => `<tr>
            <td><strong>${r.is_start ? "→ " : ""}${r.is_accept ? "*" : ""}${esc(r.state)}</strong></td>
            <td><code>{${esc(r.nfa_subset.join(", "))}}</code></td>
            ${syms.map((s) => `<td>${esc(r.moves[s])}</td>`).join("")}
          </tr>`
        )
        .join("");

      const traceHtml = c.traces
        .map(
          (tr) => `<div class="stat-card">
            <strong>${tr.accepted ? "✓ ACCEPTED" : "✗ REJECTED"}: ${esc(tr.input)}</strong>
            <div><small>${esc(tr.reason)}</small></div>
            <div><code>${tr.steps.map((st) => `${st.from_state} --[${st.symbol}]--> ${st.to_state}`).join(" ; ")}</code></div>
          </div>`
        )
        .join("");

      detail.innerHTML = `
        <p><strong>Regular Expression:</strong> <code>${esc(c.regex)}</code> ·
           Thompson NFA States: <strong>${c.nfa.state_count}</strong> →
           Subset DFA States: <strong>${c.dfa_state_count}</strong> →
           Hopcroft Minimised DFA States: <strong>${c.min_dfa_state_count}</strong></p>
        <div class="svg-viewport">${c.min_dfa_svg}</div>
        <div class="two-col mt-12">
          <div>
            <h3>Minimised DFA Transition Table</h3>
            <div class="table-wrap">
              <table class="data-table compact">
                <thead><tr><th>State</th><th>Merged Subset</th>${syms.map((s) => `<th>${esc(s)}</th>`).join("")}</tr></thead>
                <tbody>${minRows}</tbody>
              </table>
            </div>
          </div>
          <div>
            <h3>Step-by-Step DFA Word Traces (2 Accepted, 1 Rejected)</h3>
            <div style="display:flex;flex-direction:column;gap:8px;">${traceHtml}</div>
          </div>
        </div>
      `;
    }

    sel.innerHTML = auto.token_classes
      .map((c, i) => `<button class="btn-sm ${i === 0 ? "active" : ""}" data-idx="${i}">${esc(c.name)}</button>`)
      .join("");
    sel.querySelectorAll("button").forEach((b) => {
      b.addEventListener("click", () => showClass(Number(b.dataset.idx)));
    });
    showClass(0);

    const pl = auto.pumping_lemma;
    document.getElementById("pumping-lemma-box").innerHTML = `
      <p><strong>Linguistic Feature:</strong> ${esc(pl.feature)}</p>
      <p><strong>Formal Projection:</strong> <code>${esc(pl.abstract_projection)}</code></p>
      <p><strong>Witness Sentence (p = ${pl.pumping_length_p}):</strong> <code>${esc(pl.witness_sentence_w)}</code> (${pl.witness_counts.subjects} subjects, ${pl.witness_counts.predicates} predicates → Grammatical)</p>
      <p><strong>Pumped String (i = 2):</strong> <code>${esc(pl.pumped_i_2_sentence)}</code> (${pl.pumped_counts.subjects} subjects vs ${pl.pumped_counts.predicates} predicates → Ungrammatical!)</p>
      <p>${esc(pl.pumped_counts.contradiction)}</p>
    `;
  }

  function renderGrammarTab() {
    const g = BOOT.theory.ll1_grammar;
    const ffBody = document.getElementById("first-follow-tbody");
    ffBody.innerHTML = Object.keys(g.first_sets)
      .map(
        (nt) => `<tr>
          <td><strong>${esc(nt)}</strong></td>
          <td><code>{ ${esc(g.first_sets[nt].join(", "))} }</code></td>
          <td><code>{ ${esc(g.follow_sets[nt].join(", "))} }</code></td>
        </tr>`
      )
      .join("");

    document.getElementById("bnf-list").innerHTML = g.productions
      .map((p) => `<li>${esc(p.bnf)}</li>`)
      .join("");

    const slr = BOOT.theory.slr1_subgrammar;
    const terms = ["NOUN", "PROP_NOUN", "POSS", "ADJ", "NUM", "DET", "EOF"];
    const gotos = ["NP", "ModList", "Mod"];
    document.getElementById("slr-table").innerHTML = `
      <thead>
        <tr>
          <th>State</th>
          <th>LR(0) Kernel &amp; Closure Items</th>
          ${terms.map((t) => `<th>${t === "EOF" ? "$" : t}</th>`).join("")}
          ${gotos.map((nt) => `<th>${nt}</th>`).join("")}
        </tr>
      </thead>
      <tbody>
        ${slr.states_and_table
          .map(
            (r) => `<tr>
              <td><strong>${r.state}</strong></td>
              <td><small><code>${r.items.map(esc).join("<br/>")}</code></small></td>
              ${terms.map((t) => `<td><code>${esc(r.action[t] || "")}</code></td>`).join("")}
              ${gotos.map((nt) => `<td><code>${esc(r.goto[nt] || "")}</code></td>`).join("")}
            </tr>`
          )
          .join("")}
      </tbody>
    `;

    async function runSlrTrace() {
      const text = document.getElementById("slr-input").value;
      const resp = await fetch("/api/slr-np", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      const out = await resp.json();
      const box = document.getElementById("slr-trace-box");
      if (!out.steps || !out.steps.length) {
        box.innerHTML = `<div class="diagnostics-box">${esc(out.error)}</div>`;
        return;
      }
      box.innerHTML = `
        <div><strong>SLR(1) Verdict:</strong> ${out.accepted ? "✓ ACCEPTED" : "✗ REJECTED — " + esc(out.error)}</div>
        <div class="table-wrap max-h-300 mt-12">
          <table class="data-table compact">
            <thead><tr><th>States</th><th>Symbols</th><th>Lookahead</th><th>Action</th></tr></thead>
            <tbody>
              ${out.steps
                .map(
                  (s) => `<tr><td><code>${esc(s.states)}</code></td><td><code>${esc(s.symbols)}</code></td><td>${esc(s.lookahead)}</td><td><strong>${esc(s.action)}</strong></td></tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `;
    }

    document.getElementById("btn-slr-run").addEventListener("click", runSlrTrace);
    runSlrTrace();
  }

  async function loadCorpusEvaluation() {
    const resp = await fetch("/api/corpus");
    const rep = await resp.json();
    const st = rep.token_statistics;
    document.getElementById("corpus-summary-cards").innerHTML = `
      <div class="stat-card"><div class="stat-val">${rep.matched} / ${rep.total} (${rep.accuracy_percent}%)</div><div class="stat-lbl">Corpus Expected Label Match</div></div>
      <div class="stat-card"><div class="stat-val">${st.total_word_tokens}</div><div class="stat-lbl">Total Word Tokens Analyzed</div></div>
      <div class="stat-card"><div class="stat-val">${st.tone_marked_percentage}%</div><div class="stat-lbl">Words Carrying Explicit Tone Marks</div></div>
      <div class="stat-card"><div class="stat-val">${st.most_frequent_words.slice(0, 3).map((w) => `${w.word}(${w.count})`).join(", ")}</div><div class="stat-lbl">Most Frequent Limbum Words</div></div>
    `;
    const tbody = document.getElementById("corpus-tbody");
    tbody.innerHTML = rep.results
      .map(
        (r) => `<tr class="clickable-row" data-sent="${esc(r.limbum)}" title="Click to load in Live Compiler">
          <td><strong>${esc(r.id)}</strong></td>
          <td>${esc(r.limbum)}</td>
          <td><code>${esc(r.expected_label)}</code></td>
          <td><code>${esc(r.actual_label)}${r.actual_stage ? " (" + esc(r.actual_stage) + ")" : ""}</code></td>
          <td>${r.passed_check ? "✓ PASS" : "✗ FAIL"}</td>
          <td>${esc(r.actual_label === "accept" ? r.english_translation : r.error_detail)}</td>
        </tr>`
      )
      .join("");

    tbody.querySelectorAll(".clickable-row").forEach((tr) => {
      tr.addEventListener("click", () => {
        setDirectionUI("lmp_to_en");
        elLimbumInput.value = tr.dataset.sent;
        document.querySelector('.tab-btn[data-tab="tab-compiler"]').click();
        compileCurrent();
      });
    });
  }

  function renderLexiconTable(filterText) {
    const q = (filterText || "").trim().toLowerCase();
    const rows = (BOOT.lexicon || []).filter(
      (e) =>
        !q ||
        e.word.toLowerCase().includes(q) ||
        e.english.toLowerCase().includes(q) ||
        e.french.toLowerCase().includes(q) ||
        e.domain.toLowerCase().includes(q) ||
        e.category.toLowerCase().includes(q)
    );
    document.getElementById("lexicon-tbody").innerHTML = rows
      .map(
        (e) => `<tr>
          <td><strong>${esc(e.word)}</strong></td>
          <td><code>${esc(e.token_class)}</code></td>
          <td>${esc(e.category)}</td>
          <td>${esc(e.domain)}</td>
          <td>${esc(e.noun_class || "—")}</td>
          <td>${esc(e.number || "—")}</td>
          <td>${esc(e.gloss)}</td>
          <td>${esc(e.english)}</td>
          <td>${esc(e.french)}</td>
        </tr>`
      )
      .join("");
  }

  document.getElementById("btn-run-corpus").addEventListener("click", loadCorpusEvaluation);
  document.getElementById("lex-search").addEventListener("input", (ev) => renderLexiconTable(ev.target.value));

  async function init() {
    const resp = await fetch("/api/bootstrap");
    BOOT = await resp.json();
    document.getElementById("pill-lexicon").textContent = `${BOOT.lexicon.length} Lexicon Words`;
    setDirectionUI("lmp_to_en");
    renderSampleChips();
    renderAutomataTab();
    renderGrammarTab();
    renderLexiconTable("");
    await compileCurrent();
    await loadCorpusEvaluation();
  }

  init();
})();
