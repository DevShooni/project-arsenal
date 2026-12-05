# Build prompt for Google Gemini AI Studio — Arsenal Command Center

Paste this whole brief into AI Studio as the build prompt, and attach all 9 files from the `gemini_app_data` folder with it. The app it builds is a web app for one user (Mr. Dev Ju) to browse and ask about his AI trading-strategy testing project.

## What to build

A single-page web app called **Arsenal Command Center**. Its job: let the user see, at a glance, what 118 strategy tests found, how the premium-harvesting book performed in its first scored replay, what still needs his decision, and let him ask questions about any of it in plain language. It is a window onto the testing, not a trading tool.

## The data (attached files — the app reads ONLY these, never the live internet, for facts)

- `arsenal_status.json` — the "right now" snapshot. Start here: record counts, the Phase 2A book result, leg diagnosis, test #107 progress, pending decisions, the user's rules. Show its `as_of` date prominently.
- `tests_index.json` — the full ledger: 118 completed tests, each with return, t-stat, gate tally, placebo result, verdict, and finding reference. This is the source of truth for the test explorer.
- `findings.json` — the 47 findings (F-1 to F-47) behind the tests.
- `grades_v9.csv` — the grading of all 118 tests (A/B/C/Fail/UNGRADED).
- `phase2a_replay_report.md` — the full report of the book's 2015–2024 replay (FAILED).
- `phase2a_replay_numbers.json` — the replay's numbers (returns, t-stats, drawdowns, diagnostics).
- `phase2a_leg_diagnosis.md` — why each leg performed the way it did.
- `phase2a_rerun_report.md` — the re-run with the time-based governor release and corrected benchmark (core FAILED by 9.7pp; ROE recovered to +130.95%).
- `phase2a_rerun_numbers.json` — the re-run's numbers. This is the latest book result; the original replay files above are the earlier run it follows.

Key facts the app must get right (they are all in the attached files — do not contradict them):
- 118 tests completed, **0 admitted**. Nothing is deployed anywhere, not even on paper.
- The book (EY long 35%, ROE long 35%, vol put-spreads 30%, $100k paper) FAILED its first scored replay: +58.1% vs a +271.6% benchmark, monthly t 1.68 vs the 2.0 bar.
- The re-run (time-based governor release + corrected benchmark) also FAILED its core bar, but much closer: +149.6% vs +159.3%, t 2.38 (pass), drawdown 22.1% (pass). ROE recovered to +130.95% once legs could re-enter; VOL still fails its own breakeven test. This re-run is the latest book result.
- The diagnosis: the kill-switches (governors) permanently stood all three legs down with no way back in — the whole book sat in cash the last 31 months. ROE's failure is the governor, not the factor. EY is the only keepable candidate. The benchmark itself was survivorship-tilted.
- Grade B (T087, T097) means "needs a fresh second window before ANY paper use" — it is NOT a success.
- Test #107 (institutional 13F holdings) is still running and is the last test of the old hunt; the user said let it finish.
- Paper only. Live trading is NOT authorized. There is no live money anywhere in this project.

## Features

1. **Overview dashboard (first screen).** Big, plain numbers: 118 tests, 0 admitted, grade counts, book replay verdict (FAILED) with book return vs benchmark and t-stat, #107 progress bars, and the pending decisions list from `arsenal_status.json`. A short "what this means" line in plain language.
2. **Test explorer.** Searchable, filterable table of all 118 tests: filter by verdict (FAIL NULL / VOID / BLOCKED), by grade, by family (insider, buyback, vol, factor, etc.). Clicking a test shows its detail: return, t-stat, gate tally, placebo result, and its finding. Sort by return and by t-stat.
3. **Book view.** The three legs with their returns, t-stats, and one-line diagnosis each; the diagnostics (P4 random, P5 placebo, P7 fragility); the two big findings (governors with no re-entry; tilted benchmark); and the open question about whether any leg is worth keeping.
4. **Ask about it.** A chat box where the user asks questions ("why did #105 fail?", "which legs are keepable?", "what's left to decide?") and Gemini answers ONLY from the attached files, in short plain language, with the source file named. If the answer is not in the data, it says so instead of guessing. Never invent a number.
5. **Decisions.** A simple list of the pending decisions from `arsenal_status.json`, each with one line of context. Tapping one marks it "noted" locally only (it does not send anything anywhere).

## Design

- Clean, dark, finance-terminal feel — like a Bloomberg-lite dashboard, not a report. Big numbers, small labels, one accent color for pass/good and one for fail/bad. Keep it uncluttered: the user asked for a webapp UI, not a wall of text.
- Short answers everywhere. The user dislikes long-winded replies; keep every explanation to a sentence or two unless he asks for more.
- Mobile-first: he will open this on his phone.

## Hard constraints

- **Read-only.** The app never edits, deletes, or re-scores anything, never runs a test, never places a trade, never connects to a broker. It reads the attached snapshot files only.
- **No live money, no live trading, no broker connections.** Do not add any.
- **Numbers come from the attached files.** If a number is not in them, the app says "not in the data" rather than estimating.
- **Show the data date** (`as_of` in `arsenal_status.json`) on the dashboard, so the user can tell when the snapshot goes stale. Refreshing means uploading a fresh data bundle — the app should say that on the dashboard in one line.
- **Do not call any test a success that isn't one.** Grade B is a queue, not a pass. A test that passed its gate but failed its placebo is a FAIL, not a near-win.

## How the user will use it (for reference, not a feature)

He pastes this brief into AI Studio with the 7 data files attached, opens the built app, and checks it when he wants a status or an answer. When the testing moves on (a test lands, a decision is made), Moose regenerates the data bundle and he re-uploads it.
