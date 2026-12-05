# Addendum 2 — everything changed since Addendum 1 (2026-12-04 11:46 PST)

Unpack this over the main handoff tarball's contents in `pearleye`
(the same way as Addendum 1). It carries the Moose state bundle
for the Orca session plus everything that landed after Addendum 1.

## Files

- `MOOSE_BOOTSTRAP.md` — **read first.** Bootstraps a second
  Moose instance in Orca: identity, the director/deployer split,
  the pause, the honesty rules, first steps. The director chat
  remains the authority; this instance is its counterpart.
- `ORCAMUSE_FIRST_PROMPT.md` — the paste-ready first message for
  the Orca Muse after install: read the bootstrap + memory, then
  confirm the state back briefly. Do not start any test.
- `MEMORY.md`, `AGENTS.md`, `SOUL.md`, `IDENTITY.md`, `USER.md` —
  current copies. MEMORY.md now records: the full pause, the
  curriculum direction (v1 written), the Project Director role,
  Antigravity/Neon, Orca, and the AG-001 revision flag.
- `memory/` — the memory tree (people/groups indexes are empty;
  the dated notes carry the working record).
- `projects/ai-trading/arsenal/design/algo_development_curriculum.md`
  — the curriculum v1 (8 stages, identifier profiles §3: asset
  class, instrument, regime — all three confirmed by the user).
- `projects/ai-trading/arsenal/handoffs/antigravity/` — the
  director's assignment queue: README, ASSIGNMENT_TEMPLATE.md,
  INDEX.md, and AG-001-foundation-core.md (flagged NEEDS
  REVISION: Neon already deployed a rough draft of the
  foundation, so the brief must become review/reconcile, not
  build-from-scratch).
- `projects/ai-trading/paper_engine/phase2a_rerun_numbers.json` —
  re-run numbers with the diagnostics landed (P4 PASS, P5 VOIDED,
  P7 F=0, R1 ablation).
- `projects/ai-trading/paper_engine/phase2a_rerun_report.md` —
  re-run report with the diagnostics appendix (§Diagnostics).
- `projects/ai-trading/paper_engine/phase2a_rerun_diagnostics_checkpoint.json`
  + `phase2a_rerun_diagnostics.log` — the diagnostics run record
  (interrupted once by a VM restart at P5 perm 125/200, resumed
  from checkpoint, completed).

## Not in here

- `institutional_13f_test107/data/snapshots/a1.parquet` (~330 MB)
  — excluded by size; the fetch is PAUSED at 126,910/148,324 and
  resumes from the checkpoint log, not from the parquet. The
  duplicate-rows note is in Addendum 1.
- No venvs, no raw caches, no secrets (same exclusions as the
  main handoff; see DATA_MANIFEST.md).
- The main tarball and Addendum 1 are untouched.
