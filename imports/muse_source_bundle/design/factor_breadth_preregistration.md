# Factor premia at breadth — value, quality, low-vol — pre-registration

**Status: DESIGN ONLY. No test has run under this document. Nothing here was
tuned on numbers, because there are no numbers yet. Test number to be
assigned at dispatch (expected #88 or later — #86 is pinned, #87 landed;
Control B, if it runs first, takes the next number). The design does not
depend on the number.**

**Direction:** the next step toward the paper-trade stage, on the user's
instruction to keep going on our own judgment. Test #87 closed trend and
FX carry at breadth as powered NULLs, and explicitly left one price-data
direction open: cross-sectional factor premia at breadth — value, quality,
and low-volatility have never been tried at any breadth in this arsenal.
This design tests whether a DIFFERENT premium survives the same gate at
breadth. It is not a trend/carry variant.

## Guardrail — one sentence

**If this comes back positive, it rules out that #87's powered NULLs were
about public price data generally — it would show a different, non-trend/
carry premium survives the same gate at breadth, i.e. the failure was
specific to trend and carry, not to price data as a class.** A positive
result with power would be the first evidence in this arsenal that a
cross-sectional factor premium works when the panel is wide enough. A
powered negative closes value, quality, and low-vol as a lens at breadth
— the last untried price-data direction at this scale.

## 0. Context — what this test is and is not

**What it is.** One test with three legs, judged as a combined portfolio
AND per leg, under Protocol W + Ruler v2:

- **Leg 1 — value:** book-to-market sort on a broad US equity panel,
  long top decile / short bottom decile, monthly rebalance.
- **Leg 2 — quality:** profitability (ROE) sort on the same panel,
  long top decile / short bottom decile, monthly rebalance.
- **Leg 3 — low-vol:** trailing-volatility sort, long lowest-vol decile
  ONLY (long-only — the premium is in holding low-vol names, not in
  shorting high-vol ones), monthly rebalance.

Two pre-registered combined variants (§4.4): **F-a** equal-risk thirds
(value 1/3, quality 1/3, low-vol 1/3) and **F-b** 50/50 value/quality
(the pure long/short factor pair, no long-only sleeve). Each variant is
a separate algo by the user's definition and is judged independently,
with a `factor_variant` tag on every output (§7).

**What it is not.** Not a re-test of anything already decided:

- Not B7/B11/B12 cross-sectional momentum (4h crypto, 20–30d ranking —
  tested, rejected on concentration). These legs are monthly, daily-bar
  based, on fundamentals + trailing vol, on a 300–500 name US equity
  panel.
- Not test #87 at a different parameter. Trend (time-series, each market
  on its own return) and carry (rates/roll) are different premia from
  cross-sectional value, quality, and low-vol (relative ranking within
  one asset class on firm characteristics). The sanctioned successor
  question is the one #87 left open in its own write-up.
- Not a Fama-French factor replication on factor returns. FF factor
  series (HML, RMW) are portfolio returns, not trade lists — they
  cannot be judged under Ruler v2 (no per-trade net $, no HHI, no
  episode). They appear in this design only as a benchmark diagnostic
  (§6.5), never as the test.
- Not an ARGUS variant. No HMM governor, no Sharpe meta-allocator, no
  Kelly sizing — §4 states what is banned and why, from the ARGUS
  diagnosis.

**The combined portfolio is the primary verdict, per variant (F-a/F-b).**
The three legs are different return sources (value vs quality vs
low-vol) combined at fixed risk weights — the portfolio-of-algos
structure the whole project is building toward. Per-leg verdicts are
reported alongside (same gate, same ruler) so a combined pass or fail
can be decomposed, not swept.

## 1. Data sources — grounded in what is actually fetchable (probed 2026-11-29)

Every source below was probed from this VM before this document was
written. Probes were HEAD requests or single-record fetches, not
dataset pulls. **No full dataset has been fetched for a run.**

### 1.1 Fundamentals — SEC EDGAR XBRL company facts API (PRIMARY, VERIFIED)

**`data.sec.gov/api/xbrl/companyfacts/CIK{10-digit}.json` and
`.../companyconcept/CIK.../{taxonomy}/{tag}.json` — free, no key.**
Probed 2026-11-29: `companyconcept` for AAPL
(CIK 0000320193) `us-gaap/StockholdersEquity` returned **HTTP 200,
35 KB, 268 entries, 2006-09-30 → 2026-09-26, forms 10-K / 10-Q /
8-K**, with filing (`filed`) dates on every observation. The
submissions API and full-text search were already verified fetchable
in the text-edge work (test #85). Contact header is the established
one: `User-Agent: ArsenalResearch devmoose@muse.ai` (the EDGAR
contact resolved for step 2; SEC fair-access rules require a real
monitored address).

**What EDGAR supplies for this test (all as XBRL facts with filing
dates):**

| Concept (us-gaap unless noted) | Used for |
|---|---|
| `StockholdersEquity` | Book equity — value numerator, quality denominator |
| `NetIncomeLoss` | Annual net income — quality (ROE) numerator |
| `EntityCommonStockSharesOutstanding` (dei) | Shares outstanding — market-cap denominator |

**Point-in-time discipline (frozen, from the text-edge lesson):** a
fact is usable at a rebalance only if its EDGAR `filed`
(acceptance) date is strictly before the rebalance date. Fiscal
period-end dates are NEVER used for timing — only filing dates.
This is the same discipline as step 2's entry rule (next open
strictly after `acceptanceDateTime`).

