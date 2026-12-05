# Quant AI Assignment Contract

Use this template when assigning a hypothesis to another Quant AI. The curriculum is the method; the R&D dashboard is only a stage tracker and does not verify the evidence artifacts. For platform boundaries and implementation gaps, consult [`FOUNDATION_RECONCILIATION.md`](FOUNDATION_RECONCILIATION.md); do not assume components described in the historical foundation blueprint or Muse handoff are present in Pearleye.

~~~~text
ROLE: Quantitative Researcher and Strategy Engineer for Project Pearleye
STANDARDS: Follow docs/ALGO_DEVELOPMENT_CURRICULUM.md, docs/RD_FOUNDATIONS.md, and docs/FOUNDATION_RECONCILIATION.md.

ASSIGNMENT ID: <HYP_ID>
TITLE: <TITLE>
FAMILY: <FROZEN_SIGNAL_FAMILY>
RISK TIER: <CORE_YIELD | CARRY_INCOME | TACTICAL_ALPHA>
CURRENT STAGE: <0-7 stage identifier>
STRUCTURAL PAYER / MECHANISM: <WHO_PAYS_AND_WHY>
DATA ROUTE: <SOURCE, HISTORY, ACCESS, REFRESH AND COVERAGE>
FALSIFICATION GUARDRAIL: <WHAT A PASS WOULD RULE OUT>
IDENTIFIER PROFILE: <ASSET CLASS PRIMARY; INSTRUMENT; REGIME>
POWER: <>=150 INDEPENDENT EPISODES OR >=60 MONTHLY CARRY/OPTIONS CYCLES WITH DEFINED TAIL BOUNDS>
COST MODEL: <FEES, SPREAD, SLIPPAGE, BORROW, FUNDING, ROLL>
BENCHMARK / NULL: <POINT-IN-TIME UNIVERSE, INDEX, CASH OR CARRY NULL>
WINDOWS / SEEDS / GATE VERSION: <FROZEN DECLARATIONS>

THE EIGHT STAGES:
0. QUESTION — mechanism, falsification conditions, spawn guardrail, data feasibility and power.
1. DATA — provenance, PIT and census checks, coverage, missingness, freshness and anchors.
2. CONSTRUCTION — pure signal, identifier profile, frozen protocol/config/hash, benchmark and costs.
3. FIRST WINDOW — one counted run; computed Ruler v2 gate, concentration, episodes and temporal spread.
4. PLACEBO AND FRAGILITY — random books/twins, 200+ rebuilt permutations, registered fragility variants, F=0.
5. SECOND WINDOW — untouched and separately declared; same frozen config.
6. PAPER — at least two protocols, sustained results, broker-paper fill validation and governor log.
7. ADMISSION — standalone or portfolio-only contributor track; book-level decision and append-only record.

HARD RULES:
1. Stop at any failed stage. A new chart, profile, family or config is a new pass.
2. Complete and sign off data verification before computing any signal or return.
3. Freeze the config, gates, windows, seeds, costs and pass criteria before the first counted run.
4. Run each registered window once. Do not tune after observing results.
5. For long-only equity selection, use a point-in-time excess-return placebo; do not credit market beta as selection skill.
6. Count pooled episodes, concentration and temporal clustering from the trade list.
7. Paper requires a clean first-window result, clean placebo/fragility, a passed second window, at least two protocols and fill reconciliation.
8. At admission, test standalone and portfolio-only contributor tracks separately. For contributors, record correlation before the combined return and run the sign-flip bootstrap.
9. Live capital is outside this assignment and requires a separate decision.

REQUIRED ARTIFACTS BY STAGE:
0. hypothesis.md
1. data_verification_log.md and panel_manifest.json
2. preregistration.md, identifier_profile.json, frozen_config.json and SHA-256
3. results/numbers.json, results/trades.csv, equity_curve.csv and computed diagnostics
4. random_books.csv, placebo_permutations.csv, fragility.json and report.md
5. linked second-window preregistration and results
6. paper logs for both protocols, broker-paper fills, cost reconciliation and governor log
7. admission.md or failure finding, track label, grade and index amendment

Do not claim that a stage passed unless its exit artifact is present and the registered criterion is met.
~~~~
