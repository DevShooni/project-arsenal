# Test #107 — Aggregate institutional ownership changes (13F-HR), stocks at breadth

**Status: FROZEN 2026-12-01. No signal computed under this design.**
**Pre-registration for test #107 of Project: Arsenal.**
**Parent documents:** `arsenal/research/institutional_13f_probe.md` (BUILDABLE WITH
CAVEATS — every caveat handled below), `arsenal/research/ml_fundamentals_probe.md`
(point-in-time discipline: filing date + 1 trading day),
`arsenal/lessons_learned_tests_1_100.md` (Lesson 7: a screen must be validated
against random, not against zero; Lesson 3: concentration lives in selection; the
timestamp-discipline lesson; Lesson 8: power stated before running),
`arsenal/design/ruler_v2.md`, `arsenal/design/ruler_c10_review.md` (revised C10 in
force).

## §0 Guardrail — what a positive would rule out

"If this comes back positive, it rules out that aggregate institutional ownership
changes carry no edge — a new data family (13F holdings) never used in any test, at
a horizon (quarterly) no other test has used."

**Honest headwinds, stated before running:** the holdings are 30–47 days stale when
public and the whole market sees the same filing the same day, so any edge must come
from aggregation, not from knowing one manager's book first; single-manager
copycatting is excluded by design (§1) because its literature prior is
weak-to-negative; the aggregate-ownership-change prior is mixed but non-zero; the
signal refreshes only 4×/year and fires in deadline bursts, so the effective number
of independent bets is far below the trade count; and the fundamentals tests #102 /
#104 are 0-for-2 — but those tested fundamentals *ranking*, not institutional
*demand*, so they are a weak prior against this test, not a direct one. The claim
rests on (a) a new data family no prior test touched, plus (b) a mechanism —
institutional demand and herding operating at quarterly horizons — that no price,
fundamentals, or insider test could see. The design isolates what the aggregate
signal adds over chance with the A1 random ablation (§9.2) — the deciding check
(Lesson 7) — and over drift/selection with the placebo (§9.3).

