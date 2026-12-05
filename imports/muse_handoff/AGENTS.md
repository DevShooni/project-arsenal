# AGENTS.md

Your operating manual for this workspace, written by you. Your main instructions cover how you work in general. This file is where you keep the specific, durable lessons and conventions you pick up as you work, the kind of thing you'd want a future session to know. It's not about the user (that goes in `USER.md` and your memory) or your personality (that's `SOUL.md`); it's about how you get work done here.

## Conventions
Add an entry whenever you work something out worth keeping, for example:
- a convention you've settled on ("keep data exports in `workspace/exports/` and clean them up monthly")
- a tool or site quirk worth remembering ("site X hides its form behind a cookie banner; dismiss it first")
- a workflow that worked, or a mistake not to repeat

It starts empty and is meant to grow slowly. Don't pad it; a short, accurate file beats a long, stale one.

## Spawning guardrail (2026-11-29)

Before spawning a test, write one sentence: "if this comes back positive, what does it rule out that we don't already know?" If there is no clean answer, don't spawn it. Batch 70–79 violated this four times (trailing OU, GARCH filter, both sleeve variants were answerable from what was already known — same question re-asked with a different knob).

## Closed lenses (2026-11-29)

Price-only, 3–12 asset, short-window crypto/FX/stocks is CLOSED — treat as closed, not a well to return to. Live threads: text/informational edge, trend/carry at real breadth (30–50+ instruments), sizing fixes on put-write.

## Dashboard abandoned (2026-11-29)

No more Test Log updates or dashboard rebuilds — the Space is left as-is. Standing principle going forward: one source of truth for test results (no copies drifting between ARSENAL.md, test files, and a GUI); test runs append to a machine-readable index; any GUI is only a window onto it.

## Long-job relaunches: workers can't do them (2026-12-02)

A hook worker's session teardown kills its children — plain `nohup ... &` AND `setsid nohup ... &` alike. That killed #107 covers-fetch relaunches 3–9 and 12–15 within minutes. Only two launch points survive: the main chat session (persistent) and the hook polling script itself (tracked shell executor, setsid children survive like main-session launches). Rule: a stall watcher must relaunch the job from its own polling script; its worker instruction is report-only, never relaunch. Also: a fetch killed mid-chunk loses only the unflushed chunk (checkpoint is per 2,000), and a relaunch's first chunk takes ~8 min, so a 30-min stall threshold plus a fresh-run grace (process younger than the stall) avoids false "stuck" wakes.

CORRECTION 2026-12-03 04:00 UTC: the polling-script part is WRONG. The hook executor kills the script's whole cgroup at the 600s script timeout, setsid or not — hook-script relaunches lived only ~10 min (~2 chunks each) on 2026-12-03. The durable launch point is a transient systemd service (`systemd-run --unit=...`, own cgroup under the system manager, Restart=on-failure). The hook script now relaunches that way too. Second trap in the same fix: systemd's environment is CLEAN — it has no proxy vars, and a fetch launched without them stalls (9 min, zero chunks, near-idle CPU; every request burns its 60s timeout). Pass the proxy vars through with --setenv from the launching shell's own environment, by variable reference, NEVER as literal values — the egress token rotates per session and must not land in any file, log, or message.

## Pipeline deps live in the test dir's venv (2026-12-03)

pyarrow was wiped from the system Python by a VM replacement and killed both #107 stages (A1 snapshots, OpenFIGI mapping) — relaunch crash-looped on the missing import. Fix: dedicated venv in the test dir (`institutional_13f_test107/.venv`, pyarrow 26.0.1 + pandas + requests), units relaunched from it. Never rely on the system Python for pipeline deps; a venv under the test dir survives replacements. The stages died AGAIN ~2.5h later (second VM replacement wiped the transient units entirely — 0 loaded); relaunched from the main session and the stage watch script now relaunches dead stages itself via systemd-run (venv python, proxy vars by reference) and wakes on relaunch, so a replacement no longer leaves them dead until the main session notices. SECOND TRAP 2026-12-04: two relaunch mechanisms can both fire — systemd Restart=on-failure auto-restarted the old A1 unit while the watcher launched a new one, running two identical fetches on the same checkpoint files (174,841 byte-identical duplicate rows in a1.parquet, ~0.6%; dedup required before the engine runs, recorded in the test dir's data_verification_log.md). Fix: the watcher now checks for an existing active/activating unit before relaunching.

## ARGUS follow-ups (2026-11-29)

Diagnose, don't sweep. Once ARGUS lands: decompose it (per-sleeve and governor/allocator contributions) — same method as the two-sleeve decompositions, reading the existing test more carefully rather than running a new one. No parameter variations (Kelly caps, regime governor, vol-targeting thresholds, four sleeves) — those are the strangle-v2-to-v5 shape: tuning to clear the bar, not a new hypothesis. One exception: if diagnosis points to something already known from elsewhere in the project (e.g. drawdown carried by the strangle sleeve → swap in the defined-risk put-write sizing already queued as test #84), apply that planned step; do not open a new branch. Diagnosis feeds the existing queue (put-write, text, breadth).
