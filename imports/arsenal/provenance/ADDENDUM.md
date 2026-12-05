# Arsenal migration — addendum (supplement to the main handoff)

This archive supplements `arsenal_handoff.tar.gz` (built 2026-12-04 11:07 UTC,
SHA256 `a1cdfca1fe168ac9b5fee782451b9b2a90bf40fd888a7e7f69057b12411c9190`).
It contains only files that changed after that build. To apply: extract this
archive over the unpacked main bundle — every file sits at its bundle-relative
path and overwrites the stale copy. Nothing in the main tarball was rebuilt or
altered. The main tarball's `HANDOFF.md` and `DATA_MANIFEST.md` still apply;
nothing in this addendum supersedes them except the items listed below.

## Files

- `projects/ai-trading/paper_engine/run_phase2a_rerun_diagnostics.py`
  Written 2026-12-04 19:23 UTC, after the main tarball. The diagnostics runner
  for the Phase 2A re-run (P4 random book, P5 placebo, P7 fragility, R1
  ablation) under the re-run's frozen config: time-based governor release
  (K4 12-month, K3 3-month) and the frozen RSP total-return benchmark. Verified
  absent from the main tarball (`tar -tzf` grep returns nothing), so the
  re-run diagnostics cannot be run from the tarball alone. The diagnostics
  themselves have NOT been run — no checkpoint or log exists yet. Run only on
  the new agent's go-ahead; the counted re-run (book +149.58%, t 2.3751) is
  untouched.
- `projects/ai-trading/arsenal/gemini_app_data/` (9 files, refreshed 2026-12-04 15:39 UTC)
  `arsenal_status.json`, `phase2a_rerun_report.md`, `phase2a_rerun_numbers.json`
  are new/updated; the other six (`tests_index.json`, `findings.json`,
  `grades_v9.csv`, `phase2a_replay_report.md`, `phase2a_replay_numbers.json`,
  `phase2a_leg_diagnosis.md`) are unchanged since the main tarball and are
  included so the folder is complete as-is. The refresh adds the re-run as the
  latest book result (core FAILED by 9.7pp; ROE recovered to +130.95% with the
  time-based release; VOL still failing), the migration to pearleye, and #107
  status. Use this folder, not the copy in the main tarball, when building the
  Arsenal Command Center app in Gemini AI Studio.
- `projects/ai-trading/arsenal/gemini_app_brief.md`
  Updated 2026-12-04 15:39 UTC alongside the bundle refresh: it now lists 9
  data files and names the re-run as the latest book result.
- `projects/ai-trading/arsenal/institutional_13f_test107/data_verification_log.md`
  Appended 2026-12-04 12:57 UTC. Records the concurrent-run duplicate rows in
  `data/snapshots/a1.parquet`: 174,841 byte-identical (accession, cusip) pairs
  (~0.6% of rows) from two A1 fetches running at once. Required before the
  engine runs: deduplicate the parquet on (accession, cusip) keeping one copy,
  and re-verify the row count against the log. Do NOT edit the parquet while
  the fetch runs.
- `hooks/scripts/test107_stage_watch.sh`
  Fixed 2026-12-04 ~13:01 UTC. The watcher now checks for an existing
  active/activating `test107-snap-a1-*` (or `test107-openfigi-*`) systemd unit
  before relaunching a dead stage. This prevents the 2026-12-04 incident in
  which systemd's Restart=on-failure auto-restarted the old A1 unit while the
  watcher launched a new one, running two identical fetches on the same
  checkpoint files (the source of the duplicate rows above). The watcher still
  relaunches dead stages itself via systemd-run (test dir venv python, proxy
  vars by reference) and wakes on relaunch.
- `AGENTS.md`
  Updated 2026-12-04 13:02 UTC with the duplicate-trap note (second trap in
  the long-job relaunches section): two relaunch mechanisms can both fire;
  the watcher now checks for an existing unit first. Also records that the
  stage watch relaunches dead stages itself.
- `MEMORY.md`
  Current copy (differs from the tarball's copy by one line: the migration
  entry now records the main tarball's delivery — 2026-12-04 03:07 PST,
  3,895 entries, SHA256 `a1cdfca1…c9190` — instead of "being packaged").

## #107 live state as of 2026-12-04 19:42 UTC (this addendum's timestamp)

- A1 snapshot fetch: RUNNING, PID 5226 (unit `test107-snap-a1-20261204_190552`
  lineage; relaunched by the watcher after the usual stall). Progress
  `already_done=121,048` of 148,324 (~81.6%), 27,276 remaining. No `DONE a1:`
  line yet.
- OpenFIGI mapping: COMPLETE (`DONE mapping in 2812 s`, mapped 5,286 /
  100,428; `cusip_ticker.csv` written). No map process running.
- The main tarball's #107 status is a snapshot as of 02:21 PST and is stale
  on this point: at that time both stages were still running and the mapping
  had not finished. The mapping completion and the A1 progress above are the
  current state.
- The duplicate-rows note above is the only known data defect outstanding on
  #107; the continuation coordinator's plan already includes a units check
  and the dedup step before the engine runs.
