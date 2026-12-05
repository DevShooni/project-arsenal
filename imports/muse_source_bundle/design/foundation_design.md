# Foundation Design — One Platform for Testing and Future Trading

**Status: DESIGN ONLY (2026-12-03).** No code has been written for this
foundation, no test has been run under it, no existing file has been
moved or changed. This document is the blueprint. It is the answer to
the user's 2026-12-03 direction: build something solid in structure
and scalable — one platform/engine for testing and future trading —
instead of continuing to bolt pieces onto the current setup.

**Lineage.** This design stands on three documents and one standing
principle:

- `arsenal/ground_zero_redesign.md` — the five principles
  (payer-first; book is the unit; new data only; long-only default;
  paper early with kill switches) and the pivot rule.
- `arsenal/design/premium_harvesting_portfolio_design.md` — the pivot
  product: EY/ROE/vol legs, $100k paper book, kill switches K1–K7,
  Phase 2A replay → 2B forward paper → 2C broker paper (IBKR).
- `paper_engine/PAPER_ENGINE.md` — the simulated broker that already
  works (26/26 harness, deterministic replay) and its known gaps.
- The user's standing principle: **the framework matters as much as
  the algo** — rebalance frequency, costs, max-hold, universe size
  and gate design decided outcomes more than the signal itself.
  The foundation is the framework made explicit, so those choices
  are frozen, versioned, and auditable instead of living in scripts.

**Paper only.** Nothing in this design enables live money. There is
no live broker adapter, no credentials path, no live order route.
Live trading is a separate decision for the user, and the foundation
is built so that decision has to be made deliberately — it cannot
happen by accident, by a config change, or by a new adapter
appearing. (§3.5, §8.)

## 0. The foundation in one paragraph

One platform, `platform/`, with six layers and one rule: **each layer
depends only on the layer below it, and each layer owns exactly one
kind of decision.** Data fetches and caches (L0). Universes and
panels turn raw facts into tradable sets (L1). Signals decide (L2).
Execution fills and holds positions (L3 — the existing paper engine,
adopted, not rewritten). The conductor allocates, sizes, and kills
(L4). The ledger records everything, append-only, and is the only
source of truth (L5 — the existing index generator, adopted, not
rewritten). A test is a frozen config run once through the layers;
a book is a frozen config run forward through the same layers; the
only difference between a backtest and paper trading is which data
adapter feeds L0 and which execution adapter sits in L3. That is the
whole idea. Everything else in this document is the consequences.

## 1. Architecture

### 1.1 The layers

| Layer | Name | Owns | Contract (one sentence) |
|---|---|---|---|
| L0 | Data | Fetching, caching, staleness, provenance | Every number the platform uses arrives with its source, fetch time, and extractor version, or it does not arrive at all. |
| L1 | Universe & Panel | Universe definitions, panel builds, extractor versions | A universe is a frozen named set; a panel is a versioned build from named extractors, reproducible from its manifest. |
| L2 | Signal / Algo | Decision rules only | A signal is a pure function of a panel and a universe: same inputs, same outputs, no market access, no state. |
| L3 | Execution | Fills, costs, positions, settlement | An execution adapter takes orders and returns fills with full audit (mid, spread, slippage, fee); it never decides what to trade. |
| L4 | Conductor | Allocation, sizing, kill switches, the event loop | The conductor asks legs for orders on their calendar, submits them through L3, enforces kills as latched states, and never auto-resumes. |
| L5 | Ledger / Results | The record: runs, verdicts, findings, grades | Append-only; the generator is the only writer of the index; a verdict is computed by the judgement pipeline, never typed by hand. |

### 1.2 Dependency rule (the load-bearing rule)

Layers depend **only downward**. L2 may read L1 and L0. L3 may read
L0 (for marks) and nothing above it. L4 may call L2 (ask for
orders), L3 (submit), and L0 (freshness checks). L5 may read
anything but **nothing above L5 may read L5 for a decision** —
no leg, no conductor, and no execution adapter ever looks at the
index, a grade, or a past verdict to decide what to do. That rule
is what stops the record from becoming an input to the next test,
which is how tuning after seeing numbers happens.

### 1.3 What each layer must never do

| Layer | Must never |
|---|---|
| L0 | Decide what is tradable, compute a signal, or serve stale data as fresh. |
| L1 | Change a universe or a panel without a new version; silently drop names (drops are counted and recorded). |
| L2 | Hold state between calls, touch a broker, read the ledger, or see the future (its inputs are point-in-time by construction). |
| L3 | Decide position size or leg selection; re-tune its fill model to fit a broker (K7: the model is recalibrated once, the legs are never retuned to fit the broker). |
| L4 | Trade inside a backtest (the conductor exists only in forward/live modes); re-enable a killed leg without a recorded reason; reweight a book without a new pre-registration. |
| L5 | Edit history. A correction is a new entry (an amendment), never an overwrite. |

### 1.4 Where the existing pieces fit (adopted, not rewritten)

