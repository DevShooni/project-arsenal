const fmtMoney = (v) =>
  (v < 0 ? "-$" : "$") +
  Math.abs(Number(v || 0)).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

const fmtNum = (v, d = 2) =>
  v === null || v === undefined ? "—" : Number(v).toFixed(d);

function showToast(msg, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = "toast" + (isError ? " error" : "");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => el.classList.add("hidden"), 3500);
}

function govPill(state) {
  const cls = state === "normal" ? "good" : state === "stand_down" ? "bad" : "warn";
  return `<span class="pill ${cls}">${state}</span>`;
}

function verdictPill(v) {
  const cls = v.startsWith("PASS")
    ? "good"
    : v === "FAIL_INCONCLUSIVE" || v === "PENDING"
      ? "warn"
      : "bad";
  return `<span class="pill ${cls}">${v}</span>`;
}

document.querySelectorAll("nav button").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("nav button").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const tab = btn.dataset.tab;
    ["overview", "rd", "sleeves", "research", "income", "desk", "replay"].forEach((t) => {
      document.getElementById(`tab-${t}`).classList.toggle("hidden", t !== tab);
    });
  });
});

function renderEquityChart(points) {
  const svg = document.getElementById("equity-chart");
  const deltaEl = document.getElementById("curve-delta");
  if (!points || points.length < 2) {
    deltaEl.textContent = "Need 2+ ticks";
    svg.innerHTML = `<text x="20" y="95" fill="#8a99b2" font-size="13">Run 2+ orchestrator ticks to plot equity curve.</text>`;
    return;
  }
  const vals = points.map((p) => p.total_equity);
  const start = vals[0];
  const end = vals[vals.length - 1];
  const pct = start > 0 ? ((end - start) / start) * 100 : 0;
  deltaEl.textContent = `${pct >= 0 ? "+" : ""}${pct.toFixed(2)}% over ${vals.length} ticks`;

  const min = Math.min(...vals) * 0.996;
  const max = Math.max(...vals) * 1.004;
  const span = Math.max(1e-6, max - min);
  const pts = vals.map((v, i) => {
    const x = (i / (vals.length - 1)) * 612 + 14;
    const y = 166 - ((v - min) / span) * 140;
    return [x.toFixed(1), y.toFixed(1)];
  });
  const line = pts.map((p) => p.join(",")).join(" ");
  const area = `14,174 ${line} 626,174`;
  svg.innerHTML = `
    <defs>
      <linearGradient id="eqGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.32" />
        <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.0" />
      </linearGradient>
    </defs>
    <polygon points="${area}" fill="url(#eqGrad)" />
    <polyline fill="none" stroke="#38bdf8" stroke-width="2.5" points="${line}" />
    <text x="14" y="18" fill="#8a99b2" font-size="11">High ${fmtMoney(Math.max(...vals))}</text>
    <text x="14" y="184" fill="#8a99b2" font-size="11">Low ${fmtMoney(Math.min(...vals))}</text>
  `;
}

function renderBars(containerId, entries, isMoney = true) {
  const el = document.getElementById(containerId);
  if (!entries.length) {
    el.innerHTML = `<div class="kpi-sub">No data recorded yet.</div>`;
    return;
  }
  const maxVal = Math.max(1, ...entries.map(([, v]) => Math.abs(v)));
  el.innerHTML = entries
    .map(
      ([k, v]) => `
      <div class="bar-row">
        <div class="bar-label">${k}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, (Math.abs(v) / maxVal) * 100)}%;background:${v >= 0 ? "var(--good)" : "var(--bad)"};"></div></div>
        <div class="num" style="width:92px;">${isMoney ? fmtMoney(v) : fmtNum(v, 1) + "%"}</div>
      </div>`
    )
    .join("");
}

let cachedTests = [];
let demoModeActive = false;
let replayModeActive = false;

