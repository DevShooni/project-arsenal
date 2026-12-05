# Test #89 — Two-sleeve portfolio: MOP trend (A2 construction) + defined-risk put-write (#84 construction), one book: PRE-REGISTRATION

**Status: PRE-REGISTERED 2026-11-30, frozen before any signal is computed.**
Run once, no tuning, no filter changes after seeing numbers. If any
parameter is unimplementable as written, STOP and report — do not
substitute. Deviations, if any, are recorded in §10 BEFORE running.

## Guardrail question

If this comes back positive, it rules out that standalone failure means
portfolio failure — the legs were never meant to run alone. If it comes
back negative, it rules out the rescue hypothesis: the two
best-verified premiums in the arsenal cannot save each other, and the
portfolio idea does not fix what the standalone bar caught.

## The question

95 tests, zero admitted. The gate stopped being the binding constraint
a while ago — we have had 8/9s and a 9/9. What kills tests now is the
placebo and beats-random: invented rules turn out to be market direction
or the sizing stack doing the work. The only things with real t-stats
are premiums documented before we touched them:

- Control A2 (MOP 12-month trend, hold-until-flip, Hurst costs,
  1985–2009): **+172.29%, t = 6.2743, 1,170 trades, DD −8.46%, 8/9** —
  fails only literal C10 (episode 0.3080); (b)/(c) pass their bars and
  sit below the block-shuffle anchor median. Caveat, carried forward:
  commodities carry 62.85% of the P&L (vs the 50% §5 bar).
- Test #84 (defined-risk put-write, vertical put spreads, SPY+QQQ+IWM,
  2015–2024): **+73.23%, t = 2.1978, 282 trades, DD −50.63%, 6/9** —
  fails beats-random (+73.23% vs random +74.35%), DD, and episode
  (59.45%; largest episode 2022-05-03, 6 trades, −$13,061.60).
  First vol significance pass (t ≥ 2.0).

This test runs those two verified premiums together as sleeves in one
$10k book on the common window 2015–2024. It is the first portfolio
test in the arsenal, and the first test of the contributor bar (§7).
It is NOT a re-score of A2's 1985–2009 window and NOT a re-run of #84:
A2's construction runs on the fresh window 2015–2024, and #84's
construction runs inside a portfolio at the density its $5k half
supports (Deviation D-1, §10).

## Priors (stated before running)

- The trend premium was real in the paper window (A2 t = 6.27, timing
  +221pp over shuffle) and weak in Control B's window (2010–2026,
  t = 0.0068, §5.3 VOID). The 2015–2024 window is a fresh draw: no
  directional prior on the trend sleeve's t here.
- The vol premium bleeds premium every month (long leg) and caps the
  tail; #84's t = 2.20 says the net of those two clears significance
  on its own window. In a portfolio at 1/6 size (§10), its % economics
  are identical to #84's — no directional prior beyond #84's.
