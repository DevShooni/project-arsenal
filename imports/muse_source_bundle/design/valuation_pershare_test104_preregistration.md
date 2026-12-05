# Test #104 — Valuation family via per-share features (earnings yield): supervised ML ranker, stocks at breadth

**Status: FROZEN 2026-12-01. No signal computed under this design.**
**Pre-registration for test #104 of Project: Arsenal.**
**Parent documents:** `arsenal/research/complexity_question.md` (§3 candidate 1, §4 — the ML
candidate; #102 is now 0-for-1), `arsenal/ml_fundamentals_test102/results/report.md` and
`arsenal/design/ml_fundamentals_test102_preregistration.md` (#102 in full, deviations D-1–D-4),
`arsenal/research/ml_fundamentals_probe.md` (tag table), `arsenal/lessons_learned_tests_1_100.md`
(Lessons 4 and 7), `arsenal/design/ruler_v2.md`, `arsenal/design/ruler_c10_review.md`
(revised C10 in force).

## §0 Guardrail — what a positive would rule out

"If this comes back positive, it rules out that valuation features carry no edge beyond the
other fundamental families tested in #102 — the model exploits valuation ranking on data
#102 never used, and it beats its own random twin and the hand-built value sort through the
identical stack."

**Honest headwinds, stated before running:** #88 tested hand-built value at breadth (B/M leg)
and failed NULL — so the claim does NOT rest on "value works"; it rests on (a) a different
value measure (earnings yield from per-share EPS, not book/market — B/M needs shares and is
unavailable under the D-4 ban), plus (b) ML exploiting nonlinear interactions of valuation
features no hand rule can express. The design isolates what ML adds over the hand-built
value sort with the A2 ablation (§9.3) and over chance with the A1 random ablation (§9.2) —
the A1 ablation is the deciding check (Lesson 7). **#102's own result is a headwind too:**
its GBM (+2.93%, t −0.01) was beaten decisively by a single-factor hand rule on the same
stack, and its random twin was nearly as good — so the burden on this test is the same:
beat random AND beat the hand-built sort, on a feature family #102 never touched.

**Why this is a new test, not a rescue of #102:** different feature family — valuation was
never tested (cut under D-4, not failed), pre-registered before any signal on these features,
on a different core universe flag (EPS availability, not #102's core features). The ONLY
deliberate differences from #102 are the feature family and the core flag; the model,
hyperparameters, window, costs, judging, placebo, and fragility are identical to #102's,
so a different outcome is attributable to the feature family, not to a changed stack.

**What this test is not:** not a rescue of any withdrawn result; not a variation on a closed
lens; not a long-only claim (#102's long leg ranked well and its short leg failed — this test
is dollar-neutral decile long/short as pre-registered, same as #102; no long-only variant is
claimed or run).

## §1 Data sources (all free, no key, verified from this VM)

Same sources as #102 §1, unchanged: EDGAR XBRL companyfacts (`data.sec.gov/api/xbrl/companyfacts/CIK….json`),
EDGAR submissions (+ sub-files), SEC `company_tickers.json`, Wikipedia S&P 500 changes table +
current constituents list, Yahoo chart API (`/v8/finance/chart`) daily raw closes + volumes,
SPY as market proxy. **Environment:** the #102 venv (`ml_fundamentals_test102/.venv`) —
Python 3.12.3, scikit-learn 1.9.1, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, requests 2.34.2,
pyarrow 26.0.1. Model: `sklearn.ensemble.HistGradientBoostingRegressor`. No other ML library.
User-Agent for EDGAR: `Project Arsenal devmoose@muse.ai`, ≤10 req/s, 0.2 s sleep between calls.
**The #102 on-disk data are reused, not re-fetched:** EDGAR facts (814/820 CIKs, 2.95 GiB),
Yahoo prices (655 CSVs), S&P 500 roster reconstruction, ticker→CIK map — all verified by #102
Stage D and re-verified for the EPS/DPS tags in the design-phase verification below (§11).
No new EDGAR fetch is needed unless the run agent finds a file corrupt or missing.

## §2 Universe — formed per date, survivorship-aware (same as #102 §2, core flag changed)

- **Base:** S&P 500 constituents at each formation date, reconstructed by walking back from
  the current constituents list using the Wikipedia changes table (additions / removals with
  effective dates), exactly as #100/#102. Re-verified in the data verification log (§11)
  before any signal: spot-check 5 known changes against Wikipedia and #100's `events.csv`.
  Known lineage gaps from #102 carry over unchanged (FB→META rename has no Wikipedia row;
  CBS→VIAC→PARA lineage absent; PARA never enters the roster) — the roster is NOT patched.
- **Filters at each formation date** (all stated pre-signal; a name failing any filter is
  excluded that month and the exclusion is counted in the verification log):
  1. CIK mapped (same fallback chain as #102 §2 item 1; unmappable names excluded that month,
     counted as `excluded_no_cik` — residual survivorship bias quantified per year in the log).
  2. At least one filed 10-K/10-Q with availability date (§4) ≤ formation date.
  3. Yahoo price history ≥ 13 months through the prior trading day.
- **No market-cap filter (D-4 ban, absolute):** share counts are not used anywhere in this
  test — no share counts, no market-cap ratios, no fourth cleaning round. If a feature needs
  shares, it is cut, not cleaned. S&P 500 membership is the size/liquidity screen.
- **Core flag (§5.3):** TTM diluted EPS and TTM basic EPS both available point-in-time
  (§4). Names failing the core flag are excluded that month (`excluded_missing_core`).
- **Expected size:** ~416 names per formation month (design-phase verification: joint
  diluted+basic TTM coverage 59,012 / 63,712 = 92.62% of the 448.7-name/month eligible pool
  over the 142 OOS formation months). If any OOS month realises <300 names, it is recorded
  in the log; the design does not change.
- **No other selection.** Nothing is selected on returns, on any price, or on any feature
  value. The probe's today-roster selection is NOT used (survivorship-biased by construction
  — fine for a probe, forbidden for the test).

## §3 Tag mapping — frozen table (EPS/DPS only; shares banned)

| Quantity | Tag(s) | Note |
|---|---|---|
| Earnings per share, diluted | `EarningsPerShareDiluted` (unit `USD/shares`) | Flow, TTM (§4). Design-phase verification (§11): present in 822/831 facts files; 808/822 tickers with ≥1 raw point; 778 tickers with ≥1 TTM month. |
| Earnings per share, basic | `EarningsPerShareBasic` (unit `USD/shares`) | Flow, TTM (§4). Present in 821/831 files; 807 tickers with ≥1 raw point; 778 with ≥1 TTM month. |
| Dividends per share, declared | `CommonStockDividendsPerShareDeclared` | **CUT (§3.1) — coverage 49.76% of the OOS pool; thin. Not used.** |
| Dividends per share, cash paid | `CommonStockDividendsPerShareCashPaid` | **CUT (§3.1) — coverage 21.86% of the OOS pool; thin. Not used.** |
| Shares outstanding (any tag) | — | **BANNED under D-4. No share tag is read, no market-cap ratio is computed, no fourth cleaning round is attempted.** |

**Extraction rule (frozen, identical to #102's `extract_entries`):** per (name, tag, fiscal
period), latest filed wins, tie latest fiscal period end. 10-K/10-Q only. **Dual-duration
note (verified in design phase, §11):** a 10-Q filing carries BOTH a YTD value and a
standalone-quarter value for EPS/DPS under the same (fy, fp), filed date, and period end
(e.g. AAPL FY2023 Q2 diluted EPS: YTD 3.62 and quarterly 1.52 in the same filing). The
#102 extraction keeps the first entry in file order on the tie — the design-phase check
compared this against an explicit earliest-start (YTD) pick on a sampled 1,757 (name, tag,
period) cells and found **1,757/1,757 agreement**, so the frozen extraction picks the YTD
value. The run agent MUST use #102's `extract_entries` verbatim for EPS/DPS (same code,
same tie behaviour) and MUST NOT re-derive the YTD pick by another rule — the verification
above is the evidence the rule is correct, not a licence to change it.

