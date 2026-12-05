# Test #109 — Actual share repurchases (executed buybacks), stocks at breadth

**Status: FROZEN 2026-12-01. Amended pre-signal 2026-12-01 (D-109-2); no signal computed under any version of this design.**
**Pre-registration for test #109 of Project: Arsenal.**
**Parent documents:** `arsenal/research/buyback_probe.md` (BUILDABLE, both constructions —
this test is construction (b), actuals; construction (a), announcements, is test #108,
running in parallel under a separate coordinator),
`arsenal/design/ml_fundamentals_test102_preregistration.md` (§§2, 4, 8, 9 reused
verbatim unless stated otherwise),
`arsenal/lessons_learned_tests_1_100.md`, `arsenal/design/ruler_v2.md`,
`arsenal/design/ruler_c10_review.md` (revised C10 in force).

## §0 Guardrail — what a positive would rule out

"If this comes back positive, it rules out that actual repurchase intensity carries no
edge — a new signal (executed buybacks, not announcements) on data #102 never used as
a signal, with a mechanism (management returning cash at scale) distinct from
fundamentals ranking and from announcement effects — and it beats its own random twin
through the identical stack."

**Honest headwinds, stated before running:** (a) #102 and #104 both failed powered
NULL on the same stack (monthly cross-sectional ranker, same universe, same costs) —
the stack is not the question here; the signal is. A third NULL on the same stack
says the stack's universe and construction are not where the edge lives, not that
this signal is special. (b) The signal is stale by construction: the 10-Q's
issuer-purchases activity is 1–4 months old when it becomes usable (probe §2). The
literature's buyback effect is fastest around the announcement; for an intensity
effect to survive a 1–4 month lag it must be slow and persistent, not an event
reaction — this test bets on exactly that, and the lag is the reason a NULL here
would be informative rather than a foregone conclusion. (c) The intensity is
sector-loaded by construction: revenue scale differs by sector (retailers carry huge
revenue at thin margins; software the reverse), so the sort will tilt toward
high-margin sectors. The A1 ablation (§9.2) is the guard — a sector tilt that is not
an edge loses to its own random twin. (d) The bottom decile is mostly genuine
non-buyers (intensity exactly 0) — the short leg is a bet against non-buyers, which
inside the S&P 500 includes growth names that reinvest rather than return cash. The
per-leg diagnostics (§9.1) make a one-sided pass visible.

**What this test is not:** not a rescue of any withdrawn result; not a variation on a
closed lens; not the announcement test (#108 — a different signal, a different
coordinator, no shared engines or numbers). Executed-repurchase data has never been
used as a signal in any test. The unit is a monthly cross-sectional ranker at breadth,
not a single rule. **No ML model is used** — this is a hand-built single-factor sort
(§6); a GBM on one feature would be complexity for its own sake, and the
complexity_question.md conclusion (complexity is not the missing ingredient) is
respected by not adding any.

**Scope (D-4 ban, carried forward): NO shares anywhere in this test — no share counts,
no market-cap ratios, no fourth cleaning round.** The D-4 shares data is still dirty
(v3 census: 8 unexplained jumps vs the <5 bar); reusing it would be the forbidden
fourth round. If a feature needs shares, it is cut, not cleaned. §11 item 10 is an
engine audit asserting the ban, not a census.

## §1 Data sources (all free, no key, verified from this VM)

| Source | Use | Status |
|---|---|---|
| EDGAR XBRL companyfacts (`data.sec.gov/api/xbrl/companyfacts/CIK….json`) | Repurchase dollar tags + revenue (values, fiscal period ends, filed dates, forms) | Verified by probe: tag union 48/50 names; `PaymentsForRepurchaseOfCommonStock` 45/50 |
| EDGAR submissions (`data.sec.gov/submissions/CIK….json` + sub-files) | Filing dates per accession (point-in-time join) | Verified by #102 (join 10/10 incl. sub-files) |
| SEC `company_tickers.json` | Ticker → CIK mapping | Verified by #102: 50/50 mapped |
| Wikipedia S&P 500 changes table + current constituents list | Historical S&P 500 membership by date (roster reconstruction, same source and method as #100/#102) | Verified by #100 (414 rows, 361 in-window) and #102 |
| Yahoo chart API (`/v8/finance/chart`) | Daily raw closes + volumes, 2010–2026 | Verified by #102: 50/50 names covered; Yahoo v7 quote endpoint is 401 from this VM and is NOT used |
| SPY (Yahoo) | Market proxy for the EW-B&H diagnostic | Same anchor as all prior tests |

**Environment:** reuse #102's venv (`ml_fundamentals_test102/.venv`, scikit-learn 1.9.1,
numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, requests 2.34.2) if present; if it cannot
be reused, create a matching one and record the versions in the verification log.
No ML library is used by the engine (single-feature sort, §6) — the venv is reused
for version parity, not for a model. User-Agent for EDGAR:
`Project Arsenal devmoose@muse.ai`, ≤10 req/s, 0.2 s sleep between calls.

## §2 Universe — formed per date, survivorship-aware (verbatim #102 §2)