function renderReplayChart(values) {
  const svg = document.getElementById("replay-equity-chart");
  if (!Array.isArray(values) || values.length < 2) {
    svg.innerHTML = `<text x="20" y="95" fill="#8a99b2" font-size="13">Staged book equity points unavailable.</text>`;
    return;
  }
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.max(1e-9, max - min);
  const points = values.map((value, index) => {
    const x = 14 + (index / (values.length - 1)) * 612;
    const y = 166 - ((value - min) / span) * 140;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");
  svg.innerHTML = `<polyline fill="none" stroke="#38bdf8" stroke-width="2.5" points="${points}" />`;
}

function renderReplayView(payload) {
  const data = payload.numbers;
  const metrics = data.metrics || {};
  const p5 = data.p5_placebo || {};
  document.getElementById("replay-window").textContent = `REPLAY window: ${data.window[0]} through ${data.window[1]} · ${data.n_months} staged monthly observations`;
  document.getElementById("replay-book-return").textContent = `${metrics.book_return_pct >= 0 ? "+" : ""}${fmtNum(metrics.book_return_pct)}%`;
  document.getElementById("replay-benchmark-return").textContent = `${metrics.benchmark_return_pct >= 0 ? "+" : ""}${fmtNum(metrics.benchmark_return_pct)}%`;
  document.getElementById("replay-monthly-t").textContent = fmtNum(metrics.monthly_t, 4);
  document.getElementById("replay-max-dd").textContent = `${fmtNum(metrics.max_drawdown_pct)}%`;
  document.getElementById("replay-core-verdict").textContent = "FAIL";
  document.getElementById("replay-placebo").textContent = "VOIDED";
  document.getElementById("replay-placebo-detail").textContent = `Median ${fmtNum(p5.median_return_pct)}% · ${p5.n_perms_t_ge_2}/${p5.n_perms} permutations had t ≥ 2`;
  document.getElementById("replay-k3-releases").textContent = String(data.k3_releases);
  document.getElementById("replay-k4-releases").textContent = String(data.k4_releases);
  document.getElementById("replay-end-state").textContent = `Staged end state: all three legs ended in cash; ROE stood down again. K4 stood-down list: ${(data.k4_stood_down || []).join(", ") || "none recorded"}.`;
  renderReplayChart(data.book_equities);
  const names = ["EY-LONG", "ROE-LONG", "VOL"];
  document.getElementById("replay-legs-body").innerHTML = names.map((name) => {
    const leg = (data.leg_stats || {})[name] || {};
    return `<tr><td><strong>${name}</strong></td><td class="num">${leg.total_return_pct >= 0 ? "+" : ""}${fmtNum(leg.total_return_pct)}%</td><td class="num">${fmtNum(leg.monthly_t, 4)}</td><td class="num">${fmtNum(leg.max_drawdown_pct)}%</td></tr>`;
  }).join("");
  document.getElementById("replay-source-path").textContent = payload.source_path;
}

function renderTestsTable() {
  const q = document.getElementById("filter-search").value.toLowerCase();
  const filtered = cachedTests.filter(
    (t) =>
      !q ||
      (t.test_id || "").toLowerCase().includes(q) ||
      (t.title || "").toLowerCase().includes(q) ||
      (t.reason || "").toLowerCase().includes(q)
  );
  document.getElementById("research-count").textContent = `${filtered.length} tests shown`;
  document.getElementById("tests-body").innerHTML = filtered
    .slice(0, 150)
    .map(
      (t) => `
      <tr>
        <td><strong>${t.test_id}</strong></td>
        <td>${t.family || "—"}</td>
        <td><span class="pill ${t.grade === "B" ? "warn" : t.grade === "A" ? "good" : ""}">${t.grade}</span></td>
        <td>${verdictPill(t.verdict)}</td>
        <td>${t.gate_score || "—"}</td>
        <td class="num">${t.return_pct !== null && t.return_pct !== undefined ? fmtNum(t.return_pct) + "%" : "—"}</td>
        <td class="num">${fmtNum(t.t_stat)}</td>
        <td class="num">${t.trade_count || 0}</td>
        <td style="max-width:340px;color:var(--muted);">${t.reason || t.title || ""}</td>
      </tr>`
    )
    .join("");
}

async function loadTests() {
  const grade = document.getElementById("filter-grade").value;
  const verdict = document.getElementById("filter-verdict").value;
  const params = new URLSearchParams();
  if (grade) params.set("grade", grade);
  if (verdict) params.set("verdict", verdict);
  const res = await fetch(`/api/tests?${params.toString()}`);
  const data = await res.json();
  cachedTests = data.tests || [];
  renderTestsTable();
}

async function promoteSleeve(sleeveId, stage) {
  const res = await fetch("/api/sleeves/promote", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sleeve_id: sleeveId, stage }),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Stage change blocked", true);
    return;
  }
  showToast(`Updated ${sleeveId} -> ${stage}`);
  await refreshAll();
}

