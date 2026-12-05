# Test #102 — Supervised ML on cross-sectional fundamental + price features, stocks at breadth

**Status: FROZEN 2026-12-01. No signal computed under this design.**
**Pre-registration for test #102 of Project: Arsenal.**
**Parent documents:** `arsenal/research/complexity_question.md` (§3 candidate 1, §5 skeleton),
`arsenal/research/ml_fundamentals_probe.md` (BUILDABLE WITH CAVEATS — every caveat handled below),
`arsenal/lessons_learned_tests_1_100.md`, `arsenal/design/ruler_v2.md`,
`arsenal/design/ruler_c10_review.md` (revised C10 in force).

## §0 Guardrail — what a positive would rule out

"If this comes back positive, it rules out that cross-sectional stock selection on
fundamental features contains no edge beyond hand-built factors — the model can exploit
nonlinear interactions no hand rule can, on data (fundamentals) no prior test used — and
it beats its own random twin through the identical stack."

**Honest headwinds, stated before running:** F-11 (selection cannot create an edge) and
#88 (random deciles matched or beat the real factor portfolio) are real priors against
this test. The claim rests on (a) nonlinear interactions no hand rule can express, plus
(b) features #88 did not use (accruals, multi-horizon momentum interactions, growth,
R&D intensity). The design isolates what ML adds over hand-built factors with the A2
ablation (§9.3) and over chance with the A1 random ablation (§9.2) — the A1 ablation is
the deciding check (Lesson 7). **Complexity is not the claim; new data is.** If this
test fails its random ablation, the honest conclusion (complexity_question.md §4) is
that complexity is not the missing ingredient at all.

**Scope narrowing (D-4, 2026-12-01 — see Deviation log):** the valuation family
(earnings yield, book/market) is UNAVAILABLE in this test — valuation ratios need
share counts, and three rounds of verification showed EDGAR share counts cannot be
made clean enough (D-1/D-2/D-3). The test therefore covers profitability, accruals,
leverage, growth, and price features only. The A2 ablation is quality-only for the
same reason. The guardrail above still stands on the remaining features.

**What this test is not:** not a rescue of any withdrawn result; not a variation on a
closed lens. Fundamentals history has never been used in any test. The unit is a monthly
cross-sectional ranker at breadth, not a single rule.

## §1 Data sources (all free, no key, verified from this VM)

| Source | Use | Status |
|---|---|---|
| EDGAR XBRL companyfacts (`data.sec.gov/api/xbrl/companyfacts/CIK….json`) | Fundamental facts (values, fiscal period ends, filed dates, forms) | Verified by probe: 50/50 names, median 512 tags/name |
| EDGAR submissions (`data.sec.gov/submissions/CIK….json` + sub-files `CIK…-submissions-001.json` …) | Filing dates per accession (point-in-time join); sub-files needed for pre-2018 filings (the `recent` array covers only ~1,000 filings) | Verified by probe: join 10/10 incl. sub-files |
| SEC `company_tickers.json` | Ticker → CIK mapping | Verified by probe: 50/50 mapped |
| Wikipedia S&P 500 changes table + current constituents list | Historical S&P 500 membership by date (roster reconstruction, same source and method as #100) | Verified by #100 (414 rows, 361 in-window) |
| Yahoo chart API (`/v8/finance/chart`) | Daily raw closes + volumes, 2010–2026 | Verified by probe: 50/50 names covered; Yahoo v7 quote endpoint is 401 from this VM and is NOT used |
| SPY (Yahoo) | Market proxy for the excess-return label (§6.3) and the EW-B&H diagnostic | Same anchor as all prior tests |

**Environment:** Python venv `ml_fundamentals_test102/.venv` with scikit-learn 1.9.1,
numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, requests 2.34.2 (installed 2026-12-01,
recorded in the data verification log). Model: `sklearn.ensemble.HistGradientBoostingRegressor`.
No other ML library is used. User-Agent for EDGAR: `Project Arsenal devmoose@muse.ai`,
≤10 req/s, 0.2 s sleep between calls (probe-measured: ~85 s per 100 requests).

## §2 Universe — formed per date, survivorship-aware

- **Base:** S&P 500 constituents at each formation date, reconstructed by walking back
  from the current constituents list using the Wikipedia changes table (additions /
  removals with effective dates), exactly as #100 reconstructed its event set. The
  reconstruction is re-verified in the data verification log (§11) before any signal:
  spot-check 5 known changes against Wikipedia and against #100's `events.csv`.
- **Filters at each formation date** (all stated pre-signal; a name failing any filter
  is excluded that month and the exclusion is counted in the verification log):
  1. CIK mapped. Fallback chain if `company_tickers.json` has no entry:
     `company_tickers_exchange.json`, then EDGAR browse by ticker. If no CIK is found
     by any route, the name is excluded that month (counted as `excluded_no_cik`).
     *Known limitation, stated now:* the CIK list is current, so a name that died
     and is unmappable is lost — a residual survivorship bias, quantified per year
     in the log. Names with a mappable CIK keep their full EDGAR + Yahoo history
     even after delisting.
  2. At least one filed 10-K/10-Q with availability date (§4) ≤ formation date.
  3. Yahoo price history ≥ 13 months through the prior trading day (needed for MOM12,
     §5). Names that just listed are excluded until they have it.
- **No market-cap filter (D-4, 2026-12-01):** the §2 filter-4 market-cap floor/band
  is REMOVED. Share counts are not used anywhere in this test (D-1/D-2/D-3), so no
  market-cap filter can be computed; S&P 500 membership is the size/liquidity screen.
- **Expected size:** ~450–500 names per formation month. If any OOS month realises
  <300 names, it is recorded in the log; the design does not change.
- **No other selection.** Nothing is selected on returns, on any price, or on any
  feature value. The probe's today-roster selection is NOT used (survivorship-biased
  by construction — fine for a probe, forbidden for the test).

## §3 Tag mapping — frozen table (probe corrections applied)