- **Base:** S&P 500 constituents at each formation date, reconstructed by walking back
  from the current constituents list using the Wikipedia changes table (additions /
  removals with effective dates), exactly as #100/#102. The reconstruction is
  re-verified in the data verification log (§11) before any signal: spot-check 5 known
  changes against Wikipedia and against #100's `events.csv`.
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
  3. Yahoo price history ≥ 13 months through the prior trading day.
- **No market-cap filter:** share counts are not used anywhere in this test, so no
  market-cap filter can be computed; S&P 500 membership is the size/liquidity screen.
- **Expected size:** ~450–500 names per formation month. If any OOS month realises
  <300 names, it is recorded in the log; the design does not change.
- **No other selection.** Nothing is selected on returns, on any price, or on any
  feature value.

## §3 Tag mapping — frozen table (probe corrections applied)

### §3.1 Repurchase dollars — the tag union, one tag per (name, fiscal period)

| Priority | Tag | Note |
|---|---|---|
| 1 | `PaymentsForRepurchaseOfCommonStock` | Cash-flow tag, USD. Most complete (probe: 45/50). The standard line item when a company repurchases. |
| 2 | `TreasuryStockValueAcquiredCostMethod` | USD. Fallback only when priority 1 is absent for that period — the APA case (APA buys back under `TreasuryStock*` tags only, 57 pts, and has NO cash-flow tag). |
| 3 | `StockRepurchasedDuringPeriodValue` | USD. Fallback only when priorities 1–2 are absent for that period. |
| 4 | `StockRepurchasedAndRetiredDuringPeriodValue` | USD. Fallback only when priorities 1–3 are absent for that period. |

**One tag per (name, fiscal period), chosen by the frozen priority order — never by
which tag "looks best", and never summed across tags.** The same dollars reported
under two tags are never double-counted: the priority rule takes exactly one. The
order is a convention (priority 1 is the most complete and the standard cash-flow
line), not a claim that one tag measures a different quantity — all four are "dollars
spent repurchasing common stock" in the period. **Shares tags are NOT used**
(`TreasuryStockSharesAcquired`, `StockRepurchasedDuringPeriodShares`,
`StockRepurchasedAndRetiredDuringPeriodShares`) — shares are banned (§0). The
authorised-amount tags (`StockRepurchaseProgramAuthorizedAmount1`,
`StockRepurchaseProgramAuthorizedAmount`) are NOT used — the probe verified they are
not an announcement proxy (they lag by weeks and go stale per name).

**YTD behaviour check — SUPERSEDED by D-109-2 (2026-12-01).** No per-tag YTD/quarterly
classification is stated or needed; the `start` field decides each group under the
§3 context-selection rule. The verification log (§11 item 3) now verifies the context
rule (cross-context agreement check) instead of a per-tag behaviour claim. The
§3.1 pre-committed amendment path ("if a tag behaves as per-quarter rather than YTD,
use that tag as-is") is subsumed by D-109-2: the quarterly-context fallback is now
the per-group rule, not a per-tag amendment.

### §3.2 Revenue — verbatim #102 §3

Per-period first tag present, frozen priority order: 1.
`RevenueFromContractWithCustomerExcludingAssessedTax` 2. `Revenues` 3.
`SalesRevenueNet` 4. `RevenueFromContractWithCustomerIncludingAssessedTax` 5.
`RealEstateRevenueNet` 6. `OperatingLeasesIncomeStatementLeaseRevenue` 7.
`InterestIncome`. Flow, TTM (§4). One tag per (name, period), chosen by the frozen
order. The #102 revenue construction is reused verbatim — including its YTD
differencing (§4.2) — and if #102's on-disk panel is reused, it is verified (§11
item 4) rather than trusted.

### §3.3 Total assets — for the sensitivity check only (§9.3)

`Assets` (stock, balance sheet, latest filed). Used ONLY by the reported sensitivity
(§9.3), never by the primary signal. No other tag is read by the engine.