**Restatement policy (same as #102 §3):** for the same (name, tag, fiscal period), the
latest-filed value supersedes earlier filings. A restated value enters only once its own
filing date arrives (§4) — revision noise, not a leak.

### §3.1 Dividend yield is CUT (design-phase decision, 2026-12-01, before any signal)

The secondary feature (dividend yield = TTM dividends per share / price) was conditional on
its tag verifying at breadth. It did not: `CommonStockDividendsPerShareDeclared` covers
**49.76%** of OOS pool name-months (31,704 / 63,712) and only 470 of 768 pool tickers ever
have a TTM DPS month; `CommonStockDividendsPerShareCashPaid` covers 21.86%. The thinness is
structural, not a data gap — most of the missing names are non-payers, not unreported
payers — so no imputation or substitution repairs it. Per the parent brief the feature is
CUT, not substituted: no zero-for-non-payers variant, no DPS proxy, no replacement yield
measure. A dividend-yield variant with a zero-for-non-payers construction would be a
different pre-registration, not this test. The test proceeds on earnings-yield features only.

## §4 Point-in-time rule and the YTD → standalone-quarter → TTM construction (same as #102 §4)

### §4.1 Point-in-time rule (frozen; the leakage control)

A fundamental enters the feature set only on its **availability date = EDGAR filing date +
1 trading day**. Fiscal period end is NEVER the availability date. Trading days are SPY's
Yahoo bar dates. **Staleness rule (same 15-month rule as #88/#102 §4.1):** a fundamental is
usable only if its filing date is within 15 months of the formation date; older values are
treated as missing. The verification log (§11) re-runs the #102 leakage check on the EPS
panel: 0 violations.

### §4.2 10-Q flow items are year-to-date — the differencing step (same as #102 §4.2)

EPS in a 10-Q is YTD for the fiscal year, not the standalone quarter (verified on AAPL in
design phase: FY2023 Q2 YTD diluted EPS 3.62 vs quarterly 1.53). The build MUST difference
YTD values into standalone quarters and sum the last four into TTM before ANY feature is
computed. **Frozen construction, per (name, EPS tag)** — identical to #102 §4.2 rules 1–5:
dedupe by (fiscal year, fiscal quarter), latest filed wins; fiscal-year assignment by next
10-K period end; standalone Q1 = YTD(Q1), Q2 = YTD(Q2) − YTD(Q1), Q3 = YTD(Q3) − YTD(Q2),
Q4 = annual(10-K) − YTD(Q3); availability of a standalone quarter = (latest filed date
among the facts used) + 1 trading day; **TTM = sum of the 4 most recent standalone quarters
whose availability dates are ≤ d; TTM requires 4 consecutive standalone quarters — a gap
makes TTM missing** (no partial TTM, no annualisation of fewer quarters).

**Verification (before any feature is computed, §11):** the AAPL-style spot check — the four
standalone quarters of a fiscal year must sum to the reported annual — on 5 names, plus the
sum-check census over all (name, fiscal year) pairs. Design-phase result (§11): AAPL FY2024
diluted EPS standalone quarters 2.18 / 1.53 / 1.40 / 0.97 sum to **6.08 = the reported
annual exactly**; census over all names: 9,074 complete fiscal years vs 2,156 incomplete
(incomplete = a fiscal year missing a YTD piece → that TTM is missing, per rule 5).

## §5 Features — frozen list (4 features + 2 missingness indicators; valuation ONLY)

All features are computed at each formation month-end T (last trading day of the month)
from data available under §4.1 (fundamentals) and prices through the prior trading day T−1
(so the signal is computable before the T close). "Latest" below means latest filed value
with availability date ≤ T (and within the 15-month staleness rule).

### §5.1 Valuation features (per-share; NO shares anywhere)

| # | Feature | Formula |
|---|---|---|
| V1 | Earnings yield, diluted | TTM diluted EPS / close(T−1) |
| V2 | Earnings yield, basic | TTM basic EPS / close(T−1) |
| V3 | EPS growth | TTM diluted EPS / TTM diluted EPS 12 months ago − 1 (the 12-months-ago TTM is the TTM available at T − 12 months); **missing if the prior TTM ≤ 0** (a growth rate off a non-positive base is meaningless) |
| V4 | Earnings-yield change | V1 / V1 12 months ago − 1 (V1 12 months ago = the earnings yield computable at T − 12 months); **missing if the prior V1 ≤ 0** |

**Deliberate exclusion (decision, §15): NO price-momentum / volatility / turnover features.**
#102 already tested momentum (1/6/12m), volatility, and dollar volume on this stack; including
them here would confound attribution — a positive could be carried by momentum, which is not
the valuation claim. This test isolates the valuation family: the model sees valuation
features only. Book/market, sales per share, and cash-flow per share are unavailable (all need
shares) and are cut under the D-4 ban, not proxied.

### §5.2 Price basis

Prices are Yahoo raw closes (split-adjusted, dividends not — same basis as #102). The EY
denominator is close(T−1); entry/exit closes and the label use raw closes, SPY likewise.
Dividends excluded by design (same accepted simplification as #87/#88/#102, applying equally
to longs and shorts).

### §5.3 Missingness policy (frozen pre-signal — no decision after seeing numbers)

- **Core features V1, V2:** if EITHER is missing for a name-month, the name-month is
  EXCLUDED from that month's training rows and from that month's ranking. No imputation
  for core features. Joint design-phase coverage: 59,012 / 63,712 = 92.62% of OOS pool
  name-months carry both.
- **Growth features V3, V4:** if missing, impute the **same-month cross-sectional median**
  across the month's qualifying names, and set the corresponding missingness indicator
  (M1 for V3, M2 for V4) to 1 (0 otherwise) — the #102 §5.3 thin-feature rule, applied
  here to growth features whose missingness (a loss a year ago, a TTM gap) is itself
  informative. Design-phase proxy coverage (TTM present now AND 12 months ago):
  57,820 / 63,712 = 90.75% of OOS pool name-months — the realised V3/V4 missing rate
  after the prior-value ≤ 0 rule is reported by the run agent, not assumed here.
- **TTM gaps:** §4.2 rule 5 — fewer than 4 consecutive standalone quarters → TTM missing
  → name-month excluded (core) or imputed (V3/V4).
- **Shares / market cap:** NOT used anywhere in this test (D-4). No share tag, market-cap
  filter, or shares-based feature exists in the engine.

### §5.4 Feature preprocessing (frozen — same as #102 §5.4)

Each feature is **cross-sectionally rank-transformed to uniform [0,1] within each
feature-month** (average ranks for ties) before training and before prediction. The transform
uses only that month's names — no leakage — and neutralises outliers (a near-zero price
makes raw EY explode; the rank does not care) and cross-time scale drift. The two indicators
(M1, M2) are 0/1 and are NOT rank-transformed. The model therefore sees 6 inputs
(4 rank features + 2 indicators) per name-month.

## §6 Model — one primary, frozen hyperparameters (same as #102)

- **Primary model: `HistGradientBoostingRegressor`** (scikit-learn 1.9.1). Chosen for the
  same reason as #102: the guardrail's whole point is nonlinear interactions (EY × growth,
  EY level × EY change) — a penalised logistic (linear) model cannot express them, and would
  test a different, weaker claim. Using the identical model and hyperparameters as #102 is
  deliberate: the feature family is the only thing that changes, so the comparison to #102
  is clean. No model selection after seeing OOS: there is exactly one primary model.
- **Hyperparameters (frozen):** `max_iter=300`, `learning_rate=0.05`,
  `max_leaf_nodes=31`, `min_samples_leaf=50`, `l2_regularization=1.0`,
  `early_stopping=False`, `random_state=42`, loss `squared_error`. No other hyperparameters
  are set (all remaining values are library defaults for 1.9.1).
- **Target (label):** next-month excess price return = (close(T_{m+1})/close(T_m) − 1)
  − (SPY close(T_{m+1})/SPY close(T_m) − 1), raw closes, dividends excluded (same basis as
  the book's P&L, §8). The label is the RAW excess return, not rank-transformed; the market
  component is removed by the SPY subtraction.
- **Prediction → ranking:** at each formation, the trained model scores every qualifying
  name; names are ranked by predicted excess return (descending). Ties (near-impossible for
  continuous GBM scores) break by ticker alphabetical, deterministically.
- **No performance-based sizing anywhere** (Lesson 4, hard ban). Sizing is equal weight
  within decile, set by the sort — never by any sleeve's or the model's own recent P&L.

## §7 Walk-forward — expanding window, OOS 2015-01 → 2026-10 (same as #102 §7)

- **Feature months:** month-ends Jan 2010 – Oct 2026. TTM features are first computable
  ~2011 for most names (4 quarters of history needed); training rows begin when features
  are first computable.
- **Warm-up:** minimum 5-year warm-up. First OOS return month is Jan 2015 (formation at
  the Dec 2014 close). Training at formation T_m uses all feature-months Jan 2010 ..
  m−1 with complete core features and known labels (the most recent known label at T_m
  is feature-month m−1, whose return runs T_{m−1} → T_m).
- **Retraining:** the model is retrained from scratch at EVERY formation month (142
  formations, Dec 2014 – Sep 2026) on the expanding training set. No online updating,
  no warm-starting (deterministic, auditable).
- **OOS months:** Jan 2015 – Oct 2026 = **142 months**. Positions formed at the Dec 2014
  close are held through Jan 2015; the last formation is Sep 2026, held to the Oct 2026
  close. Positions open at the window end (2026-10-31) force-close, pay the 0.05% cost,
  and are excluded from month/quarter close shares (F-13 convention).
- **Blocks (Protocol W, 9 blocks):** the 142 OOS months are split into 9 contiguous spans;
  sizes differ by at most 1; the earliest blocks get the extra month (7 blocks of 16 months,
  2 blocks of 15 months). Block consistency: net return > 0 in ≥ 5 of 9 blocks.

## §8 Portfolio construction, costs, and trade accounting (same as #102 §8)

- **Formation:** at each formation close T_m, long the top decile by predicted excess
  return, short the bottom decile. Decile size = max(10, floor(N/10)) names per side,
  N = qualifying names that month (~41 per side expected at N ≈ 416).
- **Sizing:** $10,000 book, $5,000 long / $5,000 short (dollar-neutral, 100% gross),
  equal weight within each decile side. No leverage, no gross-cap breach (100% ≤ 150%).
- **Borrow:** shorting S&P 500 large caps is assumed available, as in #100/#102 — stated
  as an assumption, NOT verified. If this test passes, the borrow check is part of the
  Protocol L validation (same treatment as #100); borrow was never verified for any
  short-leg claim in this project, and 85.6% of #100's shorts were unverifiable from free
  sources.
- **Hold:** 1 month, to the next formation close. A name that stays in its decile is
  treated as a new trade each month (the #88 convention: a roll is a round-trip; each
  name-month is one trade in the trade list).
- **Costs:** 0.05% round-trip on turned-over notional (Protocol W realistic equities cost).
  **Charged at exit:** a name-month trade whose exit closes the position (the name leaves
  the book next month, or the window end) carries 0.05% of its exit value; a name-month
  trade that continues into the next month carries 0. The sum over all trades is exactly
  0.05% × (value of all exits) = one round-trip per completed position. Turnover (fraction
  of book value entering + leaving each month) is reported monthly.
- **P&L basis:** price-only, raw closes (round-11 rule — adjclose is never a trade price).
  Dividends excluded by design (same accepted simplification as #87/#88/#102, applying
  equally to longs and shorts).
- **Per-trade record (the ruler's unit):** one name held one month = one trade. Recorded
  per trade: name, side, entry date, exit date, entry price, exit price, gross $, cost $,
  net $, net %. Expected ~11,600 trades (~82 positions/month × 142 months; decile ≈ 41
  names/side at N ≈ 416/month).
- **Equity curve:** monthly portfolio net returns (after costs), from the $10,000 book.
  Max drawdown is read off this curve (bar ≤ 15%).

## §9 Judging — Protocol W + Ruler v2, plus the two ablations and the placebo

### §9.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is ONE check. A
not-read check (denominator guard binds) is NOT a pass. Pass = all 8 binding checks pass
AND the placebo does not void (§9.4).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return, Jan 2015 – Oct 2026, on $10k |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = label-shuffle retrain (§9.2). The deciding check (Lesson 7) |
| 3 | Beats benchmark | Reported, never a fail | No | Cash 0% (dollar-neutral leg, ruler §3). Equal-weight S&P 500 price B&H reported as a diagnostic |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes | Expected ~11,600 |
| 6 | Max drawdown | ≤ 15% | Yes | On the monthly net equity curve |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set, computed on the pooled cross-ticker trade list per the user's cross-ticker episode rule) is a reported diagnostic only. Month-close share: all positions close monthly, so a month's share is that month's net P&L share of pooled — the check reads as a temporal-concentration check, which is its intent here |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §7 |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series (§8). Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Cross-sectional correlation caveat (stated pre-signal, not discovered later):** the
per-trade t treats ~11,600 name-months as independent, but positions within a month share
factor exposure, so the true sampling noise is larger than the per-trade t implies. Two
guards are reported alongside and are part of the verdict's reading: (a) the A1 ablation
(§9.2) — if the learned ranker does not beat its random twin, the t is meaningless; (b) a
**monthly-portfolio t** (t on the 142 monthly portfolio net returns) reported as a
diagnostic. The per-trade t remains the binding test (the #88/#87/#102 convention for
portfolio tests), but a pass whose monthly t is < 2.0 is flagged in the report as
"position-level significance only" and earns no stronger reading than that.

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL; thin fail (<150) =
INCONCLUSIVE. A pass is a pass subject to fragility (§9.5) and validation (§13). A gate pass
voided by the placebo is VOID — the void supersedes the gate verdict (the #86/#90/#93
precedent).

### §9.2 Ablation A1 — random ablation (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL pipeline (same features, same rank transform, same
  hyperparameters, same walk-forward retrains, same decile formation, same costs) with the
  training labels shuffled — a permutation of the label column **within each training
  feature-month** (so each month's label distribution is preserved and only the name→label
  assignment is destroyed). The model learns noise; the portfolio is the random twin.
- **Seeds:** seed 42 is the binding comparison (check 2); seeds {7, 123, 2024, 555} are
  also run and the 5-seed median is reported. Five full walk-forward retrains.
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS return (check 2). If
  A0 fails check 2, the ML adds nothing — whatever the t-stat says — and the verdict cannot
  be a pass. This is the #88/#102 failure mode, and it is binding here by design.

### §9.3 Ablation A2 — hand-built value ablation (isolates what ML adds over hand-built value)

- **Construction:** the simple EPS-yield sort — V1 (TTM diluted EPS / close(T−1)), long top
  decile / short bottom decile, equal weight, dollar-neutral, monthly rebalance, same costs,
  same OOS window, same universe and panel as A0. One model-free sort on the primary feature.
  This is the #104 analogue of #102's A2 (ROE sort): it isolates ML vs hand-built VALUE.
  (Note the honest scope: #88's value leg was B/M, which needs shares and is unavailable
  here — A2 isolates ML vs the hand-built earnings-yield sort, not vs B/M value.)
- **Reading (reported, not binding):** A2's pooled return, t, and gate are reported alongside
  A0's. If A0 ≈ A2 (pooled returns within 1pp of each other), ML adds nothing over hand-built
  value — the verdict, if a pass, is recorded as a pass of the value sort, not of ML. If A0
  beats A2 decisively AND beats A1, ML adds something neither chance nor hand rules provide.

### §9.4 Placebo — prediction shuffle within month (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), for each OOS month, permute the
  model's predicted scores across that month's universe names (a fresh permutation per month
  per perm), form top/bottom deciles from the PERMUTED scores, and trade the REAL next-month
  returns with the real cost rule (§8). The portfolios are rebuilt from shuffled predictions
  — the placebo return is a real distribution, not a permuted net (Lesson 1, #99 template).
  No retraining is involved (the trained models are reused; only the score→name assignment
  is shuffled).
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor fail) and
  supersedes the gate verdict.
- **What the placebo tests:** selection, not timing — whether the decile spread beats random
  name selection given the realised return distribution. (A month-shuffle placebo would be
  the wrong instrument here: fundamentals are slow-moving, so month-shuffled rankings would
  resemble real rankings and void spuriously on persistence rather than on the absence of an
  edge — the #102 §9.4 reasoning, unchanged.)
- **Known asymmetry (stated pre-signal):** shuffled deciles turn over more than real deciles
  (real rankings are persistent; shuffled ones are not), so placebo portfolios pay slightly
  more in exit costs (~0.03%/month by the #102 reasoning). The asymmetry makes void triggers
  marginally HARDER to fire and is immaterial; it is stated here rather than corrected by
  borrowing the real cost series, which would break the rebuild principle.
- **Reported:** permutation count, seed, median/p5/p95 placebo return and t, share of perms
  with t ≥ 2.0, median placebo DD.

### §9.5 Fragility — Protocol R, variations V1–V6 (F reported with the verdict)

V1 cost stress 0.30% (re-score the same trade list with 0.30% exit cost — the positions do
not change, the model does not depend on costs); V2 half costs (0.025%); V3 DD 25%; V4
tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%); V5 6 blocks (re-bucket the
142 OOS months into 6 spans, ≥ 4/6 positive); V6 random median of A1 seeds {42, 7, 123}
(A0 must beat the median too, else the variation flips). F = number of variations that flip
the verdict. A pass with F > 0 is FRAGILE and earns Protocol L validation, not admission
(Lesson 11). A robust pass needs base pass AND F = 0.

## §10 Power — stated pre-signal (Lesson 8)

- **Nominal (per-trade unit):** ~11,600 name-month trades (82 positions/month × 142
  months; decile ≈ 41/side at N ≈ 416/month); per-trade σ ≈ 11.55% (the #102 realised
  per-trade σ, the honest prior for this stack and window). Detectable edge at 80% power:
  δ ≈ 2.8 × 11.55% / √11,600 ≈ **0.30% per position-month**.
- **Conservative (monthly unit):** 142 OOS months; monthly dollar-neutral portfolio σ ≈ 3%.
  Detectable monthly edge at 80% power: δ ≈ 2.8 × 3% / √142 ≈ **0.70% per month**.
- **Reading:** the test is powered for a ≥0.7%/month portfolio edge on the conservative
  monthly unit. The per-trade t (§9.1) is the binding test by the project's portfolio
  convention, but the cross-sectional correlation caveat means the honest power read is the
  monthly one — a NULL here rules out a ≥0.7%/month edge, not a 0.30% one. If the realised
  trade count is <150 (not expected), the verdict is INCONCLUSIVE, not NULL.

## §11 Data verification — design-phase gate (PASS) and run-phase completion

**Design-phase verification (this phase, 2026-12-01 — coverage counts and tag checks only;
no signal, no returns, no ranking, no model):** script
`arsenal/valuation_pershare_test104/scripts/verify_eps_coverage.py`, machine-readable results
`arsenal/valuation_pershare_test104/data/eps_coverage.json`, full log
`arsenal/valuation_pershare_test104/data_verification_log.md`. Method: #102's frozen
extraction + YTD→quarter→TTM construction, run over the full 814-file EDGAR facts on disk
(831 files attempted; 6 companyfacts 404s — the same 6 as #102: MI, MIL, TYC-old-CIK, RX,
FRC, SBNY — no fundamentals by design).

**Gate (stated in this design phase, before any signal):** the test proceeds iff TTM diluted
EPS covers ≥80% of OOS pool name-months AND ≥90% of OOS pool tickers have ≥1 TTM month;
the secondary DPS feature is included iff its tag covers ≥80% of OOS pool name-months.

| Check | Result | Gate |
|---|---|---|
| EPS Diluted — OOS pool name-months | 59,199 / 63,712 = **92.92%** | ✅ PASS (bar 80%) |
| EPS Diluted — OOS pool tickers with ≥1 TTM month | 755 / 768 = **98.3%** (median 142/142 TTM months; p10 38; 13 pool tickers with zero TTM months in OOS) | ✅ PASS (bar 90%) |
| EPS Basic — OOS pool name-months | 59,256 / 63,712 = 93.01% | ✅ (supporting) |
| Joint V1+V2 core — OOS pool name-months | 59,012 / 63,712 = **92.62%** (≈415.6 names/month) | ✅ PASS |
| V3/V4 proxy (TTM now AND 12m ago) — OOS pool | 57,820 / 63,712 = 90.75% | ✅ (supporting; realised V3/V4 missing rate after the prior-≤0 rule is reported by the run agent) |
| DPS Declared — OOS pool name-months | 31,704 / 63,712 = **49.76%** (470/768 tickers ever) | ❌ CUT (§3.1) |
| DPS CashPaid — OOS pool name-months | 13,929 / 63,712 = 21.86% (235 tickers ever) | ❌ CUT (§3.1) |
| Files with EPS Diluted tag | 822 / 831 | ✅ |
| TTM sum-check census (EPS Diluted) | 9,074 complete FY / 2,156 incomplete (incomplete → TTM missing per §4.2 rule 5) | ✅ |
| AAPL FY2024 spot check | Standalone quarters 2.18 / 1.53 / 1.40 / 0.97 sum to **6.08 = reported annual exactly** | ✅ PASS |
| YTD-pick diagnostic | #102 extraction vs explicit earliest-start (YTD) pick: **1,757 / 1,757 agree** on sampled (name, tag, period) cells | ✅ PASS |
| PIT leakage (design phase) | 0 violations by construction (availability ≤ month-end enforced for every TTM cell); 63,961 stale TTM cells gated out by the 15-month rule across all 4 tags | ✅ |

**Coverage by year (EPS Diluted, OOS pool):** 2015 93.5%, 2016 93.3%, 2017 91.3%, 2018 90.2%,
2019 89.9%, 2020 91.3%, 2021 91.1%, 2022 93.9%, 2023 95.3%, 2024 94.9%, 2025 94.8%, 2026
95.3% (Jan–Sep). No year below 89.9% — coverage is stable across the window, not carried by
one era. **Verdict: the EPS gate PASSES at breadth. The test is NOT blocked.** The DPS
secondary is cut for thinness (§3.1); no shares-based feature is substituted — the D-4 ban
stands.

**Run-phase completion (the run agent completes BEFORE any signal is computed):** the data
verification log (`valuation_pershare_test104/data_verification_log.md`) is a DRAFT from this
phase. Before any feature or model computation, the run agent must complete it:
1. **S&P 500 roster reconstruction:** 5 known membership changes spot-checked against
   Wikipedia and #100's `events.csv`; roster size per year reported.
2. **EDGAR fetch completeness:** reuse of #102's on-disk facts confirmed (file count,
   sha256 spot-check on 5 files); CIK mapping rate; submissions + sub-files present per CIK.
3. **Filing-date join:** the #102 10/10 check repeated on a fresh sample (5 names × 2 tags,
   incl. pre-2018 accessions via sub-files) — this time including an EPS tag.
4. **YTD → TTM spot check (§4.2):** four standalone quarters sum to the reported annual on
   5 names (AAPL FY2024 included — the design-phase example); count of series failing the
   sum check and their treatment (excluded, recorded).
5. **PIT leakage check:** 0 violations (no panel row with availability date after its
   month-end) — re-run on the full EPS panel; plus the naive-rule contamination share.
6. **Yahoo prices:** coverage per name; anchors checked (AAPL 2020-01-02 = $75.09, SPY =
   $324.87); raw closes used as trade prices (Lesson 6 trap checklist: split-adjusted
   closes, window CIK, denominator guard, window-end convention).
7. **Per-date universe:** names per formation month; exclusion counts per month by reason
   (no CIK, no filing, <13m prices, missing core V1/V2); `excluded_no_cik` per year
   (residual survivorship-bias quantification); realised V3/V4 missing rates after the
   prior-≤0 rule.
8. **Environment:** sklearn/numpy/pandas/scipy/requests/pyarrow versions; hyperparameters as
   in §6; seeds (42 primary; A1 seeds {42, 7, 123, 2024, 555}; placebo seed 42).
9. **Scale:** raw EDGAR bytes reused, panel rows/bytes, build timings (EPS panel build only).
10. **Shares — NOT APPLICABLE, by design (D-4 ban).** No shares column is read, no
    market-cap census is run, no fourth cleaning round is attempted. This item is recorded
    as vacated by the ban, not as a check that passed.

No feature, model, or signal computation happens before this log is complete. If any
check fails, the test BLOCKS until the design is amended (deviation recorded here) or the
data problem is fixed without touching the frozen rules.

## §12 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on 142 monthly rebalances × ~82 names. No single month should
dominate: check 7's month-share bar (≤25%) enforces it, and the largest-month diagnostic is
reported. **Honest caveat, stated now:** the model's predictions are slow-moving
(fundamentals update quarterly), so consecutive months' portfolios overlap heavily — the 142
months are NOT 142 independent bets. The effective number of independent bets is lower, and
the monthly-portfolio t (§9.1) is the guard against over-reading the per-trade t. The
per-leg diagnostics (long leg alone, short leg alone, per-decile) are reported so a pass
carried by one side is visible, as in #100/#102. **Cross-ticker episode rule (user's catch,
2026-11-29):** episode/HHI checks are computed on the pooled cross-ticker trade list —
trades open on the same date across tickers are one episode, not one per ticker.

## §13 Paper path — the bar is unchanged

A pass earns Protocol L second-window validation (three non-overlapping sub-windows of the
OOS period, or a forward window if one exists by then); the walk-forward itself is NOT a
second window. The second protocol for the paper bar is named pre-signal: **Gate C on the
pooled trade list** (the #100/#102 naming). Paper trading only after passing under ≥2
protocols AND surviving second-window validation. Paper only — live trading is not decided
and not in scope.

## §14 Build stages (for the coordinator's execution)

1. **Stage D (data):** reuse #102's roster + EDGAR + Yahoo on disk (verify per §11, do not
   re-fetch unless a file is corrupt/missing); build the PIT EPS panel (vectorised — sort by
   availability date, searchsorted per month-end; the #102 panel code is the template, with
   EPS tags in place of the flow tags and NO shares pipeline at all); build TTM + features
   V1–V4 + indicators; complete the data verification log (§11). Verify the stage before
   any model code runs.
2. **Stage E (engine):** walk-forward training + prediction (A0), A1 (5 seeds), A2, portfolio
   simulation + costs, placebo (200 perms), fragility re-scores, gate + numbers + report.
   Run ONCE. No tuning after seeing numbers, no re-scores, no parameter variations, no model
   selection after seeing OOS.
3. **Landing:** ARSENAL.md entry as Test #104; report back with verdict, full numbers, and
   file paths. The parent adds the index row and regenerates the frontier.

## §15 Decision log (every decision, dated)

- 2026-12-01 — Test dispatched as #104 (parent's task; user's standing instruction: keep
  iterating, choose when a decision is needed). Valuation family via per-share EPS — the
  family #102 cut under D-4, never tested.