async function openPromptModal(hypId) {
  const res = await fetch(`/api/rd/prompt?hyp_id=${encodeURIComponent(hypId)}`);
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Unable to load prompt", true);
    return;
  }
  document.getElementById("modal-title").textContent = `Quant AI Assignment — ${hypId}`;
  document.getElementById("modal-prompt-text").textContent = data.prompt;
  document.getElementById("prompt-modal").classList.remove("hidden");
}

async function advanceHypothesis(hypId, nextStage) {
  const stageExitPrompt = {
    data: "Confirm the hypothesis, payer, falsification guardrail, and data route are frozen.",
    construction: "Confirm the data verification log passes with zero unresolved PIT violations and coverage is accounted for.",
    first_window: "Confirm the identifier profile, protocol, windows, costs, gate and config hash were frozen before signal computation.",
    placebo_fragility: "Confirm the first-window Ruler v2 gate passed.",
    second_window: "Confirm placebo passed and fragility is F = 0.",
    paper: "Confirm the untouched second window passed with the frozen config.",
    admission: "Confirm paper passed under at least two protocols and fills were reconciled.",
  };
  const exitPrompt = stageExitPrompt[nextStage];
  if (exitPrompt && !window.confirm(`${exitPrompt}\n\nThis records a manual stage attestation.`)) return;
  const res = await fetch("/api/rd/hypotheses/advance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      hyp_id: hypId,
      next_stage: nextStage,
      ...(exitPrompt
        ? {
            ...( ["placebo_fragility", "second_window", "paper", "admission"].includes(nextStage) ? { verdict: "PASS" } : {}),
            notes: `Manual stage attestation: ${exitPrompt}`,
          }
        : {}),
    }),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Advance blocked", true);
    return;
  }
  showToast(`${hypId} -> ${nextStage}`);
  await refreshAll();
}

async function stopHypothesis(hypId, terminalStage, currentVerdict) {
  const reason = window.prompt(`Record why this pass ends as ${terminalStage}:`);
  if (!reason || !reason.trim()) return;
  const verdict = terminalStage === "blocked"
    ? "BLOCKED"
    : (["PENDING", "PASS", "PASS_FRAGILE"].includes(currentVerdict) ? "FAIL_INCONCLUSIVE" : currentVerdict);
  const res = await fetch("/api/rd/hypotheses/advance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      hyp_id: hypId,
      next_stage: terminalStage,
      verdict,
      notes: `${terminalStage}: ${reason.trim()}`,
    }),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Unable to end pass", true);
    return;
  }
  showToast(`${hypId} recorded as ${terminalStage}`);
  await refreshAll();
}