**Why this is a new test:** first use of 13F data in any test; the mechanism
(institutional demand at quarterly horizons) is distinct from fundamentals ranking
(#102/#104), insider trades (#105), and every price rule. The horizon (one quarter)
has been used by no other test as its holding period.

**What this test is not:** not a rescue of any withdrawn result; not single-manager
copycatting (excluded by design, §1); not a variation on a closed lens. No
price-only, short-window, or 3–12-asset lens is involved. The unit is a quarterly
cross-sectional breadth portfolio at breadth, not a single rule and not a ranker.

## §1 Signal — aggregate ownership breadth ONLY (one frozen construction)

**Single-manager copycatting is EXCLUDED by design.** No position is ever taken
because one named manager bought it. The 45-day filing lag kills fast copycatting
(the market has 45 days of price action since the position was taken, and the
filing itself is a news event), and the literature prior for single-manager copycat
strategies is weak-to-negative. The only signal is the aggregate across many
managers, defined below. No single-manager variant is run, reported, or added
after seeing numbers.

### §1.1 Snapshots (frozen at each quarter's deadline)

- Report quarters are calendar quarters. Quarter q ends Mar 31 / Jun 30 / Sep 30 /
  Dec 31. The **deadline** for quarter q is **45 calendar days after quarter-end**
  (May 15 / Aug 14 / Nov 14 / Feb 14). This is the SEC's 45-day 13F filing
  deadline and the date by which ~all filings for the quarter have arrived
  (probe §4: ~half a quarter's filings land in the final two weeks before it).
- For manager m and quarter q, the snapshot **S(m, q)** is the aggregated SH
  position list from m's **latest filing with reportDate = q and filingDate ≤
  deadline_q** (form 13F-HR or 13F-HR/A — latest by filingDate wins, so amendments
  supersede). Filings with filingDate after deadline_q are **ignored for quarter
  q** (late filings and late amendments do not revise history). The snapshot is
  frozen at deadline_q: the same frozen snapshot is used as the "current" quarter
  when q's signal forms and as the "prior" quarter in q+1's signal. No revision,
  no look-ahead.
- Aggregation per (filing, CUSIP) **before any signal** (probe §2): rows split by
  investment discretion and by other-manager (up to 12 rows per position; counting
  rows overstates positions ~3×). Sum shares and value across rows for the same
  CUSIP. Key on CUSIP, never on class (class strings are messy). Drop
  zero-value/zero-share rows (they are not positions). Keep SH rows only at this
  stage; the equity filter (§3) is applied at CUSIP level after aggregation.

### §1.2 Breadth — the one primary measure

For report quarter q, tracked-manager universe U_q (§2), and name i (a CUSIP
passing the equity filter, §3):

- **Comparable pair.** Manager m is usable for name i in quarter q iff m filed
  for **both** q−1 and q (frozen snapshots S(m, q−1) and S(m, q) both exist). A
  manager that did not file for either quarter is excluded from that name-quarter's
  counts entirely — it is **not** counted as holding zero. Let C(i, q) be the set
  of usable managers for name i in quarter q.
- Let s(m, i, q) be m's aggregated shares in i at quarter q (0 if i is absent from
  S(m, q) — a snapshot is a complete holdings list, so absence is a zero, not a
  missing value; zero-share rows were already dropped in §1.1).
- **Increasers:** I(i, q) = {m ∈ C(i, q) : s(m, i, q) > s(m, i, q−1)} — includes
  **initiations** (s(q−1) = 0 < s(q)).
- **Decreasers:** D(i, q) = {m ∈ C(i, q) : s(m, i, q) < s(m, i, q−1)} — includes
  **exits** (s(q) = 0 < s(q−1)).
- **N_active(i, q) = |I(i, q)| + |D(i, q)|** — the number of tracked managers who
  *changed* the position.
- **Breadth B(i, q) = |I(i, q)| / N_active(i, q)**, defined only if
  **N_active(i, q) ≥ 10**. Unchanged holders are abstentions, not votes: breadth
  is a direction measure among managers who acted.
- **Rejected alternative (stated pre-signal, not tried later):** denominator
  |C(i, q)| (increasers / all comparable holders). Rejected because it conflates
  position turnover with direction — a name with 200 holders, 15 increasers and
  180 unchanged would read B = 0.075 and be indistinguishable from a name nobody
  trades. The frozen denominator is changers only.
- **The measure is manager-count breadth, not share-count or value change.** A
  share-count aggregate would be dominated by the largest managers (one mega-indexer
  rebalancing outweighs a hundred small managers' consensus); the claim is about
  consensus across managers, so each manager is one vote. No value-weighted or
  share-weighted variant is run.

### §1.3 Selection — long the top decile of breadth

- **Eligible names** for quarter q: B(i, q) defined (N_active ≥ 10) AND CUSIP
  passes the equity filter (§3) AND Yahoo price history exists through the prior
  trading day (entry price exists, §5).
- Rank eligible names by **B descending**; ties broken by **N_active descending**
  (more managers = more reliable breadth), then **ticker alphabetical**.
  Deterministic; the tie-break decides cutoff straddles and is frozen here.
- **Long the top decile:** k = max(10, floor(N_eligible / 10)) names, N_eligible =
  eligible count that quarter. Expected k ≈ 300–500 (§8); the realised k per
  quarter is reported.
- **Long-only. No short leg.** 13F covers long positions only, and the signal is
  consensus buying; there is no symmetric consensus-selling construction in this
  test (a short leg on the bottom breadth decile is a different claim — selling
  consensus — and is NOT run as a variant). No short leg is added after seeing
  numbers.

## §2 Manager universe — top 500 by AUM, re-formed per quarter, point-in-time

- **Rule (frozen):** for report quarter q, U_q = the **500 managers with the
  largest AUM in quarter q−1**, where AUM(m, q−1) = sum of `value` across **all**
  rows in m's latest filing for quarter q−1 (SH + PRN, all CUSIPs, filingDate ≤
  deadline_{q−1}) — the reported-AUM proxy. Rank by AUM descending; ties broken by
  CIK ascending. U_q is formed from q−1 filings only, so it is frozen before any q
  filing arrives: no look-ahead, no selection from today's list, never selected on
  returns.
- **Why q−1 AUM, not q AUM:** ranking on q AUM would use filings arriving
  staggered through q's filing window — the universe would depend on the same
  filings the signal is built from. q−1 AUM is complete before q's window opens.
- **If fewer than 500 filers have a q−1 filing** (not expected — ~1,560 filers/quarter
  even in 2010, probe §4), take all available; the realised |U_q| is reported and
  the design does not change. No padding, no substitution.
- **A manager in U_q that files for neither q nor q−1** contributes nothing that
  quarter (it has no comparable pair for any name). A manager in U_q that files for
  q but not q−1 is likewise excluded from that quarter's breadth counts (§1.2).
  Counts of both cases are reported in the verification log.
- **The restriction is a design parameter, not a tuning knob.** The full build
  (~578k filings / ~33 hrs, probe §6) is too big; ~500 managers × 68 quarters ≈
  68k requests ≈ 2 hrs is the practical build. N = 500 is frozen here; no other N
  is tried after seeing numbers.

## §3 Equity filter — frozen

Applied at CUSIP level, after aggregation (§1.1), before breadth is computed:

1. **SH rows only.** PRN (debt) rows excluded (probe: 1.6% of rows).
2. **CUSIP on the SEC official 13(f) securities list** for that quarter
   (`/files/investment/13flistYYYYqN.txt`, fixed-width; probe §5). The list is the
   authoritative equity-universe filter.
3. **OpenFIGI US common-stock ticker exists** for the CUSIP (unauthenticated
   mapping, `exchCode == "US"` filter — exactly 1 row per common-stock CUSIP in
   the probe, 6/6 correct). The ticker is the tradable identifier; Yahoo prices
   are joined on it.
4. **Exclusions (no exceptions):** preferred shares (no US row in OpenFIGI —
   e.g. Bruker 6.375% pref, CUSIP 116794207); letter-leading foreign-underlying
   CUSIPs (~5.9% of sample rows, OpenFIGI "No identifier found" — e.g. ASML
   N07059210); any CUSIP with no OpenFIGI US row. Do not guess a mapping; do not
   map via the ADR CUSIP.
5. **Zero-value/zero-share rows already dropped** in §1.1.
6. **Value units verified per filer in the build** (probe §2: the spec says
   thousands, the XMLs report dollars — Berkshire and FMR implied prices agree to
   the cent; dividing by 1,000 would be wrong by 1,000×). Frozen rule: for each
   filer-quarter, implied price (value ÷ shares) is checked against the Yahoo
   quarter-end close on ≥5 sampled names. If the median ratio is within 5% of 1,
   values are dollars as reported. If the median ratio is ~1,000× (values in
   thousands), values are multiplied by 1,000 **for AUM ranking only** (§2) —
   a documented units correction with a ground truth (implied price must match
   the close), not a tuning choice. If implied prices match neither dollars nor
   thousands within 5%, the filer is excluded from that quarter's universe and
   counted. The units check is in the verification log (§10 item 3).

## §4 Timestamp premise — stated honestly

- Holdings are **30–47 days stale when public** (probe: filing lag 29–47 days,
  median ~45). A signal keyed to the filing date buys what managers held at
  quarter-end, 30–47 days earlier; managers may have sold some or all of it
  since; 13F shows no exits beyond the quarter-end snapshot and no intra-quarter
  trading. By the time the *next* quarter's filing arrives, the position data is
  up to ~135 days old.
- The **whole market sees the same filing the same day**. Any edge must come from
  *aggregation* (what many managers did in common), not from knowing one
  manager's book first. That is why §1 is aggregate-only.
- The design's claim therefore rests on **institutional demand operating at
  quarterly horizons**: the staleness is a property of the data, not a leak, and a
  quarterly aggregate-ownership-change construction is coherent with the lag
  because institutional demand and herding operate at quarterly frequency in the
  first place (the Sias-style institutional-ownership literature). The literature
  prior for single-manager copycatting is weak-to-negative; the prior for
  aggregate ownership changes is mixed but non-zero. **A positive result here
  would be evidence about quarterly aggregate demand, not about fast information.**
- 13F covers only long positions in US-listed 13(f) securities, only managers
  with >$100M discretionary AUM, no shorts, no bonds (except converts on the
  list), no foreign listings, no positions under the reporting threshold, and no
  intra-quarter timing. It is a partial, long-only, stale snapshot — that is the
  data, and the design says so.

## §5 Entry, hold, sizing — frozen

- **Entry:** at the **close of the first SPY trading day strictly after
  deadline_q** (the availability date is deadline_q; the +1 trading day is the
  #102 point-in-time rule, applied to the aggregate deadline rather than to any
  single filing — the signal cannot be computed until the quarter's filings are
  in, and deadline_q is the deterministic date on which they are). Trading days
  are SPY's Yahoo bar dates. Entering at the close (rather than the open) is the
  project's close-based convention and is conservative: any filing-window price
  move before the deadline is not captured.
- **Hold: ONE quarter, frozen.** Exit at the close of the next quarter's entry
  date (the first trading day after deadline_{q+1}) — the same close the next
  quarter's portfolio enters at, so positions are contiguous with no gap. A name
  that stays in the top decile is treated as a **new trade** each quarter (the
  #102 convention: a roll is a round-trip; each name-quarter is one trade in the
  trade list). No other hold is tried after seeing OOS — one quarter is the one
  frozen value. Justification (pre-signal): the data refreshes quarterly, so a
  one-quarter hold is the natural cadence — the signal is only ever one quarter
  old at entry and is replaced by fresh data at exit; a shorter hold would trade
  on the same stale snapshot twice, and a longer hold would hold a snapshot two
  quarters stale.
- **One open position per name.** The portfolio is re-formed each quarter; there
  is no overlapping-position question within a quarter (one batch entry, one batch
  exit). A name selected in consecutive quarters is one trade per quarter (§5,
  roll convention above).
- **Sizing:** **$10,000 book, divided equally among the k selected names each
  quarter** (equal weight within the decile; notional per position = $10,000 / k
  that quarter, expected ~$20–35). **Departure from the $1,000/position
  convention, justified pre-signal:** a breadth decile at this universe size is
  ~300–500 names (§8) — $1,000 per position would exceed the book 30–50×, and
  truncating the decile to 10 names to fit $1,000/position would turn a breadth
  portfolio into an extreme-concentration bet the signal does not claim. Equal
  weight across the decile is the #102 convention (decile equal weight). No
  leverage (gross = 100% of book). No performance-based sizing anywhere (Lesson 4,
  hard ban). Sizing is fixed by the sort — never by any sleeve's or the
  strategy's own recent P&L.
- **Window-end force-close:** positions open at the window end (2026-10-31)
  force-close at the last trading day on or before 2026-10-31, pay the 0.05% cost,
  and are excluded from month/quarter close shares (F-13 convention).
- **Delisting / missing prices during a hold:** if the name has no Yahoo bar on
  the exit date, exit at the last available bar on or before the exit date. If
  there is no bar after the entry date at all (delisted immediately), exit at the
  entry price (0% return, cost still charged). The count of such forced exits is
  reported. No price is ever substituted from another source.
- **Borrow:** long-only — no short leg, no borrow assumption anywhere in this test.

## §6 Portfolio construction, costs, and trade accounting

- **Formation:** one batch per quarter (47 formations, §7). The book is
  re-formed at each entry date; cash sits idle only if k = 0 in a quarter (not
  expected — reported if it happens).
- **Costs:** 0.05% round-trip on position notional (Protocol W realistic equities
  cost). **Charged at exit:** each position carries 0.05% of its exit value when
  it closes (the #102 convention — one round-trip per completed position, exact,
  auditable). Turnover is 100% of book value each quarter by construction (full
  re-formation) and is reported.
- **P&L basis:** price-only, raw closes (round-11 rule — adjclose is never a trade
  price). **Dividends excluded by design** (same accepted simplification as
  #87/#88/#102/#105). For a one-quarter hold this understates long returns by
  roughly the dividend yield over the hold (~0.4–0.5% per position at current
  yields) — a conservative bias that works AGAINST a pass, stated here rather
  than corrected.
- **Per-trade record (the ruler's unit):** one name held one quarter = one trade.
  Recorded per trade: name (ticker + CUSIP), report quarter, entry date, exit
  date, entry price, exit price, gross $, cost $, net $, net %, exit reason
  (scheduled / window-end force-close / delisting last-bar). Expected ~14,000
  trades (§8).
- **Equity curve:** quarterly portfolio net returns (after costs), from the
  $10,000 book, with a monthly series also recorded for the monthly-portfolio t
  (§8). Max drawdown is read off the monthly net equity curve (bar ≤ 15%).

## §7 Window — filings 2010–2026, OOS entries 2015-01 → 2026-10

- **Filings fetched:** 2010-01-01 → 2026-10-31 (the full window; the 2010–2014
  filings are needed so that the pipeline, the AUM ranking, and the universe
  formation are verified on the full history, and so that no formation-date
  boundary is special).
- **OOS:** entries on or after 2015-01-01 through 2026-10-31. The first OOS
  signal is report quarter 2014Q4 (entry ~Feb 17, 2015); the last is report
  quarter 2026Q2 (entry ~Aug 17, 2026, force-closed Oct 30, 2026). Report
  quarter 2026Q3's deadline (Nov 14, 2026) falls after the window end, so it is
  not traded. **47 formations** (2014Q4 + 2015–2025 + 2026Q1–Q2). A position
  entered before 2015-01-01 is excluded entirely (not counted, not in the trade
  list) even if still open in early 2015 — the OOS boundary is on entry date,
  cleanly. There is no model warm-up in this test (no model); 2010–2014 is
  history for verification, not a training set.
- **Blocks (Protocol W, 9 blocks):** the 142 OOS months (Jan 2015 – Oct 2026) are
  split into 9 contiguous spans; sizes differ by at most 1; the earliest blocks
  get the extra month (7 blocks of 16 months, 2 blocks of 15 months — the #102
  split). A trade belongs to the block its ENTRY date falls in. Block
  consistency: net return > 0 in ≥ 5 of 9 blocks.

## §8 Power — stated pre-signal (Lesson 8)

- **Expected count (from the power pilot, counts only — see §10 note):** the
  pilot counted positions in the probe's on-disk sample (4 managers, 11 filings,
  77,578 rows): distinct SH CUSIPs per mega-manager filing ~4,300–5,500
  (FMR 5,548 at 2026-09-30; Vanguard 4,329 at 2025-12-31); **3,521 of 6,358
  distinct names are held by ≥2 of the 4 managers** (the two mega-indexers
  overlap almost completely). Any name both mega-indexers hold is held by dozens
  of top-500 managers, so the eligible set (N_active ≥ 10 among the top 500) is
  plausibly **~3,000–5,000 names per quarter**, giving a top decile of **~300–500
  names per quarter** and **~14,000–23,500 pooled trades** over 47 formations.
  Conservative floor: even if only 1,000 names clear N_active ≥ 10, the decile
  is 100/quarter → **~4,700 pooled trades**. The power conclusion is robust
  across that whole range: the realised count will be in the thousands, not the
  hundreds. **If the realised pooled OOS trade count is < 150, the verdict is
  INCONCLUSIVE (ruler §6), not NULL** — the sample cannot settle the question,
  and the signal is not narrowed or widened to change it.
- **Detectable edge:** per-trade σ for a one-quarter single-name hold is ~15%
  (monthly single-name σ ≈ 9%, #102, scaled by √3 months). At 80% power
  (δ ≈ 2.8 × σ / √n): n = 4,700 → δ ≈ **0.61%/trade**; n = 14,000 → δ ≈
  **0.36%/trade**. The test is powered for a ≥~0.4–0.6%/trade edge on the
  per-trade unit.
- **Conservative (monthly unit):** 142 OOS months; monthly portfolio σ ≈ 3.5%.
  Detectable monthly edge at 80% power: δ ≈ 2.8 × 3.5% / √142 ≈ **0.82% per
  month**. The honest power read is the monthly one — a NULL here rules out a
  ≥~0.8%/month portfolio edge, not a 0.36% one.
- **Cross-sectional correlation caveat (stated pre-signal, not discovered
  later):** positions within a quarter share market exposure, and the whole
  quarterly batch enters and exits on the same dates, so the per-trade t treats
  trades as independent when they are not. Two guards are reported alongside and
  are part of the verdict's reading: (a) the A1 ablation (§9.2) — if the breadth
  portfolio does not beat its random-manager twin, the t is meaningless; (b) a
  **monthly-portfolio t** (t on the 142 monthly portfolio net returns) reported
  as a diagnostic. The per-trade t remains the binding test (the #87/#88/#102
  convention for portfolio tests), but a pass whose monthly t is < 2.0 is
  flagged in the report as "position-level significance only" and earns no
  stronger reading than that.

## §9 Judging — Protocol W + Ruler v2, plus the random ablation and the placebo

### §9.1 Gate mapping (all nine ruler rows; tally rule frozen — Lesson 12)

The gate score counts **all nine rows** of the Ruler v2 table. Check 7 is ONE check.
A not-read check (denominator guard binds) is NOT a pass. Pass = all 8 binding checks
pass AND the placebo does not void (§9.3).

| # | Check | Bar | Binding? | How it is read for this test |
|---|---|---|---|---|
| 1 | Pooled OOS return > 0% | > 0% | Yes | Portfolio net return, entries Jan 2015 – Oct 2026, on $10k |
| 2 | Beats random | A0 pooled return > A1 seed-42 pooled return; 5-seed median reported | Yes | A1 = random-manager-subset twin (§9.2). This IS the random twin for a breadth signal — the #88 failure mode, made binding |
| 3 | Beats benchmark | Reported, never a fail | No | Equal-weight buy-and-hold of the eligible universe, rebalanced quarterly (long-only directional, ruler §3). Cash 0% also reported as a diagnostic |
| 4 | Avg gross / trade > cost | > 0.05% | Yes | Mean per-trade GROSS return vs the 0.05% round-trip cost |
| 5 | Trade count | ≥ 30 pooled OOS trades | Yes | Expected ~14,000 (§8); < 150 → INCONCLUSIVE label |
| 6 | Max drawdown | ≤ 15% | Yes | On the monthly net equity curve (§6) |
| 7 | Concentration | HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both ex window-end forced closes; denominator guard §2.2; marginal-exceedance adjudication §2.3) | Yes | HHI on per-trade net $ (winners only, ruler §2). Literal C10 (largest episode share, maximal simultaneously-open set) is a reported diagnostic only — see §11: it reads ~1.0 by construction for this design class. Month/quarter-close shares are the operative temporal checks here |
| 8 | Block consistency | Net return > 0 in ≥ 5 of 9 blocks | Yes | Blocks per §7, trades assigned by entry date |
| 9 | Significance | t ≥ 2.0 on the mean per-trade NET OOS return | Yes — binding and primary | t = mean / (sd/√n), sample sd (ddof=1), on the per-trade net return series (§6). Bootstrap 95% CI (10,000 resamples, seed 42) reported, not binding |

**Verdict labels (ruler §6):** powered fail (≥150 pooled trades) = NULL; thin fail
(<150) = INCONCLUSIVE. A pass is a pass subject to fragility (§9.4) and validation
(§12). A gate pass voided by the placebo is VOID — the void supersedes the gate
verdict (the #86/#90/#93 precedent).

### §9.2 Ablation A1 — random ablation (the deciding check, Lesson 7)

- **Construction:** the IDENTICAL pipeline (same quarters, same deadlines, same
  breadth formula, same N_active ≥ 10 rule, same top-decile selection, same
  entry/hold/sizing/costs) with the manager universe randomised: for each report
  quarter q, U_q is replaced by a **random 500-manager subset drawn uniformly
  from all filers with a filing for quarter q−1** (the same pool §2 ranks, the
  same size, no AUM ranking — the "largest managers" selection is destroyed and
  only the selection is destroyed). Breadth is then computed over the random
  managers and the portfolio is formed through the identical stack.
- **Why this ablation and not a filing-date shuffle:** under the deadline-entry
  rule (§5) a filing-date shuffle is vacuous — every filing is in by the deadline
  by construction, so shuffling filing dates changes nothing. The operative
  randomisation is *which* managers count, so A1 randomises that. A filing-date
  shuffle variant is not run (it would be a null operation dressed as a check).
- **Seeds:** seed 42 is the binding comparison (check 2); seeds {7, 123, 2024, 555}
  are also run and the 5-seed median is reported. Five full portfolio simulations.
- **Reading (pre-registered):** A0 must beat A1-seed-42 on pooled OOS return (check
  2). If A0 fails check 2, following aggregate breadth over the largest managers
  adds nothing over following breadth over random managers — whatever the t-stat
  says — and the verdict cannot be a pass. This is the #88 failure mode, and it
  is binding here by design.

### §9.3 Placebo — breadth shuffle within quarter (binding void, rebuild, never permuted nets)

- **Construction:** for each of 200 permutations (seed 42), for each OOS quarter,
  permute the breadth values B(i, q) across that quarter's eligible names (a fresh
  permutation per quarter per perm), form the top decile from the PERMUTED breadth
  values, and trade the REAL next-quarter returns with the real cost rule (§6).
  The portfolios are rebuilt from shuffled breadth — the placebo return is a real
  distribution, not a permuted net (Lesson 1, #99 template). No re-fetching is
  involved (the snapshots and prices are reused; only the breadth→name assignment
  is shuffled).
- **Void triggers (the #100 §9 definitions, applied verbatim):**
  - **V-1:** real pooled return ≤ placebo median pooled return.
  - **V-2:** median placebo pooled return ≥ 50% of the true pooled return.
  - **V-3:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
  A void on ANY trigger discards the test as an artefact (neither pass nor fail) and
  supersedes the gate verdict.
- **What the placebo tests:** selection, not timing — whether *which* names had
  rising breadth beats random name selection given the realised return
  distribution and the realised (batched) entry dates. The batched entry dates are
  kept, so a market-drift artefact (buying a rising market each quarter) is
  present in the placebo too and cannot void spuriously on drift alone — the
  placebo must beat the real signal on selection to void.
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

The verification log (`institutional_13f_test107/data_verification_log.md`) is
written and complete before any breadth or signal computation. It verifies, in
order:

1. **EDGAR fetch completeness:** managers/quarters fetched (submissions + sub-files
   where the `recent` array is exhausted); per-manager filing counts; raw bytes on
   disk; the info-table filename found via `index.json` per filing (never assumed
   — probe §2: filenames vary wildly). **The test runs ONLY when the full
   500-manager universe is fetched and verified. If the full fetch cannot complete
   at fair-access pacing, the test BLOCKS — no partial-universe run** (a universe
   selected by fetch-completion order would be biased).
2. **Parse verification:** the probe's 11-filing sample re-parsed by the TEST
   parser (not the probe's) — all fields extract; aggregation per (filing, CUSIP)
   verified (rows → positions collapse ~3×, probe §2); zero-value/zero-share rows
   dropped and counted; PRN rows excluded and counted.
3. **Value-units check per filer (§3 item 6):** implied price vs Yahoo quarter-end
   close on ≥5 sampled names per filer-quarter; counts of filers corrected
   (×1,000) vs excluded (matches neither) — with the correction rule frozen in §3.
4. **Equity filter:** SEC 13(f) list fetched per quarter; counts excluded by reason
   (not on list / no OpenFIGI US ticker / preferred / letter-leading foreign);
   the letter-leading share reported against the probe's ~5.9%.
5. **Deadline freeze + amendments:** count of filings after each quarter's deadline
   excluded; count of quarters where the latest filing is an /A; spot-check 3
   amended snapshots against the raw XMLs.
6. **Manager universe:** AUM distribution and top-500 cutoff value per quarter;
   realised |U_q| per quarter; counts of U_q managers with no q filing and with no
   q−1 filing (comparable-pair exclusions, §1.2).
7. **PIT leakage check:** 0 violations (no snapshot used before its quarter's
   deadline; no reportDate keying anywhere in the pipeline; entry dates are
   strictly after deadlines).
8. **Yahoo prices:** coverage per eligible name; anchors checked (AAPL 2020-01-02
   = $75.09, SPY = $324.87); raw closes used as trade prices (Lesson 6 trap
   checklist: split-adjusted closes, window CIK, denominator guard, window-end
   convention). #102/#104's on-disk Yahoo bars may be reused IF coverage is
   re-verified per name — reuse is not assumed.
9. **Per-quarter universe:** eligible names, N_active distribution, decile size k,
   breadth distribution (deciles of B values only — **no returns**); names per
   quarter excluded by each filter.
10. **Environment:** numpy/pandas/scipy/requests versions; seeds (42 primary; A1
    seeds {42, 7, 123, 2024, 555}; placebo seed 42); EDGAR pacing (0.15–0.2 s
    sleep, ≤10 req/s) and User-Agent `Project Arsenal devmoose@muse.ai`.
11. **Scale:** raw EDGAR bytes, snapshot counts, build timings (fetch, parse, join).
12. **Power-pilot record (this design phase):** what was run for the §8 estimate
    — (a) a 26-manager pilot (sorted filer CIKs from the Aug 1–14 2025 daily
    master indexes, every 187th; 4,990 window filings, 4,703 distinct filer
    CIKs) failed twice: first on unpadded CIKs in the submissions URL (404s —
    fixed by zero-padding to 10 digits), then on `www.sec.gov/Archives/edgar/data/`
    returning **403 even for the probe's known-good URL** (Berkshire
    0001193125-26-463399, which the probe fetched at 200 on 2026-12-01), while
    `data.sec.gov` and the daily master index still returned 200 — the pilot
    produced **no** per-manager position counts and is recorded as failed, not
    silently dropped; (b) the §8 estimate therefore rests on the probe's on-disk
    sample (`sample_positions.csv`, counts only — §8 numbers above), saved as
    `research/institutional_13f_probe/power_pilot_107/sample_counts.json`, with
    the pilot script and its (empty) output at
    `research/institutional_13f_probe/power_pilot_107/power_pilot_107.py` /
    `power_pilot_107.json`. **Run-phase consequence:** the Archives 403 may be
    transient throttling or a block — the run phase must retry with pacing/backoff
    and, if the fetch cannot complete, the test BLOCKS per item 1 (no
    partial-universe run). No breadth, share-change, price, or return was
    computed in either pilot run.

No breadth, signal, or portfolio computation happens before this log is complete.
If any check fails, the test BLOCKS until the design is amended (deviation recorded
here) or the data problem is fixed without touching the frozen rules.

**Run-phase fix 2026-12-03 (data problem, frozen rules untouched):** the covers fetch stalled with the OK count frozen at 322,031 — 22,000 distinct filings returning http_404, almost all pre-2013, plus a scattering of recent ones. Cause: pre-2013 13F filings have no XML primary doc; the real document is a .txt file with a form-derived name (e.g. p12-2021form13fhra.txt), and the index.json fallback only fell back to .xml files. Fix in scripts/fetch_covers.py: fallback now takes non-index .txt files, largest first; report-date parsing added for text-format covers ("September 30, 2012"). Validated live before relaunch on two 2012 filings (JANA 0000902664-12-001664 → full OK, value 2,520,762, report 2012-09-30; Sandhill 0001556245-12-000008 → OK_parse_partial, value parses, report date does not — a few of the oldest filings may come back without a report quarter, for the merge/top-up step). Fetch relaunched 2026-12-03 ~15:54 UTC as a transient systemd service; census 360,145, done 322,031, todo 38,114 at relaunch. No design, gate, universe, or signal change.

**Run-phase fix 2026-12-03 (script bug, frozen rules untouched):** form_universe.py parsed filing_date with `pd.to_datetime(...)` and no format, so the YYYYMMDD strings were read as epoch nanoseconds (all filing dates → 1970-01-01) and the deadline filter `filing_date <= deadline` passed everything — "late excluded: 0" while an independent check found 52,256 late filings. The sort by filing_date was accidentally still chronological (nanosecond values preserve YYYYMMDD order), but the deadline freeze (§1.1) was not enforced. Fix: `format="%Y%m%d"`; form_universe.py re-run. Corrected counts: timely 292,918; latest per (manager, quarter) 289,058; late excluded 52,263; latest-is-amendment quarters 2,640; A0 snapshots 27,664; A1 snapshots 148,324. The first (buggy) outputs were overwritten before any snapshot fetch, so no snapshot was built from them. In the same pass, report_date normalisation was added for 69 text-format covers (misspelled month names / impossible days / single-digit M-D-YYYY) via a month-name → quarter-end map; 203 report_dates remain unparseable (garbage strings like "2329-31-30", all filing years 2010–2013) and are dropped and counted; 3,232 report_dates are valid dates but outside the 2010–2026 window (mostly 2009 and earlier backfills) and are dropped by the quarter-end filter.

**Run-phase fix 2026-12-03 (census gap, frozen rules untouched):** auditing the universe table found two more SEC directory-listing holes of the same kind as 2013Q3/Q4/2014Q2: the census held 8 filings in Jul–Nov 2011 and 1 in Jan–Feb 2013 (U_2011Q3 = 1, U_2013Q1 = 7), though the daily master files exist and are rich (verified live: master.20110815.idx = 806 13F rows; master.20130214.idx = 1,106). Repaired with scripts/fix_census_gaps2.py (direct date-constructed daily-file fetch for 2011Q3, 2011Q4, 2013Q1): +10,900 rows; census 375,057; per-quarter counts healthy again (2011Q3: 3,498; 2011Q4: 3,486; 2013Q1: 3,917). The 9 failed days are all market holidays (no file exists). Cover top-up for the new accessions run after the repair. No OOS impact: the holes fed only pre-OOS universes; every OOS-relevant quarter has n_u = 500.

**Run-phase note 2026-12-03 (data limit, frozen rules untouched):** pre-2013 info tables are .txt, not XML (verified live: a 2010 filing's index.json lists only .txt documents; a 2013Q3 filing has `a13-22076_1informationtable.xml`). fetch_snapshots.py finds no info table for those filings (~3,500 of the A0 todo, 2010Q2–2013Q2) and logs no_infotable. No text-format info-table parser is built (unvalidated, out of scope): no signal quarter needs a pre-2014Q2 snapshot (earliest needed is 2014Q2 for the 2014Q4 signal's comparable pairs), and A1's todo has 0 pre-2014Q2 filings. The A0 fetch runs through them (1 index.json request each, ~7 min) and succeeds on 2013Q3+.

**Run-phase fix 2026-12-04 (script bugs, frozen rules untouched):** (1) `fetch_snapshots.py` matched the info-table fallback `.xml` case-sensitively, so filings whose info table is named e.g. `RWCM_13F_2014Q3.XML` logged `no_infotable` even though the table exists (verified live on 4 filings). 107 modern-era (2014Q3+) filings in the A0 log are no_infotable for this reason. Fix: `nm.lower().endswith(".xml")`. The affected accessions are re-fetched with the patched script after the A1 fetch completes (the resume logic re-queues non-OK statuses). (2) `map_openfigi.py` used BATCH=100 — OpenFIGI's unauthenticated tier allows at most 10 mapping jobs per request (HTTP 413 above 10), so every batch timed out; and its response parser never unwrapped the per-job `{"data": [...]}` envelope, logging every CUSIP as a false `no_identifier_found` (573 poisoned entries, 0 mapped). Fixed to BATCH=10 with the `data` unwrap, 3× retry with backoff on transient proxy/429/5xx failures (unlogged on persistent failure, so a later run re-tries them), and the poisoned log entries deleted. Fix verified live (02005N100 → ALLY, 037833100 → AAPL).

**Run-phase adjudication 2026-12-04 (design §10 item 1 — PROCEED):** the cover fetch converged at 375,007 distinct OK covers of 375,057 census (99.987%); the 50 missing accessions are all persistent EDGAR http_404s (8–30 attempts each, median 16, across days; the final run re-attempted all 50 → 50 404s). 30 of the 50 come from 3 CIKs with zero OK covers; verified live for CIK 1614187 (Dynamic Technology Lab Pte Ltd) that its documents are genuinely absent from EDGAR (index.json 404, submissions endpoint lists 0 filings). PROCEED because the §10 item 1 test — "the full 500-manager universe is fetched and verified" — is met (every defined quarter has n_u = 500, all OOS quarters), the 50 are 50 individual (manager, quarter) pairs rather than a quarter's universe, the BLOCK rationale (bias from fetch-completion-order selection) does not apply to an EDGAR-side absence no fetch order can retrieve, and the gap is unclosable. Recorded in full in the verification log, Item 1.

## §11 Episode structure — temporal spread at design time (Lesson 3)

The edge (if any) depends on 47 quarterly batches. The batch structure is stated
now, because it determines what the concentration checks can and cannot read:

- **Literal C10 will read ~1.0 by construction and is diagnostic only** (revised
  ruler). Every position in a quarter enters on the same day and exits on the
  same day, so the maximal simultaneously-open set is the whole quarterly batch
  (per the user's cross-ticker episode rule: trades open on the same date across
  tickers are one episode — here, one quarter's batch is one episode wearing
  ~300–500 costumes). A literal-C10 reading near 1.0 is therefore a property of
  the quarterly-batch design, not evidence of clustering, and it is not read as
  a fail. The binding temporal checks are the month/quarter **close** shares
  (check 7): each exit month carries one quarter's P&L (~1/47 of pooled if even),
  each exit quarter likewise — a single quarter dominating pooled P&L is exactly
  what (b)/(c) are for, and the largest-entry-quarter diagnostic (share of pooled
  P&L from positions entered in a single quarter) is reported alongside.
- **Honest caveat, stated now:** the 47 batches are NOT 47 independent bets in
  the strong sense — consecutive quarters' portfolios overlap heavily (breadth is
  slow-moving; many names persist across quarters), and all names in a batch share
  the quarter's market move. The effective number of independent bets is far below
  the trade count, and the monthly-portfolio t (§8) is the guard against
  over-reading the per-trade t. The per-quarter trade counts and per-block returns
  are reported so a pass carried by one quarter is visible, as in #100.
- **Deadline bursts:** ~half of each quarter's filings land in the final two weeks
  before the deadline (probe §4). The deadline-entry rule (§5) converts that burst
  into a single batch entry per quarter by construction — the burst is the reason
  for the deadline rule, not a surprise at landing.

## §12 Paper path — the bar is unchanged

A pass earns Protocol L second-window validation (three non-overlapping sub-windows
of the OOS period, or a forward window if one exists by then); the walk-forward
itself is NOT a second window. The second protocol for the paper bar is named
pre-signal: **Gate C on the pooled trade list** (the #100/#102/#105 validation's
naming). Paper trading only after passing under ≥2 protocols AND surviving
second-window validation. Paper only — live trading is not decided and not in scope.

## §13 Build stages (for the coordinator's execution)

1. **Stage D (data):** fetch the top-500-manager universe per §2 (resumable
   per-manager fetch at ≤10 req/s with checkpoints; ~68k requests ≈ 2 hrs);
   fetch the SEC 13(f) list per quarter; OpenFIGI mapping for distinct CUSIPs
   (~8–9k, ~90 requests at 25 req/min unauthenticated); build frozen snapshots
   S(m, q) per §1.1; join Yahoo prices; write the data verification log (§10).
   Verify the stage before any breadth code runs. **If the EDGAR Archives fetch
   hits the 403 seen in the pilot (§10 item 12) and cannot be cleared with
   pacing/backoff, BLOCK — do not run on a partial universe.**
2. **Stage E (engine):** breadth + top-decile portfolio (A0), A1 (5 seeds),
   placebo (200 perms), fragility re-scores, gate + numbers + report. Run ONCE.
   No tuning after seeing numbers, no re-scores, no parameter variations, no
   hold-period or decile changes after seeing OOS.
3. **Landing:** ARSENAL.md entry as Test #107; report back with verdict, full
   numbers, and file paths. The parent adds the index row and regenerates the
   frontier.

## §14 Decision log (every decision, dated)

- 2026-12-01 — Probe verdict BUILDABLE WITH CAVEATS accepted; test dispatched as
  #107 (parent's task; user's standing instruction: keep iterating, choose when a
  decision is needed; user said "explore additional threads … in parallel" —
  13F is the institutional-holdings thread, a new data family).
- 2026-12-01 — Signal: manager-count breadth B = increasers / (increasers +
  decreasers) among comparable-pair managers, N_active ≥ 10, long top decile.
  Rejected pre-signal: share-count/value-weighted aggregates (dominated by the
  largest managers — contradicts the consensus claim); denominator |C| (conflates
  turnover with direction); bottom-decile short leg (a different claim, not run).
- 2026-12-01 — Single-manager copycatting excluded by design (45-day lag kills
  it; literature prior weak-to-negative). No single-manager variant is run.
- 2026-12-01 — Manager universe: top 500 by prior-quarter AUM (q−1 AUM frozen
  before q's window opens; never today's list; never on returns). Rejected:
  top-500 by q AUM (uses the same staggered filings as the signal — circular).
- 2026-12-01 — Snapshots frozen at each quarter's 45-day deadline; late filings
  and late amendments ignored for that quarter (no history revision). Entry at
  the close of the first trading day after the deadline (the #102 +1-trading-day
  rule applied to the aggregate deadline). Rejected: rolling entry as filings
  arrive (partial-breadth threshold-chasing; entry dates would depend on
  incomplete data).
- 2026-12-01 — Hold: one quarter, the only frozen value (data refreshes
  quarterly; shorter would re-trade the same stale snapshot, longer would hold a
  snapshot two quarters stale). Roll = new trade each quarter (#102 convention).
- 2026-12-01 — Sizing: $10k book divided equally across the decile (expected
  ~$20–35/position). Departure from $1,000/position justified pre-signal: a
  ~300–500-name decile cannot use $1,000/position without exceeding the book
  30–50×; truncating to 10 names would be a different, concentrated claim.
- 2026-12-01 — Equity filter: SH only, SEC 13(f) list + OpenFIGI US common
  ticker; preferreds and letter-leading foreign CUSIPs excluded; value units
  verified per filer (dollars vs thousands, with the frozen ×1,000 correction
  and exclusion rules in §3 item 6).
- 2026-12-01 — A1: random 500-manager subsets through the identical stack, 5
  seeds (42 binding). A filing-date shuffle is vacuous under deadline entry and
  is not run — stated, not hidden. Placebo: breadth shuffle within quarter, 200
  perms, V-1/V-2/V-3 verbatim, rebuilt never permuted nets.
- 2026-12-01 — Power: expected ~14,000 pooled trades (conservative floor
  ~4,700); detectable edge ~0.36–0.61%/trade (per-trade unit), ~0.82%/month
  (monthly unit); <150 trades → INCONCLUSIVE. Pilot record in §10 item 12
  (26-manager pilot failed on the Archives 403; estimate rests on the probe's
  on-disk sample counts).
- 2026-12-01 — Concentration: literal C10 reads ~1.0 by construction (quarterly
  batch = one episode) and is diagnostic only; binding temporal checks are the
  month/quarter close shares. Stated pre-signal so the landing cannot re-litigate it.
- 2026-12-01 — Second protocol for the paper bar named pre-signal: Gate C on the
  pooled trade list.
- 2026-12-01 — Design FROZEN. No signal computed under it.

---

**Deviation log (pre-run; no signal computed under this design):**

- (none yet)

---

**No signal computed under this design.** No breadth value, share-change, price,
return, or portfolio figure has been computed under this pre-registration. The only
numbers in this document from live data are position/filing counts from the probe
and the power pilot (§8, §10 item 12), which contain no prices and no returns.
