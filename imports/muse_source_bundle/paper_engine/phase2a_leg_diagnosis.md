# Phase 2A Leg Diagnosis — ROE first, then EY and VOL

Diagnosis only. Read from the counted run (`phase2a_replay_numbers.json`),
the diagnostics, and the rebuilt QV panel. No new scored test, no re-score
of #102/#104, no tuning, no verdict changes. Every number below was
recomputed from the saved files, not quoted from the report.

## Headline

**ROE failed because of the K4 governor, not the factor.** K4 stood the leg
down on 2017-01-31 — a trailing gap of 11.12pp, just 1.12pp over the bar —
and the stand-down is permanent: the leg sat in cash for 94 of 120 months,
forfeiting ~+140pp of factor return in Feb 2017–Oct 2021 alone. The ROE
factor itself was weakly positive over the decade (top decile beat the
universe; spread t 1.85, below the 2.0 bar) and neither concentration nor
costs explain any of the gap.

## 1. ROE — K4 timing: the whole story is the stand-down

From `leg_equities` in `phase2a_replay_numbers.json` (121 month-ends,
idx 0 = 2014-12-31):

| Leg | Last equity move | Invested months | Cash months | Return while invested | Total |
|---|---|---|---|---|---|
| ROE-LONG | idx 26, 2017-02-28 | 26 | 94 | +11.29% | +11.29% |
| EY-LONG | idx 75, 2021-03-31 | 75 | 45 | +133.60% | +133.60% |
| VOL | idx 89, 2022-05-31 | 89 | 31 | +26.51% | +26.51% |

The ROE leg's entire +11.29% was earned in its first 26 months. After the
flatten on 2017-02-17 its equity is a flat line at $38,934.53 for 94 months.

**The K4 trip, recomputed** (from `leg_equities` + `benchmark_monthly` —
matches the stored events exactly):

- ROE, 2017-01-31: leg trailing 12m +16.37%, benchmark +27.49%, gap
  **11.12pp** (bar: 10pp). The leg had a good absolute year (+16.37%); it
  tripped for trailing a hot benchmark by 1.12pp over the bar.
- EY, 2021-02-26: leg +36.12%, benchmark +46.70%, gap **10.58pp**. Same
  shape: a strong absolute year, a 0.58pp-over-the-bar trip.

**The stand-down is permanent — read in the code, not assumed.**
`replay_driver.py::_check_k4` appends the leg to `k4_stood_down` and
`_rebalance_qv` returns immediately for any leg in that list. There is no
release, no re-entry check, no expiry anywhere in the driver. A leg that
trips once is dead for the rest of the replay. (This is the frozen design's
"no auto-resume" invariant applied to a leg-level kill switch.)

**What the cash cost.** The benchmark compounded +209.86% in the 95 months
after the ROE trip (from `benchmark_monthly`). The ROE factor itself did
better than that in the same window (see §2).

**The random twin's timing** — the stored P4 seed-42 run was reproduced
with the frozen driver (`random_book(seed=42)`; book return reproduced
exactly, 90.11%) to recover its event log, which the numbers file does not
store:

- Twin EY tripped 2021-01-29 (leg +15.18% vs bench +26.19%), invested
  74 months, +65.50%.
- Twin ROE tripped **2021-10-29** (leg +48.92% vs bench +63.50%, gap
  14.58pp), invested **83 months**, +203.44%, monthly t 2.54.

So the twin's ROE decile got 57 more invested months than the real leg —
including the whole Feb 2017–Oct 2021 stretch. The gap is, first and
foremost, a time-in-market gap created by K4 tripping 4¾ years earlier on
the real leg than on the twin.

## 2. ROE — while invested: the factor was weakly positive, not dead

Decile analysis from the rebuilt panel (`qv_panel/data/panel_qv.parquet`,
ROE = `ttm_NetIncomeLoss / StockholdersEquity`, ranked within the
`QVPanel.universe()` pool each month, equal-weight next-month returns from
the on-disk Yahoo closes, exact month-end closes only). Cross-checked
against the frozen A2 trades file (`trades_a2_roe_rebuilt.csv`, long side,
equal-weight mean `net_ret` by entry month) — the two constructions agree
in shape; the A2 file is the closer mirror of the leg and is used for the
counterfactual.

**Full decade, 120 months (gross, equal-weight):**

| Series | Total | Monthly mean | Monthly t |
|---|---|---|---|
| ROE top decile (D10, panel calc) | +333.44% | +1.346% | 3.04 |
| ROE top decile (D10, A2 trades) | +290.41% | — | — |
| ROE bottom decile (D1) | +310.05% | +1.416% | 2.25 |
| Middle decile (D5) | +167.05% | +0.959% | 2.02 |
| Universe (EW mean) | +211.07% | +1.084% | 2.29 |
| D10 − universe spread | — | +0.262%/mo | 1.85 |