- The combined book's prior is genuinely mixed: diversification should
  cut the drawdown (the two sleeves' worst months differ — trend's
  worst is trend-following's, vol's is 2022-05/06), but the trend
  sleeve's commodity concentration (62.85% in A2) and the vol sleeve's
  episode concentration (59.45% in #84) may both survive pooling.

## §1 Universe, window, capital

- Capital **$10,000**, split 50/50: sleeve T $5,000, sleeve V $5,000.
  Each sleeve is sized per its own rules on its half (§2, §3).
- Common window **2015-01-01 → 2024-12-31** for BOTH sleeves.
  No fitted parameters anywhere, so the whole window is the test
  window. No history/OOS split for the book (the 9 blocks in §5 are
  the Protocol W block structure, not a fit/validation split).
- Trend warm-up: the futures panel is loaded from 2013-01-01 so the
  trailing-252d signal and 63d vol have full history before the first
  trade. Warm-up 2013–2014 is used for signal/sizing only — **no
  trades before 2015-01-01**, and no warm-up P&L enters any result.
- Vol sleeve: entries per #84's calendar, first entry 2015-01-02
  (first trading day the next monthly expiry is ≤ 45 DTE), last
  expiry 2024-12-20. No warm-up needed (selection is per-entry, from
  the options snapshot that day).

## §2 Sleeve T — trend, A2 construction verbatim

Replicate Control A2 (hold-until-flip) exactly; reuse
`control_a/run_control_a.py`'s engine functions where possible
(`load_window`, `compute_signals`, `trend_targets`, `simulate`,
`judge` helpers), adapted only for the window and the $5k capital.

- Universe: the 49 mapped instruments from Control A
  (`control_a/data/data_verification.json`, mapping table). All 49
  entered the panel by ~2006, so all 49 qualify from 2015-01-01.
  Minimum ≥ 40 all classes: expected PASS (49) — verified in the data
  verification log before any signal.
- Signal: trailing **252-trading-day raw-close return sign at
  month-end**, monthly rebalance on the first trading day.
  Hold-until-flip (A2): a position closes only when its signal flips.
- Sizing (no performance-based sizing anywhere): inverse-63d-vol per
  market, **10% annualised vol target**, scalar clamped [0.25, 2.0],
  single-market cap 10% of sleeve capital, **gross cap 150% of sleeve
  capital ($7,500) ENFORCED in code** (as in A2, which bound at 272/272
  rebalances). Drawdown stand-down, driven by the SLEEVE's own equity
  curve: halve positions at −10% (back to full above −5%), cash for 20
  calendar days at −15% (latched on NEW crossings only). The factor
  scales daily P&L, not ledger notionals (as in A2).
- Costs: Hurst/Ooi/Pedersen (2017) Exhibit B1 schedule from the
  package's cost panel (one-way, round-trip = 2×). For 2015–2024 the
  post-2003 tier applies to every trade: equities 6 bp / bonds 1 bp /
  FX 3 bp / commodities 10 bp, charged on notional turned over.
  A2 pays on net weight change only (hold-until-flip).
- Window-end: positions open at 2024-12-31 are force-closed on the
  last trading day; the force-close P&L is included in the pooled
  return but EXCLUDED from the binding (b)/(c) computation (ruler
  §2, F-13) and reported with-window-end as a diagnostic.
- Data: `trendfollowing` 1.4.0 back-adjusted continuous futures,
  loaded via `trendfollowing.universe.load_data()` under
  `~/workspace/.tf-venv/bin/python` (the package is installed there;
  it is NOT in the system python).

## §3 Sleeve V — vol, #84 construction verbatim (except D-1)

Replicate test #84 exactly; reuse
`volatility/short_strangle/put_write_defined_risk.py`'s calendar,
validation and selection code where possible.

- Universe: SPY, QQQ, IWM. Window 2015-01-02 → 2024-12-31.
- ENTRY: first trading day the NEXT monthly (third-Friday) expiry is
  ≤ 45 DTE — identical calendar construction to #84 / strangle v2 /
  #73. Holiday rule: third Friday a market holiday (2019-04-19,
  2022-04-15) → preceding Thursday per OCC rule.
- SELECTION: short leg = nearest 30-delta put (delta −0.35 to −0.25)
  by dataset delta; long leg = nearest 10-delta put (delta −0.15 to
  −0.05) by dataset delta, same expiry, strike strictly below the
  short strike. Filters bid > 0, ask > bid, IV ≤ 1.0 on BOTH legs.
  If no qualifying pair exists on an entry date, SKIP that month and
  record the skip — do not substitute another delta or width.
- FILLS: sell the short leg at the bid, buy the long leg at the ask
  (4 PM EOD snapshot). Hold to expiry. Payoff at expiry vs the
  underlying close: short payoff max(0, K_short − S), long payoff
  max(0, K_long − S); net payoff = short − long. Net credit =
  (bid_short − ask_long) × 100.
- P&L per spread: net = net credit − net payoff − commissions.
  Commissions $0.65/leg, 2 legs, entry + exit = **$2.60 per spread
  per trade** (pre-registered per #84).
- SIZING: see Deviation D-1 (§10). The spread's max loss (strike
  width minus net credit, × 100) is the risk unit and is recorded per
  trade.