**Restatement policy (verbatim #102 §3):** for the same (name, tag, fiscal period),
the latest-filed value supersedes earlier filings. A restated value enters only once
its own filing date arrives (§4). **Same-filing conflict rule (D-109-2, 2026-12-01 — REPLACES the #102 median
tie-break, which Stage D verification showed is wrong for these tags; see Deviation
log).** Conflicting values for one (name, tag, fiscal period) in the same filing are
NOT disagreements about one quantity — they are different quantities in different
XBRL contexts, distinguished by the entry's `start` field (verified on disk by the
coordinator: AON FY2025 treasury Q2 carries $500M with `start` 2025-01-01 (YTD) and
$250M with `start` 2025-04-01 (quarterly) in one filing; the retired-value tag's
FY2025 10-K carries $1,000M with `start` 2025-01-01 (the year's flow) and $26,200M
with `start` 2012-04-01 (cumulative balance since 2012)). A median across contexts
blends them into a value appearing in no filing and is FORBIDDEN. **Frozen rule, per
(name, tag, fiscal year, fiscal quarter) group from the winning filing (latest filed,
per the restatement policy):** let FY start be the `start` of the entries whose `end`
is the fiscal year's first quarter-end (equivalently, the day after the previous
fiscal year's 10-K period end). Select the entry with the earliest `start` that is
≥ FY start (in-year contexts only; entries with `start` < FY start are cumulative
balances and are ignored). If that earliest in-year `start` equals FY start, the
value is a YTD value (differenced per §4.2). If it is later than FY start, the value
is a standalone quarterly value (used as-is, no differencing; §4.2 step 3). If no
entry has `start` ≥ FY start, the fact is missing for that period. If several entries
share the selected `start` (same context, same quantity — e.g. duplicates), take
their MEDIAN (the median is legitimate within one context; it is forbidden across
contexts). **The rule is per-group, not per-tag:** a tag's behaviour varies by name
and by filing (AON's retired tag is quarterly in 10-Qs and annual-flow in the 10-K),
so no per-tag YTD/quarterly classification is stated — the `start` field decides
each group. **This rule applies to ALL flow tags in this test (repurchase tags and
revenue tags).**

**Duplicate facts (probe §2):** the same (period-end, value) is re-filed in later
filings' comparative columns (AAPL FY2024 $94.95B filed 2024-11-01, 2025-10-31, and
2026-11-03). Take the EARLIEST filed date per value — the point-in-time rule needs
it. (This is the same rule as #102's restatement policy read from the other side:
latest-filed value wins per period; earliest filed date is the availability date.)

## §4 Point-in-time rule and the YTD → standalone-quarter → TTM construction

### §4.1 Point-in-time rule (frozen; the leakage control — verbatim #102 §4.1)

A fundamental enters the feature set only on its **availability date = EDGAR filing
date + 1 trading day**. Fiscal period end is NEVER the availability date. Trading days
are SPY's Yahoo bar dates. **Staleness rule (same 15-month rule as #88 §3.2 / #102
§4.1):** a fundamental is usable only if its filing date is within 15 months of the
formation date; older values are treated as missing.

### §4.2 10-Q flow items are year-to-date — the differencing step (verbatim #102 §4.2)

10-Q flow values are YTD for the fiscal year, not standalone quarters (probe spot
check, AAPL FY2026: Q1 $24.70B, 6M $36.99B, 9M $62.09B, FY $86.39B — standalone
quarters 24.70 / 12.29 / 25.10 / 24.30, summing to the reported annual, verified).
The build MUST difference YTD values into standalone quarters and sum the last four
into TTM before ANY intensity is computed. Balance-sheet (stock) items — Assets — are
point-in-time as filed and need no such step.

**Frozen construction, per (name, flow tag):**
1. Collect facts with form 10-K (annual) or 10-Q (YTD), fiscal period end, value,
   filed date. Dedupe by (fiscal year, fiscal quarter) — latest filed wins (§3).
2. Fiscal-year assignment: a 10-Q belongs to the fiscal year whose 10-K period end is
   the next 10-K period end at or after the 10-Q's period end.
3. Standalone quarter (sequential, D-109-2): process each fiscal year's quarters in
   order, maintaining the running sum of standalone quarters so far. A YTD value's
   standalone = YTD value − running sum before it (Q1 = YTD(Q1) − 0; Q2 = YTD(Q2) −
   standalone(Q1); Q3 likewise; the 10-K annual is the YTD value for Q4, so standalone
   (Q4) = annual − running sum of Q1–Q3). A quarterly-context value's standalone = the
   value itself, used as-is, and it adds to the running sum. This is identical to the
   original differencing when all YTD contexts exist, and generalises it to groups
   where only the quarterly context is reported.
4. Availability of a standalone quarter = (latest filed date among the facts used to
   compute it) + 1 trading day. A quarter is available only once every fact it was
   differenced against has been filed.
5. **TTM at date d** = sum of the 4 most recent standalone quarters whose
   availability dates are ≤ d. **TTM requires 4 consecutive standalone quarters; a gap
   makes TTM missing** (the name-month is then excluded under §5.3 — no partial TTM,
   no annualisation of fewer quarters).