| Existing component | Layer | Status in the foundation |
|---|---|---|
| `paper_engine/engine.py` (`PaperBroker`, `FillModel`, `RiskConfig`) | L3 | Adopted as the simulated execution adapter. Its interface (`register_algo`, `order`, `flatten`, `check_risk`, `reconcile`, `equity`) becomes the interface every future execution adapter must implement. |
| `paper_engine/replay.py` (`run_replay`, `load_bars_csv`) | L3/L5 | Adopted as the deterministic replay mode: same bars + same config = same fills. Replay is how a run is audited. |
| `paper_engine/options_data.py` (Yahoo chains, Black-Scholes delta, K6 staleness) | L0 | Adopted as the options-chain adapter. Its staleness statuses (`fresh`/`stale`/`fetch_failed`/`missing`) are the L0 staleness contract for options data. |
| `paper_engine/options_sleeve.py` (spreads, intrinsic settlement, K2/K3/R1 latches) | L3 | Adopted as the options sleeve inside L3. It exposes kill latches; it does not enforce them — enforcement is L4's job. |
| `paper_engine/.venv` | L0 | The engine environment. Adapters that need third-party packages (yfinance) live in the venv, never in system Python. |
| QV panel rebuild (in flight, `arsenal/qv_panel/`) | L1 | Adopted on arrival as the first L1 panel built under the new rules: fixed extractor, versioned, with a manifest. |
| `arsenal/build_tests_index.py` + `tests_index.json` / `findings.json` | L5 | Adopted unchanged as the only writer of the index. The foundation adds a run registry (§2.4) *under* the generator; it never writes the index directly. |
| `arsenal/design/grading_system.md` + `research/grade_all_v*.py` | L5 | Adopted unchanged as the judgement layer's grading rules. Grades are computed from stored fields at landing; the foundation makes the stored fields computed, not typed (§2.3). |
| #107 pipeline (covers, snapshots, OpenFIGI mapping) | L0/L1 | A data build in progress, not a platform component. Its outputs (universe, panels) enter L1 through the normal panel-build path with manifests — they do not get a special route. |

Nothing is moved. `STRUCTURE.md` froze existing files where they
are, and the foundation respects that: it wraps and adopts, it does
not reorganise. New platform code lives in one new place (§1.5).

### 1.5 Layout

```
~/workspace/projects/ai-trading/
  platform/                  — NEW: the foundation. Nothing else moves.
    data/                    — L0: adapters + cache + provenance
      adapters/
        yahoo_equities.py    — prices (adopts the #102/#104 Yahoo use)
        yahoo_options.py     — wraps paper_engine/options_data.py
        edgar.py             — companyfacts / filings (adopts #102/#104/#105/#107 fetchers)
        fred.py              — risk-free rate (adopts options_data's FRED use)
        broker.py            — broker data adapter (Phase 4; IBKR paper)
      cache/                 — one file per source+key, with manifest
      provenance.py          — fetch records, extractor versions, input hashes
    universe/                — L1: universe definitions + panel builds
      universes/             — one frozen file per universe (adopts STRUCTURE.md §5)
      panels/                — panel builds, each with a manifest
      extractors/            — versioned extractors (see §4.4 for the F-39 rule)
    signal/                  — L2: leg/signal implementations (pure functions)
    execution/               — L3: adapter interface + paper broker binding
      adapter.py             — the interface every execution adapter implements
      paper.py               — binds paper_engine.engine.PaperBroker + options sleeve
      broker_ibkr.py         — Phase 4 only; does not exist until then
    conductor/               — L4: event loop, allocation, kill-switch state machine
    ledger/                  — L5: run registry, judgement pipeline, generator bridge
      runs/                  — one directory per run (manifest, trades, equity, placebo)
      judgement.py           — gate / placebo / fragility / contributor stages
      validate.py            — pre-generator checks (recomputes tallies from files)
    config/                  — frozen configs: Book, Protocol, Gate, Leg (see §2.1)
  paper_engine/              — UNCHANGED: adopted as L3 (see §1.4)
  arsenal/                   — UNCHANGED: the record (index, findings, designs, tests)
```

### 1.6 Interfaces (named, so a builder can follow them)

- **Data adapter** — `fetch(key, window) -> (rows, provenance)`,
  where `provenance = {source, fetched_at_utc, extractor_version,
  input_hash, row_count}`. Every adapter returns provenance with
  every fetch. No provenance, no data.
- **Panel build** — `build_panel(universe, extractor_version,
  window) -> (panel_path, manifest)`, where the manifest records
  universe version, extractor version, source hashes, row counts,
  dropped-name accounting, and the validation check (§4.4).
- **Signal** — `decide(panel, universe, as_of) -> orders`, a pure
  function. It receives only data available at `as_of`. It returns
  orders, never positions. It holds no state between calls.
- **Execution adapter** — the `PaperBroker` interface:
  `register_algo`, `order`, `flatten`, `check_risk`, `reconcile`,
  `equity`, plus `attach` for sleeves. Any future broker adapter
  implements the same methods with the same semantics, so a book
  can move from simulated to broker paper without changing the
  conductor or the legs.
- **Conductor tick** — `tick(as_of)`: freshness check (K6) →
  risk check (K1–K4 from L3 state) → ask legs on their calendar
  → submit orders through L3 → log everything. One tick, one log
  entry, every time.
- **Run** — `run(config_hash, mode) -> run_id`, where `mode` is
  `replay`, `forward`, or `broker`. The run registry records the
  config hash, input hashes, seeds, versions, and all outputs
  under `runs/<run_id>/`. A run id is forever; a re-run gets a new
  id and the old one stays.

## 2. Testing as a first-class citizen (the priority layer)

