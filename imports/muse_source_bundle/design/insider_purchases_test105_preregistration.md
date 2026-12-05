# Test #105 — Insider purchases (Form 4 open-market buys), stocks at breadth

**Status: FROZEN 2026-12-01. No signal computed under this design.**
**Pre-registration for test #105 of Project: Arsenal.**
**Parent documents:** `arsenal/research/insider_form4_probe.md` (BUILDABLE — every
caveat handled below), `arsenal/research/ml_fundamentals_probe.md` (point-in-time
discipline), `arsenal/design/ml_fundamentals_test102_preregistration.md` (§4 PIT rule,
§2 universe formation), `arsenal/lessons_learned_tests_1_100.md` (Lesson 7: a screen
must be validated against random, not against zero; Lesson 3: concentration lives in
selection; the timestamp-discipline lesson), `arsenal/design/ruler_v2.md`,
`arsenal/design/ruler_c10_review.md` (revised C10 in force).

## §0 Guardrail — what a positive would rule out

"If this comes back positive, it rules out that insider purchases carry no edge — a
new data family (Form 4) never used in any test, with a mechanism (insiders trade on
private information) that no price or fundamentals test could see."

**Honest headwinds, stated before running:** purchases are rare (P is 7.3% of
transactions in the probe sample, and 15 of the 19 P rows in that sample are a single
DRIP catch-up filing — genuine discretionary purchases are ~1.5% of transactions, and
only 4 of 20 sample names had any); sales dominate purchases ~4.6:1; buys cluster in
time (insiders buy the dip together), so the effective number of independent bets is
far below the trade count; and the fundamentals tests #102/#104 are 0-for-2 — but
those tested fundamentals *ranking*, not insider *information*, so they are a weak
prior against this test, not a direct one. The claim rests on (a) a new data family
no prior test touched, plus (b) a mechanism with a real literature prior
(Lakonishok & Lee 2001; Seyhun 1986; Cohen, Malloy & Pomorski 2012: open-market
purchases by officers/directors predict positive abnormal returns over the following
3–12 months, while sales do not). The design isolates what the insider signal adds
over chance with the A1 random ablation (§9.2) — the deciding check (Lesson 7) —
and over timing/drift with the placebo (§9.3).

**What this test is not:** not a rescue of any withdrawn result; not a variation on
a closed lens. Form 4 data has never been used in any test. The unit is an event
study at breadth (follow insider purchase clusters), not a cross-sectional ranker and
not a price rule.

## §1 Data sources (all free, no key, verified from this VM)