async function refreshAll() {
  const ovRes = await fetch("/api/overview");
  const ov = await ovRes.json();
  replayModeActive = !!ov.replay_mode;
  if (replayModeActive) {
    document.getElementById("mode-pill").textContent = "REPLAY";
    document.getElementById("mode-pill").className = "pill accent";
    document.getElementById("live-lock-pill").textContent = "NO EXECUTION";
    document.getElementById("live-lock-pill").className = "pill good";
    document.getElementById("as-of").textContent = "Finished historical result · display only";
    document.getElementById("replay-banner").classList.remove("hidden");
    document.querySelector("header .controls").classList.add("hidden");
    document.querySelectorAll("nav button").forEach((button) => {
      const visible = button.dataset.tab === "replay";
      button.classList.toggle("hidden", !visible);
      button.classList.toggle("active", visible);
    });
    ["overview", "rd", "sleeves", "research", "income", "desk", "replay"].forEach((tab) => {
      document.getElementById(`tab-${tab}`).classList.toggle("hidden", tab !== "replay");
    });
    const replayRes = await fetch("/api/replay/phase2a");
    if (!replayRes.ok) throw new Error("Staged REPLAY data unavailable");
    renderReplayView(await replayRes.json());
    return;
  }

  const [slRes, incRes, govRes, rdRes] = await Promise.all([
    fetch("/api/sleeves"),
    fetch("/api/income"),
    fetch("/api/governor-events"),
    fetch("/api/rd/hypotheses"),
  ]);
  const sl = await slRes.json();
  const inc = await incRes.json();
  const gov = await govRes.json();
  const rd = await rdRes.json();

  demoModeActive = !!ov.demo_mode;
  document.querySelector('nav button[data-tab="replay"]').classList.toggle("hidden", demoModeActive);
  document.getElementById("mode-pill").textContent = demoModeActive ? "DEMO · SIMULATED" : ov.execution_mode.toUpperCase();
  document.getElementById("mode-pill").className = demoModeActive ? "pill warn" : "pill accent";
  document.getElementById("live-lock-pill").textContent = demoModeActive ? "BROKER DISABLED" : (ov.allow_live_trading ? "LIVE UNLOCKED" : "LIVE LOCKED");
  document.getElementById("live-lock-pill").className = "pill " + (demoModeActive ? "good" : (ov.allow_live_trading ? "warn" : "good"));
  const demoBanner = document.getElementById("demo-banner");
  demoBanner.textContent = demoModeActive
    ? `${ov.run_label} · ${ov.demo_notice} · RUN ${ov.demo_run_id}`
    : "";
  demoBanner.classList.toggle("hidden", !demoModeActive);
  document.getElementById("tick-btn").classList.toggle("hidden", demoModeActive);
  document.getElementById("stress-btn").classList.toggle("hidden", demoModeActive);
  document.getElementById("tick-vix").classList.toggle("hidden", demoModeActive);
  document.querySelectorAll('nav button[data-tab="rd"], nav button[data-tab="research"], nav button[data-tab="desk"]').forEach((button) => {
    button.classList.toggle("hidden", demoModeActive);
  });
  if (demoModeActive) {
    document.querySelectorAll("#tab-sleeves button").forEach((button) => button.classList.add("hidden"));
  }
  document.getElementById("as-of").textContent = `As of ${ov.as_of}`;

  const p = ov.portfolio;
  document.getElementById("kpi-equity").textContent = fmtMoney(p.total_equity);
  document.getElementById("kpi-cash").textContent = `Cash: ${fmtMoney(p.cash_balance)}`;
  document.getElementById("kpi-income").textContent = fmtMoney(p.realized_income_total);
  document.getElementById("kpi-income").className = "kpi-val " + (p.realized_income_total >= 0 ? "pos" : "neg");
  const annYield = p.total_equity > 0 ? ((p.monthly_income_run_rate * 12) / p.total_equity) * 100 : 0;
  document.getElementById("kpi-run-rate").textContent = `Yield Run-Rate: ${fmtMoney(p.monthly_income_run_rate)}/mo (${annYield.toFixed(2)}% ann.)`;
  document.getElementById("kpi-unrealized").textContent = fmtMoney(p.unrealized_pnl);
  document.getElementById("kpi-unrealized").className = "kpi-val " + (p.unrealized_pnl >= 0 ? "pos" : "neg");
  document.getElementById("kpi-exposure").textContent = `Gross ${fmtNum(p.gross_exposure_pct, 1)}% · Net ${fmtNum(p.net_exposure_pct, 1)}%`;
  document.getElementById("kpi-dd").textContent = `${fmtNum(p.drawdown_pct)}%`;
  document.getElementById("kpi-sleeves-count").textContent = `${ov.counts.sleeves_active} active · ${ov.counts.sleeves_in_testing} testing`;
  document.getElementById("kpi-tests").textContent = ov.counts.research_tests;
  const bCnt = (ov.counts.research_by_grade || {}).B || 0;
  document.getElementById("kpi-grades").textContent = `Grade B: ${bCnt} · R&D Queue: ${ov.counts.rd_hypotheses || 0}`;

  renderEquityChart(ov.equity_curve);
  renderBars("income-bars", Object.entries(ov.income.by_category || {}), true);
  renderBars("tier-bars", Object.entries(ov.tier_allocation_pct || {}), false);

  const posEntries = Object.entries(p.positions || {});
  document.getElementById("positions-body").innerHTML = posEntries.length
    ? posEntries.map(([sym, qty]) => `<tr><td><strong>${sym}</strong></td><td class="num">${fmtNum(qty, 3)}</td></tr>`).join("")
    : `<tr><td colspan="2" class="kpi-sub">100% cash</td></tr>`;

  const sleeves = sl.sleeves || [];
  const activeSleeves = sleeves.filter((s) => s.stage === "paper_shadow" || s.stage === "live_active");
  document.getElementById("overview-sleeves-body").innerHTML = activeSleeves
    .map(
      (s) => `
      <tr>
        <td><strong>${s.name}</strong><div class="kpi-sub">${s.sleeve_id}</div></td>
        <td>${s.tier}</td>
        <td>${govPill(s.governor_state)}</td>
        <td class="num">${fmtNum(s.target_capital_weight * 100, 1)}%</td>
        <td class="num">${fmtNum(s.target_capital_weight * s.governor_scale * 100, 1)}%</td>
        <td class="num">${fmtNum(s.t_stat)}</td>
      </tr>`
    )
    .join("");

  document.getElementById("all-sleeves-body").innerHTML = sleeves
    .map(
      (s) => `
      <tr>
        <td><strong>${s.sleeve_id}</strong></td>
        <td><strong>${s.name}</strong><div class="kpi-sub">${s.description}</div></td>
        <td>${s.tier}</td>
        <td><span class="pill">${demoModeActive ? "DEMO ONLY" : s.stage}</span></td>
        <td>${s.grade} · ${verdictPill(s.verdict)}</td>
        <td>${govPill(s.governor_state)} (${fmtNum(s.governor_scale * 100, 0)}%)</td>
        <td class="num">${s.return_pct !== null ? fmtNum(s.return_pct) + "%" : "—"}</td>
        <td class="num">${fmtNum(s.t_stat)}</td>
        <td>
          ${s.stage === "gauntlet_queue" ? `<button class="btn" onclick="promoteSleeve('${s.sleeve_id}', 'paper_shadow')">To Paper</button>` : ""}
          ${s.stage === "paper_shadow" ? `<button class="btn" onclick="promoteSleeve('${s.sleeve_id}', 'retired')">Retire</button>` : ""}
        </td>
      </tr>`
    )
    .join("");

  // R&D pipeline rendering
  const stageCounts = ov.counts.rd_by_stage || {};
  const visibleStages = [
    ["question", "0 · Question"],
    ["data", "1 · Data"],
    ["construction", "2 · Construction"],
    ["first_window", "3 · First window"],
    ["placebo_fragility", "4 · Placebo / fragility"],
    ["second_window", "5 · Second window"],
    ["paper", "6 · Paper"],
    ["admission", "7 · Admission"],
    ["legacy_review", "Legacy / mapping required"],
    ["rejected", "Rejected"],
    ["blocked", "Blocked"],
  ];
  document.getElementById("rd-stage-strip").innerHTML = visibleStages
    .map(
      ([st, label]) => `
      <div class="stage-box">
        <div class="kpi-label">${label}</div>
        <div class="cnt">${stageCounts[st] || 0}</div>
      </div>`
    )
    .join("");

  document.getElementById("closed-families-chips").innerHTML = (rd.closed_families || [])
    .map((f) => `<span class="pill bad">${f}</span>`)
    .join("");

  const nextStageMap = {
    question: "data",
    data: "construction",
    construction: "first_window",
    first_window: "placebo_fragility",
    placebo_fragility: "second_window",
    second_window: "paper",
    paper: "admission",
  };
  document.getElementById("rd-body").innerHTML = (rd.hypotheses || [])
    .map((h) => {
      const nxt = nextStageMap[h.stage];
      const stageLabel = visibleStages.find(([stage]) => stage === h.stage)?.[1] || h.stage;
      return `
      <tr>
        <td><strong>${h.hyp_id}</strong><div class="kpi-sub">${h.family}</div></td>
        <td><strong>${h.title}</strong><div class="kpi-sub">${h.payer_mechanism}</div><div class="kpi-sub">Data: ${h.data_route}</div></td>
        <td><span class="pill accent">${h.tier}</span></td>
        <td><span class="pill warn">${stageLabel}</span></td>
        <td>${verdictPill(h.verdict)}</td>
        <td class="num">${fmtNum(h.t_stat)}</td>
        <td>
          <div class="controls">
            <button class="btn primary" onclick="openPromptModal('${h.hyp_id}')">AI Brief</button>
            ${nxt ? `<button class="btn" onclick="advanceHypothesis('${h.hyp_id}', '${nxt}')">&rarr; ${nxt}</button>` : ""}
            ${!["rejected", "blocked", "legacy_review"].includes(h.stage) ? `<button class="btn" onclick="stopHypothesis('${h.hyp_id}', 'rejected', '${h.verdict}')">End: fail</button><button class="btn" onclick="stopHypothesis('${h.hyp_id}', 'blocked', '${h.verdict}')">End: blocked</button>` : ""}
          </div>
        </td>
      </tr>`;
    })
    .join("");

  document.getElementById("income-ledger-body").innerHTML = (inc.income.recent || [])
    .map(
      (e) => `
      <tr>
        <td>${demoModeActive ? '<span class="pill warn">DEMO</span> ' : ""}${e.timestamp}</td>
        <td>${e.sleeve_id}</td>
        <td>${e.category}</td>
        <td class="num ${e.amount >= 0 ? "pos" : "neg"}">${fmtMoney(e.amount)}</td>
        <td style="color:var(--muted);">${e.description}</td>
      </tr>`
    )
    .join("");

  document.getElementById("governor-body").innerHTML = (gov.events || [])
    .map(
      (g) => `
      <tr>
        <td>${demoModeActive ? '<span class="pill warn">DEMO</span> ' : ""}${g.timestamp}</td>
        <td>${g.sleeve_id}</td>
        <td>${g.from_state} &rarr; <strong>${g.to_state}</strong></td>
        <td class="num">${fmtNum(g.scale * 100, 0)}%</td>
        <td style="color:var(--muted);">${g.reason}</td>
      </tr>`
    )
    .join("");

  document.getElementById("fills-body").innerHTML = (inc.fills || [])
    .map(
      (f) => `
      <tr>
        <td>${f.order_id}</td>
        <td>${f.timestamp}</td>
        <td><span class="pill warn">${demoModeActive ? "DEMO · SIMULATED" : "SIMULATED"}</span></td>
        <td><strong>${f.symbol}</strong></td>
        <td><span class="pill ${f.side === "BUY" ? "good" : "warn"}">${f.side}</span></td>
        <td class="num">${fmtNum(f.quantity, 3)}</td>
        <td class="num">${fmtMoney(f.fill_price)}</td>
        <td class="num">${fmtMoney(f.notional)}</td>
        <td class="num neg">${fmtMoney(-(f.fee + f.slippage_cost))}</td>
      </tr>`
    )
    .join("");

  await loadTests();
}