Today a test is a new codebase. `#105`'s `run_test105.py` is ~400
lines that re-implement the pipeline locally — its own `simulate()`,
its own placebo, its own fragility, its own gate tally, its own
outputs — and `#111`'s `run_test111.py` re-implements the same
phases again, differently. `common.py` has shared metrics and a
generic simulator, but only for the old price-only harness
(`load_bars`, `add_indicators`, `simulate_trades`,
`run_random`); the new-data tests do not use it. Every test that
re-implements a pipeline stage is a chance to implement it wrong,
and the record shows the chances were taken: a gate tally counted
binding-only (T115, caught months later by a proof-check), a
placebo void recorded by hand, a denominator-guard artifact read
as concentration. The foundation's testing layer is a shared
library that owns the honesty machinery. A test is a declaration
over shared components, not a new codebase. **The library is the
only code that implements the pipeline. Tests do not have run
scripts.**

### 2.1 A test is a declaration

A test is declared by three artifacts, all frozen before any
signal is computed:

1. The pre-registration design document (as now — the
   human-readable hypothesis, rules, and pass criteria).
2. A **frozen config** — one JSON object with a sha256 hash:

```json
{
  "test_id": "T105",
  "signal": {"module": "signal.insider_form4", "params": {"code": "P", "staleness_days": 10, "floor_usd": 10000, "hold_days": 90, "max_concurrent": 10}},
  "universe": {"ref": "U-EDGAR-FILERS-v3"},
  "protocol": {"ref": "P-W", "costs_bps": 5, "capital": 10000},
  "gate": {"ref": "Gate-W", "rows": 9},
  "variations": ["V1_cost030", "V2_cost_half", "V3_dd25", "V4_tight_conc", "V5_blocks6", "V6_a1_median3"],
  "seeds": {"primary": 42, "a1": [42, 7, 123, 2024, 555], "placebo": 42, "bootstrap": 42},
  "windows": {"oos": ["2015-01-01", "2026-10-31"]}
}
```

3. A run id, assigned by the run registry at declaration time.

The runner is shared and is the only entry point:
`platform test run <test-id>`. It loads the frozen config,
verifies the hash, runs data verification, runs the single
counted run, runs the judgement pipeline, and writes the run
directory. What a test author writes is the signal function (a
pure function, §1.6) + the config + the design doc. Everything
else is library. **An alternate iteration of a strategy —
different parameter, different universe, different gate — is a
config change, not a copied runner script.** The signal
implementation does not change; the config does.

Two compositions, to make this concrete:

- **#105 as a declaration:** signal `insider_form4` with the
  params above; universe `U-EDGAR-FILERS-v3`; protocol `P-W`;
  gate `Gate-W`. The 400 lines of `run_test105.py` collapse to
  the signal function (the entry/exit rule) plus this config.
  The simulate/placebo/fragility/gate/output code disappears —
  it is the library.
- **Portfolio Test #1 as a declaration:** three leg configs
  (EY-LONG, ROE-LONG, VOL) composed under one `Book` config
  with weights 35/35/30, kill switches K1–K7, and pass criteria
  P1–P7. A book is a declaration too — the same runner, the same
  pipeline, the legs judged individually and the book judged as
  a book.

### 2.2 The shared test library: the pipeline, stage by stage

The library (`platform/ledger/`) owns these stages. Each stage is
one function with named inputs and outputs, and each writes its
own artifact into `runs/<run-id>/`. No stage is optional, no
stage's output is typed by hand, and no test re-implements any
of them:

| # | Stage | Function | Inputs → outputs | What it enforces |
|---|---|---|---|---|
| 1 | Pre-registration | `preregister(config)` | Config + design doc → frozen config + hash + run id | The config is frozen before any signal is computed. The runner refuses a config whose hash was recorded after any run artifact exists for that test id, and refuses to run a config that was modified after freezing. There is no "edit the config and re-run" — only "declare a new config." |
| 2 | Data verification | `verify_data(manifest)` | Data refs → verification log | Stage P/D as code: provenance present on every input, row counts reconciled against census, staleness statuses all `fresh`, panel validation gate passed (§4.4). A failure here fails the run **before any signal is computed**. #109 blocked at Stage D; in the foundation, Stage D is a function, not a phase someone remembers to do. |
| 3 | The single counted run | `run_once(config)` | Frozen config → trades, equity curve, `numbers.json` | The run registry assigns the run id at declaration; the run executes once. A second execution under the same (test, config hash) is refused unless flagged as a re-run with a recorded reason — and a re-run gets a new run id; the first run's artifacts are never overwritten. Fixed seeds come from the config. Deterministic replay: `replay --check <run-id>` re-executes from the manifest and compares outputs exactly. A run whose replay diverges is a failed run, not a result. |
| 4 | Gate evaluation | `evaluate_gate(trades)` | Trades + gate ref → gate dict + tally | The Ruler v2 tally is **computed** from the gate dict (all nine rows), never typed. The stored `gate_score` is the computed value. |
| 5 | Placebo | `placebo(trades, seeds)` | Trades + config seeds → `placebo.csv` + void flags | 200 perms, rebuilt from the trade list. V-1/V-2/V-3 are computed from the perms file, not from a hand-typed flag. A placebo whose median or t-share crosses its trigger fires whether or not anyone noticed. |
| 6 | Fragility | `fragility(config)` | Config variation set → F (0–6) | The six variations are declared in the config before the run. Each variation is a sub-run with its own id. A variation added after the run is a new config, not a variation. |
| 7 | Second-window validation | `second_window(run_id)` | First run id + fresh window → linked run id | A separate run on a fresh window, declared before it executes, linked to the first run id. The pipeline refuses a paper recommendation until the linked second-window run exists and passes (F-06: 0-for-6 on second windows). |
| 8 | Contributor bar | `contributor_bar(leg, book)` | Leg + book monthly returns → pass/fail | Grading §5 / #89 bar: correlation recorded **before** the combined return, sign-flip bootstrap (1,000 flips, seed 42). A sleeve is a contributor only by passing this bar inside a pre-registered portfolio test. |
| 9 | Recording | `record(run_id)` | Run artifacts → index row + finding + grades row | Append-only, through the generator bridge (§2.5). The verdict is the pipeline's output. The landing routine assembles from pipeline artifacts; it does not transcribe a coordinator's notes. |

