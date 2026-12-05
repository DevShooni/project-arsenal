# Assignment AG-001: Foundation core (P1)

**Status:** queued — NEEDS REVISION (2026-12-04 15:45 PST): Neon already deployed a rough draft of the foundation on Orca. This brief as written (build P1 from scratch) is now wrong. It must become a review-and-reconcile brief: audit Neon's draft against the foundation design, complete the gaps, and run the exit test. Do NOT hand off the build version.
**Implements:** `arsenal/design/foundation_design.md` §6 (Phase P1), §2.2 (shared test library), §2.5 (failure-mode prevention), §1.5 (layout), §4.1–§4.2 (data layer); `arsenal/design/algo_development_curriculum.md` §5 (stage → pipeline mapping)
**Depends on:** none. P0 components it adopts have already landed (options sleeve 99/99, QV panel rebuilt, replay driver 112/112, engine 26/26, options-data 54/54).

## Goal

Build the foundation core so every future test runs on one shared
platform instead of a per-test codebase: data arrives through
versioned adapters with provenance, a test is a frozen config with
a hash, the honesty machinery (gate, placebo, fragility, second
window, recording) is library code, and a pre-generator validation
gate refuses to record anything the files do not support. When
this is done, the old pattern — a new `run_testNNN.py` per test —
is impossible, and the exit test in Acceptance criteria passes.

## Context

Paths are relative to the `pearleye` workspace root. The design
docs are the authority; do not re-argue them here.

- **Foundation design** (`arsenal/design/foundation_design.md`):
  §1 layers L0–L5 and the dependency rule (each layer depends
  only on the layer below; nothing above L5 reads L5 for a
  decision); §1.5 layout under `platform/`; §1.6 interfaces
  (data adapter, panel build, signal, execution adapter,
  conductor tick, run); §2.1 a test is a declaration (design doc
  + frozen config JSON + run id); §2.2 the nine pipeline stages;
  §2.5 the failure-mode table; §6 phase table, P1 row.
- **Curriculum** (`arsenal/design/algo_development_curriculum.md`)
  §5 maps each curriculum stage to the pipeline stage it becomes
  in code. The curriculum is the method; this assignment builds
  the machine that runs it.
- **Existing modules to adopt, not rewrite** (all under
  `projects/ai-trading/`): `paper_engine/engine.py` (26/26
  harness) as the L3 paper adapter interface; `paper_engine/
  options_data.py` (54/54) as the options-chain adapter;
  `paper_engine/options_sleeve.py` (99/99) as the options sleeve
  inside L3; `paper_engine/replay_driver.py` (112/112) as the
  deterministic replay; `arsenal/qv_panel/` as the first L1
  panel (versioned, with manifest); `arsenal/build_tests_index.py`
  (generator v29) as the only writer of the index.
- **Record state:** 118 completed tests, 0 admitted, 47
  findings; grades v9. The historical record is a read-only
  archive — this assignment does not re-score it, does not
  change any stored verdict, and does not touch
  `tests_index.json` / `findings.json` directly.
- **Standing decisions that constrain this work:** paper only
  by construction (no live broker adapter, no credentials path,
  no live order route — foundation §3.5, invariant I8). The
  engine forbids shorting; intraday/sub-minute is out of scope.
  Book notional $100k paper (user-confirmed). Conductor is
  Moose-in-the-loop with explicit kill-release (no auto-resume,
  invariant I7) — the conductor itself is Phase 3, not this
  assignment.

## Scope

**In:**
- `platform/` scaffold per foundation §1.5 (data, universe,
  signal, execution, conductor [empty stub only], ledger,
  config).