document.getElementById("filter-grade").addEventListener("change", loadTests);
document.getElementById("filter-verdict").addEventListener("change", loadTests);
document.getElementById("filter-search").addEventListener("input", renderTestsTable);

document.getElementById("toggle-rd-form").addEventListener("click", () => {
  document.getElementById("rd-form-panel").classList.toggle("hidden");
});

document.getElementById("rd-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const fd = new FormData(ev.target);
  const payload = Object.fromEntries(fd.entries());
  payload.expected_trades = Number(payload.expected_trades || 150);
  payload.expected_monthly_cycles = Number(payload.expected_monthly_cycles || 0);
  payload.tail_bounds_defined = payload.tail_bounds_defined === "on";
  const res = await fetch("/api/rd/hypotheses", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    showToast(data.error || "Hypothesis rejected", true);
    return;
  }
  ev.target.reset();
  document.getElementById("rd-form-panel").classList.add("hidden");
  showToast(`Registered ${data.hypothesis.hyp_id}`);
  await refreshAll();
  await openPromptModal(data.hypothesis.hyp_id);
});

document.getElementById("tick-btn").addEventListener("click", async () => {
  const vix = Number(document.getElementById("tick-vix").value || 16.0);
  const res = await fetch("/api/orchestrator/tick", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ vix_level: vix }),
  });
  if (res.ok) showToast(`Orchestrator tick completed (VIX ${vix})`);
  await refreshAll();
});