The verdict is the pipeline's output, not an input. A test that
cannot pass through a stage cannot reach a verdict.

### 2.3 Module contracts for a test

Each existing module has a contract for any test that uses it,
and a list of things a test is forbidden from doing. The
contracts are the point: the modules built so far stay the
components, and the testing layer is what stops a test from
going around them.

| Module | Contract for a test | A test is forbidden from |
|---|---|---|
| Paper engine (L3) | The execution/broker layer. It takes orders and returns fills with full audit (mid, spread, slippage, fee); it holds positions and enforces risk. Any test's execution goes through it. | Hand-rolling fills; computing its own P&L from prices; bypassing the fill model; calling `common.py:simulate_trades` as execution (that function is a legacy compatibility shim for old price-only replays, not an execution path for new tests). |
| Options-data module (L0) | Serves any options strategy, not just #84's construction: chains with provenance + staleness statuses, Black-Scholes delta from IV, `select_put_spread` as one selection rule among others. | Reading Yahoo directly; computing delta its own way; using a chain whose status is not `fresh`; inventing its own staleness rule. |
| Options sleeve (L3) | Serves any options strategy: generic spread construction, intrinsic settlement, margin reservation, K2/K3/R1 latches. A new options strategy is a new selection rule + a sleeve config, not a new settlement engine. | Naked short options (rejected outright); inventing its own settlement or margin math; releasing a kill latch without a recorded reason. |
| QV panel (L1) | Serves any fundamental strategy: a versioned EPS/ROE panel with a manifest (universe version, extractor version, coverage accounting). | Building its own EPS panel from raw EDGAR; using a panel built on a superseded extractor version; silently dropping names (drops are counted in the manifest). |
| Extractors (L1) | Versioned parsing with hand-verified regression cases (§4.4). A panel records its extractor version; any result traces to it. | Calling raw EDGAR facts without the extractor; changing an extractor without a new version and new regression cases. |
| `common.py` | Legacy shared code, adopted as a compatibility shim: the old metrics and price-only simulator stay available so old tests' replays reproduce exactly. | Using it as the execution or judgement path for a new test. New tests use the platform library; `common.py` is frozen history, not a toolkit. |
| Index / generator (L5) | The single source of truth. `build_tests_index.py` is the only writer of `tests_index.json` / `findings.json`. | Writing its own results file outside the index. A test's results are its run directory plus its index row — nothing else. No test writes to `ARSENAL.md` directly: in the foundation, `ARSENAL.md` becomes a generated view of the index (like the frontier), so the second copy that drifted cannot drift. |
| Data layer (L0) | All data arrives through adapters with provenance and staleness statuses (§4.1). | Reading raw data bypassing the data layer — no test opens a raw download, a scraped CSV, or a live endpoint directly. A signal receives panel data; it never receives file paths to raw downloads. |

### 2.4 Parameterised iteration: families without multiplying code

A family is one signal template plus a parameter grid declared
in the config. The grid is frozen before any variant runs. Each
variant is a config instance with its own hash, its own
pre-registration, its own run id, and its own verdict. Variants
are siblings, not edits — and the family is judged by a rule
declared up front, not by picking the best result afterwards.

**Example — the vol sleeve at different deltas.** One signal
function, `put_spread`, parameterised by delta bands:

```json
{"family": "vol-spread-deltas",
 "primary": {"short_delta": -0.30, "long_delta": -0.10},
 "diagnostics": [{"short_delta": -0.25, "long_delta": -0.08},
                 {"short_delta": -0.35, "long_delta": -0.12}],
 "selection_rule": "the primary variant's verdict is the family verdict"}
```

**Example — the EY leg at different deciles.** One signal
function, `rank_decile`, parameterised by decile cut:

```json
{"family": "ey-deciles",
 "primary": {"decile": "top10"},
 "diagnostics": [{"decile": "top5"}, {"decile": "top20"}],
 "selection_rule": "the primary variant's verdict is the family verdict"}
```

The guardrails that survive parameterisation — these are the
design decisions, not questions:

1. **The primary variant and the selection rule are declared
   before any variant runs.** The family verdict is the primary
   variant's verdict. Non-primary variants are diagnostics:
   reported, never cherry-picked.
2. **If the primary fails and a diagnostic passes, the family
   does not pass.** The passing diagnostic is a new hypothesis:
   it needs its own pre-registration, its own second window,
   and its own run — it does not rescue the family. (This is
   the multiple-comparisons rule, stated before any run.)
3. **The grid is frozen.** The runner refuses a grid edit after
   the first variant's run. A variant added after seeing another
   variant's numbers is a new declaration, flagged post-hoc in
   its run record; it cannot be the primary of anything.
4. **Each variant gets the full pipeline.** Gate, placebo,
   fragility, second window — per variant, not per family.
   A family report lists every variant with its verdict; it
   never reports only the best one.
5. **No code multiplies.** One signal function, one runner, N
   configs, N run directories, one family report. The
   difference between the 30/10 and the 25/8 spread is two
   numbers in a config, not a copied `run_testNNN.py`.

### 2.5 Failure-mode prevention (what the library makes impossible)

