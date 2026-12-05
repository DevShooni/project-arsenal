# QV panel — rebuilt EPS panel for the premium-harvesting portfolio

**Status: DATA PREP ONLY (2026-12-04).** This folder holds the rebuilt
quality/value panel for the portfolio's QV legs (EY-LONG, ROE-LONG —
`design/premium_harvesting_portfolio_design.md` §2). No signal, no backtest,
no verdict, no grade, no finding, and no index row was computed or changed
here. The A2 reproduction below is a verification check against
already-published numbers, not a new test.

This panel is a **shared component** (foundation principle: tests as
declarations over shared components, not per-test copy-paste). It replaces
the #102 v3 panel's non-shares columns and the #104 EPS panel as the data
input for the QV legs. It does not replace the #102/#104 panels themselves —
those are frozen test artifacts and are untouched.

## What it is

`data/panel_qv.parquet` — one row per (ticker, month_end), 202 month-ends
Jan 2010–Oct 2026, 817 tickers, 165,034 rows (same shape as the old panels):

| Columns | Source |
|---|---|
| `ttm_EPSDiluted`, `ttm_EPSBasic` (+ `_avail`, `_end`, `naive_ttm_*`) | TTM diluted/basic EPS, D-109-2 context extraction |
| `ttm_NetIncomeLoss`, `ttm_NetCashProvidedByUsedInOperatingActivities`, `ttm_GrossProfit`, `ttm_ResearchAndDevelopmentExpense`, `ttm_Revenue` (+ `_avail`, `_end`) | TTM flows, D-109-2 context extraction; Revenue is the priority merge across 7 tags (same order as #102 D-2) |
| `Assets`, `StockholdersEquity` (+ `_avail`, `_end`) | Point-in-time stocks, old extractor (D-109-2 does not touch stocks) |

Leg inputs: EY-LONG ranks by `ttm_EPSDiluted / price` (price = Yahoo close
at T−1); ROE-LONG ranks by `ttm_NetIncomeLoss / StockholdersEquity`.
Universe is `ml_fundamentals_test102/data/universe_monthly_v4.csv`, REUSED
not rebuilt. Prices are the #102 on-disk Yahoo closes, REUSED not re-fetched.

## The fix (F-39)

The shared first-in-file-order extractor (`extract_entries`, used by #102
step4c and #104 `build_eps_panel.py`) ignores the XBRL `start` field. Amazon
reports OCF and net income in its 10-Qs under BOTH a trailing-twelve-month
context and a YTD context, and the old pick grabs the TTM value for every
Q1–Q3 since 2021. This rebuild uses the D-109-2 context rule instead
(`design/buyback_actuals_test109_preregistration.md`, frozen 2026-12-01;
extractor copied from `buyback_actuals_test109/scripts/build_repurchase_panel.py`):

- FY start = max start among the Q1 winner group's entries, else day after
  the previous fiscal year's 10-K end (cumulative-only Q1 loses to the fallback).
- Select the entry with the earliest start ≥ FY start (in-year only; start <
  FY start is a cumulative balance, ignored). Earliest in-year start == FY
  start → YTD value (differenced by the running-sum rule); later → standalone
  quarterly value. No in-year context → fact missing. Median only within one
  shared start.
- Winner filing per (fy, fp): latest filed, tie latest end. Availability:
  earliest filed date among filings carrying the winning value (§3.3
  duplicate rule — a deliberate change from #102/#104's winner-filed
  availability; it is point-in-time correct, the value was public on the
  earlier date, and it moves some TTMs available one month sooner — see the
  timing-shift decomposition in `data/verification.json`).
- Flow series use sequential running-sum differencing (YTD: standalone = YTD
  − running sum of earlier standalones, blocked by a gap; quarterly:
  standalone as-is, adds to the running sum).

Everything else is the frozen #102/#104 construction verbatim: 202 month-ends,
15-month staleness, availability = filed + 1 trading day, TTM = sum of 4
consecutive standalone quarters. NO shares tag is read anywhere (D-4 ban).

## AMZN before/after (audit §4 expected values — all four match)

| Tag | Month | Old panel | Rebuilt panel | Audit true TTM |
|---|---|---|---|---|
| OCF | 2026-05-29 | $174.14B | **$148.53B** | $148.5B |
| OCF | 2026-10-30 | $177.12B | **$168.30B** | $168.3B |
| Net income | 2026-05-29 | $102.52B | **$90.80B** | $90.8B |
| Net income | 2026-10-30 | $135.97B | **$134.78B** | $134.8B |

AMZN 2026 Q1 standalones (the picked values that were wrong): NI $30.26B
was $90.8B; OCF $26.03B was $148.5B. AMZN EPS TTM is UNCHANGED at both
months ($8.36 / $12.37) — EPS was never affected by the AMZN defect
(first-in-file-order already picked YTD for EPS). Group-level check vs the
audit's `groups.parquet`: the rebuilt pick equals the YTD median in
99.99–100% of groups with a YTD context (all tags). The only differing
groups (3 per tag) are GAS FY2010 — a dual-CIK ticker-reuse case (Nicor Inc
vs AGL Resources); Nicor's FY2010 has no determinable FY start so its
groups are missing and AGL's value survives. All 3 are pre-OOS; no OOS
group differs.

## What changed vs the old panels (cell-level)

- EPS diluted: 4,506 / 108,590 compared TTM cells changed (4.15%);
  1,762 by >1%, 1,341 by >10%. Of the changed cells, 2,976 are timing
  shifts (D-109-2 earliest-filed availability) and 1,530 are genuinely
  new values (context corrections).
- Net income: 1,886 / 103,924 changed (1.82%); OCF 1,529 / 99,532 (1.54%);
  Revenue 5,658 / 105,738 (5.35%); Gross profit 551; R&D 360.
- Non-null TTM cells are ~4–6% fewer than the old panels (EPS diluted
  113,250 → 108,611; NI 108,470 → 103,933): D-109-2 marks 11,923 groups
  `missing_no_fystart` + 1,629 `missing_no_inyear` across all tags (5.0%
  of EPS-diluted groups) where the old extractor picked an unverifiable
  value. The audit (§7) measured the same 5.3–8.7% unverifiable share; the
  rule drops those picks rather than guessing the context.
- Stocks sanity: rebuilt Assets / StockholdersEquity match the v3 panel
  EXACTLY (133,597 / 124,968 compared cells, 0 differing) — same old
  extractor, same data, as designed.

## Coverage accounting (same as #102/#104)

- Roster: 822 tickers in `universe_monthly_v4.csv` (202 months).
  Statuses, all months: included 43,195; excluded_missing_core 37,491;
  excluded_lt13m_prices 19,209; excluded_no_filing 2,450 name-months.
- Yahoo drops: **170 of 822 roster names (20.7%) have no Yahoo price file
  at all** — acquired/delisted names (ABMD, AET, AGN, TWTR, WFM, …; full
  list in `data/verification.json`). They are accounted for upstream by the
  universe (`excluded_lt13m_prices` / `excluded_no_filing`) and by the
  price-gap filter in the leg construction, not silently skipped. 655 price
  files on disk (656 including SPY).
- EDGAR facts: 831 files read, 6 missing, 0 unparseable, 5 tickers with no
  facts file.
- OOS pool (Dec 2014–Sep 2026, 142 months): EY pool
  (included + excluded_missing_core) 63,712 name-months; ROE pool
  (included only) 36,154 name-months. Panel presence per leg input is in
  `data/verification.json` (`oos_ey_panel_presence` /
  `oos_roe_panel_presence`).
- Feature-count impact of the rebuild (all 202 months): #104 pool
  core_missing 6,637 → 8,357 (+1,720); #102 pool core_missing 193 → 3,480
  (+3,287 — the ROE leg needs 7 fields at T and T−12, so it is more exposed
  to the ctx-missing groups). Price-gap and label-missing counts are 0 in
  both, as in the original runs.

## A2 reproduction (hand-built legs, from the rebuilt panel)

Phase 1 + Phase 3 code copied VERBATIM from `run_test104.py` /
`run_test102.py` (same pool, filters, price anchors, decile rule, costs);
only the panel source changed. Self-test first: recomputing the per-trade
t-stat and compounded pooled return from the ORIGINAL `trades_a2.csv`
files reproduces the published `numbers.json` A2 values exactly
(t 1.8366 / 1.4161; pooled +39.04% / +21.45%), so the comparison is trusted.

| Leg | Reference (old panel) | Rebuilt panel | Difference |
|---|---|---|---|
| EY long (#104 A2) | n 5,831; +$9,569.82; mean +1.3644%/trade; t 10.74 | n 5,759; +$9,361.71; mean +1.3347%; t 10.48 | −72 trades, −$208.11 (−2.2%), t −0.26 |
| ROE long (#102 A2) | n 3,542; +$7,833.67; mean +1.1552%; t 7.75 | n 3,350; +$8,157.81; mean +1.2101%; t 7.86 | −192 trades, +$324.14 (+4.1%), t +0.11 |
| EY pooled A2 | +21.45%, $2,162.40, t 1.42, n 11,662 | +20.99%, $2,120.81, t 1.38, n 11,518 | −$41.59 |
| ROE pooled A2 | +39.04%, $3,581.64, t 1.84, n 7,084 | +40.75%, $3,689.04, t 2.22, n 6,700 | +$107.40 |

**Reading:** both long legs reproduce closely (dollars within 2–4%,
t within 0.3, trade counts within 1–5%). The differences come from (a) the
ctx-missing groups dropping ~4–6% of TTM cells (fewer names per formation)
and (b) corrected values changing some decile memberships. The signs are
mixed (EY slightly worse, ROE slightly better), as expected from a data
correction rather than a bias. Nothing was tuned to match — the code is
verbatim and the panel is the only input that changed.

**What this does NOT do:** it does not re-score #102 or #104. The verdicts
belong to the frozen tests as run (A0 pooled books, t −0.01 / 0.21); a
data-prep reproduction is not a re-run and changes no verdict, grade,
finding, or index row. Note the ROE pooled A2 t moves 1.84 → 2.22 on the
rebuilt panel — that is a property of the corrected data, recorded here,
not a new result for #102.

## Files

| File | What |
|---|---|
| `build_qv_panel.py` | The rebuild (run: `ml_fundamentals_test102/.venv/bin/python build_qv_panel.py`; ~2 min; full rebuild from raw facts, deterministic given the same inputs) |
| `verify_qv_panel.py` | AMZN check, cell diffs, stock sanity, coverage accounting → `data/verification.json` |
| `reproduce_a2_legs.py` | A2 long-leg reproduction → `data/a2_reproduction.json`, `data/trades_a2_ey_rebuilt.csv`, `data/trades_a2_roe_rebuilt.csv` |
| `data/panel_qv.parquet` | The panel (165,034 rows, 33 columns) |
| `data/panel_qv_build.json` | Build diagnostics |
| `data/qv_per_period.pkl` | Per-ticker per-tag (fy, fp) → (value, filed, end, ctx) series, for verification |
| `data/verification.json` | All verification numbers (AMZN, diffs, coverage, GAS note, decomposition) |
| `data/a2_reproduction.json` | Reproduction numbers + self-test |

## Refresh cadence (monthly — documentation + runnable script, no schedule wired)

The panel is a full rebuild from raw facts, not an incremental append, so a
refresh is a re-run, not a patch. Run once a month, in the first week after
month-end (filings land with a lag; the panel's availability rule is filed +
1 trading day and the 15-month staleness rule tolerates the lag — a refresh
run mid-month for the prior month-end is the normal case, not a catch-up).

1. **Roster:** refresh the S&P 500 roster (Wikipedia current + historical,
   as `step1_roster.py` did) for index adds/drops; update
   `cik_fetch_list_final.csv` / `ticker_cik_map_final.csv` for new names.
2. **EDGAR facts:** re-download the companyfacts JSONs
   (`ml_fundamentals_test102/scripts/step2e_fetch_edgar.py` — note it SKIPS
   existing files, so for a refresh the `facts_CIK*.json` files must be
   force-re-downloaded or deleted first; they are versioned by EDGAR on each
   update). Same UA (`Project Arsenal devmoose@muse.ai`), same 0.2 s sleep.
   New CIKs from step 1 are fetched the same way.
3. **Prices:** re-run `step3_fetch_prices.py` with the range extended past
   2026-10-31 (Yahoo chart API, raw closes; new tickers get a file, dead
   names stay absent and are counted in the coverage accounting — never
   silently skipped).
4. **Universe:** re-run the universe build (`step5c_universe_v3.py`
   lineage) so `universe_monthly_v4.csv` gains the new month(s) with the
   same status rules.
5. **Rebuild:** run `build_qv_panel.py` (uses the #102 venv; ~2 min for
   the current window). It rewrites `data/panel_qv.parquet`,
   `data/panel_qv_build.json`, `data/qv_per_period.pkl` in place.
6. **Verify:** run `verify_qv_panel.py` and `reproduce_a2_legs.py` and
   check the AMZN spot values and the A2 long legs against the numbers in
   this README before the panel is used by the portfolio test. If the A2
   legs move by more than a few percent, stop and investigate — a large
   move means the new data (not the fix) changed something.
7. **Use:** the portfolio test (Phase 2A replay driver) reads
   `data/panel_qv.parquet` + `universe_monthly_v4.csv` + the Yahoo closes.
   The panel is point-in-time by construction (availability = filed + 1
   trading day); the forward legs re-run this refresh monthly and never
   trade on a stale panel (K6: a rebalance with a failed refresh is skipped,
   not run on old data).

Do NOT wire this to a schedule from here — the refresh is a manual monthly
run until the conductor owns it. Do NOT extend the window past Oct 2026
without also extending the price range and the universe (steps 3–4); the
build asserts 202 month-ends and will fail loudly otherwise.