- Cash settlement at intrinsic assumed; early-assignment / pin risk
  unmodelled (same limitation as #84, stated not hidden).
- DATA: `research/options_data/` (GitHub mirror
  anahatsingh-ui/options-dataset-hist): SPY/QQQ/IWM yearly Parquet
  2015–2024 + underlying prices. Mandatory filters bid > 0, ask > bid,
  IV ≤ 1.0. Parquet is read with DuckDB (`duckdb` must be installed
  into the .tf-venv before the data verification log; pyarrow is
  unusable on this VM — if DuckDB cannot be installed, BLOCK, do not
  substitute a reader that changes the data).
- CALENDAR ASSERTION (before any trading numbers): entry set must be
  120 (entry, expiry) pairs per underlying, identical across the three
  underlyings, and identical to #84's pairs. If not, STOP and report.

## §4 Capital split and the combined gross cap

- Sleeve T: $5,000. Sleeve V: $5,000. The book is the sum of the two
  sleeve equity curves; the book return is on $10,000.
- **Gross, sleeve V:** worst-case spread loss. For an open (fractional)
  spread, gross = max loss × size fraction = (strike width − net
  credit) × 100 × (1/6). At most 6 fractional spreads are open at
  once (two monthly vintages × three underlyings); typical worst-case
  per spread is ~$500–2,000, so the vol sleeve's gross runs ~$500–
  $2,000 — small against the combined cap. (§5.4 of the task brief:
  this definition is what makes the combined cap enforceable.)
- **Combined gross cap 150% of $10,000 = $15,000, ENFORCED at every
  monthly rebalance.** Enforcement order, frozen: vol positions are
  fixed by the calendar (entered per §3, held to expiry — they cannot
  be scaled at rebalance); the trend sleeve's targets are scaled down
  pro-rata if trend gross + vol open worst-case would exceed $15,000.
  The trend sleeve's own $7,500 cap (§2) applies first. Report the
  realised max combined gross and the number of rebalances where the
  combined cap bound.
- No cross-sleeve leverage: neither sleeve borrows the other's capital.

## §5 Monthly alignment, book equity, blocks

- The book's equity curve is DAILY: the sum of the two sleeve equity
  curves on $10,000. Sleeve T is marked daily (futures returns).
  Sleeve V is marked at intrinsic (as in #84): a spread's P&L is
  recognised at expiry (credit − payoff − commissions); intra-month
  the open spread contributes its worst-case loss to the gross (§4)
  but no P&L to the equity curve. The book's max drawdown is computed
  on this daily curve — it is a LOWER BOUND on the true
  mark-to-market drawdown for the vol sleeve, the same caveat as #84,
  stated not hidden.
- Monthly P&L = calendar-month change in book equity. The 120 months
  2015-01 → 2024-12 are the book's return series.
- Protocol W blocks (9), chronological, by calendar month:
  sizes [14, 14, 14, 13, 13, 13, 13, 13, 13] = 120 months.
  B1 2015-01→2016-02, B2 2016-03→2017-04, B3 2017-05→2018-06,
  B4 2018-07→2019-07, B5 2019-08→2020-08, B6 2020-09→2021-09,
  B7 2021-10→2022-10, B8 2022-11→2023-11, B9 2023-12→2024-12.
  A block is positive if its net P&L > 0. Check 8 needs ≥ 5/9.
- Per-trade records: EVERY trade (both sleeves) records net $ and
  net % = net $ / $10,000 (common denominator — the book's capital),
  gross $, entry/exit dates, sleeve tag. The pooled per-trade series
  is the basis of check 9 (t-stat) and the bootstrap CI. (The t-stat
  is invariant to the choice of common denominator, since mean and sd
  scale together; $10,000 is the book's capital, so the sum of
  per-trade net % equals the book's total return.)
- Expected pooled trade count: ~500 trend trades (A2 ran 1,170 over
  ~23 OOS years) + 360 fractional spread trades (120 months × 3
  underlyings) ≈ 800–900. Well above the 150-trade power line (§6),
  so a fail is NULL, not INCONCLUSIVE.

## §6 Judging — the combined book: Protocol W + Ruler v2 exactly

`design/ruler_v2.md` (with the 2026-11-29 C10 revision) governs.
Literal C10 is a reported diagnostic only; the binding concentration
check is HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex
window-end, with the §2.2 denominator guard and §2.3
marginal-exceedance adjudication. Portfolio adaptations, frozen here
(the ruler is written for single-strategy tests; these are the minimal
adaptations to a two-sleeve book, stated before any numbers):

| # | Check | Portfolio definition (frozen) |
|---|-------|-------------------------------|
| 1 | Pooled return > 0% | Book return on $10,000 over 2015–2024 > 0% |
| 2 | Beats random | Real book return > combined random, seed 42 matched; 5-seed median also reported. Combined random = random trend sleeve (independent fair coin per market per month, position set to the coin each month, through the identical sizing stack, caps and stand-down) + random vol sleeve (#84's random-delta spreads verbatim: short ~ U(−0.50, −0.10), long ~ U(−0.20, −0.02), same entry/expiry pairs, 1/6 scaling), same 50/50 split. One seed drives both sleeves' randomness in a run. Seeds: 42 binding; 1–5 for the median |
| 3 | Beats benchmark | NON-BINDING. Report two lines: vs cash 0% (the vol sleeve's benchmark) and vs equal-weight buy-and-hold of the trend panel (the A2 bench, excess returns). Neither fails the book |
| 4 | Avg gross/trade > cost | Per-sleeve, both must pass: trend — avg gross % per trade on position notional > trade-weighted mean round-trip Hurst cost (A2's check 4); vol — avg net $/trade > 0 (spread + commissions inside net, #84's W4 adaptation) |
| 5 | ≥ 30 pooled trades | Pooled trade list (both sleeves) ≥ 30 |
| 6 | Max drawdown ≤ 15% | On the daily book equity curve (§5); intrinsic-marking lower-bound caveat applies to the vol sleeve |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40%, all computed on the POOLED trade list (both sleeves), ex window-end forced closes; denominator guard §2.2 ($500 on $10,000); marginal-exceedance adjudication §2.3 (≤ 5pp over the bar within the guarded §5.4 anchor ≤ p95 does not fail; > 5pp fails regardless). Literal C10 (largest episode share, maximal simultaneously-open sets across BOTH sleeves) reported as a diagnostic with its per-sleeve breakdown |
| 8 | Blocks ≥ 5/9 | §5 block structure; block positive iff net P&L > 0 |
| 9 | Significance | **t ≥ 2.0 on the mean per-trade NET return, binding and primary.** t = mean / (sd / √n) on the pooled per-trade net % series (net $ / $10,000), sample sd (ddof=1), n = pooled trades. Bootstrap 95% CI on the mean per-trade net return (10,000 resamples, seed 42) reported alongside, not binding |

- Power rule (ruler §5): ≥ 150 pooled trades → powered, fail = NULL;
  < 150 → INCONCLUSIVE. Expected ~800–900 trades: a fail is NULL.
- Fragility F over V1–V6 (ruler §4, V4 tightened: HHI ≤ 0.06,
  month ≤ 20%, quarter ≤ 32%). Portfolio adaptations, frozen:
  V1 cost stress — trend costs at flat 0.30% one-way on notional
  turned over (replacing Hurst) AND vol commissions at $30 per
  full-spread-equivalent ($5.00 per 1/6 fractional spread);
  V2 half costs — trend Hurst halved AND vol commissions $1.30 per
  full spread ($0.22 per fractional spread); V3 DD limit 25%;
  V4 tighter concentration (above); V5 6 blocks (≥ 4/6 positive,
  the 120 months re-bucketed into 6 × 20 months); V6 random median
  of seeds {42, 7, 123} (check 2 vs the median random, not seed 42).
  F = number of variations that flip the verdict. A robust pass needs
  base pass AND F = 0. A pass with F > 0 is fragile and earns
  second-window validation (Protocol L), not admission.
- §5 temporal bars (ruler/design): months with trades ≥ 24; top-3
  months combined share reported; largest asset-class share ≤ 50%
  reported (asset classes = the trend sleeve's four classes +
  "options" as a fifth class for the vol sleeve's P&L). The
  asset-class bar is reported per the A2 caveat (A2 failed it at
  62.85% commodities) — it is a §5 bar, and a fail on it is read
  under §5.3 below, not silently dropped.
- Reading the result (§5.3 of `design/positive_control.md`,
  adapted — this is a test, not a control, so there is no control
  VOID; the verdict is per ruler §6):
  - Fail on return or t → the portfolio hypothesis shows no edge in
    this window; the book is NULL. The premise "the two premiums
    combine into a passing book" fails.
  - Fail on literal C10 alone, all other binding checks pass, AND
    (b)/(c) pass against the §5.4 anchor → the concentration reading
    goes to review per ruler §2.3; no verdict change, no re-score.
  - Fail on (b)/(c) against the anchor → the clustering failure is
    REAL; the gate is doing its job.
  - Fail on DD/blocks AND on concentration together → compound
    failure, read the two dimensions independently.
  - Pass → earns Protocol L second-window validation. NOT paper.
    The paper bar (pass under ≥ 2 protocols + second-window
    validation) sits above this test and is unchanged.

## §7 Judging — the sleeves: the contributor bar (DRAFTED HERE, FIRST USE)

The contributor track is a separate, distinctly-labelled admission
track, decided in the project record (2026-11-29): standalone
profitability stays the primary bar; a sleeve that fails standalone
but passes the contribution bar may be deployed ONLY as part of a
portfolio via the conductor, never alone. This test is the first
concrete case, which is the user's condition for drafting the bar.
The standalone bar is NOT loosened by anything in this section.

Definitions, frozen before any signal. Monthly return series (in % of
the $10,000 book): r_T(t) = sleeve T's $ P&L in month t / $10,000,
r_V(t) = sleeve V's $ P&L in month t / $10,000, r_B(t) = r_T(t) +
r_V(t). Per-trade series: every trade's net $ (sleeve-tagged).

1. **Correlation recorded BEFORE the combined return is computed.**
   For each sleeve, compute the Pearson correlation between the
   sleeve's monthly return series and the book's monthly return
   series, and record it in the results file before the combined
   gate verdict is computed. (The correlation is a reporting
   requirement, not a pass/fail threshold — it states how much of
   the book's movement rides on that sleeve.)
2. **Sign-flip bootstrap (the pass test).** For sleeve S, generate
   1,000 sign-flip versions of the book: for each of S's trades
   independently, multiply its net $ by +1/−1 with p = 0.5 (seed 42);
   the other sleeve's trades are unchanged; recompute the pooled
   per-trade net % series and the book's t-stat (check 9's statistic)
   for each flipped book. Sleeve S **PASSES the contributor bar iff
   the real book t-stat exceeds the 95th percentile of the 1,000
   flipped book t-stats.** Rationale: flipping destroys the sleeve's
   signal while preserving its magnitude distribution; if the sleeve
   adds real edge, the real t sits above the flipped distribution.
   If the sleeve is noise, the real t sits inside it.
3. **Leave-one-out diagnostic (reported, not binding).** For each
   sleeve, report the book WITHOUT that sleeve: its return, t-stat,
   DD and gate score. This states what the sleeve contributes in
   levels, alongside the flip test's statement in significance.
4. **Label.** A sleeve passing the contributor bar is recorded as
   "CONTRIBUTOR — portfolio-only, never alone". A sleeve failing it
   is recorded as "NOT A CONTRIBUTOR". The contributor verdict is
   per-sleeve and independent of the combined book's gate verdict:
   a sleeve can pass the contributor bar even if the combined book
   fails the gate, and vice versa. Passing the contributor bar earns
   NOTHING on its own — no paper, no admission; it only licenses
   deployment inside a portfolio whose combined book has passed.

## §8 Placebos and anchors

- **Timing placebo (diagnostic, reported, does NOT override the gate
  verdict).** Single-month shuffle of the book's monthly P&L series
  (200 shuffles, seed 42): permute the 120 monthly book returns,
  recompute the pooled return for each shuffle, report the median
  and p5/p95. If the real book return sits BELOW the shuffle median,
  flag "timing adds nothing" in the interpretation. Pre-registered:
  this does not void the test and does not change the verdict —
  the verdict is the gate verdict (§6). (Contrast #86, whose own
  design carried a §6.3 void rule; this design deliberately does
  not — the gate is the judge here.)
- **§5.4 block-shuffle anchor (for (b)/(c) adjudication ONLY, ruler
  §2.3).** If (b) or (c) exceeds its fixed bar, run the anchor: shuffle
  the book's monthly P&L in 12-month blocks (200 shuffles, seed 42),
  recompute the (b)/(c) shares for each shuffled book, apply the
  denominator guard to the anchor shares (exclude shuffles with
  |pooled| < $500), report the guarded median and p95. 24-month
  block sensitivity (same, 24-month blocks). The anchor is run ONLY
  to adjudicate an exceedance, not for every test.
- **Per-sleeve randoms (reported).** Trend random (seed 42, 5-seed
  median) and vol random (seed 42, 5-seed median) as defined in §6
  check 2, reported per sleeve alongside the combined random.

## §9 Decision log

- 2026-11-30 — Test #89 spawned by the user's tap ("draft and then
  run?") on Moose's portfolio-direction recommendation. Coordinator
  (subagent) owns design freeze → one run → report; parent owns the
  landing (index row, frontier, user report).
- 2026-11-30 — Sleeves locked: A2 construction verbatim
  (hold-until-flip, Hurst costs) + #84 construction verbatim
  (vertical put spreads, #73 calendar). No fitted parameters.
- 2026-11-30 — Capital $10k, 50/50 split ($5k/$5k), combined gross
  cap 150% ($15,000) enforced at rebalance; vol gross = worst-case
  spread loss (§4). Decided in the task brief; the enforcement order
  (vol fixed by calendar, trend scaled) settled in the design.
- 2026-11-30 — Common window 2015–2024 for both sleeves; trend
  warm-up 2013–2014 for signal/sizing only, no trades, no P&L.
- 2026-11-30 — Deviation D-1 (§10): vol sleeve trades 1/6 of #84's
  monthly spread position (1/6 spread per underlying per month).
  Recorded BEFORE any signal, with the full math and the rejected
  alternative (literal 1 spread → sleeve ruin in the 2022-05
  episode). The parent is flagged to review D-1 at landing.
- 2026-11-30 — Monthly alignment settled (§5): daily book equity,
  vol P&L recognised at expiry (intrinsic marking, lower-bound DD
  caveat as in #84); blocks [14,14,14,13,13,13,13,13,13].
- 2026-11-30 — Judging locked (§6): Protocol W + Ruler v2 exactly,
  with the frozen portfolio adaptations for checks 2/3/4 and the
  fragility variations. Timing placebo is a diagnostic only — no
  void rule in this design.
- 2026-11-30 — Contributor bar drafted (§7): correlation recorded
  before the combined return; trade-level sign-flip bootstrap, 1,000
  flips, seed 42; pass iff real book t > p95 of flipped.
  Portfolio-only label; earns nothing on its own.
- 2026-11-30 — Paper path locked: a pass earns Protocol L
  second-window validation. Paper trading only after that (pass under
  ≥ 2 protocols + second window). Nothing here earns paper by itself.

## §10 Deviations

- **D-1 — vol sleeve sizing (density-preserving), RECORDED BEFORE
  ANY SIGNAL.** #84's sizing rule is "1 spread per $10k capital per
  underlying", and #84 ran each underlying on its own $10k book
  (pooled capital $30k, 3 spreads/month). This test's vol sleeve has
  $5k. The literal reading — 1 spread per underlying per month on
  $5k — runs the sleeve at 6× #84's spreads-per-dollar density, and
  is rejected on the numbers: #84's largest episode (2022-05-03, 6
  trades open, −$13,061.60 on $30k) would be −261% of the $5k sleeve,
  and the pooled drawdown (−50.63% on $30k, 2022-06-16) would be
  −304% — the sleeve is ruined by a sizing artifact, and the
  guardrail question becomes unanswerable. The faithful economic
  replication preserves #84's density exactly: the vol sleeve trades
  **1/6 of #84's monthly spread position — 1/6 spread per underlying
  per month** (360 fractional spread trades over the window). Its %
  economics are then identical to #84's: same % returns, same % DD,
  same t-stat (scale-invariant), Mar-2020 and 2022-05 losses at the
  same % of sleeve capital. Fractional spreads are legitimate in a
  backtest (the trend sleeve already trades fractional futures
  positions). The calendar, selection, fills and commissions are
  verbatim #84; only the position size is scaled, and the scale
  factor (1/6 = $5k / $30k) is fixed by the capital split, not
  chosen after seeing numbers. The combined book's t-stat counts
  each fractional spread as one trade (its net % is 1/6 of a full
  spread's), which is economically honest — smaller positions
  contribute less per trade.
- (Further deviations, if any, must be added here by the run agent
  BEFORE running, or the test BLOCKS. No silent adjustments.)
- **D-2 — placebo/anchor implementation (RECORDED AFTER THE RUN BY
  THE COORDINATOR; decided and implemented by the run agent BEFORE
  any judging, and documented in the engine header, PROGRESS.md, the
  report and numbers.json at run time — but not in this §10 until
  after the run, which is a record-keeping miss, not a design change).**
  The design's §8 wording ("permute the 120 monthly book returns")
  was implemented with the control design's established machinery:
  shuffle the trend sleeve's monthly 252d-return signals and re-run
  the engine with the vol sleeve fixed, for both the single-month
  timing placebo and the §5.4 block-shuffle anchor. Reason: a literal
  permutation of additive monthly $ P&L is order-invariant
  (sum commutative) and degenerate — every shuffle returns the
  identical pooled total — and the anchor's denominator guard
  ("exclude shuffles with |pooled| < $500") only makes sense under
  re-simulation. Verdict impact: NONE. The timing placebo is
  diagnostic-only by design (§8 — no void rule), and the anchor
  cannot adjudicate this run because both (b)/(c) exceedances
  (+10.49pp, +15.91pp) are > 5pp and fail per §2.3 regardless of the
  anchor. Recorded here so the frozen design states what actually
  ran; the pre-registered §8 wording stands as written for the
  record, and any future portfolio test should fix the wording
  before running rather than re-implementing it mid-run.

## §11 Files and run procedure

- Data verification log (`portfolio_test89/data_verification_log.md`)
  is written BEFORE any signal is computed: trend panel (49/49
  mapped, all in-panel from 2015-01-01, Hurst cost panel present,
  warm-up 2013–2014 available); options data (SPY/QQQ/IWM Parquet
  2015–2024 + underlying prices present, filters validated,
  calendar assertion 120 pairs/underlying identical to #84's);
  environment (`~/workspace/.tf-venv/bin/python` with
  trendfollowing 1.4.0; DuckDB installed into the venv).
- Engine: `portfolio_test89/run_portfolio_test89.py`, reusing
  `control_a/run_control_a.py` (trend sleeve) and
  `volatility/short_strangle/put_write_defined_risk.py` (vol sleeve)
  where possible. Run ONCE. No tuning after seeing numbers.
- Outputs (mirroring `factor_breadth/`): `portfolio_test89/`
  `results/report.md`, `results/numbers.json`, trade CSVs
  (combined pooled list + per-sleeve lists),
  `data_verification_log.md`, engine script, `PROGRESS.md`.
- ARSENAL.md entry appended as Test #89. The index row and findings
  are the parent's job at landing — the run agent does NOT touch
  `tests_index.json` / `findings.json`, and does NOT touch the
  dashboard Space.
