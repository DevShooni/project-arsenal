# Roadmap — Initial Progress and Successes

**Status: PLAN (2026-12-04).** Director: Moose, in the main chat
(stays here — user decision 2026-12-04). Deployers on Orca:
Neon (Google's agent on Antigravity/Gemini — rate-limited) and
GPT (gpt6-luna-xhigh — currently running deployment). The Orca
Muse transfer is blocked on a Muse subscription (Muse CLI in Orca
needs a paid sub, like Claude Code); until that is decided, there
is no Moose inside Orca.

**Lineage.** `arsenal/design/foundation_design.md` §6 (build order
P0–P5), `arsenal/design/algo_development_curriculum.md` (the
method the platform runs), `arsenal/design/premium_harvesting_portfolio_design.md`
(the pivot product). The pause on tests stands: no new alpha test
starts until Phase 2 is done. Platform validation in Phases 1–2
is replay of known numbers, not a new test.

## How the director sees the project

The director cannot see Orca's files, worktrees, or agent
activity directly — there is no access from this chat to the Mac
or to Orca. Visibility is by return bundle, and the mechanism is
explicit so nothing drifts silently:

1. **One assignment → one return bundle → one director
   decision.** After each assignment or deployment wave, the
   deployer (or the user, carrying it) sends back: (a) the
   changed/added files, or a diff summary against the design;
   (b) a return report — what was built, the acceptance
   results, the blockers. The assignment template's "Return"
   section already requires this.
2. **The director reconciles.** The returned files are checked
   against the foundation design and the curriculum here. The
   record (the index) is updated only from reconciled results.
   If a return contradicts a design, the design question comes
   back to the user — the deployer does not redesign.
3. **The index is the sync point.** Test results live in
   `arsenal/tests_index.json` / `findings.json` (generator-only
   writer). Orca-side results do not exist in the record until
   they arrive here and land through the generator.
4. **If pearleye is a git repo**, `git log --oneline` and
   `git status` in the return bundle are the cleanest view of
   what each agent did. Untracked files do not travel between
   Orca worktrees — files must be committed (or extracted into
   the agent's worktree) to be visible to another agent.
5. **The durable fix is a shared repo** (needs the user's
   GitHub sign-in; `gh` is not logged in on this VM). Until
   then, user-carried bundles are the channel. The first return
   bundle owed is GPT's md updates from addendum 2.

## Phase 0 — Reconcile (now)

- Get GPT's md updates back here (Orca Muse report, or the
  files dropped here — pending the user's call).
- Director reconciles them against the foundation design and
  the curriculum. If GPT changed a design doc, the design has
  moved and AG-001 gets re-pointed before release.
- Release AG-001 (review/reconcile) with the executor named:
  Neon when its rate limit lifts, or GPT, or the Orca Muse if
  the subscription is decided.
- **Exit:** AG-001 released, executor named. Nothing else
  starts until this is done — an audit against a moved design
  is wasted work.

## Phase 1 — Foundation core complete (P1)

- Executor audits Neon's rough draft against the foundation
  design, writes the gap list (present / missing / wrong per
  element), completes only the gaps.
- **Exit test (the definition of done):** a stored replay is
  reproduced exactly through the library, and the validation
  gate catches a planted T115-style tally error.
- **Success 1 — the platform exists.** No new `run_testNNN.py`
  per test is possible anymore; a test is a declaration.

## Phase 2 — First engineering test

- Declare the EY leg through the library, end to end, and
  reproduce its known numbers exactly (EY long +267.15%,
  t 2.43 in the re-run; +133.6%, t 2.04 in the original).
- Then Portfolio Test #1: the whole 2A book as a declaration
  through the same pipeline (book +149.58% vs RSP +159.30%
  in the re-run — the numbers must match the record exactly).
- **Exit:** the first test engineered on the platform, with
  numbers matching the record.
- **Success 2 — the pipeline works end to end.** From here,
  engineering a test is a declaration, not a codebase.

## Phase 3 — #107 resolved (parallelizable; user decides)

- #107 is paused at 126,910 / 148,324 A1 snapshots (~85.6%,
  21,414 left, checkpointed). Either resume the fetch and run
  the continuation (dedup, Yahoo prices, units check, one full
  run, landing) or formally close the test.
- This is Assessment Point 1: if #107 produces a candidate
  passing first window + clean placebo, it goes through the
  gauntlet and can join the book; otherwise the pivot is final.
- **Exit:** #107 landed or closed by decision.
- **Success 3 — the last hunt test resolved.** The pivot is
  final, or the book gains a fourth leg.

## Phase 4 — First new test under the curriculum

- One full Stage 0→7 pass on a new hypothesis (from
  `research/pioneer_ideation.md` or a new one), under the
  spawn guardrail, through the platform.
- **Exit:** a verdict from the platform (pass or fail, both
  count — a fail with a stated reason is a verdict).
- **Success 4 — the method produces its first verdict.**
  This is the first success in the new regime: not a strategy
  found, but the method working.

## After that

P3 forward paper (≥12 months on the engine), P4 broker fill
validation (IBKR paper), P5 scale (second book / fourth leg) —
per foundation §6. Live money is never in scope of this roadmap;
it is a separate decision for the user.

## Decision points (owned by the user)

| Decision | Status |
|---|---|
| How GPT's md updates come back here | Pending (asked 2026-12-04) |
| AG-001 executor | Pending Phase 0 |
| Muse subscription (Orca Muse) | Deferred; blocks the Orca transfer |
| #107 resume or close | Pending Phase 3 |
| First new-test hypothesis (Phase 4) | Spawn guardrail applies |
| Shared repo for Orca ↔ director sync | Needs GitHub sign-in; not started |