| Quantity | Tag(s) | Note |
|---|---|---|
| Net income | `NetIncomeLoss` | Flow, TTM (§4) |
| Revenue | Per-period first tag present, frozen priority order: 1. `RevenueFromContractWithCustomerExcludingAssessedTax` 2. `Revenues` 3. `SalesRevenueNet` 4. `RevenueFromContractWithCustomerIncludingAssessedTax` 5. `RealEstateRevenueNet` 6. `OperatingLeasesIncomeStatementLeaseRevenue` 7. `InterestIncome` | Flow, TTM. One tag per (name, period), chosen by the frozen order — never by which tag "looks best". Tags 5–6 are REIT fallbacks, 7 is the bank fallback (a consistent per-name series; growth on it is meaningful). The probe's union covered 48/50; the full order should cover ~all names. A name with no tag in the list for a period has no revenue that period. **D-2 (2026-12-01, pre-run correction — see Deviation log): item 1 was originally written as `RevenueFromContractWithCustomerExcludingTaxes`, which does not exist (0/814 facts files). The correct taxonomy name is `...ExcludingAssessedTax` (520 files). Same concept, correct name, same #1 priority.** |
| Operating cash flow | `NetCashProvidedByUsedInOperatingActivities` | Flow, TTM. The skeleton's `NetCashProvidedByOperatingActivities` DOES NOT EXIST (probe: 0/50) — the "UsedIn" form is the correct tag (50/50). |
| Assets | `Assets` | Stock (balance sheet), latest filed |
| Book equity | `StockholdersEquity` | Stock, latest filed |
| Gross profit | `GrossProfit` | Flow, TTM. Thin (probe: 23/50 names, 35.5% of name-months) — missingness policy §5.3 |
| R&D expense | `ResearchAndDevelopmentExpense` | Flow, TTM. Sector-specific (probe: 24/50) — missingness policy §5.3 |
| Shares outstanding | **Primary: `dei:EntityCommonStockSharesOutstanding`** (cover-page tag, unit "shares", full count by construction — one value per filing). **Fallback** (only when dei is missing for that filing): `CommonStockSharesOutstanding`, then `WeightedAverageNumberOfDilutedSharesOutstanding`, then `WeightedAverageNumberOfSharesOutstandingBasic`, WITH the scale-normalisation rule (below). Availability for dei values = the filing's filed date + 1 trading day (same rule as all facts). **D-3 (2026-12-01, pre-run correction — see Deviation log): every shares observation is then split-adjusted (§3.1), jump-guarded (§3.2), and plausibility-banded (§3.3) before use. The dei tag is NOT clean on its own (typos, placeholders, subsidiary/wrong-class counts — D-3).** | Stock, latest filed; first present wins. Used for market cap and turnover denominator. **D-1 (2026-12-01): the us-gaap share tags are NOT consistently scaled share counts (filers report in millions / thousands / full counts; ~1,000× jumps; zero/negative values), so they cannot be the primary source. The dei cover-page tag is the primary source; the us-gaap chain is fallback-only, normalised.** |
| (not used) | `Debt`, `ShortTermDebt`, `CostOfRevenue`, `NetCashProvidedByOperatingActivities` | Bare `Debt` does not exist (probe: 0/50) — leverage uses the Assets − Equity identity instead (§5). `CostOfRevenue` is not needed (gross margin uses `GrossProfit` directly). |

**Restatement policy (stated, probe behaviour):** for the same (name, tag, fiscal period),
the latest-filed value supersedes earlier filings. Restatements are therefore a small,
honest source of revision noise, not a leak — a restated value enters only once its own
filing date arrives (§4).

**Same-filing conflict tie-break (D-1, 2026-12-01):** if multiple values exist for the
same (name, tag, fiscal period) from the SAME filing (multiple XBRL contexts — e.g.
three different diluted-share values for one fiscal end), take the MEDIAN of the
conflicting values. Deterministic; stated pre-signal.

**Scale-normalisation rule for the us-gaap shares fallback (D-1, 2026-12-01):** for
each name, compute the modal decade of its us-gaap share values across all filings
(the decade, in log10, containing the most values). Any fallback share value whose
log10 differs from the modal decade by ≥ 2 (i.e. >100× away) is rescaled by the nearest
power of 1,000 to the modal decade. Values ≤ 0 are treated as missing (not rescaled).
Genuine split moves (≤50×) are never rescaled — they sit inside the 100× band. This
rule applies ONLY to the us-gaap fallback path; dei values are full counts by
construction and are never normalised.

### §3.1 Split-adjustment of shares (D-3, 2026-12-01)

**VACATED by D-4 (2026-12-01): shares are not used in this test. §§3.1–3.3 are
retained as the record of the three cleaning rounds, not as live rules.**

Yahoo closes and volumes are retroactively split-adjusted to current terms, while EDGAR
share counts are in as-filed terms — so an unadjusted shares × price product understates
pre-split market caps by the split factor (e.g. CMG 149 months and NVDA 82 months below
$1B in the v2 census are split artifacts, not small companies). **Every shares
observation is therefore multiplied by the cumulative split factor for splits occurring
after the observation's `end` date** (split events from the Yahoo chart API meta per
ticker: date + numerator/denominator; a 4:1 split contributes ×4, a 1:10 reverse split
×0.1). This puts shares in current split terms, matching Yahoo's prices and volumes,
so market cap and turnover are split-invariant by construction.

### §3.2 Split-aware jump-guard on the shares series (D-3, 2026-12-01)

After split-adjustment, genuine shares changes are smooth (buybacks/issuance are <2×
per quarter). A value deviating >5× from the trailing median is a data error, not a
corporate event. **Rule (point-in-time safe — trailing only, no future filings used):**
process each name's monthly latest-filed shares series in order; a value is ACCEPTED
iff it is within 5× of the median of the raw values in the trailing 6 months (or if
fewer than 2 raw values exist in the trailing window, accept it). A rejected value is
treated as missing and the series carries forward the last accepted value. Consequences,
stated now: single-filing typos and placeholders are rejected and never adopted (the
trailing median stays at the good level); a genuine >5× level change (merger, Ch. 11
emergence) is rejected for ~2–3 filings until the trailing median flips to the new
level, then adopted — a few months of stale shares per corporate action (~12 such
actions in the census), accepted as the cost of the guard; a persistently bad value
that eventually flips the trailing median is caught by the plausibility band (§3.3).