**Verification (before any signal is computed, §11):** the AAPL-style spot check —
the four standalone quarters of a fiscal year must sum to the reported annual — on 5
names for the repurchase tag (AAPL FY2026 included — the probe's example), plus a
count of how many name-tag series fail the sum check and why. A failed sum check on
a series excludes that series (the name's TTM for that tag is missing) and is
recorded; it does not trigger a re-derivation of the rule.

## §5 The signal — buyback intensity (one feature, frozen)

**Intensity (the ONLY feature):** TTM repurchase dollars (§3.1, §4.2) / TTM revenue
(§3.2, §4.2). Both are TTM flows from the same filings, on the same availability
dates, needing no shares. It measures the share of a year's sales returned to
shareholders via executed buybacks.

**Denominator choice — decided pre-signal, with the alternatives recorded:** revenue
is chosen over operating cash flow (rejected: OCF can be near zero or negative,
which makes the ratio unstable and the sort meaningless for those names) and over
total assets (rejected for the primary: a stock denominator against a flow numerator
is a scale mismatch across time, and assets are reserved for the §9.3 sensitivity so
the primary and the sensitivity test different scales). Revenue is a flow on the same
period basis as repurchases, available for ~48/50 names, and strictly positive for
operating companies. **The sector-loading caveat is accepted and stated (§0(c)) —
the sort will tilt toward high-margin sectors, and the A1 ablation is the guard.**

**Zero rule (frozen):** a name with filed 10-K/10-Qs and NO repurchase dollar tag
fact in the TTM window has intensity exactly 0 — a genuine non-buyer (the cash-flow
statement would carry the line if the company repurchased; the probe's audit found
the two tag-less names, AAT and ACAD, also carry no authorisation tag, i.e. plausibly
genuine non-buyers, not a data gap). Zero is a valid intensity, not a missing value:
the bottom decile will be mostly zeros, by design. A name with SOME repurchase facts
but an incomplete TTM window (a gap — §4.2 rule 5) is EXCLUDED (missing TTM), not
zeroed. No imputation anywhere.

**Tie-break (frozen):** names are ranked by intensity descending; ties (near-certain
in the zero mass) break by ticker alphabetical, deterministically (the #102 §6
convention). **Stated plainly:** when the zero mass exceeds a decile, the bottom
decile is an alphabetical subset of non-buyers — the signal carries no information
within the zero group, so any subset is as good as any other, and the A1 shuffle
(§9.2) has the same property, so the comparison is fair.

**Missingness policy (frozen pre-signal — no decision after seeing numbers):** if
either TTM (repurchases or revenue) is missing for a name-month, the name-month is
EXCLUDED from that month's ranking. No imputation. Negative revenue (not expected for
operating companies; if observed) makes the intensity undefined → excluded.

## §6 Construction — monthly cross-sectional ranker (verbatim #102 §§6–8, minus the model)

- **No model.** The ranker IS the sort: at each formation month-end T (last trading
  day of the month), rank qualifying names by intensity (§5) descending. Long the top
  decile, short the bottom decile. Decile size = max(10, floor(N/10)) names per side,
  N = qualifying names that month (~45–50 per side expected).
- **Sizing:** $10,000 book, $5,000 long / $5,000 short (dollar-neutral, 100% gross),
  equal weight within each decile side. No leverage, no gross-cap breach (100% ≤
  150%). **No performance-based sizing anywhere** (Lesson 4, hard ban).
- **Borrow:** shorting S&P 500 large caps is assumed available, as in #100/#102 —
  stated as an assumption, NOT verified. If this test passes, the borrow check is part
  of the Protocol L validation (same treatment as #100); borrow was never verified for
  any short-leg claim in this project.
- **Hold:** 1 month, to the next formation close. A name that stays in its decile is
  treated as a new trade each month (the #88/#102 convention: a roll is a round-trip;
  each name-month is one trade in the trade list).
- **Costs:** 0.05% round-trip on turned-over notional (Protocol W realistic equities
  cost). **Charged at exit:** a name-month trade whose exit closes the position (the
  name leaves the book next month, or the window end) carries 0.05% of its exit value;
  a name-month trade that continues into the next month carries 0. The sum over all
  trades is exactly 0.05% × (value of all exits) = one round-trip per completed
  position. Turnover (fraction of book value entering + leaving each month) is reported
  monthly.
- **P&L basis:** price-only, raw closes (round-11 rule — adjclose is never a trade
  price). Dividends excluded by design (same accepted simplification as #87/#88/#102,
  applying equally to longs and shorts).
- **Per-trade record (the ruler's unit):** one name held one month = one trade.
  Recorded per trade: name, side, entry date, exit date, entry price, exit price,
  gross $, cost $, net $, net %. Expected ~13,000 trades (~90–100 positions/month ×
  142 months).
- **Equity curve:** monthly portfolio net returns (after costs), from the $10,000 book.
  Max drawdown is read off this curve (bar ≤ 15%).
- **Feature months:** month-ends Jan 2010 – Oct 2026. TTM intensity is first
  computable ~2011 for most names (4 quarters of history needed).
- **OOS months:** Jan 2015 – Oct 2026 = **142 months** — the SAME OOS window as #102
  and #104, so the three fundamentals tests are directly comparable. Positions formed
  at the Dec 2014 close are held through Jan 2015; the last formation is Sep 2026,
  held to the Oct 2026 close. Positions open at the window end (2026-10-31)
  force-close, pay the 0.05% cost, and are excluded from month/quarter close shares
  (F-13 convention).
- **Blocks (Protocol W, 9 blocks):** the 142 OOS months are split into 9 contiguous
  spans; sizes differ by at most 1; the earliest blocks get the extra month
  (7 blocks of 16 months, 2 blocks of 15 months). Block consistency: net return > 0 in
  ≥ 5 of 9 blocks.

## §9 Judging — Protocol W + Ruler v2, plus the random ablation, the placebo, and one sensitivity

### §9.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is ONE check.
A not-read check (denominator guard binds) is NOT a pass. Pass = all 8 binding checks
pass AND the placebo does not void (§9.4).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return, Jan 2015 – Oct 2026, on $10k |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = intensity shuffle (§9.2). The deciding check (Lesson 7) |
| 3 | Beats benchmark | Reported, never a fail | No | Cash 0% (dollar-neutral leg, ruler §3). Equal-weight S&P 500 price B&H reported as a diagnostic |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes | Expected ~13,000 |
| 6 | Max drawdown | ≤ 15% | Yes | On the monthly net equity curve |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set) is a reported diagnostic only. Month-close share: all positions close monthly, so a month's share is that month's net P&L share of pooled — the check reads as a temporal-concentration check, which is its intent here |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §6 |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series (§6). Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Cross-sectional correlation caveat (stated pre-signal, not discovered later):** the
per-trade t treats ~13,000 name-months as independent, but positions within a month
share factor exposure, so the true sampling noise is larger than the per-trade t
implies. Two guards are reported alongside and are part of the verdict's reading:
(a) the A1 ablation (§9.2) — if the sort does not beat its random twin, the t is
meaningless; (b) a **monthly-portfolio t** (t on the 142 monthly portfolio net
returns) reported as a diagnostic. The per-trade t remains the binding test (the
#88/#87/#102 convention for portfolio tests), but a pass whose monthly t is < 2.0 is
flagged in the report as "position-level significance only" and earns no stronger
reading than that. **Per-leg diagnostics** (long leg alone, short leg alone) are
reported so a pass carried by one side is visible, as in #100/#102.

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL; thin fail
(<150) = INCONCLUSIVE. A pass is a pass subject to fragility (§9.5) and validation
(§13). A gate pass voided by the placebo is VOID — the void supersedes the gate
verdict (the #86/#90/#93 precedent).

### §9.2 Ablation A1 — random ablation (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL pipeline (same universe, same intensity panel, same
  decile formation, same costs) with the intensity values **shuffled across names
  within each formation month** (a fresh permutation per month per seed; each month's
  intensity distribution — including the zero mass — is preserved and only the
  name→intensity assignment is destroyed). The portfolio is the random twin.
- **Seeds:** seed 42 is the binding comparison (check 2); seeds {7, 123, 2024, 555}
  are also run and the 5-seed median is reported. Five full walk-forwards of the sort
  (no model to retrain).
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS return (check 2).
  If A0 fails check 2, the sort adds nothing — whatever the t-stat says — and the
  verdict cannot be a pass. This is the #88 failure mode, and it is binding here by
  design.

### §9.3 Sensitivity — assets denominator (reported, NOT binding, NOT an ablation)

- **Construction:** the identical sort on TTM repurchase dollars / latest total Assets
  (stock, §3.3), same universe, same costs, same OOS window. One construction only.
- **Reading (pre-registered):** reported as a denominator-robustness diagnostic. The
  verdict rests on A0 + A1 + placebo; the sensitivity cannot pass or fail the test.
  If A0 passes and the sensitivity fails, the result is recorded as
  denominator-dependent; if both pass, the result is recorded as denominator-robust.
  This is NOT an A2 in the #102/#104 sense — there is no ML model here for a hand
  rule to be compared against, so the A2 slot does not exist in this test.

### §9.4 Placebo — intensity shuffle within month (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), for each OOS month, permute
  the intensity values across that month's universe names (a fresh permutation per
  month per perm), form top/bottom deciles from the PERMUTED intensities, and trade
  the REAL next-month returns with the real cost rule (§6). The portfolios are rebuilt
  from shuffled intensities — the placebo return is a real distribution, not a permuted
  net (Lesson 1, #99 template). No retraining is involved (there is no model; only
  the intensity→name assignment is shuffled).
- **Explicit note (stated pre-signal, not discovered later):** for a single-feature
  sort, A1 (§9.2) and the placebo share the shuffle mechanism — there is no model
  whose labels and whose predictions could be shuffled separately, as in #102. They
  differ in purpose and in N (A1: 5 seeds, the matched random twin for check 2; the
  placebo: 200 perms, the void distribution). They are two readings of one instrument,
  not two independent instruments, and the report says so.
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor fail) and
  supersedes the gate verdict.
- **What the placebo tests:** selection, not timing — whether the intensity spread
  beats random name selection given the realised return distribution. (A month-shuffle
  placebo would be the wrong instrument here: intensities are slow-moving — filings
  update quarterly — so month-shuffled rankings would resemble real rankings and void
  spuriously on persistence rather than on the absence of an edge.)
- **Reported:** permutation count, seed, median/p5/p95 placebo return and t, share of
  perms with t ≥ 2.0, median placebo DD.

### §9.5 Fragility — Protocol R, variations V1–V6 (F reported with the verdict)

V1 cost stress 0.30% (re-score the same trade list with 0.30% exit cost — the
positions do not change, the sort does not depend on costs); V2 half costs (0.025%);
V3 DD 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%); V5 6
blocks (re-bucket the 142 OOS months into 6 spans, ≥ 4/6 positive); V6 random median
of A1 seeds {42, 7, 123} (A0 must beat the median too, else the variation flips).
F = number of variations that flip the verdict. A pass with F > 0 is FRAGILE and earns
Protocol L validation, not admission (Lesson 11). A robust pass needs base pass AND
F = 0.