**Why EDGAR and not a vendor:** it is the only free source of
point-in-time, per-name fundamentals with full history on this VM.
Compustat is not free and is not probed. SimFin / FMP / Alpha
Vantage / Nasdaq Data Link SF1 are keyed or paywalled and are not
the primary source; they are not probed here and no agent signs up
for any of them.

### 1.2 Prices — Yahoo Finance daily bars (ESTABLISHED, CURRENTLY RATE-LIMITED)

**`query2.finance.yahoo.com/v8/finance/chart/{SYM}` — raw closes
only, never adjusted close** (the round-11 rule). This endpoint is
the project's workhorse (rounds 7, 11, 13, #77, #78, #82, #83, #85,
#87 — most recently 45 series fetched for #87 on 2026-11-29).

**Probe result, stated plainly: the endpoint returned HTTP 429
("Edge: Too Many Requests") on three attempts on 2026-11-29 evening
(query2 twice, query1 once).** This is most plausibly transient IP
throttling — the same endpoint delivered bulk fetches days ago —
but it is NOT confirmed fetchable at this moment, and this design
does not pretend otherwise. Mitigations, pre-registered:

- **Reuse cached bars first.** `step3_test87/prices/` (45 Yahoo
  series) and `event_driven/text_edge/prices/` (S&P 100 prices)
  already hold daily bars on disk; the run reuses them where the
  symbol matches and fetches only the remainder.
- **Retry with exponential backoff** (5 attempts, 60s → 10 min) on
  429 before declaring a failure.
- **If Yahoo is still 429 at run time, the price leg is BLOCKED**
  (data failure, not a thinner test on fewer names). The run does
  not proceed on a subset.

**Yahoo `quoteSummary` fundamentals are NOT a source.** Probed
2026-11-29: `v10/finance/quoteSummary/AAPL?modules=
balanceSheetHistory` returned **HTTP 401 "Invalid Crumb"** — the
endpoint now requires crumb auth. It is also recent-only (4 years)
where it works. This is documented, not re-probed at run time.

**Stooq is NOT a fallback.** Probed 2026-11-29: `stooq.com/q/d/l/
?s=aapl.us&i=d` returned HTTP 200 but serves a JavaScript
proof-of-work challenge page, no CSV. Not usable from this VM.

### 1.3 Benchmark only — Fama-French factor data (VERIFIED, NOT THE TEST)

**Kenneth French data library, Dartmouth — free, no key.** Probed
2026-11-29: library page **HTTP 200**;
`F-F_Research_Data_5_Factors_2x3_CSV.zip` **HTTP 200**. The zip was
NOT downloaded — a HEAD check only; no factor data has been fetched
for a run.

**What it is and is not:** monthly factor RETURNS (HML, RMW, SMB,
CMA, market) from 1963. A return series is not a trade list: it
carries no per-trade net $, no HHI, no episode, so it cannot be
judged under Ruler v2. It is used only as a benchmark diagnostic
(§6.5): the realised HML/RMW monthly returns over the test window,
reported alongside the legs' returns. If the legs pass and the FF
factors also earned their documented premium in the same window,
that corroborates; if the legs fail while HML/RMW earned, that is a
divergence to explain (universe, construction, costs) — it does not
overturn the gate verdict either way.

### 1.4 NOT sources (established, do not re-probe in this run)

- Compustat / WRDS (paywalled, no access).
- Any keyed fundamentals vendor (SimFin, FMP, Alpha Vantage,
  Nasdaq Data Link SF1) — no signup, no key, not the primary source.
- Yahoo `quoteSummary` fundamentals (401, §1.2).
- Stooq (JS challenge, §1.2).
- Front-month continuous prices as a fundamentals proxy — prices
  are prices; they supply returns and vol only, never book equity
  or earnings.
- Adjusted closes anywhere in this test (round-11 rule stands).

### 1.5 Data-feasibility verdict per leg (pre-registered)

| Leg | Required data | Verdict |
|---|---|---|
| Value (B/M) | EDGAR book equity + shares outstanding + Yahoo prices (market cap, returns) | **FETCHABLE, conditional on Yahoo** — EDGAR verified 200; Yahoo currently 429 (§1.2 mitigations apply) |
| Quality (ROE) | EDGAR book equity + net income + Yahoo prices (returns) | **FETCHABLE, conditional on Yahoo** — same as value |
| Low-vol (trailing vol) | Yahoo prices only | **FETCHABLE, conditional on Yahoo** — no fundamentals needed; blocked only if Yahoo stays 429 |

**No leg is BLOCKED on its own data at design time.** The single
shared dependency is Yahoo prices (§1.2). If that dependency fails
at run time, the whole test is BLOCKED, not any one leg — and the
block is reported with the 429 evidence, not worked around with a
thinner universe.

## 2. Universe — S&P 500 as of 2010-01-01, reconstructed (no look-ahead)

### 2.1 The roster and the reconstruction method

**Universe: the S&P 500 constituents as of 2010-01-01.** Membership
is fixed at the start of the window and never changes after it:
names enter the test only if they were in the index on 2010-01-01.
Names that leave the index later (delisting, acquisition, drop)
stay in the panel under the delisting rule (§2.3) — they are not
replaced, and no name is added after 2010. This is what makes the
test free of index-membership look-ahead: the roster is knowable on
2010-01-01, and nothing in it uses information from after that date.