- L0 adapters wrapping the existing fetchers (§4.2): Yahoo
  equities, Yahoo options (wrap `options_data.py`), EDGAR
  (wrap the existing #102/#104/#105/#107 fetchers), FRED
  (split out of `options_data.py`). Each implements
  `fetch(key, window) -> (rows, provenance)` with provenance
  `{source, fetched_at_utc, extractor_version, input_hash,
  row_count}`. Cache: one file per source+key plus a cache
  manifest. Staleness statuses generalised from the options
  statuses (`fresh`/`stale`/`fetch_failed`/`missing`); no
  trading on stale data, ever.
- Config-as-code: frozen config JSON with sha256 hash
  (§2.1); the runner refuses a config modified after freezing
  and refuses a second execution under the same (test, config
  hash) unless flagged as a re-run with a recorded reason (new
  run id; first run's artifacts never overwritten).
- Run registry: `platform/ledger/runs/<run-id>/` holding the
  config hash, input hashes, seeds, versions, and all outputs.
  `replay --check <run-id>` re-executes from the manifest and
  compares outputs exactly.
- Judgement pipeline as code (§2.2 stages 1–9):
  pre-registration, data verification, single counted run,
  gate evaluation (computed from the gate dict, all nine rows
  — never typed), placebo (200 perms, V-1/V-2/V-3 computed from
  the perms file), fragility (six declared variations, F 0–6),
  second-window validation (linked run; refuses a paper
  recommendation until the linked run exists and passes),
  contributor bar (correlation recorded before the combined
  return + 1,000-flip sign-flip bootstrap, seed 42), recording
  (append-only, through the generator bridge).
- Pre-generator validation (§2.5): recomputes the gate tally
  from the stored gate dict and refuses to generate on
  disagreement; checks stored placebo flags against
  `placebo.csv`; applies the denominator-guard rule
  (concentration shares stored null when the guard binds, never
  read); grades computed from stored fields, never typed.
- `ARSENAL.md` becomes a generated view of the index (like the
  frontier). No component keeps its own copy of a verdict.

**Out (explicitly):**
- Conductor loop (Phase 3), live feeds (Phase 3), IBKR broker
  adapter (Phase 4), P2 book declaration, any new test, any
  re-scoring of past tests, any change to a stored verdict.
- No live money, no live broker adapter, no credentials path.
- No scope beyond this assignment. If a design gap appears,
  stop and report it; do not redesign.
- **Do not touch #107.** Test #107 is PAUSED by the director
  (user order 2026-12-04 15:16 PST): its A1 fetch is stopped
  at already_done=126,910/148,324 (~85.6%, checkpointed,
  resumable) and its stage-watch hook is disabled. Do not
  restart the fetch, do not re-enable the hook, do not run the
  post-fetch continuation. Wrapping the EDGAR fetcher code as
  an adapter is in scope; executing a live fetch against EDGAR
  for #107 is not. Use stored/cached data for the exit test.

## Work

Numbered steps, in order. Name the files to create or change.

1. Scaffold `platform/` per foundation §1.5. Nothing existing
   moves: `paper_engine/` and `arsenal/` stay where they are
   (§1.4). New code lives only under `platform/`.
2. L0 adapters (§4.1–§4.2): wrap Yahoo equities, Yahoo options
   (`options_data.py`), EDGAR fetchers, and FRED as adapter
   files under `platform/data/adapters/`. Keep the wrapped
   modules' behaviour unchanged — the adapter is a thin
   interface plus provenance and cache, not a rewrite. EDGAR
   adapter enforces checkpoint-resume and per-chunk flushes
   (the two things the #107 fetch saga proved necessary).
   Adapters needing third-party packages (yfinance) run in the
   existing `paper_engine/.venv`, never system Python.
3. Cache + provenance manifest (`platform/data/cache/`,
   `platform/data/provenance.py`): one file per source+key,
   manifest records fetch time and input hash. Replay reads
   the cache, never the network.
4. Config-as-code (`platform/config/`): frozen config schema
   per §2.1 (test_id, signal module + params, universe ref,
   protocol ref, gate ref, variations, seeds, windows) with
   sha256 hash; freeze/refuse rules as specified above.
5. Run registry (`platform/ledger/runs/`): assign run ids at
   declaration; record config hash, input hashes, seeds,
   versions, outputs; implement `replay --check <run-id>`.
6. Judgement pipeline (`platform/ledger/judgement.py`):
   implement stages 1–9 from §2.2 as library functions with
   named inputs/outputs, each writing its artifact into the
   run directory. Gate, placebo flags, and fragility count are
   computed from files, never typed. The pipeline refuses a
   paper recommendation until the linked second-window run
   exists and passes.
7. Pre-generator validation (`platform/ledger/validate.py`):
   implement every row of the §2.5 failure-mode table.
   Validation runs before any generation; on disagreement it
   refuses and reports what disagrees.
8. `ARSENAL.md` as a generated view: the generator bridge
   renders it from the index (same pattern as the frontier).
   Remove no history; the generated view must reproduce the
   current file's content for all 118 entries before it
   replaces it.
9. Exit-test fixture: a stored test replay (use the Phase 2A
   re-run artifacts: `paper_engine/phase2a_rerun_numbers.json`
   + report) plus a fixture with a deliberately introduced
   T115-style tally error (stored gate "2/9" where the dict
   computes "3/9", or equivalent). See Acceptance criteria.

## Acceptance criteria

Commands to run and what must pass. Be exact — this is what
"done" means, and it must be checkable without asking the
director.

- `platform test run <a stored test id>` through the library
  reproduces that test's stored numbers exactly (book return,
  monthly t, drawdown, gate tally) — deterministic replay, same
  inputs → same outputs. Any divergence is a failed run, not a
  result.
- The validation gate catches the planted T115-style tally
  error in the fixture: `validate.py` refuses to generate and
  reports the tally disagreement (stored vs computed). A phase
  whose exit test fails is not done — P1 is not done until
  this catches.
- All nine pipeline stages run end-to-end on a declaration:
  pre-registration freezes a config hash; data verification
  fails before any signal is computed when an input lacks
  provenance; a second execution under the same (test, config
  hash) is refused without a flagged re-run reason.
- Every §2.5 failure-mode row has a passing check: gate tally
  recomputed, placebo flag vs `placebo.csv` agreement,
  denominator-guard nulls, grades from stored fields only,
  single record (no second copy of any verdict).
- Adopted modules' harnesses stay green after the wrap:
  engine 26/26, options-data 54/54, options sleeve 99/99,
  replay driver 112/112. Run them and report the counts.
- `ARSENAL.md` generated view reproduces the current file's
  content for all 118 entries (diff empty) before it replaces
  the hand-maintained file.
- No test was run, no live fetch was executed for #107, no
  stored verdict changed. State this explicitly in the return.

## Return

When done, report: what was built, the acceptance results (each
criterion with its command output), and anything that did not
match the brief. If blocked, report the blocker and stop — do
not work around it by changing scope. If a design gap appears,
report it as a question for the director; do not redesign.