Two things stand out. First, the top decile beat the universe by ~80–120pp
over the decade — the factor was not dead. Second, the **bottom** decile
did just as well (+310% vs +333%): the sort barely distinguishes top from
bottom; both extremes beat the middle. The spread's t is 1.85, below the
2.0 bar — a weak factor, not an edge.

**Split at the trip:**

| Window | D10 | Universe | D10 − universe |
|---|---|---|---|
| 2015-01–2017-01 (leg invested, 25m) | +23.10% | +19.35% | +0.116%/mo |
| 2017-02–2024-12 (leg in cash, 95m) | +252.10% | +160.64% | +0.301%/mo |

The factor was *better* in the window the leg missed than in the window it
was invested. K4 fired at the start of the factor's best stretch.

**The no-K4 counterfactual (A2 trades, gross):** had the leg stayed
invested in the top decile for all 120 months it would have earned
+290.41% gross. The leg's own cost drag, measured in its invested window
(A2 +17.68% vs leg +11.29% over the same 25 cohorts = ~0.24pp/month),
brings that to roughly **+192% net** (labelled estimate: geometric monthly
mean 1.141% minus 0.243pp/month drag, compounded 120 months). The random
twin earned +203.44%. In other words: without K4, the real leg and the
random twin land in the same place. The governor, not the factor, is the
difference.

**Decomposing the 192.15pp gap (real +11.29% vs twin +203.44%):**

- ~**140pp is K4 timing.** The A2 top decile earned +139.91% in Feb
  2017–Oct 2021, the 57 months the twin had and the real leg missed.
- ~**21pp is factor-vs-lucky-random in the shared window.** Over Jan
  2015–Oct 2021 the real top decile earned +182.33% (A2) vs the twin's
  +203.44%. The twin also beat the universe (+150.26% over the same
  window) by ~53pp — it was a lucky random draw, the strongest of the
  five P4 seeds (5-seed median random book +49.60% < real +58.10%; this
  is the same seed-fragility the P7 V6 finding records).
- The rest is compounding interaction plus the leg's cost drag (~0.24pp/mo).

## 3. ROE — concentration: not the cause

From the A2 trades file, long side, 2014-12-31–2024-11-29:

- 14–32 names per month (median 19); 101 distinct tickers ever held.
- Monthly turnover 7.2% mean (names persist ~14 months on average).
- Per-name contribution to the decile's summed monthly returns: top name
  AAPL 5.3%, top 5 combined 22.4%; worst name PBI −3.17pp. No single-name
  dominance.
- HHI at rebalance (equal weight): 1/19 ≈ 0.053 at the median month.
- Sector mix cannot be checked: no sector field exists in the panel or
  the universe file (`universe_monthly_v4.csv` carries only
  month_end/ticker/status). Name-level, the decile is diversified; nothing
  here explains a 192pp gap.

## 4. ROE — costs: immaterial

Book-level QV execution cost is $1,179.30 on $1,240,238.99 gross notional
(3,388 fills; fees $620.12, engine-vs-assumption divergence $559.18) —
`cost_reconciliation` in the numbers file. Upper bound: if **all** of it
were ROE's, that is 3.37% of its $35,000 allocation against a 192.15pp
gap. By trade count (412 ROE long trades in its invested window vs 2,809
EY) ROE's rough share is ~$151. Costs are not the story; the measured
drag is ~0.24pp/month (§2).

## 5. ROE verdict (one line)

**K4/governor problem, primarily:** a permanent stand-down on a 1.12pp-
over-the-bar trailing gap put the leg in cash for 94 of 120 months,
forfeiting ~+140pp of factor return; the factor itself was weakly
positive (spread t 1.85), and concentration and costs are immaterial.

## 6. EY sketch — the only leg with evidence of signal

- Real EY +133.60% vs twin +65.50% over nearly the **same** window (real
  tripped Feb 2021, twin Jan 2021; invested 75 vs 74 months). A genuine
  same-window win of ~68pp — the cleanest leg-level evidence in the run.
