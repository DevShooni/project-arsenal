# Test #112 — Crowded shorts / short-interest covering (FINRA)

**Status: FROZEN 2026-12-01.** Pre-registered before any signal exists. No deviations at freeze.
**Verdict rule:** see §6. Run once. No tuning after seeing numbers.

## Deviations / Stage-D findings (pre-signal — no frozen rule changes)

- **D-1 — Published days-to-cover is a censored field.** Stage D found, verified exact on all 3,466,047 rows with ADV > 0: published DTC = 0.00 if SI == 0, else clip(SI/ADV, 1.00, 999.99), rounded to 2dp (0 mismatches). The floor binds on 43.4% of rows, the cap on 4.3%. No rule changes: §3 uses the published DTC as frozen. Consequences, stated here: the floor cannot affect the top-decile ranking (top-decile DTC is far above 1.00); the cap creates ties at 999.99 at the extreme top, broken alphabetically per §3.
- **D-2 — MidCap roster backward walk must process events in reverse-chronological order.** Set operations do not commute: a name added 2020 and removed 2022 must be OUT of a 2019 snapshot, which requires processing the 2022 removal-reversal first, then the 2020 add-reversal. The first (chronological-order) version inflated early snapshots to 492 names/month in 2018 vs the true 400. Implementation fix only; the roster method (§1) is unchanged.
- **D-3 — VOID applies only to a gate pass (landing precedent #106/#111/#113).** §6 as frozen says "VOID if placebo voids (regardless of gate tally)". At the #111 and #113 landings the parent adjudicated the opposite: where the gate does not pass there is no pass to void, so the verdict stays FAIL NULL (powered) or FAIL INCONCLUSIVE (thin) and the placebo result is reported in full. This design is amended to that precedent BEFORE any run: VOID requires all 8 binding checks to pass AND a placebo trigger to fire. No signal exists yet; the amendment changes no trade, only the verdict label in the failing case.
- **D-5 — SI panel parser dropped ~11,600 rows from four 2018 files (Stage D correction, pre-run).** One row per file (2018-03-29/04-13/04-30/05-31) carries an unterminated quote in the company-name field ('ELEMENTS "Dogs of the Dow"'); default csv quoting swallowed the rest of each file (panel rows for 2018-03-29 stopped at symbol DOCOF). Fix: parse with `csv.QUOTE_NONE`, strip surrounding quotes. Panel rebuilt: 4,023,934 rows (was 3,978,578; +45,356 recovered); items 3/4 re-verified, conclusions unchanged. No design change — the source is still all 212 FINRA files as frozen.
- **Post-run engine correction (no design change):** the V6 fragility branch stored only the check-2 comparison as `binding_pass` and compared it against the full-gate base verdict, counting a spurious flip (first full run reported F = 1). Fixed to the frozen §4 definition — V6 is the full gate re-evaluated with check 2 referenced to the median of A1 seeds {42, 7, 123} — and the engine was re-run; the re-run reproduced run 1 exactly except F: 1 → 0. Pre-run engine fixes (same class, before the full run): `equity_curve` rewritten cleanly (dead code + undefined `mtm_cum` call removed); `gate_tally` gate score counts True rows only (null check-7 is not a pass, #104 precedent).

## Guardrail

If this comes back positive, it rules out that short-interest crowding carries no edge beyond price momentum — i.e. that the squeeze dynamic is fully priced once short interest is public.

## §0 Pre-freeze design decisions (D-0) — brief deviations, recorded before any signal

**D-0a — OOS window starts 2018-01, not 2015-01.** The task brief assumes OOS from 2015-01. Verified live 2026-12-01: FINRA's own short-interest files begin at settlement date **2018-01-12** (`shrt20180112.csv` → 200, 15,580 rows); `shrt20171215.csv` → 403, and all 2015–2017 settlement dates probed → 403. The Hugging Face mirror (`FinzData/finra-short-interest`, the only mirror found) covers only 2025-12-15 → 2026-10-30 (22 settlement dates) — a recent scrape, not history. No free source carries bi-monthly short interest before 2018. The window is therefore **2018-01-01 → 2026-10-30 (entries)**, pre-registered here. This is a data-depth fact, not a tuning choice; no signal exists yet.

**D-0b — Crowding is measured by days-to-cover, not SI % of float.** The brief's construction is "short interest as % of float in the top decile". Historical float is not available free: Yahoo float is a current-only snapshot, and EDGAR share counts are under the **D-4 ban** (#102 — no shares, no fourth cleaning round; the ban binds any future shares-dependent design). Days-to-cover (SI / average daily volume) is the standard crowding measure, is published in the same file, and needs no share count. The signal therefore uses **days-to-cover in the top decile** in place of SI % of float. Same mechanism (a large short book relative to the flow that can absorb it), different denominator.

**D-0c — The signal uses bi-monthly short interest ONLY.** The brief allows daily short-sale volume, bi-monthly interest, or both in a stated combination. The daily files (FINRA CDN CNMS) start 2019-01-02 and cover Nasdaq-listed names only (NYSE daily files live on ftp.nyse.com back to 2015, a second source with a second venue split); the bi-monthly interest file covers all listed + OTC names in one file and contains everything the construction needs (SI level, prior print, ADV, days-to-cover). The daily files are used only as a **Stage-D diagnostic** (§8 item 8 — reported, never traded on). One data dependency, full window, no venue split.

**D-0d — Long-only, so borrowability is vacuous.** The brief requires a pre-registered borrow rule because #100's validation showed borrow cannot be assumed. This test takes **no short positions** (long the crowded names when covering starts). There is no borrow assumption anywhere in the design, so there is nothing to restrict or disclose. If a future variant adds a short leg, it needs a borrow rule; that variant is out of scope here.

## §1 Source, universe, metrics

- **Primary source: FINRA bi-monthly short-interest files only**, `https://cdn.finra.org/equity/otcmarket/biweekly/shrtYYYYMMDD.csv`, where YYYYMMDD is the **settlement date**. Free, no key, no signup. Pipe-delimited, quoted fields (pre-2019 files unquoted — the parser handles both). Columns used: `symbolCode`, `currentShortPositionQuantity` (SI), `previousShortPositionQuantity` (SI_prev), `averageDailyVolumeQuantity` (ADV), `daysToCoverQuantity` (DTC), `changePercent`, `settlementDate`. ~15,500–22,600 rows per file, 2018-01-12 → 2026-10-30 (~211 settlement dates, ~400 MB raw). Fetch paced at ≥ 0.3 s between requests.
- **Universe: S&P 500 + S&P MidCap 400, per formation date.**
  - S&P 500: **reuse #102's `roster_monthly.csv` verbatim** (Wikipedia changes-table method, verified by #100/#102; month_end 2010-01-31 → 2026-10-31, ~504 names/year). No rebuild.
  - S&P MidCap 400: build by the **same method** in Stage D (Wikipedia "List of S&P 400 companies", "Selected past and announced changes" table → monthly snapshots). Verified the same way as #102 (§8 item 5: 5 spot-checked changes, roster size per year). If the changes table proves unbuildable, the fallback — pre-registered here — is current MidCap 400 members with first Yahoo bar ≤ formation date, disclosed as survivorship-biased toward survivors; the S&P 500 leg is unaffected either way.
  - Membership at formation: the roster snapshot with the greatest `month_end` **strictly before** the publication date (no look-ahead; a name joining mid-month enters the universe only at the next month-end snapshot).
  - Ticker join: SI `symbolCode` → roster `ticker` (plain form). Normalisation pre-registered: `/` → `.` when matching (e.g. BRK/B → BRK.B); `ticker_yahoo` is used for Yahoo only. Join failures are counted by reason in the verification log, never silently dropped.
- **Prices: Yahoo chart endpoint** (`query1.finance.yahoo.com/v8/finance/chart/{ticker}`, explicit period1/period2, interval=1d — `range=max` returns monthly bars, #108 verification). Raw closes are the trade-price basis; adjclose is never used as a trade price. A name with no Yahoo bars at entry (404 delisted / empty indicators, #100's gap) is **skipped and recorded, not substituted**.
- **No signups, no spending, no accounts, no API keys.**

## §2 Timing / point-in-time

- Settlement dates S: the 15th and the last business day of each month (FINRA Rule 4560; if the 15th is a weekend/holiday, the previous business day).
- **Publication date P = S + 7 business days** (FINRA: data "provided for publication on the 7th business day after the reporting settlement date"). Business days are NYSE trading days, taken from SPY daily bars. The rule is verified in Stage D against three independently published observations (§8 item 2: 2026-10-30 → 2026-11-10; 2026-11-13 → 2026-11-24; 2026-11-30 → 2026-12-09).
- **Entry: close of the first trading day after P (P+1).** The signal uses only values published on or before P. No look-ahead: SI is measured at S, published at P, traded at P+1.
- **Exit: close of entry + 20 trading days.** Exits run to their natural close past the window end (last cohort exits ~2026-11-30). There are **no window-end forced closes** by design.

## §3 The signal (ONE construction, frozen here)

Per settlement date S (publication P), over eligible names:

- **Eligibility:** name is in the universe at P AND has a SI row at S AND a SI row at the prior settlement date S−1 AND SI > 0 AND ADV > 0 AND DTC finite and > 0. (The S−1 row is needed for the trigger; the file's own `previousShortPositionQuantity` is cross-checked against it in §8 item 3.)
- **Crowding:** days-to-cover in the **top decile** of eligible names at S. Ties broken by ticker, alphabetical ascending (deterministic).
- **Covering trigger:** SI declined **≥ 5%** vs the prior print: `(SI_S − SI_{S−1}) / SI_{S−1} ≤ −0.05`, computed from the quantities (cross-checked against the file's `changePercent`, §8 item 3). Rationale for the 5% floor, stated before any signal: sub-5% moves are within reporting noise and revision range; the trigger must be a material shrinkage of the short book, not a rounding wobble.
- **Selection:** among qualifiers (top-decile DTC AND trigger), take the **top 10 by DTC** (ties: ticker alphabetical). If fewer than 10 qualify, take all of them. A formation with 0 qualifiers is a skip, recorded.
- **Trade:** LONG each selected name. **Size: $500 per position. Max 20 concurrent** (two cohorts × 10; formations are ~10 trading days apart and holds are 20 trading days, so two cohorts are normally open). If a name is already held from an earlier cohort, skip the new entry (recorded as a skip — same rule as #106).
- **Expected n:** ~211 formations × 10 ≈ 2,100 trades before skips (price-missing, already-held). The report states the realised n.

## §4 Execution, sizing, costs

- **Book:** $10,000. Position notionals are fixed ($500) and do not compound with equity — same convention as prior tests.
- **Costs:** **0.05% of position notional per trade, charged once at exit** (equities rate, ruler §1 check 4). Gross return = price return over the hold; net return = gross − 0.05%.
- **Long-only.** No borrow, no borrow fee, no short P&L anywhere.
- **Equity curve:** daily mark-to-market. Each open position is marked at each day's Yahoo close; equity = $10,000 + realised net $ + open MTM $. Max drawdown is computed on this daily series. Final equity must equal $10,000 + pooled net $ (asserted in verification).

## §5 OOS window, blocks, warm-up

- **OOS window:** entries 2018-01-01 → 2026-10-30. First signal: settlement 2018-01-12 → publication ~2018-01-24 → entry ~2018-01-25. The S−1 row for the first settlement comes from the 2017-12-29 file — **that file is 403, so the first tradable formation is the second settlement date (2018-01-31)**, whose prior print (2018-01-12) exists. Recorded here so the missing first formation is expected, not a bug.
- **Warm-up is inside the window:** the DTC decile and the trigger need only the current and prior prints — no long warm-up. Early blocks are not thin by construction.
- **Blocks (Protocol W):** 9 equal calendar spans over 2018-01-01 → 2026-10-30, trades bucketed by ENTRY date. Block boundaries are computed in the engine and reported.
- **Power (pre-run statement):** expected pooled n ≈ 2,000. Detectable edge at 80% power, two-sided α = 0.05: δ = 2.8σ/√n. At realised per-trade σ = 8%, n = 2,000 → δ ≈ 0.50%/trade; t ≥ 2.0 implies δ = 2σ/√n ≈ 0.36%/trade. The report states the realised detectable edge at the realised n and σ. **< 150 pooled trades = INCONCLUSIVE-scale, not a fudge** (not expected to bind).

## §6 Gate, A1, placebo, fragility, verdict

- **Gate:** Ruler v2, all nine rows counted. Check 1 pooled return > 0. Check 2 beats random (A1, binding seed 42). Check 3 beats benchmark — benchmark is **equal-weight buy-and-hold of the traded universe** (per-date formation, monthly rebalanced, 2018-01-01 → 2026-10-30), non-binding (ruler §3, long-only directional). Check 4 avg gross/trade > 0.05% (the charged cost). Check 5 ≥ 30 pooled trades. Check 6 max DD ≤ 15% (daily-MTM equity curve). Check 7 concentration: HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes — none exist by design), denominator guard §2.2 (|pooled| < $500 → shares not adjudicable, check 7 not read). Literal C10 (episode share) is a reported diagnostic only. Check 8 ≥ 5 of 9 blocks positive. Check 9 t ≥ 2.0 on mean per-trade NET.
- **A1 (random ablation, binding check 2):** seeds {42, 7, 123, 2024, 555}. Each seed re-runs the engine with the signal replaced by random assignment preserving per-formation counts: random 10 names (or the real count, if fewer) from the eligible set each formation, same entry/hold/size, same already-held skip rule. Per seed report pooled_ret, t, n, gate_score. Binding comparison is seed 42; the 5-seed median is reported so a seed artefact is visible. A1 is the guardrail's first instrument: random names on the same clustered dates.
- **Placebo:** 200 permutations, seed 42. Within each formation, **permute DTC across eligible names** (the SI-decline trigger stays attached to each name) and rebuild trades with the same rules; compute pooled return + t per perm. Void triggers V-1 (real pooled return ≤ median placebo), V-2 (median placebo ≥ 50% of real), V-3 (≥ 5% of perms with t ≥ 2.0). Any trigger fires → VOID. The placebo is the guardrail's second instrument: it tests whether the **crowding rank** adds anything beyond the decline trigger.
  - **Adjudication, pre-registered:** if the placebo voids while A1 does not (real beats random names but not the rank-shuffle), the verdict is still VOID — the rank adds nothing over the trigger, and the combination as frozen has no separable crowding edge. A decline-only variant is a **separate future test**, not a rescue of this one; it is not run here.
- **Fragility V1–V6 (ruler §4):** V1 cost 0.30%, V2 half costs (0.025%), V3 DD limit 25%, V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%), V5 6 blocks (≥ 4/6 positive), V6 random median of seeds {42, 7, 123} (median A1 pooled return < A0 pooled return). **F = number of variations whose pass/fail differs from the base verdict** (either direction).
- **Verdict labels:** PASS if all 8 binding checks pass AND placebo does not void (FRAGILE if F > 0 — earns second-window validation, not admission). VOID if placebo voids (regardless of gate tally). FAIL NULL if powered (n ≥ 150) and any binding check fails. FAIL INCONCLUSIVE if n < 150. The paper bar (≥ 2 protocols + second-window validation) sits above this ruler and nothing has cleared it.

## §7 Benchmarks and diagnostics reported

- EW buy-and-hold of the traded universe (per-date formation, monthly rebalanced, 2018-01-01 → 2026-10-30) — diagnostic only (check 3).
- Monthly-portfolio t (t-stat of monthly net portfolio returns, $ basis / $10,000).
- Turnover: monthly mean (notional traded / $10,000).
- Top-5 share of winners' gross (diagnostic), HHI, episode share + date + dollars (diagnostic), month/quarter close shares with and without window-end (no forced closes exist; both figures coincide — report both anyway).
- Bootstrap 95% CI on mean per-trade net return (10,000 resamples, seed 42).
- Per-formation decomposition: qualifiers, selected, skipped (already-held / no-price) counts by formation; the largest single-formation P&L share (temporal-spread diagnostic — formations cluster by construction, so this is reported, not hidden).

## §8 Stage D verification (pre-signal — all items in the log before the engine runs)

1. **FINRA file depth:** earliest settlement date available 2018-01-12 (200); 2017-12-15 → 403; all 2015–2017 dates probed → 403. File count per settlement date; format/columns stable 2018–2026 (pre-2019 files unquoted, post-2019 quoted — parser handles both).
2. **Publication-date rule:** computed P = S + 7 business days matches the three independently published observations (2026-10-30 → 2026-11-10; 2026-11-13 → 2026-11-24; 2026-11-30 → 2026-12-09).
3. **Previous-quantity consistency:** sample 20 tickers × 5 dates: `previousShortPositionQuantity(S)` == `currentShortPositionQuantity(S−1)`; `changePercent` ≈ computed decline within 0.01pp. Mismatches logged with counts.
4. **DTC cross-check:** computed SI/ADV vs published `daysToCoverQuantity` within 1% relative on a sample of 500 rows. Mismatches logged.
5. **Rosters:** S&P 500 reuse (#102 `roster_monthly.csv`, 2010–2026, ~504 names/year); MidCap 400 changes table from Wikipedia, 5 changes spot-checked, roster size per year reported. Fallback (if unbuildable) per §1, disclosed.
6. **Yahoo anchors:** AAPL 2020-01-02 = $75.09, SPY 2020-01-02 = $324.87 (Lesson 6 anchors). Coverage sample: daily bars 2018–2026 for 10 universe tickers.
7. **GME anchor (mechanism sanity, not a signal):** settlement 2021-01-15: GME SI 61,782,730, −13.22% vs prior print, DTC 2.10; AMC SI 44,671,962, +14.56%, DTC 1.21 — the January 2021 covering episode is visible in the file as a SI decline from a high level.
8. **Daily short-volume diagnostic (not traded on):** on a sample of 20 trigger dates (2019+, when CNMS daily files exist), the short-volume ratio (ShortVolume / TotalVolume) on the 5 days after P vs its trailing 20-day median. Reported as a cross-check on the "covering" interpretation; it cannot change any trade.
9. **Per-date universe:** names per formation; exclusion counts by reason (no SI row, no prior print, ADV ≤ 0, no Yahoo price).

## §9 What this test does NOT claim

- It does not test SI % of float (D-0b — no historical float exists free).
- It does not test a pre-2018 window (D-0a — no free data exists).
- It does not test the decline trigger alone (see §6 adjudication — that is a separate future test).
- It does not assume borrow for anything (D-0d — long-only).
- A pass here would be a first-window pass: it earns second-window validation, not admission, and the paper bar sits above that.