**Reconstruction method (pre-registered):** start from the current
S&P 500 roster (Wikipedia, "List of S&P 500 companies" — probed
2026-11-29, **HTTP 200**, 573 KB) and walk the dated index-change
records backwards to 2010-01-01, cross-checked against the
"Historical components of the S&P 500" page (probed 2026-11-29,
**HTTP 200**, 1.1 MB, with dated 2010 entries present). The run
agent records the reconstruction log: every add/remove with its
date, the resulting 2010 roster, and any name whose membership
cannot be verified. **If the 2010 roster cannot be reconstructed
verifiably, the run is BLOCKED — the current S&P 500 list is NEVER
substituted silently**, because the current list is survivorship
biased (it contains only names that survived to 2026).

**Why S&P 500, on power grounds.** ~500 names at entry gives
deciles of ~30–50 names per side — each monthly rebalance holds
60–100 names per long/short leg, so no single name can carry a leg
and the pooled trade count is in the tens of thousands (§6.3). A
30–50 name panel (the minimum the task allows) would give deciles
of 3–5 names — the concentration checks would be testing the
decile construction, not the premium. A global panel would need a
second fundamentals regime (IFRS vs US GAAP) and a second EDGAR-
equivalent source; it is future work, not this test. The S&P 500
is also the panel the text-edge test already built tooling for
(S&P 100 universe, CIK mapping), so the CIK/ticker mapping path
is proven.

**Why 2010, not 2000.** XBRL filing became mandatory for large
accelerated filers in phases from 2009–2011; pre-2010 XBRL
coverage is thin and uneven, and a 2000 start would mean the value
and quality legs trade on a mostly-empty fundamentals panel for
years. 2010-01-01 is the earliest start at which the fundamentals
panel is broadly populated. This is a data constraint, not a choice
— §8 item 2 records it.

**Minimums (pre-registered gates on the run itself).** ≥ **300 names**
must qualify at entry (price history from 2010 + EDGAR XBRL facts
from 2010 + market cap ≥ $1B at 2010-01-01, computed from 10-K
shares outstanding × price) or the run is BLOCKED (data failure,
not a thinner test on 100 names). Each qualifying name must have
≥ 252 trading days of price history before its first rebalance.
If a name fails to fetch, it is recorded as excluded with the
reason — and the run proceeds only if ≥ 300 remain.

### 2.2 Sectors — the asset classes for the §5 bar

The universe is all US equities, so the "asset class" for the
largest-class bar (§5) is the **GICS sector** (11 sectors), taken
from the Wikipedia roster table at reconstruction time and frozen
in the data verification log. The ≤ 50% bar applies to the largest
sector's share of pooled net P&L. (For reference: the largest S&P
500 sector is typically 25–30% of index weight; a 50% P&L share
would mean one sector carried the result.)

### 2.3 Delisting rule (frozen before the run)

A name that stops trading is exited at its **last available Yahoo
close**; the trade records the realised P&L to that close. A name
that goes to zero (bankruptcy) records −100% on that leg's
notional for the position. A name acquired for cash or stock is
exited at the last close before delisting — no merger-arb
assumption, no post-delisting price fabricated. Every delisting
exit is recorded with the name, date, and reason in the data
verification log. Names are never replaced after delisting.

### 2.4 Exclusions (frozen, recorded, not tuned)

- **Negative book equity:** excluded from the value and quality
  sorts that month (B/M and ROE are meaningless on negative
  equity). Count recorded per rebalance.
- **Missing required facts:** a name lacking book equity, net
  income, or shares outstanding as of the rebalance is excluded
  that month. Count recorded.
- **No sector exclusions.** Financials, utilities, and REITs are
  eligible like any other name. (This differs deliberately from
  Fama-French's RMW construction, which excludes financials: the
  exclusion would be a second, untested design choice, and sector
  composition is policed by the §5 largest-sector bar instead.)
  Stated here so it is not re-litigated as an oversight.

## 3. Signal construction — the rules, fixed before running

### 3.1 Common rules (all legs)

- **Rebalance:** first trading day of each calendar month, on the
  close. Signals are computed from data available strictly before
  the rebalance (EDGAR facts with `filed` date < rebalance date;
  prices through the prior close). No look-ahead of any kind.
- **Hold:** 1 month. A position held across rebalances is closed
  and reopened as a new trade (the #78/#87 carry accounting: a
  roll is a round-trip). Trade accounting is round-trip (entry →
  exit), per-trade net $ and net % recorded (Ruler v2 §1.9).
- **Costs:** 0.05% round-trip on traded notional (Protocol W
  realistic equities cost), charged on the notional that actually
  turns over (a name that stays in its decile pays ~0 extra at
  the roll; a name that enters or exits pays the full round-trip).