document.getElementById("stress-btn").addEventListener("click", async () => {
  const res = await fetch("/api/orchestrator/tick", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      vix_level: 28.5,
      sleeve_risk_overrides: {
        "SLV-EY-LONG": { drawdown_pct: 12.5, trailing_12m_lag_pp: 8.0 },
      },
    }),
  });
  const data = await res.json();
  if (res.ok) {
    const n = (data.governor_transitions || []).length;
    showToast(`Stress tick run (${n} governor transition${n === 1 ? "" : "s"})`);
  }
  await refreshAll();
});

document.getElementById("close-modal-btn").addEventListener("click", () => {
  document.getElementById("prompt-modal").classList.add("hidden");
});

document.getElementById("copy-prompt-btn").addEventListener("click", async () => {
  const text = document.getElementById("modal-prompt-text").textContent;
  try {
    await navigator.clipboard.writeText(text);
    showToast("Quant AI prompt copied to clipboard");
  } catch {
    showToast("Select and copy the prompt manually", true);
  }
});

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  }[ch]));
}

function rulerExample() {
  const n = 180;
  const returns = [];
  const pnls = [];
  for (let i = 0; i < n; i += 1) {
    const ret = 0.5 + (i % 2 === 0 ? 1.0 : -0.7);
    returns.push(ret.toFixed(4));
    pnls.push((ret * 10).toFixed(4));
  }
  const pnlSum = pnls.reduce((sum, value) => sum + Number(value), 0);
  document.getElementById("ruler-returns").value = returns.join(", ");
  document.getElementById("ruler-pnls").value = pnls.join(", ");
  document.getElementById("ruler-pooled").value = (pnlSum / 100).toFixed(4);
  document.getElementById("ruler-random").value = "5";
  document.getElementById("ruler-bench").value = "40";
  document.getElementById("ruler-gross").value = "0.65";
  document.getElementById("ruler-cost").value = "0.05";
  document.getElementById("ruler-dd").value = "-9.5";
  document.getElementById("ruler-pos").value = "7";
  document.getElementById("ruler-blocks").value = "9";
  document.getElementById("ruler-month").value = "12";
  document.getElementById("ruler-quarter").value = "21";
  document.getElementById("ruler-protocol").value = "W";
  document.getElementById("ruler-capital").value = "10000";
  document.getElementById("ruler-placebo-med").value = "2";
  document.getElementById("ruler-placebo-share").value = "0.01";
  document.getElementById("ruler-fragility").value = "0";
}