| Failure mode from the record | Library mechanism |
|---|---|
| Tuning after seeing numbers | Frozen config hash + one counted run (§2.2 stages 1, 3). There is no second run to tune with, and no config edit after freezing. |
| Gate tallies miscounted (T115) | Gate computed from the dict by `evaluate_gate`; the pre-generator validation recomputes it and refuses to generate on disagreement. |
| Placebo voids missed | Void computed from `placebo.csv` by the library; a stored flag that disagrees with the file fails validation. |
| Denominator-guard artifacts | The guard is computed by the library from `pooled_dollars`; when it binds, concentration shares are stored null and are never read. |
| Grade inflation (grading §7) | Grades are computed from stored fields at landing; the stored fields are computed by the pipeline, not typed — so there is nothing to inflate by hand. |
| Dashboard drift (copies of the record) | One record (the index); `ARSENAL.md`, frontier, and grades are generated views. No component keeps its own copy of a verdict. |
| Copy-paste divergence between tests | There is no per-test runner to diverge. The pipeline is one library; a bug in it is fixed once, everywhere, and every past run records the library version it ran under. |

### 2.6 What the library does not do

- It does not invent signals, choose variants, or judge
  families. It enforces the pipeline; the choice of what to
  test is still governed by the spawn guardrail ("if this comes
  back positive, what does it rule out that we don't already
  know?") and by the user.
- It does not re-score past tests (grading M5). A library
  version change does not change a stored verdict; a past run
  records the library version it ran under, and a re-run under
  a new version is a new run id.
- It does not decide what is worth testing. The pivot rule,
  the closed lenses, and the user's direction decide that.
  The library makes the testing honest; it does not make it
  interesting.

## 3. Scalability

### 3.1 What scales by adding (no redesign)

| From → to | How |
|---|---|
| One leg → many legs | A leg is a `Leg` config + a signal implementation + a sleeve adapter. Adding a leg is adding those three, plus its kill-switch triggers. The book config lists its legs; the conductor iterates them. |
| One book → many books | A book is a `Book` config instance. The conductor runs one book per process (one conductor loop per book), all writing to the same ledger. Books share adapters, panels, and the execution interface; they share no state. |
| 3 assets → 30–50+ instruments | Universes are frozen definitions (§1.5). Breadth is a universe property, not a code change. Per-symbol position limits and netting already exist in the engine; the foundation adds a per-book instrument cap in the `Book` config so breadth cannot grow by accident. |
| One data source → many | A source is an adapter implementing the L0 interface (§1.6). Adding Yahoo options did not touch the equities path; adding a new source (e.g. a keyed options feed, a holdings feed) is a new adapter file, not a change to the platform. |
| Paper replay → forward paper → broker paper | Same code path, different adapters (§2.2). Replay uses cached bars; forward uses live-feed adapters; broker uses a `BrokerAdapter` implementing the L3 interface. The conductor and the legs do not know which mode they are in. |
| One test → a test family | A family is a set of tests sharing a design template (same gate, same judgement pipeline). The template is declared once; each test is a config instance. |

### 3.2 What must be rebuilt (named honestly)

- **The equities live feed.** `BinancePublicFeed` is a minimal
  poller with no retry/backoff/gap detection. It is not hardened
  by adding parameters; it is replaced by an equities feed
  adapter implementing the L0 interface (Phase 3). The replay
  path is untouched by this.
- **The engine's capital parameter.** $10,000 fixed becomes a
  `Book` config value (already flagged in the pivot design §7).
  Percentage-based risk rules scale; the parameter does not — so
  it becomes a parameter.
- **The conductor itself, once.** There is no conductor code
  today (Moose is the conductor). Phase 3 builds it once, as the
  L4 event loop. It is not bolted onto the engine — the engine is
  the broker; the conductor is the trader (PAPER_ENGINE.md).
- **Nothing else in the core.** That is the point of the layer
  boundaries: if a new leg, book, source, or broker requires
  changing `platform/` core code rather than adding a config or
  an adapter, the boundary is wrong and the change is the bug.

### 3.3 The book as the unit, at platform scale

Ground zero made the book the unit of admission. The foundation
makes it the unit of execution too: the conductor runs books, not
algos. A leg never runs alone in forward mode — it runs inside a
book, with the book's kill switches live. Standalone leg runs
exist only in replay, for diagnosis (the same decomposition the
ARGUS follow-ups required: per-sleeve and governor/allocator
contributions, read from the same run's artifacts).

### 3.4 The framework-is-the-algo principle, made concrete

The user's standing principle — rebalance frequency, costs,
max-hold, universe size, and gate design decided outcomes more
than the signal — is why those choices live in frozen configs
with hashes (§2.1), not in scripts. The platform records, for
every run, the exact framework the run used: protocol hash,
universe version, panel manifest, cost model, rebalance calendar.
Two runs that differ only in framework are two different tests
with different ids — which is exactly the dual-protocol rule, now
enforced by the run registry instead of by discipline.

### 3.5 What the foundation deliberately does NOT scale to yet

- **Live money.** No live broker adapter exists, no credentials
  path exists, and the L3 interface has no live mode. Paper only
  until a separate user decision — and that decision, when it
  comes, is a new adapter plus a new pre-registration, not a
  config flip.
- **Intraday / sub-minute trading.** The engine fills at bar
  close; the conductor ticks on leg calendars (monthly for this
  book, daily at most). Nothing here is built for sub-minute
  latency, and nothing should pretend to be.
- **Shorting.** The engine forbids it. A short venue is a new
  design (a new execution adapter, a new risk model, a new
  pre-registration), not a flag.
- **Multi-user accounts.** One user, one platform. The endgame
  question (family fund vs business for others, §7.2) decides
  whether multi-user scope ever enters Phase 5.
- **Options market-making or multi-leg beyond spreads.** The
  sleeve handles defined-risk spreads and single longs. Anything
  else is a new sleeve, not an extension of this one.

## 4. Data

### 4.1 The data layer's contract

Every adapter implements `fetch(key, window) -> (rows, provenance)`
(§1.6). The contract has four parts:

1. **Sources are adapters, not scripts.** Yahoo equities, Yahoo
   options, EDGAR, FRED, and (Phase 4) IBKR paper are each one
   adapter file. A fetch that lives in a test script is a fetch
   the platform cannot audit, cache, or reuse — and the #105/#107
   fetches, which ran for days inside test directories, are the
   reason this rule exists.
2. **Caching is explicit.** One file per source+key
   (`cache/<source>/<key>.parquet|json`) plus a cache manifest
   recording fetch time and input hash. Replay reads the cache,
   never the network. Forward reads the cache first and fetches
   only on a miss or on staleness. A cache hit is never a silent
   re-fetch.
3. **Staleness is a status, not a hope.** Every served dataset
   carries a staleness status. The statuses are the ones
   `options_data.py` already defines for options
   (`fresh`/`stale`/`fetch_failed`/`missing`), generalised:
   options chains stale after 5 trading days (K6); equities
   daily closes stale after 1 trading day in forward mode;
   EDGAR panels are versioned, never "stale", but a panel built
   on a superseded extractor version is flagged. **No trading on
   stale data** — a stale status is a skip with a log entry, and
   the skip is recorded in the run, not swallowed.
4. **Provenance is attached, not remembered.** Every row set
   carries `{source, fetched_at_utc, extractor_version,
   input_hash, row_count}`. Every run manifest carries the input
   hashes of everything it consumed. Any number in any report
   can be traced to the fetch that produced it.

### 4.2 Sources (today and next)

| Source | Adapter | Status |
|---|---|---|
| Yahoo equities (daily closes) | `yahoo_equities.py` | Exists as practice (#102/#104/#88); to be wrapped as an adapter in Phase 1. Fragile (drops dead names, rate-limits) — the adapter records drops, it does not hide them. |
| Yahoo options (chains) | `yahoo_options.py` | Exists (`options_data.py`, 54/54). Adopted. |
| EDGAR (companyfacts, filings, 13F) | `edgar.py` | Exists as test scripts (#102/#104/#105/#107 fetchers); to be wrapped as an adapter in Phase 1. Slow and large — the adapter enforces checkpoint-resume and per-chunk flushes, the two things the #107 fetch saga proved necessary. |
| FRED (risk-free rate) | `fred.py` | Exists as a function inside `options_data.py`; to be split out as an adapter in Phase 1. Keyless CSV. |
| IBKR paper (fills, positions) | `broker.py` | Phase 4 only. Does not exist until then. |

No paid source is assumed. A paid route (Tiingo, EODHD, a keyed
options feed) is a new adapter plus a user decision — never a
silent substitution.

### 4.3 Staleness rules (K6, generalised)

| Dataset | Stale after | On stale |
|---|---|---|
| Options chain (forward) | 5 trading days | Leg skips the entry; skip logged (K6) |
| Equities closes (forward) | 1 trading day | Leg skips the rebalance; skip logged (K6) |
| EDGAR panel | Never by age; flagged if extractor superseded | Panel rebuild required before use |
| Broker fills (Phase 4) | 1 trading day without a fill report | Broker leg paused; fill comparison suspended, not assumed |

The conductor checks staleness at the top of every tick (§5.1).
Staleness never produces a trade, and a skip is a first-class
event in the run log — the record of what did *not* trade is as
important as the record of what did.

### 4.4 The F-39 lesson: making the shared-extractor bug class impossible or detectable

F-39 was a latent defect in the shared `extract_entries` used by
#102/#104: Amazon reports TTM figures in its 10-Qs, and the
first-in-file-order extraction picked the TTM value instead of
the YTD value for AMZN's OCF and net income in every Q1–Q3 since
2021 (TTM OCF overstated 17%, net income 13%; ~70 name-months
per tag). It could not move either verdict — but any future test
reusing the extractor inherits it. The foundation answers that
class of bug three ways, and all three are required:

1. **Extractors are versioned and unit-tested against
   hand-verified cases.** An extractor version is a frozen
   function plus a test file of hand-verified filing cases.
   The AMZN TTM case is a regression case in the test file:
   the extractor must return the YTD value for AMZN Q1–Q3
   10-Qs, or the version does not ship. A new extractor
   version requires new hand-verified cases for whatever it
   changes.
2. **Every panel build runs a validation gate.** The audit's
   method becomes a build step: for each tag, the panel's
   values are cross-checked against the filing's own quarterly
   context, and the agreement rate is recorded in the panel
   manifest. A build whose agreement rate falls below the
   recorded baseline for that panel fails the build — it does
   not produce a panel. The audit found 98.2%/97.5%
   agreement on flow/revenue tags; the baseline is the
   recorded rate, and a drop is a signal, not a tolerance.
3. **Provenance makes the blast radius computable.** A panel
   manifest records its extractor version. Any result can be
   traced to the extractor version that built its panel. When
   an extractor version is superseded, the ledger lists every
   panel — and every run that consumed one — built on it, so
   the re-audit is a query, not an excavation. An extractor
   change never silently invalidates past results (they stand,
   as #102/#104's NULLs stand), but it always flags what
   inherits the change.

The same three rules apply to any shared parsing code, not just
XBRL: version it, test it against hand-verified cases, and make
its consumers traceable.

## 5. Conductor

The conductor is the trader; the engine is the broker. The
conductor does not live inside a backtest — backtests call legs
directly through the shared runner (§2.2). The conductor exists
only in forward and broker modes, where time actually passes.

### 5.1 The event loop

One tick, one log entry, every time:

```
tick(as_of):
  1. Freshness check (K6): ask L0 for the staleness status of
     every dataset the book needs. Any status other than `fresh`
     → the affected leg skips this tick; the skip is logged.
  2. Risk check (K1–K4): read L3 state (book equity curve,
     sleeve drawdowns, leg-vs-benchmark trailing return).
     Any trigger → the corresponding latch sets (see §5.2);
     the tick continues only for legs not latched.
  3. Ask legs on their calendar: a leg is asked for orders only
     on its rebalance date (monthly for this book). Otherwise it
     is not asked, and silence is not an error.
  4. Submit orders through the L3 execution adapter. Every
     order and every fill is logged with its audit (mid, spread,
     slippage, fee).
  5. Reconcile: book equity vs the replay prediction for the
     same date; divergence beyond the recorded tolerance is an
     event, not a number to smooth over.
```

Tick cadence follows the book: daily risk checks, monthly
rebalance asks, monthly option entries. Nothing here ticks
sub-minute. The conductor is not a low-latency system and does
not pretend to be one.

### 5.2 Sizing across sleeves

Weights are fixed in the `Book` config (35/35/30 for the pivot
book). There is no tactical reweighting, no Kelly, no
vol-targeting overlay, no performance-chasing allocator — the
ARGUS evidence says trailing-performance sizing buys after
strength and sells after weakness on mean-reverting sleeves.
Sizing changes only by a new pre-registration. The conductor
enforces the weights; it does not choose them.

### 5.3 Kill switches as code (K1–K7)

Each kill switch is a latched state in the conductor, fed by a
named source, with a named action. A latch, once set, stays set
until explicitly released with a recorded reason. **No
auto-resume anywhere** — not in the conductor, not in the
engine, not in a sleeve.

| ID | Source (who measures it) | Trigger | Action | Release |
|---|---|---|---|---|
| K1 | L3 book equity curve | Book DD ≥ 30% from peak | Flatten QV legs at next close; stop all vol entries; book frozen pending review | Conductor + user review, written note |
| K2 | Options sleeve latch (`OptionsSleeve.drawdown_pct`, `release_kill`) | Sleeve DD ≥ 40% | Stop vol entries; open spreads held to expiry | Explicit `release_kill(reason)`, recorded |
| K3 | Options sleeve latch (`release_governor`) | Sleeve DD ≥ 25% | Pause vol entries | Only when sleeve DD < 15% AND conductor releases, recorded |
| K4 | L5 ledger monthly returns vs benchmark | Either QV leg trails EW benchmark ≥ 10pp / trailing 12m | Leg stood down for review; capital idle | New pre-registration (remove or re-enable) |
| K5 | Judgement pipeline (§2.2 stage 8) | Any leg fails the contributor bar | Flagged for removal at next redesign; **not** removed mid-test | Redesign |
| K6 | L0 staleness statuses | Options data stale > 5 trading days, or any feed failure for a rebalance | Affected leg skips; skip logged | Fresh data |
| K7 | Broker adapter fill comparison (Phase 4) | Real fills worse than modelled by > 50% over ≥ 20 fills | Pause the leg on the broker; recalibrate the fill model | Recalibration + re-run of forward |

K2/K3/R1 live in the sleeve as latches; the conductor reads
them and enforces them — the sleeve exposes, the conductor
enforces, and neither auto-resumes. K1's flatten path bypasses
the stand-down rejection (a stood-down leg must still be able
to close — the harness caught this bug in the engine, and the
rule survives into the foundation).

### 5.4 The conductor and the human

Moose is the conductor through Phase 3: the loop runs, but
kill releases, leg additions/removals, and book changes are
human decisions with recorded reasons. A standalone conductor
that can re-enable after a kill is a later design (ground zero
deferred it to Phase 10-ish); the foundation builds the loop
in Phase 3 with human release, and autonomy of release is a
separate decision, not a default. The conductor never changes
a leg, a weight, or a kill level on its own — those are
config changes, and config changes are new pre-registrations.

## 6. Phases

Grounded in what exists today: engine 26/26, options-data
module 54/54, options sleeve and QV panel in flight, #107
pipeline running under the stage watch. Each phase ends in
something testable, not a document. The algo track through
these phases is pivot-leg validation and book development —
not a return to the alpha hunt (118 tests, 0 admitted, lenses
closed; #107 finishing is the last hunt test).

| Phase | Work | Unlocks | Ends testable as | Explicitly defers |
|---|---|---|---|---|
| **P0 — Finish in flight** | Options sleeve build, QV panel rebuild, #107 pipeline to landing. No new work started. | In-flight components land as foundation components (§1.4). | Sleeve harness green; panel rebuilt with manifest; #107 landed with an index row. | Everything else. |
| **P1 — Foundation core** | Wrap existing fetchers as L0 adapters; cache + provenance manifest; config-as-code with hashes; run registry; judgement pipeline as code (§2.2); pre-generator validation (§2.5); `ARSENAL.md` becomes a generated view of the index. | Every future test runs on the foundation; the honesty machinery is code, not discipline. | Re-run a stored test's replay through the library and reproduce its numbers exactly; the validation gate catches a deliberately introduced T115-style tally error in a fixture. | Conductor, live feeds, broker adapter. |
| **P2 — Portfolio Test #1 on the foundation** | The pivot book as a declaration (§2.1); Phase 2A replay through the foundation. | The book as a book, judged by the pipeline (P1–P7 from the pivot design §9). | A P1–P7 verdict produced by the pipeline, not hand-typed; the run directory + index row are the evidence. | Forward paper, broker validation. |
| **P3 — Forward paper** | Conductor loop (§5); equities live-feed adapter (replaces `BinancePublicFeed`); Yahoo options polling on the leg calendar; kill switches live. | Phase 2B: the book runs forward on the engine with kills live. | 2B running with monthly reports generated from the ledger; a kill firing is observable in the log. | Broker adapter, second book. |
| **P4 — Broker validation** | IBKR paper `BrokerAdapter` implementing the L3 interface; fill-comparison harness (engine `reconcile()` extended to real fills). | Phase 2C: fills validated per leg (K7). | A K7 verdict per leg from ≥ 20 fills; the fill model either validates or is recalibrated once. | Live money, second book. |
| **P5 — Scale** | Second book and/or a fourth leg (a #107 candidate, if one survives its gauntlet); new data adapters as needed. | Multi-book operation on one platform, one ledger. | Two books running on the same platform with separate configs, separate kill states, one index. | Live money, intraday, shorting, multi-user. |

If a phase's exit test fails, the phase is not done. In
particular: P1 is not done until the validation gate catches
the planted tally error; P2 is not done until the verdict
comes out of the pipeline; P4 is not done until K7 has a
verdict per leg. A phase that ends in a document is a phase
that did not happen.

## 7. Open questions — RESOLVED by user delegation (2026-12-03 18:44 PST)

The user delegated all four to Moose ("whatever works for you.
find a method that works"). Decisions below, with reasoning;
all four are revisable by the user at any time. Live money is
not asked anywhere — it stays a separate future decision, and
the foundation makes it impossible by construction until then.

1. **Book notional $100,000 paper — CONFIRMED.** It is driven
   by the vol sleeve's integer-spread minimum ($30k); changing
   it re-derives sizing for no benefit. It affects the capital
   parameter only, not the architecture.
2. **Endgame: FAMILY FUND.** The Garrison is a family umbrella
   (dentistry, law, real estate); a business trading for
   others would need licensing and compliance and is a
   different company. Phase 5 stays single-user and the
   question closes unless the user reopens it after the book
   proves itself.
3. **Historical record: LEAVE AS-IS (read-only archive).**
   Migration is pure cost with no new evidence; the index
   remains the single source of truth and the foundation
   does not touch the old record. The run registry starts
   fresh from P1.
4. **Conductor autonomy: MOOSE-IN-THE-LOOP with explicit
   kill-release.** A standalone conductor that re-enables
   after a kill is auto-resume with paperwork, and invariant
   I7 (no auto-resume anywhere) forbids it. A kill switch
   only means something if a person releases it with a
   recorded reason.

## 8. Invariants (the contract, in one table)

| # | Invariant | Where enforced |
|---|---|---|
| I1 | Layers depend only downward; nothing above L5 reads L5 for a decision. | Code structure (§1.2); reviewable in the layout. |
| I2 | A config change is a new config (new hash, new id). No silent edits. | `preregister` + run registry (§2.2). |
| I3 | One counted run per (test, config hash); re-runs get new ids, old artifacts stay. | Run registry (§2.2 stage 3). |
| I4 | No trading on stale data; a skip is a logged event. | L0 statuses + conductor tick (§4.3, §5.1). |
| I5 | The verdict is computed by the pipeline, never typed. | Judgement stages (§2.2). |
| I6 | One record (the index); everything else is a generated view. | Generator + validation gate (§2.5). |
| I7 | No auto-resume anywhere; a release needs a recorded reason. | Kill-switch latches (§5.3). |
| I8 | Paper only: no live adapter, no credentials path, no live mode. | Absence, by design (§3.5). |
| I9 | A correction is a new entry, never an overwrite. | Append-only ledger (§2.5). |
| I10 | The framework a run used is recorded with the run (protocol hash, universe version, panel manifest, cost model). | Run manifest (§2.1, §3.4). |

## References (record only)

- `arsenal/ground_zero_redesign.md` — five principles, pivot rule, stages.
- `arsenal/design/premium_harvesting_portfolio_design.md` — the pivot product, legs, K1–K7, Phases 2A–2C, pre-registration skeleton §9.
- `arsenal/design/grading_system.md` — §2 grades, §5 contributor bar, §8 landing fields.
- `arsenal/design/ruler_v2.md` (+ `ruler_c10_review.md`) — the gate; the T115 lesson.
- `arsenal/STRUCTURE.md` — Asset > Protocol > Algo, identifier rules, universe definitions.
- `paper_engine/PAPER_ENGINE.md` + `test_report.md` — engine design, 26/26.
- `paper_engine/options_data.py` + `options_data_README.md` — Yahoo chains, delta, K6 (54/54).
- `paper_engine/options_sleeve.py` — spreads, settlement, K2/K3/R1 latches.
- `arsenal/research/xbrl_context_audit_102_104.md` — F-39, the AMZN TTM defect, the audit method §4.4 adopts.
- `arsenal/common.py` — legacy shared harness (compatibility shim only, §2.3).
- `arsenal/build_tests_index.py` — the generator; the only writer of the index.