## §10 Power — stated pre-signal (Lesson 8)

- **Nominal (per-trade unit):** ~13,000 name-month trades (~90–100 positions/month ×
  142 months); per-trade σ ≈ 10% (single-name monthly; #102 realised 11.55%, #104
  10.52%). Detectable edge at 80% power: δ ≈ 2.8 × 10% / √13,000 ≈ **0.25% per
  position-month**.
- **Conservative (monthly unit):** 142 OOS months; monthly dollar-neutral portfolio
  σ ≈ 1–3%. Detectable monthly edge at 80% power: δ ≈ 2.8 × 3% / √142 ≈ **0.70% per
  month** (0.23%/month at σ = 1%).
- **Reading:** the test is powered for a ≥0.7%/month portfolio edge on the conservative
  monthly unit. The per-trade t (§9.1) is the binding test by the project's portfolio
  convention, but the cross-sectional correlation caveat means the honest power read is
  the monthly one — a NULL here rules out a ≥0.7%/month edge, not a 0.25% one. If the
  realised trade count is <150 (not expected), the verdict is INCONCLUSIVE, not NULL.

## §11 Data verification log — written BEFORE any signal is computed

The verification log (`buyback_actuals_test109/data_verification_log.md`) is written
and complete before any intensity or ranking is computed. It verifies, in order:

1. **S&P 500 roster reconstruction:** 5 known membership changes spot-checked against
   Wikipedia and #100's `events.csv`; roster size per year reported.
2. **EDGAR fetch completeness:** CIK mapping rate (mapped / attempted, with the
   fallback chain used); companyfacts present per CIK; raw bytes on disk. The fetch
   reuses #102's on-disk companyfacts where present; any CIK missing from disk is
   fetched fresh (≤10 req/s, 0.2 s sleep).
3. **Tag-union coverage on the FULL universe (not just the probe's 50):** per-tag
   coverage by name across all fetched companyfacts; the union coverage (names with
   ≥1 repurchase dollar tag); the APA check (treasury-only names are covered by the
   union, not called non-buyers). **Context-selection verification (D-109-2):** (a)
   the `start`-field census — distribution of selected contexts per tag (YTD vs
   quarterly vs missing) across all winning groups; (b) **cross-context agreement
   check:** for 20 sampled (name, tag, fy, fp) groups where BOTH a YTD context and a
   quarterly context exist in the winning filing, the differenced-YTD standalone must
   equal the quarterly-context value (exact, modulo $1 rounding). Agreement rate is
   reported; ANY disagreement beyond rounding BLOCKS the test pending investigation
   (it would mean the YTD selection is wrong). (c) The AON FY2025 cases are
   re-verified under the amended rule (treasury Q2 → $500M YTD; retired FY → $1,000M
   annual flow) and recorded.
4. **YTD → TTM spot check (§4.2):** four standalone quarters sum to the reported
   annual on 5 names for the repurchase tag (AAPL FY2026 included — the probe's
   example: 24.70 / 12.29 / 25.10 / 24.30 summing to 86.39); count of series failing
   the sum check and their treatment (excluded, recorded). **Stated explicitly
   (D-109-2): the sum check is an arithmetic identity given the construction — it
   catches missing quarters and fiscal-year misassignment, NOT wrong values. The
   value validation is the §11 item 3 cross-context agreement check.** The revenue
   TTM is rebuilt under D-109-2 (the rule applies to all flow tags) and reconciled
   against #102's on-disk panel on a 10-name sample (month-ends Dec 2015–Dec 2025);
   material differences are recorded and the D-109-2 build governs #109's denominator.
   This does not re-score or change #102 in any way.
5. **PIT leakage check:** 0 violations (no panel row with availability date after its
   month-end) — the probe's check, re-run on the full panel; plus the naive-rule
   contamination share (§4.1).
6. **Yahoo prices:** coverage per name; anchors checked (AAPL 2020-01-02 = $75.09,
   SPY = $324.87); raw closes used as trade prices (Lesson 6 trap checklist:
   split-adjusted closes, window CIK, denominator guard, window-end convention).
7. **Per-date universe:** names per formation month; exclusion counts per month by
   reason (no CIK, no filing, <13m prices, missing TTM); intensity availability per
   month (how many names have a computable intensity; how many are true zeros vs
   excluded); `excluded_no_cik` per year (the residual survivorship-bias
   quantification, §2).
8. **Tag-priority audit:** for a sample of 10 name-periods, verify the priority rule
   picks the cash-flow tag when present and the treasury tag only when absent; verify
   no double-counting (the same dollars under two tags are never summed). Record the
   sample.
9. **Environment:** python/pandas/numpy/scipy/requests versions; seeds (42 primary; A1
   seeds {42, 7, 123, 2024, 555}; placebo seed 42).
10. **Scale:** raw EDGAR bytes, panel rows/bytes, build timings (fetch, panel,
    intensity).
11. **Shares-ban audit (the D-4 ban, enforced):** the engine reads NO shares tag and
    computes NO market-cap ratio. Recorded as a grep-level audit of the engine source
    (no reference to any shares tag name, no `shares` column read) plus the panel
    column list. This item gates the run: if the audit finds a shares read, the test
    BLOCKS until the engine is fixed without touching the frozen rules.

No intensity, ranking, or signal computation happens before this log is complete. If
any check fails, the test BLOCKS until the design is amended (deviation recorded here)
or the data problem is fixed without touching the frozen rules.

## §12 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on 142 monthly rebalances × ~100 names. No single month
should dominate: check 7's month-share bar (≤25%) enforces it, and the largest-month
diagnostic is reported. **Honest caveat, stated now:** the intensity is slow-moving
(filings update quarterly), so consecutive months' portfolios overlap heavily — the
142 months are NOT 142 independent bets. The effective number of independent bets is
lower, and the monthly-portfolio t (§9.1) is the guard against over-reading the
per-trade t. The per-leg diagnostics (long leg alone, short leg alone) are reported so
a pass carried by one side is visible, as in #100/#102.

## §13 Paper path — the bar is unchanged

A pass earns Protocol L second-window validation (three non-overlapping sub-windows of
the OOS period, or a forward window if one exists by then); the walk-forward itself is
NOT a second window. The second protocol for the paper bar is named pre-signal:
**Gate C on the pooled trade list** (the #100/#102 validation's naming). Paper trading
only after passing under ≥2 protocols AND surviving second-window validation. Paper
only — live trading is not decided and not in scope.

## §14 Build stages (for the coordinator's execution)

1. **Stage D (data):** fetch S&P 500 roster + EDGAR (reuse #102's on-disk companyfacts
   where present) + Yahoo; build the PIT panel (vectorised — sort by availability
   date, searchsorted per month-end); build TTM repurchases + TTM revenue + intensity;
   write the data verification log (§11). Verify the stage before any ranking code
   runs.
2. **Stage E (engine):** monthly sort + portfolio simulation + costs (A0), A1 (5
   seeds), sensitivity (§9.3), placebo (200 perms), fragility re-scores, gate +
   numbers + report. Run ONCE. No tuning after seeing numbers, no re-scores, no
   parameter variations, no denominator changes after seeing OOS.
3. **Landing:** ARSENAL.md entry as Test #109; report back with verdict, full numbers,
   and file paths. The parent adds the index row and regenerates the frontier.

### §14.1 numbers.json contract (frozen — mirrors #104's flat schema)

Flat JSON. `test`: 109. `verdict`: string. `gate_score`: "X/9". `gate`: dict with keys
`1_return`, `2_beats_random`, `3_beats_benchmark`, `4_gross_gt_cost`, `5_trades`,
`6_dd`, `7_concentration`, `8_blocks`, `9_t` (booleans; row 7 null when the
denominator guard binds). `pooled_return`, `pooled_dollars`, `n_trades`,
`t_per_trade_net`, `mean_net_per_trade`, `mean_gross_per_trade`,
`bootstrap_ci_95` (two-element list), `max_drawdown` (negative),
`monthly_portfolio_t`, `hhi`, `episode_share`, `episode_date`,
`month_close_share`, `quarter_close_share`, `denominator_guard_binds` (boolean),
`blocks` (9-element list), `n_blocks_positive`, `turnover_monthly_mean`,
`placebo_void` (boolean), `placebo` dict (median pooled return, p5, p95, median t,
share of perms with t ≥ 2.0, median DD), `a1` dict (per-seed pooled return, t, n,
gate score; `median_pooled_ret`), `sensitivity_assets_denominator` dict (pooled
return, t, gate score), `legs` dict (long-leg and short-leg pooled return, t, n).
All per-trade pcts and shares stored as FRACTIONS (not percent units); max_drawdown
stored negative. The parent's indexer branch is keyed on `test == 109`.

## §15 Decision log (every decision, dated)

- 2026-12-01 — Probe verdict BUILDABLE (both constructions) accepted; this test is
  construction (b), actuals, as #109 (parent's task; user's standing instruction:
  keep iterating; #108 announcements runs in parallel under a separate coordinator).
- 2026-12-01 — Signal: TTM repurchase dollars / TTM revenue, single intensity.
  Denominator revenue chosen over operating cash flow (unstable near zero/negative)
  and over total assets (stock-vs-flow mismatch; assets reserved for the §9.3
  sensitivity). Sector-loading caveat stated, A1 is the guard.
- 2026-12-01 — Tag union with frozen priority (cash-flow > treasury-value >
  repurchased-value > repurchased-and-retired-value), one tag per (name, period),
  never summed. Shares tags and authorised-amount tags excluded (probe-verified).
  YTD behaviour of non-cash-flow tags to be verified pre-signal (§11 item 3), with a
  pre-committed amendment path if a tag is per-quarter rather than YTD.
- 2026-12-01 — Zero rule: tag-less names with filings are genuine non-buyers
  (intensity 0); incomplete TTM windows are excluded, not zeroed. No imputation.
- 2026-12-01 — No ML model: single-feature sort. A GBM on one feature would be
  complexity for its own sake; the A2 slot does not exist in this test. The §9.3
  sensitivity (assets denominator) is reported, not binding.
- 2026-12-01 — Construction mirrors #102/#104 exactly (monthly, top/bottom decile,
  dollar-neutral, 0.05% at exit, $10k, OOS Jan 2015–Oct 2026, 142 months) so the
  three fundamentals tests are directly comparable.
- 2026-12-01 — A1 and the placebo share the within-month shuffle mechanism (no model
  to distinguish label-shuffle from prediction-shuffle); stated explicitly in §9.4,
  two readings of one instrument, not two independent instruments.
- 2026-12-01 — Second protocol for the paper bar named pre-signal: Gate C on the
  pooled trade list.
- 2026-12-01 — numbers.json contract frozen (§14.1, mirrors #104's flat schema).
- 2026-12-01 — Design FROZEN. No signal computed under it.
- 2026-12-01 — Stage D verification BLOCKED on D-109-2 (median tie-break blends XBRL
  contexts; worker's census + AON evidence; coordinator verified the AON raw facts
  on disk). Design amended pre-run (deviation D-109-2 recorded above): context
  selection by `start` field, sequential running-sum differencing, cross-context
  agreement check added to §11 item 3, sum check re-scoped as an arithmetic identity,
  revenue rebuilt under the same rule. Pre-committed stopping point recorded: a
  second Stage D failure under D-109-2 blocks the test with no further conflict-rule
  round. D-109-1 build correction also recorded (group by fy, fp, accn, end). Stage D
  rebuild dispatched; no signal exists under any version of this design.

---

**Deviation log (pre-run; no signal computed under this design):**

- **D-109-1 — Panel grouping (2026-12-01, found by Stage D, code-only, not a rule
  change).** The panel builder first grouped facts by (fy, fp) and averaged a period
  with its comparative column (AAPL FY2026 Q1 $24.15B vs true $24.70B); fixed to group
  by (fy, fp, accn, end); panel rebuilt, 14 cells changed. No design rule changed.
- **D-109-2 — Same-filing conflicts are different XBRL contexts, not disagreements
  (2026-12-01, found by Stage D verification, corrected before any signal).** The
  frozen median tie-break (borrowed verbatim from #102 §3) assumes conflicting values
  for one (name, tag, fiscal period) are disagreements about one quantity (typos, as
  in #102's shares). For the repurchase flow tags they are different quantities in
  different XBRL contexts, distinguished by the entry's `start` field. Stage D
  verification (worker) documented it; the coordinator verified it against the raw
  companyfacts on disk: AON FY2025 treasury Q2, one filing, one period end, carries
  $500M with `start` 2025-01-01 (YTD) and $250M with `start` 2025-04-01 (quarterly)
  — the panel's median, $375M, appears in no filing; AON FY2025 retired-value 10-K
  carries $1,000M with `start` 2025-01-01 (the year's flow, consistent with
  $250M/quarter) and $26,200M with `start` 2012-04-01 (cumulative balance since 2012)
  — the panel's median, $13,600M, is ~13× the true flow. Census: 3,647 of 56,460
  winning (ticker, tag, fy, fp) groups (6.5%, across 362 tickers) have conflicting
  values with max/min > 2×, including the priority-1 cash-flow tag (547 groups); the
  panel's values for those groups are medians of different quantities. The §11 item 4
  sum check is vacuous under the median (it is an algebraic identity given the
  differencing) and could not have caught this — recorded here so the record shows
  why the check was re-scoped. **Correction (§3, §4.2 step 3, §11 items 3–4):**
  context-selection by `start` field (earliest in-year `start`; FY start → YTD and
  differenced; later in-year `start` → standalone quarterly, used as-is; `start` <
  FY start (cumulative) ignored; no in-year context → missing; median allowed only
  within one context). The rule is per-group, not per-tag, and applies to ALL flow
  tags (repurchase and revenue). The §3.1 pre-committed amendment path (per-tag
  per-quarter behaviour) is subsumed by it. The three open questions from the
  worker's report are resolved here: (a) no YTD context → quarterly-context value
  used as-is, else missing; (b) the retired tag's per-quarter 10-Q behaviour takes
  the quarterly fallback per group, not per tag; (c) revenue is rebuilt under the
  same rule and reconciled against #102's panel on a 10-name sample — this does not
  re-score or change #102. **Pre-committed stopping point:** if the Stage D rebuild
  under D-109-2 still fails verification — cross-context agreement below 100% modulo
  $1 rounding on the 20-group sample, or >10% of winning groups with no in-year
  context, or tag-union coverage below 90% of names — the test BLOCKS, with no
  further conflict-rule round. The context rule is corrected once; a second failure
  means the XBRL context structure is not reliably machine-readable for this signal.