| Source | Use | Status |
|---|---|---|
| EDGAR submissions (`data.sec.gov/submissions/CIK….json` + sub-files `CIK…-submissions-001.json` …) | Filing list per issuer (form, filingDate, accessionNumber, primaryDocument); sub-files needed for pre-2018 filings (the `recent` array covers only ~1,000 filings) | Verified by probe: 200 on 5/5 sample CIKs; submissions live under `filings.recent`, not `recent` |
| EDGAR Archives `index.json` per filing (`www.sec.gov/Archives/edgar/data/{CIK}/{accession}/index.json`) | File list per filing — locates the raw ownership XML | Verified by probe: 200 throughout |
| EDGAR Archives raw ownership XML (`.../{accession}/{xml}` — `form4.xml` / `doc4.xml` / `wk-form4_*.xml`, 3–26 KB) | The transaction data itself | Verified by probe: 15/15 filings parsed, 0 missing transaction dates, 0 missing share counts in the 262-transaction sample |
| SEC `company_tickers.json` | Ticker → CIK mapping | Verified by probe: 20/20 sample tickers mapped, incl. class-B ticker BF-B |
| Wikipedia S&P 500 changes table + current constituents list | Historical S&P 500 membership by date (roster reconstruction, same source and method as #100/#102) | Verified by #100 (414 rows, 361 in-window) and #102 |
| Yahoo chart API (`/v8/finance/chart`) | Daily raw closes + volumes, 2010–2026 | Verified by #102/#104: ~500 names covered; Yahoo v7 quote endpoint is 401 from this VM and is NOT used |
| SPY (Yahoo) | Market proxy for the EW-B&H diagnostic (check 3) | Same anchor as all prior tests |

**Environment:** Python venv `insider_purchases_test105/.venv` with numpy, pandas,
scipy, requests (versions recorded in the data verification log). No ML library is
used — this test has no model. User-Agent for EDGAR: `Project Arsenal
devmoose@muse.ai`, ≤10 req/s, 0.15 s sleep between calls (probe-measured pacing).
**Fetch scale (probe §5):** a 500-name universe over 2010–2026 is ~100k+ filings →
~200–300k requests at fair-access pacing, roughly 6–8 hours. The fetch is run as a
resumable background job with a checkpoint per CIK (§13); a 50-name pilot runs first
(~30 minutes).

## §2 Universe — formed per date, survivorship-aware

- **Base:** S&P 500 constituents at each entry date, reconstructed by walking back
  from the current constituents list using the Wikipedia changes table (additions /
  removals with effective dates), exactly as #100/#102. The reconstruction is
  re-verified in the data verification log (§10) before any signal: spot-check 5
  known changes against Wikipedia and against #100's `events.csv`.
- **Filters at each entry date** (all stated pre-signal; a name failing any filter is
  excluded that day and the exclusion is counted in the verification log):
  1. CIK mapped. Fallback chain if `company_tickers.json` has no entry:
     `company_tickers_exchange.json`, then EDGAR browse by ticker. If no CIK is
     found by any route, the name is excluded (counted as `excluded_no_cik`).
     *Known limitation, stated now:* the CIK list is current, so a name that died
     and is unmappable is lost — a residual survivorship bias, quantified per year
     in the log. Names with a mappable CIK keep their full EDGAR + Yahoo history
     even after delisting (probe §4: LNKD verified).
  2. Yahoo price history through the prior trading day (needed for entry/exit
     prices, §6). Names that just listed are excluded until they have it.
- **No market-cap filter.** S&P 500 membership is the size/liquidity screen (same
  as #102 post-D-4).
- **No other selection.** Nothing is selected on returns, on any price, or on any
  filing count. The probe's today-roster selection is NOT used (survivorship-biased
  by construction — fine for a probe, forbidden for the test). Universe formation
  must not select on filing counts (probe §4: per-issuer Form 4 counts vary hugely
  — JPM 130 vs MSFT 728 — and selecting on them would bias the universe toward
  filing-heavy names).

## §3 Parse rules — frozen (every probe trap handled pre-signal)

The parser is specified here, before any signal, so that no parse choice can be
made after seeing results. The probe's scripts (`research/insider_form4_probe/
parse_form4.py`, `probe_form4.py`) are the starting point; the test parser is
verified against the probe's 15-filing sample in the verification log (§10 item 3)
before the full fetch.

1. **Raw XML, never the rendered HTML.** The filing's `primaryDocument` points at
   an HTML rendering (`xslF345X06/form4.xml`, ~17 KB) that contains no data. The raw
   ownership XML is the small file at the filing root (`form4.xml` / `doc4.xml` /
   `wk-form4_*.xml`, 3–26 KB), found via the filing's `index.json`. A filing whose
   index.json lists no such file is recorded as unparseable and skipped (counted).
2. **Non-derivative table only.** Only `nonDerivativeTable` transactions are
   eligible. Derivative-table (table II) transactions are excluded entirely.
3. **Code P only, acquired only.** `transactionCoding/transactionCode` must be `P`
   (open-market purchase) AND `transactionAmounts/
   transactionAcquiredDisposedCode` must be `A` (acquired). The acquired/disposed
   code lives under `transactionAmounts`, NOT under `transactionCoding` (probe
   trap #3) — reading it from the wrong parent silently returns empty. A P row
   with code `D` is a data error and is excluded.
4. **Common stock of the traded class only.** The security title must contain
   "Common Stock" (excludes preferred, warrants, units). The XML's
   `issuerTradingSymbol` must match the universe ticker for that issuer (probe
   trap #8: share classes differ in the security title). D-code dispositions are
   excluded by rule 3 (they are not P); they cluster on corporate events (probe
   §2.7: all 17 LNKD rows are the acquisition close-out), not open-market selling.
5. **Relationship flags — three encodings, normalised.** `isOfficer`, `isDirector`,
   `isTenPercentOwner` appear as `"true"/"false"` (AAPL), `"1"/"0"` (MSFT/NVDA),
   or absent entirely (JPM, null). Normalise all three before any role filter:
   `"true"`/`"1"` → true; `"false"`/`"0"`/absent → false. **Role filter (frozen):
   include a transaction only if the owner is an officer OR a director**
   (`isOfficer` or `isDirector` true after normalisation). Pure 10% owners
   (`isTenPercentOwner` true with neither officer nor director) are EXCLUDED —
   the probe notes the heaviest filers are individuals with 700+ filings/year,
   mostly 10% owners, whose trades are fund-driven rather than information-driven.
   Owners flagged `isOther` only are excluded. An owner who is both an officer
   and a 10% owner is included (the officer flag governs).
6. **Aggregation per (owner, date, code) before any signal.** Multiple
   transactions per filing are routine (probe trap #4: one NVDA filing carries 12
   S rows on the same date at 12 prices — a 10b5-1 plan split across executions).
   Aggregate per (owner CIK, issuer CIK, transaction date, code P): sum shares,
   sum dollars (shares × price per row), dollar-weighted average price. Counting
   rows overstates trades. One aggregated row = one **purchase cluster**.
7. **Amendments supersede.** Form 4/A filings are rare (probe §2.6: 0.7% in 2026,
   2.5% in 2015) but supersede. Group by (owner CIK, issuer CIK, transaction
   date, code); within a group keep ONLY the rows from the latest-filed accession.
   Earlier filings of the same transaction are discarded (counted as superseded).
8. **Missing data.** A transaction with a missing transaction date, missing share
   count, or missing price is excluded (counted). The probe sample had 0 missing
   dates and 0 missing share counts in 262 transactions; 7/262 missing prices were
   all D/G codes — P/S prices were present 106/106, so this rule should bind
   rarely on P rows. If it binds often, that is a verification-log finding, not a
   reason to impute (no imputation anywhere in this test).

## §4 Point-in-time rule, staleness filter, dollar floor

### §4.1 Point-in-time rule (frozen; the leakage control)

A purchase cluster is usable only once filed. **Availability date = EDGAR filing
date + 1 trading day.** The transaction date is NEVER the availability date.
Trading days are SPY's Yahoo bar dates (the same calendar the price checks use).
The probe verified both dates are available per transaction
(`transactionDate` in the XML, `filingDate` in submissions), so the join needs no
new machinery. **Staleness of the information itself:** no 15-month rule is needed
here (unlike #102's fundamentals) — the signal is an event, and the staleness
filter (§4.2) is the operative freshness control.

### §4.2 Staleness filter (pre-registered, from the probe's DRIP trap)

**Exclude any purchase cluster whose filing lag (filing date − transaction date)
exceeds 10 calendar days.** The probe's lag census (§3) is the justification:
genuine S/M/A/F lags max 5 calendar days (the SEC's 2-business-day rule plus
weekend effects); the 4 genuine P rows in the sample lag 2–4 days. The 15 P rows
with lags of 468–1,273 days are a single AMT DRIP catch-up filing (15 quarterly
purchases spanning 2023-04-28 → 2026-10-20 in one filing — automatic dividend
reinvestment, not discretionary buys, verified from the footnote in the raw XML).
The 10-day cap sits at 2× the largest genuine lag and ~50× below the smallest DRIP
lag, so the separation is wide and the cap choice is not marginal. **A stale P row
is a DRIP artefact until proven otherwise.** The count excluded by this filter is
reported in the verification log (§10 item 5), including how many are DRIP-style
multi-quarter catch-ups.

### §4.3 Dollar floor (pre-registered, second guard against automatic purchases)

**Exclude any purchase cluster whose aggregate dollar value (summed over its rows)
is < $10,000.** DRIP rows are 6–46 shares each — a few thousand dollars at most.
A promptly-filed DRIP quarter (small, but within the 10-day cap) is killed by this
floor. Genuine discretionary insider buys are typically far larger; the floor is a
belt-and-braces guard, not the primary filter (staleness is). The count excluded by
this filter is reported in the verification log (§10 item 6). No other dollar
threshold is tried after seeing numbers — $10,000 is the frozen value.

## §5 Signal — purchase clusters, entry, hold, sizing

- **Signal:** a purchase cluster (§3 rules 1–8) that passes the staleness filter
  (§4.2) and the dollar floor (§4.3), on a name in the universe (§2) at its
  availability date (§4.1). Sales are NOT the signal: the literature prior, stated
  pre-signal, is that sales are mostly diversification/liquidity (10b5-1 plans)
  and uninformative, while purchases are informative. **No sales leg is added after
  seeing numbers.** If the purchase count is too thin to power the test, the verdict
  is INCONCLUSIVE-scale (§8) — the signal is NOT widened to sales to inflate the
  count.
- **Entry:** at the CLOSE of the availability date (filing date + 1 trading day).
  The +1 day already handles the information lag; entering at the close (rather
  than the open) is the project's close-based convention and is conservative — if
  the market moved on the filing day, that move is not captured. Stated as a
  conservative bias, not hidden.
- **Hold: 90 trading days, frozen.** Exit at the close of the entry date + 90
  trading days. Justification (pre-signal, literature): Lakonishok & Lee (2001)
  and Seyhun (1986) find purchase abnormal returns persist 3–12 months; Cohen,
  Malloy & Pomorski (2012) find opportunistic buys predict over the next year. A
  90-trading-day hold (~4.3 calendar months) sits inside the documented
  persistence window while keeping turnover and overlap manageable. No other hold
  is tried after seeing OOS — 90 trading days is the one frozen value.
- **One open position per name.** If a purchase cluster arrives while a position
  in that name is already open, it is logged as "merged/skipped — position already
  open" and does NOT open a new position and does NOT alter the open position
  (no size change, no hold-clock reset). The trade list stays one row per position.
  The count of skipped-while-open clusters is reported.
- **Sizing:** $1,000 notional per position, max 10 concurrent positions (the #100
  convention). Book $10,000; cash sits idle when fewer than 10 positions are open,
  and the pooled return is computed on the $10,000 book. If more than 10 clusters
  are pending on the same entry date, take the 10 with the earliest filing date
  (information-arrival order), tie-break by ticker alphabetical. Deterministic,
  stated pre-signal.
- **Window-end force-close:** positions open at the window end (2026-10-31)
  force-close at that close, pay the 0.05% cost, and are excluded from
  month/quarter close shares (F-13 convention).
- **Delisting / missing prices during a hold:** if the name has no Yahoo bar on
  the exit date, exit at the last available bar on or before the exit date. If
  there is no bar after the entry date at all (delisted immediately), exit at the
  entry price (0% return, cost still charged). The count of such forced exits is
  reported. No price is ever substituted from another source.
- **Borrow:** long-only — no short leg, no borrow assumption anywhere in this test.

## §6 Portfolio construction, costs, and trade accounting

- **Formation:** positions open on their entry dates (§5) as purchase clusters
  arrive; there is no monthly formation. The book is event-driven, not calendar
  rebalanced.
- **Sizing:** $1,000 notional per position (§5), max 10 concurrent. No leverage
  (max gross $10,000 = 100% of book). No performance-based sizing anywhere
  (Lesson 4, hard ban). Sizing is fixed per position, set by the signal — never by
  any sleeve's or the strategy's own recent P&L.
- **Costs:** 0.05% round-trip on position notional (Protocol W realistic equities
  cost). **Charged at exit:** each position carries 0.05% of its exit value when
  it closes (the #102 convention — one round-trip per completed position, exact,
  auditable). Turnover (positions entered + exited per month) is reported monthly.
- **P&L basis:** price-only, raw closes (round-11 rule — adjclose is never a trade
  price). **Dividends excluded by design** (same accepted simplification as
  #87/#88/#102). For a 90-day hold this understates long returns by roughly the
  dividend yield over the hold (~0.4–0.5% per position at current yields) — a
  conservative bias that works AGAINST a pass, stated here rather than corrected
  (correcting it would need per-name dividend data and a second P&L basis; the
  project's convention is price-only throughout).
- **Per-trade record (the ruler's unit):** one position = one trade. Recorded per
  trade: name, owner CIK, filing date, transaction date(s), entry date, exit date,
  entry price, exit price, gross $, cost $, net $, net %, exit reason (scheduled /
  window-end force-close / delisting last-bar). Expected low-thousands of trades
  (§8).
- **Equity curve:** daily (trading-day) portfolio net value from the $10,000 book,
  marking open positions at close. Max drawdown is read off this curve (bar ≤ 15%).

## §7 Window — filings 2010–2026, OOS entries 2015-01 → 2026-10

- **Filings fetched:** 2010-01-01 → 2026-10-31 (the full window; the 2010–2014
  filings are needed so that the pipeline, the lag census, and the universe
  formation are verified on the full history, and so that no formation-date
  boundary is special).
- **OOS:** entries on or after 2015-01-01 through 2026-10-31. A position entered
  before 2015-01-01 is excluded entirely (not counted, not in the trade list) even
  if it is still open in early 2015 — the OOS boundary is on entry date, cleanly.
  There is no model warm-up in this test (no model); 2010–2014 is history for
  verification, not a training set.
- **Blocks (Protocol W, 9 blocks):** the 142 OOS months (Jan 2015 – Oct 2026) are
  split into 9 contiguous spans; sizes differ by at most 1; the earliest blocks get
  the extra month (7 blocks of 16 months, 2 blocks of 15 months — the #102 split).
  A trade belongs to the block its ENTRY date falls in. Block consistency: net
  return > 0 in ≥ 5 of 9 blocks.

## §8 Power — stated pre-signal (Lesson 8)

- **Expected count:** the probe cannot pin the purchase-cluster rate precisely —
  its sample is the 5 most recent filings per name, and genuine P rows are 4 of 262
  transactions (~1.5%) after removing the DRIP filing. Scaling that rate: S&P 500
  names file on the order of tens of Form 4s per year each, so the full
  2010–2026 fetch should yield on the order of **1,000–5,000 qualifying purchase
  clusters in the OOS window** (2015–2026), after the role filter, staleness cap,
  and dollar floor. The pilot (§13) measures the realised cluster rate per
  name-year and the verification log reports it; the design does not change on the
  pilot's count. **If the realised pooled OOS trade count is < 150, the verdict is
  INCONCLUSIVE (ruler §6), not NULL** — the sample cannot settle the question, and
  the signal is not widened to sales to inflate it (§5).
- **Detectable edge:** per-trade σ for a 90-trading-day single-name hold is ~18–19%
  (monthly single-name σ ≈ 9%, #102, scaled by √4.3 months). At 80% power
  (δ ≈ 2.8 × σ / √n): n = 1,000 → δ ≈ **1.7%/trade**; n = 5,000 → δ ≈
  **0.75%/trade**. The literature's purchase abnormal returns are ~1–2% over 3–12
  months — so this test is powered only in the upper part of the expected count
  range, and a NULL here rules out a ≥ ~0.75–1.7%/trade edge (depending on realised
  n), not a small one. Stated honestly now, not discovered later.
- **Cross-sectional correlation caveat (stated pre-signal, not discovered later):**
  insider buys cluster in time — many names' insiders buy together after market
  drops — so positions entered in the same weeks share market exposure, and the
  per-trade t treats them as independent when they are not. Two guards are reported
  alongside and are part of the verdict's reading: (a) the A1 ablation (§9.2) — if
  following insider buys does not beat buying random names on the same dates, the t
  is meaningless; (b) a **monthly-portfolio t** (t on the monthly portfolio net
  returns) reported as a diagnostic. The per-trade t remains the binding test (the
  #87/#88/#102 convention for portfolio tests), but a pass whose monthly t is < 2.0
  is flagged in the report as "position-level significance only" and earns no
  stronger reading than that.

## §9 Judging — Protocol W + Ruler v2, plus the random ablation and the placebo

### §9.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is ONE check.
A not-read check (denominator guard binds) is NOT a pass. Pass = all 8 binding checks
pass AND the placebo does not void (§9.3).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return, entries Jan 2015 – Oct 2026, on $10k |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = random-name assignment (§9.2). This IS the random twin for an event signal — the #88 failure mode, made binding |
| 3 | Beats benchmark | Reported, never a fail | No | Equal-weight S&P 500 price B&H (long-only directional, ruler §3). Cash 0% also reported as a diagnostic |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes | Expected 1,000–5,000 (§8); < 150 → INCONCLUSIVE label |
| 6 | Max drawdown | ≤ 15% | Yes | On the daily net equity curve (§6) |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set) is a reported diagnostic only. Month/quarter-close shares read as temporal-concentration checks — the operative risk here, since buys cluster after drops (Lesson 3, §11) |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §7, trades assigned by entry date |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series (§6). Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL; thin fail
(<150) = INCONCLUSIVE. A pass is a pass subject to fragility (§9.5) and validation
(§12). A gate pass voided by the placebo is VOID — the void supersedes the gate
verdict (the #86/#90/#93 precedent).

### §9.2 Ablation A1 — random ablation (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL pipeline (same clusters, same entry dates, same
  hold, same sizing, same concurrency cap, same costs) with the signal→name
  assignment destroyed: each purchase cluster's entry is assigned to a RANDOM
  universe name (drawn uniformly from the names in the universe on that entry
  date), keeping the entry dates, the cluster count, and the per-date signal count
  exactly. The portfolio buys random stocks on insider-buy dates — it keeps the
  market timing of the signal (buys cluster after drops) and destroys only the
  identity of *which* names insiders bought.
- **Seeds:** seed 42 is the binding comparison (check 2); seeds {7, 123, 2024, 555}
  are also run and the 5-seed median is reported. Five full portfolio simulations.
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS return (check
  2). If A0 fails check 2, following insider buys adds nothing over buying random
  stocks on the same dates — whatever the t-stat says — and the verdict cannot be
  a pass. This is the #88 failure mode, and it is binding here by design.
- **Secondary ablation (reported, not binding):** date-shuffle — keep the tickers,
  shuffle the entry dates among clusters (same count, same names). Reported
  alongside A1 so that a timing-driven result is visible if the name assignment is
  not the carrier.

### §9.3 Placebo — signal→name shuffle (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), permute the signal→name
  assignment across the OOS clusters (a fresh permutation per perm — same
  construction as A1), rebuild the portfolios from the shuffled assignments, and
  trade the REAL next-90-day returns with the real cost rule (§6). The placebo
  return is a real distribution, not a permuted net (Lesson 1, #99 template). No
  re-fetching is involved (the clusters and prices are reused; only the
  signal→name assignment is shuffled).
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor fail) and
  supersedes the gate verdict.
- **What the placebo tests:** selection, not timing — whether *which* names insiders
  bought beats random name selection given the realised return distribution and the
  realised (clustered) entry dates. The clustered entry dates are kept, so a
  market-drift artefact (buying after drops into a recovery) is present in the
  placebo too and cannot void spuriously on drift alone — the placebo must beat
  the real signal on selection to void.
- **Reported:** permutation count, seed, median/p5/p95 placebo return and t, share of
  perms with t ≥ 2.0, median placebo DD.

### §9.4 Fragility — Protocol R, variations V1–V6 (F reported with the verdict)

V1 cost stress 0.30% (re-score the same trade list with 0.30% exit cost — the
positions do not change, the signal does not depend on costs); V2 half costs
(0.025%); V3 DD 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤
32%); V5 6 blocks (re-bucket the 142 OOS months into 6 spans, ≥ 4/6 positive);
V6 random median of A1 seeds {42, 7, 123} (A0 must beat the median too, else the
variation flips). F = number of variations that flip the verdict. A pass with
F > 0 is FRAGILE and earns Protocol L validation, not admission (Lesson 11). A
robust pass needs base pass AND F = 0.

## §10 Data verification log — written BEFORE any signal is computed

The verification log (`insider_purchases_test105/data_verification_log.md`) is
written and complete before any signal is computed. It verifies, in order:

1. **S&P 500 roster reconstruction:** 5 known membership changes spot-checked
   against Wikipedia and #100's `events.csv`; roster size per year reported.
2. **EDGAR fetch completeness:** CIK mapping rate (mapped / attempted, with the
   fallback chain used); submissions + sub-files fetched per CIK; Form 4 count per
   CIK; raw bytes on disk; per-CIK fetch checkpoint log (resumable fetch, §13).
3. **Parse verification:** the probe's 15-filing sample re-parsed by the TEST
   parser (not the probe's) — all fields extract, including the three relationship
   encodings, `transactionAcquiredDisposedCode` under `transactionAmounts`, and
   the raw-XML-via-index.json route (primaryDocument HTML must NOT be parsed).
   The NVDA 12-row filing aggregates to 1 cluster (probe trap #4).
4. **Aggregation check:** per (owner, date, code) aggregation verified on 5
   multi-row filings; cluster counts vs row counts reported.
5. **Lag census:** filing-lag distribution for P rows (median, p90, max); count
   excluded by the 10-day staleness cap (§4.2); count of DRIP-style multi-quarter
   catch-ups identified and excluded (the AMT filing re-found by the test parser).
6. **Dollar-floor census:** count excluded by the $10,000 floor (§4.3), and the
   dollar distribution of excluded vs included clusters.
7. **Amendment handling:** count of superseded transactions (Form 4/A latest-wins,
   §3 rule 7); spot-check 3 amended transactions against the raw XMLs.
8. **Role-filter census:** counts by role (officer / director / 10% only / other)
   before and after the filter; share of clusters carried by pure 10% owners.
9. **PIT leakage check:** 0 violations (no cluster with availability date after its
   entry date; no transaction-date keying anywhere in the pipeline).
10. **Yahoo prices:** coverage per name; anchors checked (AAPL 2020-01-02 = $75.09,
    SPY = $324.87); raw closes used as trade prices (Lesson 6 trap checklist:
    split-adjusted closes, window CIK, denominator guard, window-end convention).
    #102/#104's on-disk Yahoo bars may be reused IF coverage is re-verified per
    name — reuse is not assumed.
11. **Per-date universe:** names per entry date; exclusion counts by reason (no
    CIK, no price history); `excluded_no_cik` per year (the residual
    survivorship-bias quantification, §2).
12. **Pilot (50 names):** the pilot (§13) completes items 2–6, 9, 10, and 11 on
    its 50 names BEFORE the full fetch starts; the realised cluster rate per
    name-year is reported. **No returns are computed on the pilot** — the pilot is
    data verification only (parse, join, lag census, universe, price anchors,
    cluster counts). The full run is the single run.
13. **Environment:** numpy/pandas/scipy/requests versions; seeds (42 primary; A1
    seeds {42, 7, 123, 2024, 555}; placebo seed 42); EDGAR pacing (0.15 s sleep,
    ≤10 req/s) and User-Agent.
14. **Scale:** raw EDGAR bytes, cluster counts, build timings (fetch, parse, join).

No signal computation happens before this log is complete. If any check fails, the
test BLOCKS until the design is amended (deviation recorded here) or the data
problem is fixed without touching the frozen rules.

## §11 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on purchase clusters that arrive unevenly: insiders buy
together after market drops, so entries cluster in crash months and the portfolio
can be heavily exposed to a single market move. Check 7's month/quarter-close
shares enforce temporal spread, and the largest-entry-month diagnostic is reported
(share of pooled P&L from positions entered in a single calendar month). **Honest
caveat, stated now:** the 90-day holds overlap heavily within a buy cluster, so
trades entered in the same weeks are NOT independent bets. The effective number of
independent bets is far below the trade count, and the monthly-portfolio t (§8) is
the guard against over-reading the per-trade t. The per-year trade counts and the
per-block returns are reported so a pass carried by one crash-recovery window is
visible, as in #100.

## §12 Paper path — the bar is unchanged

A pass earns Protocol L second-window validation (three non-overlapping sub-windows
of the OOS period, or a forward window if one exists by then); the OOS run itself is
NOT a second window. The second protocol for the paper bar is named pre-signal:
**Gate C on the pooled trade list** (the #100/#102 validation's naming). Paper
trading only after passing under ≥2 protocols AND surviving second-window validation.
Paper only — live trading is not decided and not in scope.

## §13 Build stages (for the coordinator's execution)

1. **Stage P (pilot, 50 names):** the 50 pilot names are the first 50 tickers
   alphabetically from the S&P 500 constituents list as of 2026-12-01 (frozen list
   recorded in the verification log — deterministic, signal-blind, no selection on
   filing counts or on insider activity). Fetch + parse + join + lag census +
   universe + price anchors on the pilot only; write verification-log items 2–6, 9,
   10, 11 for the pilot. **No returns computed on the pilot.** Verify the stage
   before the full fetch starts.
2. **Stage D (data, full fetch):** resumable per-CIK fetch of submissions +
   sub-files + index.json + raw XMLs for the full 500-name universe, 2010–2026,
   at ≤10 req/s with per-CIK checkpoints; parse under the frozen §3 rules; build
   the purchase-cluster table with availability dates; join Yahoo prices; write
   the full data verification log (§10). **The test runs ONLY when the full
   universe is fetched and verified. If the full fetch cannot complete at
   fair-access pacing, the test BLOCKS — no partial-universe run** (a universe
   selected by fetch-completion order would be biased, and the pilot alone cannot
   power the test, §8).
3. **Stage E (engine):** portfolio simulation from the cluster table (A0), A1
   (5 seeds), date-shuffle secondary ablation, placebo (200 perms), fragility
   re-scores, gate + numbers + report. Run ONCE. No tuning after seeing numbers,
   no re-scores, no parameter variations, no hold-period changes after seeing OOS.
4. **Landing:** ARSENAL.md entry as Test #105 (mirroring the #104 entry format);
   report back with verdict, full numbers, and file paths. The parent adds the
   index row and regenerates the frontier.

## §14 Decision log (every decision, dated)

- 2026-12-01 — Probe verdict BUILDABLE accepted; test dispatched as #105
  (parent's task; user's standing instruction: keep iterating, choose when a
  decision is needed; user tapped "Keep going with fundamentals" — insider
  trading is the next fundamentals-family thread, a new data family).
- 2026-12-01 — Signal: purchases only (code P, officers/directors). Sales excluded
  pre-signal on the literature prior (sales are diversification/liquidity; buys are
  informative). No sales leg after seeing numbers.
- 2026-12-01 — Hold: 90 trading days, one frozen value (literature persistence
  3–12 months; 90 td sits inside it while keeping overlap manageable). Rejected:
  60 td (shorter than the documented persistence window's centre) and 180 td
  (overlap would dominate; effective independent bets would collapse).
- 2026-12-01 — Staleness cap: 10 calendar days (2× the largest genuine lag in the
  probe sample, ~50× below the smallest DRIP lag — the separation is wide, so the
  cap choice is not marginal). Dollar floor: $10,000 aggregate per cluster
  (belt-and-braces against promptly-filed automatic purchases; staleness is the
  primary filter).
- 2026-12-01 — Role filter: officers/directors only; pure 10% owners excluded
  (fund-driven, heaviest filers). Relationship encodings normalised across all
  three observed forms before filtering.
- 2026-12-01 — Entry at the close of filing date + 1 trading day (project's
  close-based convention; conservative — filing-day moves are not captured).
- 2026-12-01 — One open position per name; clusters arriving while a position is
  open are logged and skipped (no size change, no hold-clock reset). Sizing
  $1,000/position, max 10 concurrent, earliest-filing-date priority (the #100
  convention).
- 2026-12-01 — A1: random-name assignment, same dates/counts, 5 seeds (42 binding).
  Placebo: 200 perms of the same shuffle, rebuilt, V-1/V-2/V-3 verbatim. Rejected:
  a month-shuffle placebo (entry dates are the timing claim's carrier — shuffling
  them would test timing, not selection, and the clustered dates must stay in the
  placebo so drift cannot void spuriously).
- 2026-12-01 — Universe: S&P 500 at entry date (Wikipedia changes table, #100/#102
  method). No market-cap filter. Prices Yahoo raw closes; dividends excluded with
  the conservative bias stated (§6).
- 2026-12-01 — Power: expected 1,000–5,000 OOS trades; detectable edge 0.75–1.7%/
  trade at 80% power depending on realised n; <150 trades → INCONCLUSIVE, signal
  not widened to sales.
- 2026-12-01 — Second protocol for the paper bar named pre-signal: Gate C on the
  pooled trade list.
- 2026-12-01 — Build order: 50-name pilot (data verification only, no returns)
  first, then the full fetch; the test runs only on the full verified universe,
  else BLOCKS. Fetch is resumable per CIK at ≤10 req/s.
- 2026-12-01 — Design FROZEN. No signal computed under it.

---

**Deviation log (pre-run; no signal computed under this design):**

- **D-1 — Timezone-suffixed transaction dates (2026-12-03, found by Stage D verification, corrected before any signal).** The full build crashed on a malformed transaction date, `"2012-10-11-04:00"` (a date with a timezone suffix, never seen in the 51-CIK pilot). `scripts/form4_parse.py` now normalises such dates to the ISO date (`"2012-10-11-04:00"` → `"2012-10-11"`); anything without a valid ISO-date prefix is treated as missing data under §3 rule 8 (`p_missing_data` = 40 rows of 1,347,127, 0.003%). The §10 item-3 sample was re-verified after the fix and still passes 15/15. This is a data-format correction, not a choice made after seeing any result — no signal existed yet; no frozen rule changed (the §3 rule-8 missing-data treatment is the frozen rule as applied).