- 2026-12-01 — Model: HistGradientBoostingRegressor, one primary, hyperparameters identical
  to #102 §6. Rationale: the guardrail rests on nonlinear interactions; using #102's exact
  model/stack isolates the feature family as the only change. Penalised logistic rejected —
  a linear model would test a weaker claim and break comparability with #102.
- 2026-12-01 — Features: valuation ONLY (V1–V4 + M1/M2). Price-momentum/volatility/dollar-
  volume features deliberately EXCLUDED — #102 already tested them on this stack, and
  including them would let a positive be carried by momentum rather than valuation. Book/
  market, sales per share, cash-flow per share cut (need shares; D-4 ban). Dividend yield
  CUT for thin coverage (§3.1) — no substitution.
- 2026-12-01 — EPS extraction: #102's `extract_entries` verbatim (latest filed wins, tie
  latest end). Dual-duration (YTD vs standalone-quarter) tie verified 1,757/1,757 in favour
  of the YTD pick on a sampled check — the rule is verified, not assumed; the run agent
  must not re-derive it.
- 2026-12-01 — Missingness: V1/V2 core (exclude if missing); V3/V4 median-impute + indicators
  (the #102 §5.3 thin-feature rule). Growth features need a prior TTM; the prior-≤0 rule
  mirrors #102's F6.
- 2026-12-01 — Universe: S&P 500 at formation (Wikipedia changes table, #100/#102 method);
  no market-cap filter (shares banned). Core flag is EPS availability (§2). Expected
  ~416 names/month (design-phase joint coverage 92.62% of the 448.7-name/month pool).
- 2026-12-01 — A2 ablation: hand-built EPS-yield sort (V1 deciles), not a B/M sort — B/M
  needs shares and is unavailable; the ablation isolates ML vs hand-built VALUE on the
  measure this test can actually build.
- 2026-12-01 — Placebo: prediction shuffle within month (tests selection, the actual claim).
  Rejected: month-shuffle (fundamentals are slow-moving — it would void spuriously on
  persistence, not on the absence of an edge). Same reasoning as #102 §9.4.
- 2026-12-01 — A1: label shuffle within training month, 5 seeds (42 binding, median
  reported). Costs charged at exit (one round-trip per completed position; exact,
  auditable). Window-end force-close pays cost and is excluded from close shares.
- 2026-12-01 — Second protocol for the paper bar named pre-signal: Gate C on the pooled
  trade list.
- 2026-12-01 — Design-phase coverage gate PASSED (EPS Diluted 92.92% of OOS pool
  name-months, 98.3% of pool tickers; DPS cut at 49.76%). Test NOT blocked. Design FROZEN.
  No signal computed under it.

---

**Deviation log (pre-run; no signal computed under this design):**

- None. The DPS cut (§3.1) is a pre-freeze design-phase decision recorded in §15, not a
  deviation from a frozen design — the design was written with the cut already in it, on
  the basis of the design-phase verification, before any signal existed.