- **P&L basis:** price-only. Trades are entered and exited at raw
  closes (round-11 rule — adjclose is never a trade price).
  Dividends are excluded by design (the same accepted
  simplification as #87's non-bond sleeves); the value and quality
  signals are firm-characteristic signals, not dividend signals,
  and the exclusion applies equally to longs and shorts.

### 3.2 Leg 1 — value: book-to-market

- **Signal (per name, per month):** `B/M = book equity / market
  cap`, where book equity is `StockholdersEquity` from the latest
  10-K with `filed` date < rebalance date, and market cap is
  shares outstanding (`EntityCommonStockSharesOutstanding`, same
  10-K) × price at the rebalance (raw close, prior trading day).
  The 10-K must have been filed within the last 15 months or the
  name is excluded that month (stale-data exclusion, recorded).
- **Selection:** long top decile by B/M / short bottom decile by
  B/M, equal weight within each side, dollar-neutral (50% long /
  50% short of sleeve capital, gross 1.0x). Decile breakpoints are
  computed on the qualifying panel each month (no fixed thresholds).
- **Why B/M:** the canonical value signal (Fama-French HML). The
  alternative — earnings yield (E/P) — is §8 item 6, not this
  test. One signal per leg, fixed before the run; no signal
  multiplicity.
- **Benchmark (non-binding, Ruler v2 §3):** cash 0% (dollar-neutral
  leg). Fama-French HML monthly returns reported alongside (§6.5).

### 3.3 Leg 2 — quality: profitability (ROE)

- **Signal (per name, per month):** `ROE = NetIncomeLoss /
  StockholdersEquity`, both from the same latest 10-K with `filed`
  date < rebalance date (same 15-month staleness rule as §3.2).
- **Selection:** long top decile by ROE / short bottom decile by
  ROE, equal weight within each side, dollar-neutral. Decile
  breakpoints computed on the qualifying panel each month.
- **Why ROE:** operating profitability is the Fama-French RMW
  signal; ROE is its directly computable XBRL analogue (net income
  and book equity are the two most uniformly available XBRL facts
  for S&P 500 names). The RMW construction (revenues − COGS − SG&A
  − interest, over book equity) is not used because its components
  are unevenly reported across names; substituting a noisier
  composite would trade one approximation for another. Stated here
  so the choice is auditable.
- **Benchmark (non-binding):** cash 0%. Fama-French RMW monthly
  returns reported alongside (§6.5).

### 3.4 Leg 3 — low-vol: trailing volatility (LONG-ONLY)

- **Signal (per name, per month):** trailing 63-trading-day
  realised volatility of daily raw returns (Yahoo closes through
  the prior close). Annualised σ = std(daily returns) × √252.
- **Selection:** long lowest-vol decile ONLY, equal weight. No
  short leg.
- **Why long-only:** the low-volatility anomaly as documented is a
  long-side premium — low-vol stocks earn market-like returns at
  lower risk. The short high-vol leg is a different bet (high-vol
  names rebound hardest in rallies and are the most expensive and
  constrained to short), and adding it would test a crash-exposure
  trade, not the anomaly. The leg is judged on its own terms:
  its random baseline is a random long-only decile (§6.5), and its
  benchmark is the equal-weight universe B&H (non-binding).
- **Benchmark (non-binding):** equal-weight B&H of the qualifying
  panel. Cash 0% also reported.

## 4. Sizing — per-sleeve-type, from the ARGUS diagnosis (read before the run)

**The governing finding (ARGUS, test #70).** One uniform sizing rule
across sleeves with different return characteristics does not fail
uniformly — it fails differently per sleeve, and each failure hides
the others. Kelly zeroed the momentum and vol sleeves outright
(f = 0 for months on end); Kelly wrong-footed the fear sleeve (ON
in the 15 months standalone F summed to −0.87%, OFF in the 12
months it summed to +4.84% — a trailing-126d-mean Kelly fraction
turns a sleeve ON after it has done well and OFF after badly, and
F's returns mean-revert at monthly scale, so the allocator
structurally buys after strength and sells after weakness on a
signal where that is backwards); and V's Kelly went to zero off a
single warm-up trade (a trailing-mean Kelly fraction off too few
trades is noise, not a signal). **This will happen to ANY
mean-reverting sleeve sized off its own trailing performance, and
a sizing estimate's history bar must scale with trade frequency.**

**The sizing rules for this test, derived from the above (all fixed
before the run):**

1. **NO performance-based sizing anywhere in this test.** No Kelly
   fraction (full, quarter, or shrunk), no trailing-mean scaling,
   no trailing-Sharpe allocation, no "turn the sleeve up after it
   wins." This is a hard ban, not a parameter choice. The
   F-mistiming mechanism and the V single-trade mechanism are both
   pre-empted by construction. Since this design uses no
   performance-based sizing at all, the history-bar question is
   moot by construction — stated here so a future reader does not
   reintroduce it.
2. **Per-sleeve-type sizing, matched to return type:**
   - **Value and quality legs (cross-sectional, monthly, many
     names):** equal weight within each decile side. Sizing is set
     by the sort — a state variable — never by the leg's own recent
     P&L.
   - **Low-vol leg (cross-sectional, monthly, long-only):** equal
     weight within the decile. Same rule.
   - **Sleeve-level vol targeting:** each sleeve is scaled to a 10%
     annualised vol target on trailing-63d realised vol of the
     sleeve's own returns (a volatility rule, not a performance
     rule — the same construction as #87 §4.4). The vol target is
     a risk control; it is not allowed to become a sizing-by-
     returns rule through the back door.
3. **Sleeve weights are fixed before the run — two pre-registered
   variants, each judged independently.** **F-a equal-risk thirds**
   (value 1/3, quality 1/3, low-vol 1/3 — the baseline); **F-b
   50/50 value/quality** (the pure long/short factor pair, no
   long-only sleeve). F-b exists so a combined pass can be checked
   against dependence on the low-vol sleeve's net-long market
   exposure: if F-a passes and F-b fails, the pass was carried by
   the long-only leg's market beta, and it is reported as such.
   No split is chosen after seeing numbers — both run, both are
   reported, each with its own gate verdict and its own
   `factor_variant` tag in every output (§7) so entries can be
   filtered by variant. Per the user's algo definition, each
   variant is a different algo (same math, different
   protocol-criteria) — hence the separate variant tags, not one
   blended verdict. (Two variants, not three: #87 ran three splits
   because the trend/carry balance was the open question; here the
   open question is only whether the long-only sleeve carries the
   result, and one comparison variant answers it.)
4. **Hard caps:** single-name position ≤ 10% of sleeve capital
   (deciles of 30–50 names hold 2–3% each — the cap is non-binding
   in practice and is stated so it cannot be quietly exceeded);
   sleeve ≤ 50% of portfolio risk budget (F-a thirds are inside
   this; F-b halves sit exactly at it); portfolio gross exposure
   ≤ 150%. (F-a combined: gross 1.0x, net long 1/3 — the low-vol
   sleeve's long exposure. F-b combined: gross 1.0x, net 0.)
5. **Portfolio vol targeting:** 10% annualised, applied by scaling
   positions to trailing-63d realised vol (a volatility rule, not
   a performance rule).
6. **Drawdown stand-down (portfolio level only):** halve all
   positions at −10% portfolio drawdown; move to cash for 20
   calendar days at −15% (same as Gate B / ARGUS / #87). Applied
   at portfolio level, never per sleeve — a per-sleeve stand-down
   would reintroduce performance-based sizing by another name.

## 5. Temporal spread — the clustering check this test must pass

The recurring killer in this arsenal is time-clustering, not single-trade
concentration (Ruler v2 §7.3; findings index F-03, F-04): B22/#72 lost
69–84% of pooled P&L to one Sep–Dec 2024 window; #73 lost 49% to one
crash; #83 lost 38% to one month; #87 failed on episode (85–99%) and
on the month/quarter bars in all three variants. A 300–500 name panel
does not fix this by itself — 300 names can all be value traps in the
same quarter, and a monthly-rebalanced decile book can rotate into the
same crowded names at the same time. So the temporal-spread checks are
binding, alongside HHI/C10, and are measured on the POOLED
cross-ticker trade list (the cross-ticker rule: trades open on the same
date across names are one episode, not three hundred).

**Measured and reported (alongside HHI / C10):**

- C10 max episode share, maximal simultaneously-open sets (Ruler v2
  §2.1), pooled cross-ticker. Binding: ≤ 25%.
- Largest calendar-month P&L share: |net P&L of trades closing in a
  single calendar month| / |pooled net P&L|. Binding: ≤ 25%.
  Call this measure (b).
- Largest calendar-quarter P&L share: same, per quarter. Binding:
  ≤ 40%. Call this measure (c).
- Months with trades: distinct calendar months containing at least
  one OOS trade close. Binding: ≥ 24 months. (A 17-year test that
  trades in only a handful of months is not a breadth result.)
- Largest asset-class P&L share: |net P&L of trades in the largest
  GICS sector| / |pooled net P&L|. Binding: ≤ 50%. (Breadth across
  names is hollow if one sector carries the P&L. Sectors as in §2.2.)
- Diagnostic (reported, not binding): top-3 months' combined share;
  per-leg month breadth; the largest episode with its per-name
  breakdown.

**What counts as failing it (binding).** A fail on ANY of: C10 > 25%,
largest month > 25%, largest quarter > 40%, months with trades < 24,
or largest sector > 50% — fails the test even if every other check
passes. These bars are set here, before any P&L exists, and are not
adjusted after seeing which months or sectors carry the result.

### 5.1 The month/quarter anchor: block-shuffle placebo (positive_control §5.4, adapted)

Measures (b) and (c) are NOT judged against their fixed bars alone.
The fixed 25%/40% bars were calibrated on fast, event-driven books,
and nothing established they are well-calibrated for a monthly
factor book either — the same question the positive control had to
answer for its own bars. The anchor is pre-committed here, before
the run, adapted from positive_control.md §5.4:

- **The null is a BLOCK-SHUFFLE, not a single-month shuffle.** The
  factor signals are monthly rank series, and ranks are sticky:
  book equity and net income update annually (10-K), so a name's
  decile membership persists ~12 months. Partition each name's
  monthly signal-rank series into contiguous **12-month blocks**,
  shuffle the blocks, run the identical engine, 200 shuffles. The
  blocks preserve the local run-length structure the signals
  naturally have, while breaking the link between a given run and
  the actual calendar window it landed in — the real question is
  whether it matters WHEN in history a run occurred, not whether
  persistence exists at all. (A single-month shuffle would destroy
  the ~12-month stickiness and change exactly the hold-length
  structure (b) and (c) count — the flaw Claude caught in the
  control design's first proposal, corrected there before
  application. The same correction applies here.)
- **Record** the distribution of largest-month and largest-quarter
  close shares across the 200 block-shuffles (median, p95), per
  variant and per leg, WITH and WITHOUT window-end exits.
- **Interpretation, fixed now:** if the variant's (b)/(c) shares sit
  within the block-shuffle distribution (≤ p95), the lumpiness is
  consistent with the archetype's own persistence and does NOT by
  itself license the "clustering is real" reading — the
  concentration finding goes to review alongside the literal-C10
  finding. If (b)/(c) sit above the block-shuffle p95, the
  clustering exceeds what the archetype's own persistence produces,
  and the "clustering is real" reading stands.
- **Sensitivity (reported, not binding):** the same distribution
  under 24-month blocks. If the reading flips between 12- and
  24-month blocks, the reading is "sensitive to block length" and
  goes to review, not to vindication.
- **The single-month shuffle stays the null for the return-timing
  void check (§6.5) only**, where it belongs.

### 5.2 The compound-failure rule (positive_control §5.3, adopted verbatim in shape)

If a variant fails literal C10 AND drawdown/blocks together, the two
dimensions are read independently: the concentration dimension under
the §5.3 rows (literal C10 vs (b)/(c), with (b)/(c) anchored to the
§5.1 block-shuffle placebo), and the drawdown/blocks dimension as a
window statement only. The variant carries two separate readings; a
compound failure licenses neither a general "gate vindicated" nor a
general "gate miscalibrated" claim. (This is the gap 87a/87b exposed:
they matched no row of the control's table as first written.)

### 5.3 What is different here vs #87 — a pre-registered expectation

#87's literal C10 was structurally ~90%+ because the trend leg held
~40 overlapping multi-month positions with a 157-day mean hold — the
entire multi-year trade history was open on almost any date. **That
structural inflation should NOT apply here:** factor trades are
1-month holds that close and reopen monthly, so at any date only
~1 month of trades is open, and the open set turns over completely
12 times a year. If literal C10 fails here anyway, it is a real
clustering finding (many names closing in the same bad month), not
the always-invested artifact — and the miscalibration reading is
correspondingly much weaker. This expectation is written now, before
the run, so a C10 fail here cannot be re-explained after the fact as
the #87 artifact.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

- **Window:** 2010-01-01 → 2026-11-27, daily bars for prices,
  monthly grid for signals. Expanding walk-forward: 600-bar initial
  history (≈ 2.4 years, so OOS starts ≈ 2012-05), 9 OOS blocks
  (Protocol W). The 63d low-vol signal needs 63 bars; the 600-bar
  initial history satisfies it before the first OOS block. The
  fundamentals panel needs a filed 10-K before the first signal —
  names without one are excluded until filed (§2.4).
- **Clock:** trading days (daily bars) for prices; monthly rebalance
  on the first trading day of each calendar month, on the close.
- **Capital:** $10,000, single book, restarted per variant (not per
  fold — Protocol W is one expanding book, not restarted folds).
  Returns are scale-invariant; $10k is the B-track convention.
  Position sizes are fractional in the engine, never rounded to
  whole shares. Per-trade net $ and net % are recorded for every
  trade (Ruler v2 §1.9).

### 6.2 Gate — Ruler v2's nine checks, applied per variant and per leg

The gate is Ruler v2 §1 (Gate W's eight checks + t ≥ 2.0 binding
and primary). Applied to the **combined portfolio (primary verdict,
per variant F-a/F-b)** and to **each leg separately (reported
verdicts)** — same checks, same thresholds, same ruler:

| # | Check | Threshold | Binding? |
|---|---|---|---|
| 1 | Pooled OOS return | > 0% | Yes |
| 2 | Beats random (seed 42, matched) | Strategy > random | Yes |
| 3 | Benchmark | Per leg (§3.2–3.4) | **No — non-binding in all cases (Ruler v2 §3)** |
| 4 | Avg gross / trade | > cost (0.05%) | Yes |
| 5 | Trade count | ≥ 30 pooled trades | Yes |
| 6 | Max drawdown | ≤ 15% | Yes |
| 7 | Concentration | HHI ≤ 0.08 AND max episode share ≤ 25% (Ruler v2 §2) | Yes |
| 8 | Block consistency | Net > 0 in ≥ 5/9 OOS blocks | Yes |
| 9 | Significance | **t ≥ 2.0 on mean per-trade NET OOS return** | **Yes — binding and primary** |

Bootstrap 95% CI on mean per-trade net reported alongside the
t-stat (10,000 resamples, seed 42). Top-5 P&L share is a reported
diagnostic only (Ruler v2 — it is not a check).

**Fragility (Ruler v2 §4):** V1–V6 computed for the combined
portfolio and per leg. V1 cost stress 0.30% flat; V2 half costs;
V3 DD limit 25%; V4 tighter concentration (HHI ≤ 0.06, episode
≤ 20%); V5 6 blocks (≥ 4/6 positive); V6 random median of seeds
{42, 7, 123}. A pass with F > 0 is fragile and earns second-window
validation (Protocol L), not admission. A robust pass needs base
pass AND F = 0.

**Verdict labels (Ruler v2 §6):** powered fail = **NULL** (≥ 150
pooled trades); thin fail = **INCONCLUSIVE** (< 150 pooled trades),
never a flat "rejected." Any verdict resting on < 150 pooled trades
is flagged UNDERPOWERED in the verdict line.

### 6.3 Power expectation — stated before the run

Detecting a 0.30% per-trade edge at ~2% per-trade vol needs ≈ 350
trades at 80% power (Ruler v2 §5). Expected OOS trade counts
(OOS ≈ 175 months, 2012-05 → 2026-11):

- **Value leg:** deciles of ~30–50 names per side at 300–500
  qualifying names → 60–100 trades/month → **~10,000–17,000
  round-trips**.
- **Quality leg:** same construction → **~10,000–17,000**.
- **Low-vol leg:** one decile of ~30–50 names/month →
  **~5,000–8,700**.
- **Pooled, variant F-a:** **~26,000–43,000 trades. F-b: ~21,000–
  35,000.**

**Power is not the constraint on this test, by two orders of
magnitude.** The binding constraints are the t-stat (is the mean
per-trade net separable from zero at this trade count), the
concentration checks, and the §5 temporal bars. If the pooled
count somehow lands below 150, the verdict is INCONCLUSIVE by the
ruler's flagging rule — the bar is not lowered and the test is not
re-run on a shorter window to manufacture trades. (That outcome
would indicate a data failure, not a signal result, and would be
reported as such.)

### 6.4 Falsification criteria — what kills it (numbered, pre-committed)

- **F1 — Combined pooled gross ≤ 0:** the breadth hypothesis fails.
  Value, quality, and low-vol combined earn nothing over costs at
  breadth. NULL if powered (≥ 150 pooled trades).
- **F2 — One leg's gross ≤ 0 while the others pass:** decompose,
  don't sweep (ARGUS rule). The passing legs are reported on their
  own merits (own gate, own t-stat); the failing leg is a per-leg
  NULL / INCONCLUSIVE. A combined pass carried by one leg is
  reported as such, with the carrying leg named. (The F-a/F-b
  comparison exists for exactly this: if F-a passes and F-b fails,
  the low-vol sleeve carried it.)
- **F3 — C10 episode > 25% or any §5 binding bar breached:** time-
  clustering kills it. This fails the test even if return, t-stat,
  and random all pass. Read per §5.1/§5.2 (block-shuffle anchor;
  compound-failure rule) — significance and independence are
  different claims, and the episode check polices the second.
- **F4 — t < 2.0 on mean per-trade NET:** the sample cannot separate
  the edge from zero. Label per Ruler v2 §6 (NULL if ≥ 150 trades,
  INCONCLUSIVE if < 150). A t ≥ 2.0 that rests on one episode is
  still failed by C10.
- **F5 — Beats-random fails (seed 42):** the signal adds nothing
  over chance selection through the same sizing stack. Fail,
  regardless of the return sign.
- **F6 — Placebo void (§6.5):** the real leg's return does not
  exceed the shuffle-placebo median. The signal claim is VOID, not
  a pass — the timing adds nothing. (Same shape as the text test's
  timestamp-shuffle and #87's trend placebo.)

### 6.5 Placebo controls and benchmark diagnostics

- **Return timing — time-shuffled signal placebo (per leg).**
  Shuffle each name's monthly signal-rank series in time (breaks
  the signal-timing link, keeps the distribution), run the
  identical engine, 200 shuffles. **Void condition (F6):** if the
  real leg's pooled return does not exceed the shuffle-placebo
  median, the signal claim is VOID. (The single-month shuffle is
  the right null here: the question is timing, and the monthly
  rank series is the signal. For the (b)/(c) month/quarter reads,
  the block-shuffle of §5.1 applies instead — different question,
  different null.)
- **Random-selection placebo (all legs).** Same engine, random
  decile selection each month, seed 42 + 5-seed median pooled.
  This is also the gate's random baseline (check 2). The low-vol
  leg's random baseline is a random long-only decile (same
  construction, random names).
- **A1 no-signal ablation (pre-registered, ARGUS-style).** Random
  signals through the IDENTICAL sizing stack (equal weights, vol
  target, stand-down, fixed sleeve weights), seed 42 + 5-seed
  median. If A1 matches the real portfolio's return, the signal
  adds nothing and the sizing stack is doing the work — the
  verdict is a fail on the signal (reported as such, not a pass).
  This guards against the ARGUS outcome (beats random by losing
  less, driven by cash discipline, not a signal) — here the sizing
  stack has no Kelly, so A1 is the honest control for "the risk
  machinery is the edge."
- **Fama-French benchmark diagnostic (NOT the test).** Realised
  monthly HML and RMW returns over the test window, from the
  French library (§1.3), reported alongside the value and quality
  legs. No low-vol factor series exists in the FF 5-factor set, so
  none is reported for leg 3. If the legs pass and HML/RMW also
  earned in-window, that corroborates; if the legs fail while
  HML/RMW earned, record the divergence analysis (universe,
  construction, costs) — it does not overturn the gate verdict.

### 6.6 Validation and the paper bar

- **No second-window validation is triggered by a fail.** A NULL or
  INCONCLUSIVE verdict ends the test.
- **Protocol L is reserved for a passer.** The pre-registered second
  window is defined WHEN triggered, not now — because the
  constraint is data, not choice: EDGAR XBRL coverage before 2009
  is thin, so a 2000–2009 fundamentals window does not exist for
  legs 1–2 the way it did for #87's price legs. The low-vol leg
  (prices only) could validate on a 2000–2009 window; the value
  and quality legs would validate on the earliest reliable XBRL
  window (2009–2014) or on a split of the primary window defined
  at trigger time. Protocol L is validation, not a second chance
  to tune, and its exact window is recorded before any P&L is
  computed under it.
- **The paper bar sits above this ruler unchanged:** pass under at
  least two protocols AND survive second-window (or Protocol L)
  validation. A pass here earns Protocol L validation before any
  paper claim. No second-window validation is triggered by the
  design alone, and nothing in this design admits anything to paper.

## 7. Required outputs — what the run must record

- **Data verification log:** the 2010 roster reconstruction log
  (adds/removes with dates, unverifiable names); bar counts and
  first/last dates per name; EDGAR coverage per name (facts
  present, staleness exclusions per rebalance); excluded names
  with reasons; Yahoo 429/retry record (§1.2); qualifying-name
  count vs the 300 minimum. Written before any signal is computed.
- **Per-trade lists (all legs, pooled and per leg):** entry date,
  exit date, name, leg, direction, notional, gross $, net $ (after
  all costs), net % — per Ruler v2 §1.9, so the t-stat is computed
  on net, not gross. Every trade row and every gate-score record
  carries its `factor_variant` tag (`F-a thirds`, `F-b 50/50
  value/quality`) so entries can be filtered by variant.
- **Per-leg decomposition:** per-name P&L table per leg; per-sector
  P&L table; value leg — B/M decile migration (how often names
  change deciles); quality leg — same for ROE; low-vol leg —
  realised vol of the held decile vs the universe.
- **Gate scores:** Ruler v2's nine checks for the combined portfolio
  (per variant) and per leg; fragility V1–V6 (F count); bootstrap
  95% CI on mean per-trade net (10,000 resamples, seed 42).
- **Concentration and temporal spread:** HHI, C10 episode (pooled
  cross-ticker, maximal simultaneously-open sets), largest month /
  quarter / sector shares, months with trades, top-3 months'
  combined share, largest episode with per-name breakdown, AND the
  §5.1 block-shuffle distributions (median, p95) for (b)/(c) per
  variant and per leg, plus the 24-month-block sensitivity.
- **Placebos, ablation, benchmark:** shuffle-placebo distributions
  (per leg), random baselines (seed 42 + 5-seed median, all legs),
  A1 no-signal ablation, Fama-French HML/RMW realised returns over
  the window.
- **ARSENAL.md entry** as the factor-breadth test, with the per-
  variant verdicts and the per-leg decomposition stated plainly.
  No dashboard update — the dashboard is abandoned (2026-11-29);
  the record is ARSENAL.md plus the index below.
- **Index row:** the run regenerates `tests_index.json` via
  `build_tests_index.py` at landing (never hand-edit the JSON),
  adding this test's row and updating `findings.json` ONLY if the
  run establishes or reinforces a standing finding, each tagged
  with this test's number. (Foundation index delivered 2026-11-29:
  `arsenal/tests_index.json`, `findings.json`,
  `build_tests_index.py`, `tests_index_README.md`.)

## 8. Open decisions needing the user

1. **Universe — approve the S&P 500-as-of-2010 roster and the
   reconstruction method (§2.1)?** The alternative — the current
   S&P 500 list — is rejected in this design as survivorship
   biased and would need to be chosen explicitly by you, against
   the recommendation, if preferred. A smaller panel (e.g. S&P 100)
   is not recommended: deciles of 10 names would make the
   concentration checks test the construction, not the premium.
2. **Window — 2010 start.** This is a data constraint, not a free
   choice: pre-2010 XBRL coverage is thin (§2.1). A 2000 start is
   not available for legs 1–2. Recorded here so it is not
   re-proposed.
3. **Capital — $10k book as specified (§6.1)?** The B-track
   convention. Returns are scale-invariant; $10k keeps the
   position sizes small but valid for a backtest (fractional
   positions, never rounded).
4. **Variants — approve the two-variant structure (§4.4)?** F-a
   equal-risk thirds (baseline) and F-b 50/50 value/quality (the
   check on whether the long-only low-vol sleeve carries a
   combined pass). One comparison variant, not three — the only
   open question is the long-only sleeve's contribution.
5. **Low-vol — long-only as specified (§3.4), or long/short (long
   low-vol / short high-vol)?** Long-only is specified because the
   documented anomaly is a long-side premium and the short leg is
   a different, crash-exposed bet. Long/short would make the
   combined portfolio dollar-neutral in both variants, but would
   test a different claim.
6. **Value signal — B/M as specified (§3.2), or earnings yield
   (E/P)?** B/M is specified as the canonical HML signal. E/P
   (NetIncomeLoss / market cap, same 10-K timing) is the
   alternative if preferred — one signal per leg, fixed before the
   run, not both.
7. **Data — nothing here waits on a human.** EDGAR is free with no
   key; the French library is free with no key; Yahoo prices are
   the established source (§1.2). No signup, no key, no purchase
   is needed for this test. Recorded explicitly so the absence of
   a data decision is visible, not assumed.

**Resolutions — approved by the user 2026-11-29 ("Approve all as
recommended — run it").** (1) Universe approved as specified
(§2.1). (2) Window 2010, data constraint, noted. (3) Capital
$10k. (4) Two-variant structure approved (F-a, F-b). (5) Low-vol
LONG-ONLY as specified. (6) Value = book-to-market as specified.
(7) Data: nothing waits on a human; Yahoo 429 rule stands
(BLOCKED, not thinner, if still throttling at run time). Run
authorized; dispatched the same day alongside Control A.