### §3.3 Plausibility band on computed market cap (D-3, 2026-12-01)

Computed market cap = split-adjusted, guarded shares × prior close. **It must lie in
[$500M, $5T]; outside the band the shares value is treated as missing that month (the
name is excluded via missing core).** The band is far outside any legitimate S&P 500
member's market cap in any year (smallest members are ~$1B+; largest ~$4T), so it
excludes only bad data: consistently-wrong-scale fallback values (e.g. BKR, ~$10k),
subsidiary counts (e.g. APA, ~$100k), and persistent wrong-class counts (e.g. BRK.B's
Class-A count, ~$80–300M). The band is the backstop for census-blind persistent level
errors — errors with no jump for the census to see.

## §4 Point-in-time rule and the YTD → standalone-quarter → TTM construction

### §4.1 Point-in-time rule (frozen; the leakage control)

A fundamental enters the feature set only on its **availability date = EDGAR filing
date + 1 trading day**. Fiscal period end is NEVER the availability date. Trading days
are SPY's Yahoo bar dates (the same calendar the price checks use). The probe verified
0 leakage violations in 175,969 rows under this rule, and showed the rule matters:
46.8% of cells would be fresher under the naive end-date rule (median filing lag 35
days, p90 55 days). **Staleness rule (same 15-month rule as #88 §3.2):** a fundamental
is usable only if its filing date is within 15 months of the formation date; older
values are treated as missing.

### §4.2 10-Q flow items are year-to-date — the differencing step (probe §6)

10-Q flow values are YTD for the fiscal year, not standalone quarters (probe spot
check, AAPL: FY2023 annual $96,995M; Q1 FY2024 $33,916M; H1 FY2024 $57,552M =
Q1 + Q2). The build MUST difference YTD values into standalone quarters and sum the
last four into TTM before ANY flow feature is computed. Balance-sheet (stock) items —
Assets, Equity, Cash, shares — are point-in-time as filed and need no such step.

**Frozen construction, per (name, flow tag):**
1. Collect facts with form 10-K (annual) or 10-Q (YTD), fiscal period end, value,
   filed date. Dedupe by (fiscal year, fiscal quarter) — latest filed wins (§3).
2. Fiscal-year assignment: a 10-Q belongs to the fiscal year whose 10-K period end is
   the next 10-K period end at or after the 10-Q's period end.
3. Standalone quarter: Q1 = YTD(Q1); Q2 = YTD(Q2) − YTD(Q1); Q3 = YTD(Q3) − YTD(Q2);
   Q4 = annual(10-K) − YTD(Q3). Equivalently: each 10-Q standalone = its YTD value
   minus the YTD value of the immediately preceding 10-Q of the same fiscal year
   (0 if none); each 10-K standalone (Q4) = annual minus the YTD of the Q3 10-Q
   immediately preceding it.
4. Availability of a standalone quarter = (latest filed date among the facts used to
   compute it) + 1 trading day. A quarter is available only once every fact it was
   differenced against has been filed.
5. **TTM at date d** = sum of the 4 most recent standalone quarters whose
   availability dates are ≤ d. **TTM requires 4 consecutive standalone quarters; a gap
   makes TTM missing** (the name-month is then excluded under §5.3 — no partial TTM,
   no annualisation of fewer quarters).

**Verification (before any feature is computed, §11):** the AAPL-style spot check —
the four standalone quarters of a fiscal year must sum to the reported annual — on 5
names, plus a count of how many name-tag series fail the sum check and why. A failed
sum check on a series excludes that series (the name's TTM for that tag is missing)
and is recorded; it does not trigger a re-derivation of the rule.

## §5 Features — frozen list (13 features + 2 missingness indicators — D-4: F7/F8 dropped, P5 redefined)

All features are computed at each formation month-end T (last trading day of the
month) from data available under §4.1 (fundamentals) and prices through the prior
trading day T−1 (so the signal is computable before the T close). "Latest" below means
latest filed value with availability date ≤ T (and within the 15-month staleness rule).

### §5.1 Fundamentals (TTM flow unless noted)

**D-4 (2026-12-01): F7 (earnings yield) and F8 (book/market) are DROPPED — valuation
ratios need share counts, which three verification rounds showed cannot be made clean
enough (D-1/D-2/D-3). The valuation family is unavailable in this test.**

| # | Feature | Formula |
|---|---|---|
| F1 | ROE | TTM NetIncomeLoss / latest StockholdersEquity |
| F2 | ROA | TTM NetIncomeLoss / latest Assets |
| F3 | Accruals | (TTM NetIncomeLoss − TTM operating cash flow) / latest Assets |
| F4 | Leverage | (latest Assets − latest StockholdersEquity) / latest Assets (total liabilities / assets via the identity; bare `Debt` does not exist) |
| F5 | Revenue growth | TTM Revenue / TTM Revenue 12 months ago − 1 (the 12-months-ago TTM is the TTM available at T − 12 months) |
| F6 | Net-income growth | TTM NetIncomeLoss / TTM NetIncomeLoss 12 months ago − 1; **missing if the prior TTM ≤ 0** (a growth rate off a non-positive base is meaningless) |
| F9 | Gross margin | TTM GrossProfit / TTM Revenue (thin — §5.3) |
| F10 | R&D intensity | TTM ResearchAndDevelopmentExpense / TTM Revenue (sector-specific — §5.3) |

### §5.2 Price features (raw closes; dividends excluded by design, same accepted simplification as #87/#88)

| # | Feature | Formula (td = trading days; closes through T−1) |
|---|---|---|
| P1 | Momentum 1m | close(T−1) / close(T−1 − 21td) − 1 |
| P2 | Momentum 6m | close(T−1) / close(T−1 − 126td) − 1 |
| P3 | Momentum 12-1 | close(T−1 − 21td) / close(T−1 − 273td) − 1 (12-month momentum skipping the most recent month) |
| P4 | Volatility | sd of daily raw returns over the prior 63 trading days × √252 |
| P5 | Dollar volume | Mean daily dollar volume over the prior 21 trading days = mean(volume × close). **D-4 (2026-12-01): redefined from turnover (volume / shares) — shares are not used in this test.** A shares-free liquidity proxy. |

### §5.3 Missingness policy (frozen pre-signal — no decision after seeing numbers)

- **Core features F1–F6, F9*, F10*, P1–P5:** if ANY is missing for a name-month, the
  name-month is EXCLUDED from that month's training rows and from that month's ranking.
  No imputation for core features. (*F9/F10 under the thin-feature rule below.)
- **Thin features F9, F10:** if missing, impute the **same-month cross-sectional median**
  across the month's qualifying names, and set the corresponding missingness indicator
  (M1 for F9, M2 for F10) to 1 (0 otherwise). The indicator carries the information
  that the name does not report the item (itself sector-informative, e.g. banks do not
  report gross profit). No sector data is needed — the imputation is cross-sectional,
  not sectoral, by design (sector history for departed index members is not reliably
  available; the indicator does the sector work).
- **Negative book equity:** latest Equity ≤ 0 makes F1 (ROE) undefined → the name-month
  is excluded (core-feature missing). (F8 is dropped under D-4, so no B/M rule is needed.)
- **TTM gaps:** §4.2 rule 5 — fewer than 4 consecutive standalone quarters → TTM
  missing → name-month excluded.
- **Shares / market cap:** NOT used anywhere in this test (D-4). No share tag, market-cap
  filter, or shares-based feature exists in the engine. The panel's shares columns
  remain as audit artifacts only.

### §5.4 Feature preprocessing (frozen)

Each feature is **cross-sectionally rank-transformed to uniform [0,1] within each
feature-month** (average ranks for ties) before training and before prediction. The
transform uses only that month's names — no leakage — and neutralises outliers and
cross-time scale drift. The two indicators (M1, M2) are 0/1 and are NOT rank-transformed.
The model therefore sees 15 inputs (13 rank features + 2 indicators) per name-month.

## §6 Model — one primary, frozen hyperparameters

- **Primary model: `HistGradientBoostingRegressor`** (scikit-learn 1.9.1). Chosen
  because the guardrail's whole point is nonlinear interactions — a penalised logistic
  (linear) model cannot express them, and would test a different, weaker claim. No
  model selection after seeing OOS: there is exactly one primary model.
- **Hyperparameters (frozen):** `max_iter=300`, `learning_rate=0.05`,
  `max_leaf_nodes=31`, `min_samples_leaf=50`, `l2_regularization=1.0`,
  `early_stopping=False`, `random_state=42`, loss `squared_error`. No other
  hyperparameters are set (all remaining values are library defaults for 1.9.1).
- **Target (label):** next-month excess price return = (close(T_{m+1})/close(T_m) − 1)
  − (SPY close(T_{m+1})/SPY close(T_m) − 1), raw closes, dividends excluded (same
  basis as the book's P&L, §8). The label is the RAW excess return, not
  rank-transformed; the market component is removed by the SPY subtraction.
- **Prediction → ranking:** at each formation, the trained model scores every qualifying
  name; names are ranked by predicted excess return (descending). Ties (near-impossible
  for continuous GBM scores) break by ticker alphabetical, deterministically.
- **No performance-based sizing anywhere** (Lesson 4, hard ban). Sizing is equal weight
  within decile, set by the sort — never by any sleeve's or the model's own recent P&L.

## §7 Walk-forward — expanding window, OOS 2015-01 → 2026-10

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
- **Blocks (Protocol W, 9 blocks):** the 142 OOS months are split into 9 contiguous
  spans; sizes differ by at most 1; the earliest blocks get the extra month
  (7 blocks of 16 months, 2 blocks of 15 months). Block consistency: net return > 0 in
  ≥ 5 of 9 blocks.

## §8 Portfolio construction, costs, and trade accounting

- **Formation:** at each formation close T_m, long the top decile by predicted excess
  return, short the bottom decile. Decile size = max(10, floor(N/10)) names per side,
  N = qualifying names that month (~45–50 per side expected).
- **Sizing:** $10,000 book, $5,000 long / $5,000 short (dollar-neutral, 100% gross),
  equal weight within each decile side. No leverage, no gross-cap breach (100% ≤ 150%).
- **Borrow:** shorting S&P 500 large caps is assumed available, as in #100 — stated as
  an assumption, NOT verified. If this test passes, the borrow check is part of the
  Protocol L validation (same treatment as #100); borrow was never verified for any
  short-leg claim in this project, and 85.6% of #100's shorts were unverifiable from
  free sources.
- **Hold:** 1 month, to the next formation close. A name that stays in its decile is
  treated as a new trade each month (the #88 convention: a roll is a round-trip; each
  name-month is one trade in the trade list).
- **Costs:** 0.05% round-trip on turned-over notional (Protocol W realistic equities
  cost). **Charged at exit:** a name-month trade whose exit closes the position (the
  name leaves the book next month, or the window end) carries 0.05% of its exit value;
  a name-month trade that continues into the next month carries 0. The sum over all
  trades is exactly 0.05% × (value of all exits) = one round-trip per completed
  position. Turnover (fraction of book value entering + leaving each month) is reported
  monthly.
- **P&L basis:** price-only, raw closes (round-11 rule — adjclose is never a trade
  price). Dividends excluded by design (same accepted simplification as #87/#88,
  applying equally to longs and shorts).
- **Per-trade record (the ruler's unit):** one name held one month = one trade.
  Recorded per trade: name, side, entry date, exit date, entry price, exit price,
  gross $, cost $, net $, net %. Expected ~7,100 trades (~50 positions/month × 142
  months; decile ≈ 25 names/side at N ≈ 255/month).
- **Equity curve:** monthly portfolio net returns (after costs), from the $10,000 book.
  Max drawdown is read off this curve (bar ≤ 15%).

## §9 Judging — Protocol W + Ruler v2, plus the two ablations and the placebo

### §9.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is ONE check.
A not-read check (denominator guard binds) is NOT a pass. Pass = all 8 binding checks
pass AND the placebo does not void (§9.4).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return, Jan 2015 – Oct 2026, on $10k |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = label-shuffle retrain (§9.2). This IS the random twin for a learned ranker — the #88 failure mode, made binding |
| 3 | Beats benchmark | Reported, never a fail | No | Cash 0% (dollar-neutral leg, ruler §3). Equal-weight S&P 500 price B&H reported as a diagnostic |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes | Expected ~7,100 |
| 6 | Max drawdown | ≤ 15% | Yes | On the monthly net equity curve |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set) is a reported diagnostic only. Month-close share: all positions close monthly, so a month's share is that month's net P&L share of pooled — the check reads as a temporal-concentration check, which is its intent here |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §7 |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series (§8). Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Cross-sectional correlation caveat (stated pre-signal, not discovered later):** the
per-trade t treats ~7,100 name-months as independent, but positions within a month
share factor exposure, so the true sampling noise is larger than the per-trade t
implies. Two guards are reported alongside and are part of the verdict's reading:
(a) the A1 ablation (§9.2) — if the learned ranker does not beat its random twin,
the t is meaningless; (b) a **monthly-portfolio t** (t on the 142 monthly portfolio
net returns) reported as a diagnostic. The per-trade t remains the binding test (the
#88/#87 convention for portfolio tests), but a pass whose monthly t is < 2.0 is
flagged in the report as "position-level significance only" and earns no stronger
reading than that.

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL; thin fail
(<150) = INCONCLUSIVE. A pass is a pass subject to fragility (§9.5) and validation
(§13). A gate pass voided by the placebo is VOID — the void supersedes the gate
verdict (the #86/#90/#93 precedent).

### §9.2 Ablation A1 — random ablation (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL pipeline (same features, same rank transform, same
  hyperparameters, same walk-forward retrains, same decile formation, same costs) with
  the training labels shuffled — a permutation of the label column **within each
  training feature-month** (so each month's label distribution is preserved and only
  the name→label assignment is destroyed). The model learns noise; the portfolio is
  the random twin.
- **Seeds:** seed 42 is the binding comparison (check 2); seeds {7, 123, 2024, 555}
  are also run and the 5-seed median is reported. Five full walk-forward retrains.
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS return (check 2).
  If A0 fails check 2, the ML adds nothing — whatever the t-stat says — and the verdict
  cannot be a pass. This is the #88 failure mode, and it is binding here by design.

### §9.3 Ablation A2 — hand-built factor ablation (isolates what ML adds over #88)

- **Construction (D-4, 2026-12-01 — quality-only):** the #88 F-b construction CANNOT
  be replicated — its value leg (B/M) needs share counts, which are not used in this
  test. A2 is therefore the **quality leg only**: ROE (TTM NI / latest Equity), long
  top decile / short bottom decile, equal weight, dollar-neutral, monthly rebalance,
  same costs, same OOS window, same universe and panel as A0. **One documented
  difference from #88:** #88 used annual NI from the latest 10-K; A2 uses TTM NI from
  the #102 panel (the panel-consistent version of the same leg). The low-vol leg is
  NOT included (F-b, not F-a — the pure long/short factor pair, so a combined pass
  cannot be carried by a long-only leg's market beta). The value leg is unavailable,
  not omitted by choice — recorded here so the ablation's scope is honest: A2 isolates
  ML vs hand-built QUALITY only; the ML-vs-value comparison cannot be run on this data.
- **Reading (reported, not binding):** A2's pooled return, t, and gate are reported
  alongside A0's. If A0 ≈ A2 (pooled returns within 1pp of each other), ML adds nothing
  over hand-built quality — the verdict, if a pass, is recorded as a pass of the
  quality sort, not of ML. If A0 beats A2 decisively AND beats A1, ML adds something
  neither chance nor hand rules provide.

### §9.4 Placebo — prediction shuffle within month (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), for each OOS month, permute
  the model's predicted scores across that month's universe names (a fresh permutation
  per month per perm), form top/bottom deciles from the PERMUTED scores, and trade the
  REAL next-month returns with the real cost rule (§8). The portfolios are rebuilt from
  shuffled predictions — the placebo return is a real distribution, not a permuted net
  (Lesson 1, #99 template). No retraining is involved (the trained models are reused;
  only the score→name assignment is shuffled).
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor fail) and
  supersedes the gate verdict.
- **What the placebo tests:** selection, not timing — whether the decile spread beats
  random name selection given the realised return distribution. (A month-shuffle
  placebo would be the wrong instrument here: fundamentals are slow-moving, so
  month-shuffled rankings would resemble real rankings and void spuriously on
  persistence rather than on the absence of an edge.)
- **Known asymmetry (stated pre-signal):** shuffled deciles turn over more than real
  deciles (real rankings are persistent; shuffled ones are not), so placebo portfolios
  pay slightly more in exit costs (~0.03%/month by the probe's turnover reasoning).
  The asymmetry makes void triggers marginally HARDER to fire and is immaterial
  (~0.03%/month vs typical monthly returns); it is stated here rather than corrected
  by borrowing the real cost series, which would break the rebuild principle.
- **Reported:** permutation count, seed, median/p5/p95 placebo return and t, share of
  perms with t ≥ 2.0, median placebo DD.

### §9.5 Fragility — Protocol R, variations V1–V6 (F reported with the verdict)

V1 cost stress 0.30% (re-score the same trade list with 0.30% exit cost — the
positions do not change, the model does not depend on costs); V2 half costs (0.025%);
V3 DD 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%); V5 6
blocks (re-bucket the 142 OOS months into 6 spans, ≥ 4/6 positive); V6 random median
of A1 seeds {42, 7, 123} (A0 must beat the median too, else the variation flips).
F = number of variations that flip the verdict. A pass with F > 0 is FRAGILE and earns
Protocol L validation, not admission (Lesson 11). A robust pass needs base pass AND
F = 0.

## §10 Power — stated pre-signal (Lesson 8)

- **Nominal (per-trade unit):** ~7,100 name-month trades (D-4: ~50 positions/month ×
  142 months; decile ≈ 25/side at N ≈ 255/month); per-trade σ ≈ 9% (single-name
  monthly). Detectable edge at 80% power: δ ≈ 2.8 × 9% / √7,100 ≈ **0.30% per
  position-month**.
- **Conservative (monthly unit):** 142 OOS months; monthly dollar-neutral portfolio
  σ ≈ 3%. Detectable monthly edge at 80% power: δ ≈ 2.8 × 3% / √142 ≈ **0.70% per
  month**.
- **Reading:** the test is powered for a ≥0.7%/month portfolio edge on the conservative
  monthly unit. The per-trade t (§9.1) is the binding test by the project's portfolio
  convention, but the cross-sectional correlation caveat means the honest power read is
  the monthly one — a NULL here rules out a ≥0.7%/month edge, not a 0.30% one. If the
  realised trade count is <150 (not expected), the verdict is INCONCLUSIVE, not NULL.

## §11 Data verification log — written BEFORE any signal is computed

The verification log (`ml_fundamentals_test102/data_verification_log.md`) is written
and complete before any feature or model computation. It verifies, in order:

1. **S&P 500 roster reconstruction:** 5 known membership changes spot-checked against
   Wikipedia and #100's `events.csv`; roster size per year reported.
2. **EDGAR fetch completeness:** CIK mapping rate (mapped / attempted, with the
   fallback chain used); submissions + sub-files fetched per CIK; companyfacts present
   per CIK; raw bytes on disk.
3. **Filing-date join:** the probe's 10/10 check repeated on a fresh sample (5 names ×
   2 tags, incl. pre-2018 accessions via sub-files).
4. **YTD → TTM spot check (§4.2):** four standalone quarters sum to the reported annual
   on 5 names (AAPL FY2024 included — the probe's example); count of series failing
   the sum check and their treatment (excluded, recorded).
5. **PIT leakage check:** 0 violations (no panel row with availability date after its
   month-end) — the probe's check, re-run on the full panel; plus the naive-rule
   contamination share (§4.1).
6. **Yahoo prices:** coverage per name; anchors checked (AAPL 2020-01-02 = $75.09,
   SPY = $324.87); raw closes used as trade prices (Lesson 6 trap checklist:
   split-adjusted closes, window CIK, denominator guard, window-end convention).
7. **Per-date universe:** names per formation month; exclusion counts per month by
   reason (no CIK, no filing, <13m prices, market-cap floor, missing core features);
   `excluded_no_cik` per year (the residual survivorship-bias quantification, §2).
8. **Environment:** sklearn/numpy/pandas/scipy/requests versions; hyperparameters as
   in §6; seeds (42 primary; A1 seeds {42, 7, 123, 2024, 555}; placebo seed 42).
9. **Scale:** raw EDGAR bytes, panel rows/bytes, build timings (fetch, panel, features).
10. **Share-scale acceptance check — VACATED by D-4 (2026-12-01).** The item-10 census
    was run three times (v1: no census; v2: 126 unexplained jumps; v3: 8 unexplained
    jumps vs the <5 bar) and the shares input was then cut under the pre-committed
    stopping point (D-4). No feature, filter, or ablation in this test uses share counts
    or market cap, so the census has nothing left to gate. The v3 census result (19
    jumps, 8 unexplained: trailing-median contamination in ALK/FTNT/REG, cold-start
    adoption in AIZ/PRGO, plus the $5T band binding on genuine NVDA/AAPL months) is
    recorded in the log as the reason for the cut. This item is NOT APPLICABLE to the
    test as run; it is retained here so the record shows what was tried and why it was
    cut, not hidden.

No feature, model, or signal computation happens before this log is complete. If any
check fails, the test BLOCKS until the design is amended (deviation recorded here)
or the data problem is fixed without touching the frozen rules.

## §12 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on 142 monthly rebalances × ~100 names. No single month
should dominate: check 7's month-share bar (≤25%) enforces it, and the largest-month
diagnostic is reported. **Honest caveat, stated now:** the model's predictions are
slow-moving (fundamentals update quarterly), so consecutive months' portfolios overlap
heavily — the 142 months are NOT 142 independent bets. The effective number of
independent bets is lower, and the monthly-portfolio t (§9.1) is the guard against
over-reading the per-trade t. The per-leg diagnostics (long leg alone, short leg
alone, per-decile) are reported so a pass carried by one side is visible, as in #100.

## §13 Paper path — the bar is unchanged

A pass earns Protocol L second-window validation (three non-overlapping sub-windows of
the OOS period, or a forward window if one exists by then); the walk-forward itself is
NOT a second window. The second protocol for the paper bar is named pre-signal:
**Gate C on the pooled trade list** (the #100 validation's naming). Paper trading only
after passing under ≥2 protocols AND surviving second-window validation. Paper only —
live trading is not decided and not in scope.

## §14 Build stages (for the coordinator's execution)

1. **Stage D (data):** fetch S&P 500 roster + EDGAR + Yahoo; build the PIT panel
   (vectorised — sort by availability date, searchsorted per month-end; the probe's
   per-cell loop would take ~40–80 min at this scale); build TTM + features; write
   the data verification log (§11). Verify the stage before any model code runs.
2. **Stage E (engine):** walk-forward training + prediction (A0), A1 (5 seeds), A2,
   portfolio simulation + costs, placebo (200 perms), fragility re-scores, gate +
   numbers + report. Run ONCE. No tuning after seeing numbers, no re-scores, no
   parameter variations, no model selection after seeing OOS.
3. **Landing:** ARSENAL.md entry as Test #102; report back with verdict, full numbers,
   and file paths. The parent adds the index row and regenerates the frontier.

## §15 Decision log (every decision, dated)

- 2026-12-01 — Probe verdict BUILDABLE WITH CAVEATS accepted; test dispatched as #102
  (parent's task; user's standing instruction: keep iterating, choose when a decision
  is needed).
- 2026-12-01 — Model: HistGradientBoostingRegressor, one primary (guardrail rests on
  nonlinear interactions; a linear model would test a weaker claim). Hyperparameters
  frozen in §6. Library: scikit-learn 1.9.1 in the test venv (system python has no
  sklearn; `.tf-venv` has none either; PEP 668 blocks `--user` installs — a venv is
  the clean route, matching the project's venv precedent).
- 2026-12-01 — Universe: S&P 500 at formation (Wikipedia changes table, #100's method).
  Rejected: today's roster (survivorship-biased — probe-only), S&P 1500 (3.5 GB raw,
  unneeded breadth — 500 names give ~50/decile, and the measured scale stays at
  ~1.7 GB).
- 2026-12-01 — Revenue: per-period frozen priority order (§3), not per-name best-tag
  (a switcher name would lose history under best-tag; priority-per-period keeps
  continuity). Bank fallback `InterestIncome` included with the limitation stated.
- 2026-12-01 — Leverage via the Assets − Equity identity (bare `Debt` does not exist;
  a debt composite would be a second-order approximation of the same identity).
- 2026-12-01 — Missingness: core features exclude the name-month (no imputation);
  F9/F10 median-impute + indicators (cross-sectional median, NOT sector median —
  sector history for departed members is not reliably available; the indicator does
  the sector work).
- 2026-12-01 — P&L basis: price-only, raw closes, dividends excluded (#87/#88
  convention). Label: next-month excess price return vs SPY (same basis as the book).
- 2026-12-01 — Placebo: prediction shuffle within month (tests selection, the actual
  claim). Rejected: month-shuffle (fundamentals are slow-moving — it would void
  spuriously on persistence, not on the absence of an edge).
- 2026-12-01 — A1: label shuffle within training month, 5 seeds (42 binding, median
  reported). A2: #88 F-b on #102's panel/universe (TTM-based ROE — documented
  difference from #88's annual-NI legs). Low-vol leg excluded from A2 (F-b, not F-a).
- 2026-12-01 — Costs charged at exit (one round-trip per completed position; exact,
  auditable). Window-end force-close pays cost and is excluded from close shares.
- 2026-12-01 — Second protocol for the paper bar named pre-signal: Gate C on the
  pooled trade list.
- 2026-12-01 — Design FROZEN. No signal computed under it.
- 2026-12-01 — Stage D verification BLOCKED on two frozen-design defects (D-1 shares
  scale, D-2 revenue tag name) — both found before any signal, both verified by the
  coordinator against the on-disk data. Design amended pre-run (deviations D-1/D-2
  recorded above): dei cover-page tag as primary shares source + scale-normalisation
  for the us-gaap fallback + median tie-break + jump-census acceptance check (§11
  item 10); revenue item 1 corrected to `...ExcludingAssessedTax`. Neither amendment
  is a choice made after seeing a result — no feature, model, or signal exists yet.
  Stage D rebuild dispatched to re-run the panel + universe under the amended rules.
- 2026-12-01 — Rebuild STILL BLOCKED (D-3): the dei tag is not clean — 126 unexplained
  jumps vs the <5 bar (119 dei-driven: typos, placeholders, subsidiary/wrong-class
  counts). Coordinator verified the census and inspected the raw data (Berkshire dei
  has only 7 entries, all Class-A count, ending 2011; BRK-B has a price file, so its
  wrong shares matter; CMG/NVDA <$1B months are split artifacts). Design amended
  pre-run (deviation D-3): split-adjustment of shares (§3.1), trailing-only jump-guard
  (§3.2), plausibility band [$500M, $5T] (§3.3); item-10 rationale corrected; filter-4
  floor subsumed by the band. Pre-committed stopping point recorded: if the census
  still fails, cut the shares-dependent inputs (floor, F7, F8, P5→dollar volume, A2
  value leg) with no further cleaning round. Stage D rebuild v3 dispatched.
- 2026-12-01 — Rebuild v3 STILL BLOCKED: census 165 → 19 jumps but 8 unexplained vs
  the <5 bar (trailing-median contamination ALK/FTNT/REG; cold-start adoption AIZ/PRGO;
  CME filing-straddle split leak; $5T band binding on genuine NVDA/AAPL months).
  Pre-committed stopping point APPLIED (deviation D-4): cut the shares-dependent
  inputs — filter 4 removed, F7/F8 dropped, P5 redefined as mean daily dollar volume,
  A2 quality-only, item 10 vacated. No bar lowered; the recorded consequence is the
  consequence applied. The test proceeds on 13 features + 2 indicators. Universe v4
  rebuild (no floor/band, no shares in the core flag) dispatched; panel needs no
  rebuild (v3 non-shares columns final).

---

**Deviation log (pre-run; no signal computed under this design):**

- **D-1 — Share-count scale (2026-12-01, found by Stage D verification, corrected
  before any signal).** The §3 shares tags (`CommonStockSharesOutstanding` etc.) are
  not consistently scaled: 130 tickers show >5× month-to-month jumps in computed market
  cap (~1,000× both directions; e.g. MCD $218B → $214K Feb 2024; AAPL $16.8B → $16.5M
  Apr 2014), with zero/negative values and multi-context conflicts. The §2 filter-4
  floor as computed falsely excluded 63 tickers / 755 name-months (incl. AAPL, NVDA,
  MCD), and F7/P5 would have inherited the errors. Splits ruled out as the cause (max
  clean split 50×; failures need ~1,000×). **Correction:** primary shares tag is now
  `dei:EntityCommonStockSharesOutstanding` (cover-page, unit "shares", full count —
  verified by the coordinator on disk: present in 775/814 facts files; AAPL 71 entries
  0.86B–17.0B full counts, MCD 0.71B–1.09B smooth, MSFT 7.4B–8.9B smooth); us-gaap
  chain is fallback-only with the scale-normalisation rule (modal decade, rescale by
  powers of 1,000 beyond 100×, ≤0 → missing) and the median tie-break for same-filing
  conflicts. Acceptance check added to §11 (market-cap jump census, <5 unexplained
  jumps or the test blocks). This is a data-source correction, not a choice made after
  seeing any result — no feature, model, or signal exists yet.
- **D-2 — Revenue tag name (2026-12-01, found by Stage D verification, corrected
  before any signal).** Priority item 1 was written as
  `RevenueFromContractWithCustomerExcludingTaxes`, which does not exist (0/814 facts
  files — verified by the coordinator on disk). The real US-GAAP tag is
  `RevenueFromContractWithCustomerExcludingAssessedTax` (520 files). 242 companies lost
  their revenue series at the ASC 606 switch (~2018–19) under the wrong name, and the
  OOS universe realised 131–201 names/month (mean 160.1) instead of ~450–500.
  **Correction:** item 1 replaced with the correct tag at the same #1 priority — same
  concept (revenue excluding assessed taxes), correct taxonomy name. The design's
  evident intent (item 1 = the ASC 606 revenue tag) is preserved. Pure factual
  correction; no signal exists yet.
- **D-3 — Shares need split-adjustment, a jump-guard, and a plausibility band
  (2026-12-01, found by the §11 item-10 census on the v2 rebuild, corrected before any
  signal).** The D-1 amendment's premise ("dei is a full count by construction") is
  false as a correctness guarantee. The v2 census found 165 jumps >5×, 126 unexplained
  (119 dei-driven, 7 fallback-driven) vs the <5 bar. The dei tag carries five bad-value
  modes: single-filing 10³×/10⁶× typos (80 jumps in spike families alone — e.g. AEP
  2011 Q1 `481,790,955,000,000`; ORCL 2012 Q1 `4,819,056,000,000,000`); 1/100/1000
  placeholders; subsidiary-CIK counts (APA old CIK dei=1000 from 2024, 43 months);
  wrong-class counts (BRK.B Class-A count, ~1,000× understated, census-blind — and
  its dei series has only 7 entries, all 2010–2011); consistently-wrong-scale fallback
  values (BKR, millions-scale, 31 months — the modal-decade rule fixes outliers only,
  not a consistently-wrong scale). Separately, the v2 census showed the item-10
  rationale was wrong: genuine splits DO produce jumps under an unadjusted
  construction (Yahoo prices are retroactively split-adjusted; shares are not), and
  the unadjusted series understates pre-split market caps by the split factor for all
  splitters (CMG 149 months and NVDA 82 months below $1B are split artifacts).
  **Correction (§3.1–§3.3):** (1) split-adjust every shares observation by the
  cumulative split factor for splits after its `end` date (Yahoo chart-meta split
  events); (2) trailing-only jump-guard — a value >5× from the trailing-6-month median
  of raw values is rejected, carry forward the last accepted value (typos/placeholders
  never adopted; genuine level changes adopted after ~2–3 filings when the median
  flips); (3) plausibility band — split-adjusted computed market cap must lie in
  [$500M, $5T], else shares missing that month (backstop for census-blind persistent
  errors). The §2 filter-4 floor is subsumed by the band. Item-10 rationale corrected;
  acceptance unchanged (<5 unexplained jumps).
  **Pre-committed stopping point:** if the item-10 census STILL fails after this
  amendment, the shares-dependent inputs are dropped — the §2 filter-4 floor is
  removed, F7 (earnings yield) and F8 (book/market) are dropped from the feature list,
  P5 (turnover) is replaced by mean daily dollar volume (volume × price, shares-free),
  and the A2 ablation's value leg is dropped (A2 becomes quality-only) — and the test
  proceeds on the remaining features with NO further shares-cleaning round. Three
  rounds on one input is the limit; the fourth round is a cut, not a fix.
- **D-4 — The cut (2026-12-01, applied per the pre-committed stopping point).**
  The v3 census still failed: 19 jumps, **8 unexplained vs the <5 bar** (down from
  126), via two verified guard-failure mechanisms — (i) trailing-median contamination
  (ALK/FTNT/REG: a 10³× typo latest-filed for 3 months flips the 6-month median to the
  midpoint, so the typo is adopted and the episode persists 6–10 months; the band
  does not catch them — $2.4–4.0T sits inside [$500M, $5T]); (ii) cold-start adoption
  (AIZ's first value is a 10³× typo, $3.69T; PRGO's first is a round 2.0B placeholder,
  $278B — both inside the band, accepted with <2 trailing values). Two further
  findings: the §3.1 adjustment leaks on filing-straddle splits (CME's Q2-2012 10-Q
  reports a post-split count keyed off a pre-split fiscal end — multiplied twice, 2
  split jumps remain); and the $5T upper band binds on genuine mega-caps (NVDA 5
  months $5.08–5.48T, AAPL 1 month $5.07T — the band removes the largest names exactly
  when they are largest; NVDA is missing_core at 2026-09-30 on missing shares alone).
  The amendment DID fix a lot (165 → 19 jumps; all v2 split jumps gone except CME;
  CMG/NVDA pre-split market caps correct), but 8 > 5, and the remaining failures need
  a fourth rule (centered median, stricter cold-start, tighter band) — exactly the
  fourth cleaning round the stopping point forbids. **The cut is therefore applied
  as pre-committed, before any signal:** §2 filter 4 removed; F7 and F8 dropped;
  P5 redefined as mean daily dollar volume; A2 becomes quality-only; §11 item 10
  vacated (shares unused — the v3 census stands in the log as the reason for the
  cut, not as a blocking failure). The test proceeds on profitability, accruals,
  leverage, growth, and price features (13 features + 2 indicators = 15 inputs).
  No bar was lowered: the <5 acceptance was not met, and the consequence recorded
  pre-signal (cut the inputs) is the consequence applied.