function statusPill(status) {
  const cls = status === "PASS" || status === "INFO_PASS" ? "good" : status === "GUARDED" ? "warn" : "bad";
  return `<span class="pill ${cls}">${esc(status)}</span>`;
}

async function loadDigest() {
  const res = await fetch("/api/desk/digest");
  const data = await res.json();
  document.getElementById("desk-headline").textContent = data.headline || "";
  const items = data.items || [];
  document.getElementById("desk-items").innerHTML = items.length
    ? `<div class="table-wrap"><table><thead><tr><th>Kind</th><th>ID</th><th>What to look at</th></tr></thead><tbody>${items
        .map(
          (item) => `<tr><td>${esc(item.kind)}</td><td><strong>${esc(item.id)}</strong></td><td>${esc(item.title)} — ${esc(item.line)}</td></tr>`
        )
        .join("")}</tbody></table></div>`
    : `<p class="kpi-sub">Nothing is waiting in the open stages or the Grade B queue.</p>`;
  document.getElementById("desk-closed").innerHTML = (data.closed_families || [])
    .map((name) => `<span class="pill">${esc(name)}</span>`)
    .join("");
}

document.getElementById("ruler-example-btn").addEventListener("click", rulerExample);

document.getElementById("ruler-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const fd = new FormData(ev.target);
  const payload = Object.fromEntries(fd.entries());
  const res = await fetch("/api/desk/ruler", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  const box = document.getElementById("ruler-result");
  if (!res.ok) {
    box.innerHTML = `<p class="neg">${esc(data.error || "Score failed")}</p>`;
    return;
  }
  box.innerHTML = `
    <div class="section-header" style="margin-top:14px;">
      <h2 class="section-title">${verdictPill(data.verdict)} ${esc(data.binding_passed)}/${esc(data.binding_total)}</h2>
      <span class="kpi-sub">t ${fmtNum(data.t_stat, 2)} · HHI ${fmtNum(data.hhi, 3)} · scratch, not saved</span>
    </div>
    <p>${esc(data.plain)}</p>
    <div class="table-wrap"><table><thead><tr><th>Check</th><th>Status</th></tr></thead><tbody>
      ${(data.rows || []).map((row) => `<tr><td>${esc(row.label)}</td><td>${statusPill(row.status)}</td></tr>`).join("")}
    </tbody></table></div>
    ${(data.notes || []).map((note) => `<p class="kpi-sub">${esc(note)}</p>`).join("")}
  `;
});