- Invested monthly t 2.05 (ROE's was 0.74); A2 top-decile gross in the
  invested window +157.44% vs the leg's +133.60% (same ~0.24pp/mo drag).
- A2 top-decile gross over the full 120 months: +302.83%.
- Carried by: NVDA 14.33pp (9.2% of the decile's summed monthly returns),
  then LRCX, KLAC, ORLY, NFLX; top 5 combined 24.6%. NVDA is the largest
  single carrier but not a concentration story — 33–45 names/month
  (median 39), 205 distinct tickers, turnover 9.9%/mo, HHI ≈ 0.026.
- EY also tripped K4 (Feb 2021, gap 10.58pp) and sat in cash 45 months,
  missing the benchmark's +48.40% after its trip — but it had already
  banked +133.6%, so the governor cost it upside rather than the leg.
- **One-liner:** EY is the only leg that beat its random twin over the
  same window (+68pp, invested t 2.05) — real but modest signal, carried
  broadly with NVDA the largest single name.

## 7. VOL sketch — failed its null on the merits

- Monthly t 0.8053; bootstrap 95% CI of mean monthly return
  [−0.411%, +0.866%] includes zero — **fails** the cash/breakeven null
  (`vol_leg_null` in the numbers file). +26.51% over 89 invested months
  is a 0.27%/mo mean, statistically indistinguishable from zero.
- 248 entries of 360 possible; 112 skips — 91 "K3 governor latched",
  12 "R1 ban: max loss last expiry", 9 "no chain rows quoted on entry
  date" (counted from `vol_skips`).
- 5 max-loss hits in 248 settlements (2.0%); realised P&L $7,952.20.
- K3 is a one-way latch in practice: the sleeve's drawdown hit 32.28%
  (≥25% latches the governor), the last equity move was 2022-05-31, and
  the leg then sat in cash for 31 months — with no new entries the equity
  cannot recover, and the governor only releases below 15% drawdown, so
  it never releases. The first K3 skip is entry 2022-05-03; all 91 K3
  skips run from then to the end of the window.
- R1 cost $3,126.60 of P&L (ablation: realised $11,078.80 vs $7,952.20;
  entries 257 vs 248). Even with R1 off, the leg's t would still be
  ~1.0 — the governors made it worse, but the premium collection itself
  is noise.
- **One-liner:** VOL failed its cash/breakeven null on the merits (t 0.81,
  CI includes zero); K3 then froze it in cash for the last 31 months
  because a latched governor with no trading cannot recover.

## 8. What this implies for keeping legs

- **ROE — no standalone case, and unusable as built.** The factor's
  spread (t 1.85) is below the bar, and the leg as designed is a governor
  casualty: any re-run keeps K4 as frozen, and K4 as frozen kills the leg
  on a one-year trailing dip with no way back. Keeping ROE means changing
  the governor (a re-entry rule), not the factor — and that is a design
  decision, not a finding of this diagnosis.
- **EY — the only keepable candidate.** Same-window twin beat (+68pp),
  invested t 2.05, broad carry. It still needs the benchmark/governor
  fix before any re-run, and its full-window edge against the
  (survivorship-tilted) benchmark is thin — but it is the only leg with
  evidence of signal rather than evidence of absence.
- **VOL — not worth keeping as a return leg on this evidence.** t 0.81
  with a CI spanning zero; even the R1 ablation does not rescue it. Its
  only possible role would be diversification, and the contributor bar
  (P6) already rejected it.

## 9. What would settle this

- A re-run under a new pre-registration with a fixed benchmark
  (point-in-time universe or a published EW index) and a K4 that can
  release — that is the decision the diagnostics already point to, and it
  needs the user's call; this diagnosis does not run it.
- The ROE factor's spread t 1.85 cannot be settled from this window: it
  needs a fresh, out-of-sample window, which does not exist yet for
  2015–2024 data.
- Note for the record: both K4 trips in this run were triggered by
  trailing the survivorship-tilted benchmark (F-2A-1) — the benchmark's
  trailing 12m readings (+27.49% in Jan 2017, +46.70% in Feb 2021) are
  themselves inflated, so K4 as frozen trips more often than it would
  against a true index.

## Sources

- `paper_engine/phase2a_replay_numbers.json` — `leg_equities`,
  `benchmark_monthly`, `events`, `k4_stood_down`, `leg_stats`,
  `vol_leg_null`, `cost_reconciliation`, `vol_skips`, `p4_random`,
  `r1_ablation`.
- `paper_engine/phase2a_replay_report.md` — counted run + diagnostics.
- `paper_engine/replay_driver.py` — `_check_k4` (lines ~403–437),
  `_rebalance_qv` stand-down early return (line ~297).
- `paper_engine/run_phase2a_diagnostics.py` — P4 seed conventions;
  seed-42 reproduction via `random_book(hist, qv, base, 42)`.
- `arsenal/qv_panel/data/panel_qv.parquet` + `trades_a2_roe_rebuilt.csv`
  + `trades_a2_ey_rebuilt.csv` — decile and concentration analysis.
  Decile table saved at `/tmp/roe_diag_deciles.csv` (scratch).
- `paper_engine/options_sleeve.py` — K3 latch at 25% DD, release below
  15% (`K3_PAUSE_PCT`, `K3_RESUME_PCT`).