document.getElementById("governor-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const lines = document
    .getElementById("gov-steps")
    .value.split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  const steps = lines.map((line) => {
    const [drawdown, lag] = line.split(",").map((part) => part.trim());
    return { drawdown_pct: drawdown, trailing_12m_lag_pp: lag || "0" };
  });
  const res = await fetch("/api/desk/governor", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      start_state: document.getElementById("gov-start").value,
      steps,
    }),
  });
  const data = await res.json();
  const box = document.getElementById("gov-result");
  if (!res.ok) {
    box.innerHTML = `<p class="neg">${esc(data.error || "Dry-run failed")}</p>`;
    return;
  }
  document.getElementById("gov-note").textContent = data.policy_note || "";
  box.innerHTML = `<div class="table-wrap"><table><thead><tr><th>#</th><th>State</th><th class="num">Scale</th><th>Reason</th></tr></thead><tbody>${(
    data.steps || []
  )
    .map(
      (step) =>
        `<tr><td>${esc(step.step)}</td><td>${govPill(step.state)}</td><td class="num">${fmtNum(step.scale * 100, 0)}%</td><td>${esc(step.reason)}</td></tr>`
    )
    .join("")}</tbody></table></div>`;
});

document.querySelector('nav button[data-tab="desk"]').addEventListener("click", () => {
  loadDigest();
});

refreshAll();
