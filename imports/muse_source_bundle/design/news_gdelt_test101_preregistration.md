# News sentiment on GDELT — market-level tone, SPY — pre-registration (test #101)

**Status: FROZEN 2026-11-30. No test has run under this document.
No signal has been computed under it — no tone-to-position mapping,
no returns, no backtest. Every threshold, rule, date, and window
below was fixed before any run. Test number #101 is assigned at
dispatch; this document is the frozen brief for it. Any change to a
threshold, rule, date, or window after the run starts is a new test,
not a revision.**

## 0. Guardrail

**If this comes back positive, what does it rule out that we don't
already know?** It rules out that aggregate news tone is just market
drift, and it rules out that the 8-K text failure was merely a
filing problem wearing a new costume. Three features of this design
are what make a positive carry that weight, and all three are fixed
here before any signal exists:

1. **The long-bias channel that voided #86 is removed by
   construction.** #86's LLM scores skewed positive (82% long) and
   the shuffle kept the long bias and the real entry dates, banking
   +28.53% on market direction alone. This test's signal is a
   trailing rank (§4.2): by construction it fires long on ~20% of
   days and short on ~20% of days, so there is no long bias for a
   bull window to reward. A positive cannot be "long into a bull
   market" because the rule is not long.
2. **The OOS window is not one bull market.** OOS runs 2017-07-07 →
   2026-10-30 (§5): it contains the 2018 vol shock, the COVID crash,
   the 2022 bear market, and the 2023–26 bull. #86's OOS (2022–2026)
   was a bull window with a losing initial-history window as the
   tell; here there is no single-regime window for drift to hide in.
3. **The placebo tests the tone-to-day assignment, rebuilt.** The
   §8 placebo shuffles the daily tone series and rebuilds signals
   from the shuffled series — different entry days, different
   directions, different SPY returns. If the tone assignment did
   not matter, the placebo reproduces the return and voids the
   test. A positive that survives that placebo has ruled out drift,
   long bias, and random timing together.

A powered NULL closes the GDELT leg: aggregate news tone carries no
tradeable edge at this power on this design. The informational lens
would then stand at 0-for-2 powered fails (#85 dictionary, this
test) with one void (#86 LLM) — and with no live leg left, since the
8-K legs and the GDELT leg would all have been tried.

## 1. What this test is and is not — and the re-scope, stated plainly

- This is Track B of `strategy_improvement_plan.md`: the news leg on
  a new data source, GDELT. The user chose GDELT (free) over
  NewsAPI Business ($449/mo) on 2026-11-30.
- It is **NOT a re-test of #85/#86**. §2 states the differences
  explicitly (different feed, different timestamp discipline,
  different scorer, different unit, different horizon, different
  signal form).
- **Re-scope, decided pre-signal and disclosed here, not smuggled
  in:** the test as dispatched was "news sentiment on GDELT", and
  the natural first reading was per-ticker news tone on the S&P 100
  panel (the #85/#86 universe). The probe (§3) established that
  per-ticker attribution from GKG organisation fields is **not
  determinable at acceptable precision**: the fields record
  *mentions* of an organisation anywhere in an article, not whether
  the article is *about* that company, and exact legal-name matching
  returns ~zero hits. The test is therefore re-scoped pre-signal to
  **market-level news tone traded on SPY only**. The hypothesis
  changes with the re-scope, and it is stated as changed: not "news
  about company X moves X" but "the tone of the aggregate news flow
  predicts the next-3-day direction of the market". No per-ticker
  claim is made, and no per-ticker variant of this design exists.
  The alternative — blocking the whole test on attribution — was
  considered and rejected, because the market-level hypothesis is a
  genuine, distinct, testable claim on the same feed, and blocking
  would discard a fetchable source over a sub-question (which
  company a story is about) that the market-level claim does not
  need. If the run agent finds the market-level construction
  unimplementable as written, the test BLOCKS; it does not quietly
  revert to per-ticker attribution.

## 2. How this differs from #85/#86 — a NEW hypothesis, not a re-test

| Dimension | #85 (dictionary) / #86 (LLM) | #101 (this test) |
|---|---|---|
| Feed | SEC EDGAR 8-K filings (company documents) | GDELT GKG news flow (all monitored news) |
| Timestamp discipline | `acceptanceDateTime` (filing publication, to the second); entry next open, during-hours → next day's open | GKG batch "known-by" time, 13:00 UTC; entry same day's 09:30 ET open, strictly after the batch (§4.1). GKG precise publication timestamps are unreliable/stale (probe: 2013 and 2021 stamps inside a 2024 file) and are NOT used |
| Scorer | Loughran–McDonald dictionary (#85) / Muse Spark 1.3 reading anonymised text (#86) | GDELT's built-in dictionary tone, AvgTone — no model, no word list to fetch, no anonymisation question, no scorer choice at run time |
| Unit | Per-ticker panel (S&P 100, ~9,300 filings) | Market-level, single asset (SPY). Per-ticker attribution from GKG is not determinable (§3.3) |
| Signal form | Absolute threshold \|score\| ≥ 0.25, direction = sign — skewed 74% short (#85) / 82% long (#86) | Trailing-60 rank, top/bottom quintile — balanced long/short by construction (§4.2) |
| Horizon | 5-trading-day hold (filings are slow news) | 3-trading-day hold (news flow is fast; §4.3) |
| What a positive must survive | #86's void: shuffle kept long bias + real entry dates | §8 tone-shuffle rebuild; the balance construction removes the bias channel the shuffle exploited |

## 3. Data sources — grounded in what was actually probed from this VM

Probe date: 2026-11-30. The probe fetched a handful of files and
counted rows, fields, and organisation mentions. **It computed no
tone aggregate, no tone-to-position mapping, and no returns.** No
daily mean tone was computed for any day; no threshold was calibrated
from probe data (the rank rule in §4.2 needs no scale calibration —
that is why it was chosen).

### 3.1 GKG 2.1 direct files — VERIFIED FETCHABLE

- **URL pattern (verified):**
  `https://data.gdeltproject.org/gdeltv2/YYYYMMDD130000.gkg.csv.zip`
  — one 15-minute batch per trading day, 13:00 UTC.
- **Verified fetches (HTTP 200):** 2024-01-02 00:00, 13:00, 14:00,
  15:00, 19:00 UTC; 2026-11-30 00:00 UTC; 2020-01-02 13:00 UTC;
  2015-02-19 13:00 UTC; 2015-02-20, 2015-03-02, 2015-04-01,
  2015-06-01 13:00 UTC. File sizes 2.0–10.7 MB zipped.
- **Format (verified on 2020, 2024, 2026 files):** 27 columns,
  tab-separated, no header. Column 1 (`DATE`, index 1) is the batch
  timestamp `YYYYMMDDHHMMSS`, uniform across all rows in a file.
  Column 15 (`V1Tone`, index 15) is comma-separated
  `AvgTone,PositiveScore,NegativeScore,Polarity,
  ActivityReferenceDensity,SelfGroupReferenceDensity,WordCount` —
  AvgTone is the FIRST field. Tone parseable on 800/800 rows
  (2024-01-02 00:00), 1,586/1,586 (2024-01-02 14:00), 1,684/1,684
  (2020-01-02 13:00). Column 13 is `V1Organizations`
  (semicolon-separated, lowercase); column 14 is
  `V2Organizations` (with character offsets).
- **Row counts per batch (verified):** 498 (2026-11-30 00:00 UTC,
  overnight), 1,181 (2024-01-02 13:00 UTC), 1,586 (14:00 UTC),
  1,783 (15:00 UTC), 1,959 (19:00 UTC), 1,684 (2020-01-02 13:00).
  The 13:00 UTC batch carries ~1,200–1,700 records — enough for a
  stable daily mean (see §4.2).
- **Archive start (verified via masterfilelist):** the first GKG
  15-minute file is `20150218230000.gkg.csv.zip`. Files for
  2015-02-02 and 2015-02-10 13:00 UTC return **HTTP 404** — the
  15-minute archive does not exist before 2015-02-18 23:00 UTC.
  The window therefore starts 2015-02-19 (§5), not 2015-02-02.
  The first 13:00 UTC file, 2015-02-19, is verified HTTP 200.
- **Full archive is multi-terabyte and is NEVER fetched.** The
  design fetches exactly one file per trading day (§3.4).

### 3.2 GDELT DOC API — NOT USED (blocked from this VM, and too short)

- **Verified 2026-11-30:** `api.gdeltproject.org/api/v2/doc/doc`
  returns **HTTP 429** ("Please limit requests to one every
  5 seconds…") on both `timelinetone` (24h) and `artlist`
  (2020-01-02 historical) queries — the same 429 the round-15
  probe hit three times. The shared egress IP is flagged. The DOC
  API is therefore not a fetch route from this VM, for the probe
  or for the run.
- **Independent reason:** the DOC API covers roughly the last
  3 months of articles; a backtest needs years. Even if it were
  reachable it could not supply this test. It is excluded, not
  retried at run time.
- No key, no signup, no rate-limit workaround is attempted. If
  `data.gdeltproject.org` itself becomes unreachable at run time,
  the test is BLOCKED, not re-routed through the DOC API.

### 3.3 Per-ticker attribution — investigated in the probe, NOT determinable

Evidence from the 2024-01-02 15:00 UTC batch (1,783 rows), counting
organisation-field mentions only (no tone, no returns):

- "facebook" appears in 52 rows. The sampled rows are articles
  about a checkout-humility essay, crypto trading volume, a stage
  collapse, TV awards, and an FBI crash investigation — Facebook
  is mentioned incidentally (social sharing / platform), not as
  the subject. A substring match would trade Meta on stories that
  are not about Meta.
- "jpmorgan" appears in 21 rows. All sampled rows are 13F-holdings
  articles ("X shares purchased by Y") in which JPMorgan appears
  as a filer/holder, not as the subject.
- Exact legal-name matching returns ~zero: "apple inc" 0 rows,
  "microsoft corporation" 0, "amazon.com" 0, "alphabet inc" 0,
  "meta platforms" 0, "nvidia corporation" 0, "exxon mobil" 0
  ("tesla inc" 2, "jpmorgan chase" 21 — the latter all
  holdings-articles, as above).
- The organisation fields therefore record *mentions*, not
  *subject*. No field in the GKG record states what company an
  article is about, and no threshold or filter on the available
  fields separates subject-mentions from incidental mentions:
  finance-theme filtering does not help (the 13F articles carry
  finance themes too), and the XML `PAGE_TITLE` in column 26 is
  present only sometimes. **Attribution is not determinable from
  GKG fields at acceptable precision.** This is the finding that
  forces the §1 re-scope to market-level tone. It is recorded
  here so no future run re-opens per-ticker GDELT attribution
  without a new attribution source.

### 3.4 Targeted-slice fetch plan (exact) and size estimate

- **Slice:** exactly one file per trading day in the window
  (§5): `YYYYMMDD130000.gkg.csv.zip`, 2,943 files total
  (2015-02-19 → 2026-10-30). Weekends and market holidays fetch
  nothing. No other file is fetched.
- **Bounded size:** 2,943 files × ~5–8 MB zipped ≈ **15–24 GB
  streamed, not stored**. Each file is downloaded, parsed in
  memory, reduced to one aggregate row (§4.2 + diagnostics), and
  discarded. Nothing is kept except the daily aggregate table
  (~2,943 rows) and the fetch log. Estimated fetch time ~1.5–2
  hours sequential at the probed ~2 s/file; retries (§3.5) add to
  this. The run agent may fetch in small parallel batches if the
  host allows, but must stay within GDELT's fair-use expectations
  (no aggressive concurrency; ≤ 4 concurrent requests).
- **Prices:** Yahoo SPY daily OHLC (Open/High/Low/Close/Volume),
  raw opens and closes, never adjusted close as a trade price
  (round-11 lesson). On disk already:
  `arsenal/index_reconstitution_test100/prices/SPY.csv`
  (2009-12-01 → 2026-11-27, verified present 2026-11-30); the run
  agent reuses it if it covers the window through 2026-10-30,
  else fetches Yahoo daily bars for SPY and records the source.
  SPY also defines the trading calendar (§5).

### 3.5 Fetch-failure and missing-data rules (pre-signal)

- Each file fetch retries up to 3 times with exponential backoff.
  A trading day whose 13:00 UTC file cannot be fetched, or whose
  file fails the format check (§9), or whose batch contains
  **fewer than 100 records** (thin batch — holiday, outage, or
  format break), produces **NO signal that day**. The day is
  recorded as skipped (reason: fetch-fail / format-fail /
  thin-batch), never interpolated, never filled from a neighbouring
  batch or a different UTC slot. A neighbouring slot is a different
  sample, not a substitute.
- **Block rule:** if more than 5% of trading days in the window
  have no usable batch, the test is **BLOCKED** — it does not run
  on a gappy tone series. (Expected failure rate from the probe is
  ~0%: 11/11 distinct files fetched 200 except the two pre-archive
  2015-02-02/02-10 files, which are outside the window.)
- A trade whose entry open or exit close is missing (no SPY bar)
  is skipped and recorded, not filled at a neighbouring price.

## 4. Signal construction — the frozen rule

### 4.1 Timestamp discipline — airtight, stated exactly

1. **The only timestamp used is the GKG batch timestamp**
   (column 1, `YYYYMMDDHHMMSS`, UTC). For this test it is always
   `YYYYMMDD130000` — the 13:00 UTC batch. The batch timestamp is
   the "known-by" time: the records in the file exist only from
   that batch onward.
2. **The precise publication timestamps in the column-26 XML
   extras (`PAGE_PRECISEPUBTIMESTAMP`) are NOT used.** The probe
   found them unreliable: a 2024-01-02 file carries stamps from
   2013 and 2021, and only ~half the rows carry one at all (389/800
   in the 2024 file, 343/498 in the 2026 file). A timestamp that is
   sometimes years stale cannot discipline entry. Not using it is
   conservative: some articles in the batch were published hours
   before 13:00 UTC, so their tone may already be partly in the
   pre-open price — that is dilution, not leakage, exactly as in
   #100 §2.1.
3. **Entry is always after the batch time.** Entry is at the
   **open of the same trading day, 09:30 ET**. 13:00 UTC is 08:00
   EST and 09:00 EDT — strictly before the 09:30 ET open in both
   cases, year-round. No intraday entry, no "during-hours"
   judgement calls: the batch is pre-open by construction, every
   day, in both daylight regimes. The 14:00 UTC slot was rejected
   pre-signal for exactly this reason (14:00 UTC is after the
   13:30 UTC open in EDT months).
4. **No future knowledge in the scorer.** AvgTone is a fixed
   dictionary score computed by GDELT at ingest; it contains no
   model, no post-publication information, and no knowledge newer
   than the article. There is no anonymisation question and no
   scorer choice at run time.
5. **Prices are raw Yahoo opens/closes, never adjclose.**

### 4.2 Primary tone measure and signal — ONE measure, rank form

- **PRIMARY measure (the only traded measure):** `T_d` = the
  **mean AvgTone** (first field of `V1Tone`, column 15) across
  **all records** in trading day `d`'s 13:00 UTC batch. No
  language filter, no theme filter, no source filter, no
  weighting: every record in the batch counts once. (Duplicate
  URLs across sources are distinct records in the batch and count
  as distinct records — the batch is the news flow as monitored,
  and no dedupe rule is invented here. Within one 15-minute batch
  the probe found no duplicate DocumentIdentifiers: 1,783 distinct
  URLs in 1,783 rows at 15:00 UTC, 1,959/1,959 at 19:00 UTC.)
- **Signal (rank, balanced by construction):** let `r_d` be the
  ordinal rank of `T_d` within the trailing 60 trading days
  **including today** (values `T_{d-59} … T_d`). Ties are broken
  by date ascending (the earlier day ranks lower), so `r_d` is
  always a unique integer in [1, 60]. Trade rules:
  - `r_d ≥ 49` (top quintile — the 12 highest of 60) → **LONG** SPY.
  - `r_d ≤ 12` (bottom quintile — the 12 lowest of 60) → **SHORT** SPY.
  - Otherwise → no trade.
  The rank form is chosen for a stated reason: the absolute scale
  of daily mean AvgTone was NOT calibrated from any data (the
  probe computed no tone aggregate), and an absolute threshold
  would be a guess that could fire never or always. The rank
  guarantees the firing rate (~40% of days, ~20% long / ~20%
  short in expectation) and the long/short balance without any
  scale assumption. The 60-day lookback is a stated convention
  (one quarter of trading days), not fitted.
- **First signal day:** the 60th trading day of the window
  (2015-05-14, §5). Before that, `r_d` is undefined and no signal
  exists. The OOS start (§5) is far later, so the lookback is
  fully available for every OOS day.
- **Diagnostics only, never traded:** mean PositiveScore and mean
  NegativeScore (fields 2–3 of `V1Tone`) for the batch; the record
  count; the mean AvgTone over the subset of records whose
  `V1Themes` (column 7) contain `ECON_STOCKMARKET`, and that
  subset's record count. GCAM dimensions are **not used at all**
  in this test — not as a signal, not as a diagnostic. No other
  tone measure is computed for trading. Any other measure computed
  at run time is a new test, not a revision of this one.

### 4.3 Entry, exit, hold, sizing, costs — fixed

- **Entry:** open of trading day `d` (09:30 ET), strictly after
  the 13:00 UTC batch (§4.1.3). One position per signal day at
  most.
- **Exit:** close of trading day `d+2` — the position covers
  trading days `d`, `d+1`, `d+2` (a **3-trading-day hold**).
  No stop, no take-profit, no early exit, no extension. The 3-day
  hold (vs #85/#86's 5-day hold) is a stated property of the
  hypothesis: news-flow tone is fast-decaying, while filing
  language is slow. It is fixed here, not chosen after seeing
  numbers.
- **No pyramiding:** if a signal fires while a position is open,
  it is skipped and recorded. One position at a time (single
  asset).
- **Sizing:** $10,000 capital. Each position **$1,000 notional**
  (the same per-position size as #85/#86, for comparability).
  Maximum 1 concurrent position.
- **Costs:** **0.05% round-trip** on notional ($0.50 per position),
  charged at entry, deducted from net P&L.
- **Gross cap 150%, enforced:** maximum gross exposure $15,000.
  Realised maximum gross is $1,000 (one $1,000 position at a
  time), so the cap cannot bind — but it is enforced in code at
  entry and the realised maximum gross is reported, so the cap is
  real, not decorative.
- **Shorting:** the short leg is short SPY, computed from Yahoo
  OHLC exactly like the long leg (short return =
  `−(close[d+2]/open[d] − 1)`). No fallback is needed: SPY short
  P&L is arithmetically computable from the same OHLC series.
  Whether a paper broker supports shorting SPY is a Phase-2
  execution question, not a backtest question.
- **P&L:** long return = `close[d+2]/open[d] − 1`; short return =
  `−(close[d+2]/open[d] − 1)`. Net $ = $1,000 × return − $0.50.
  Per-trade net $ and net % are recorded for every trade
  (ruler §1.9).

## 5. Universe, window, blocks — fixed before any signal

- **Universe: SPY only.** The traded asset is the S&P 500 ETF.
  There is no panel, no roster, no survivorship question.
- **Window: trading days 2015-02-19 → 2026-10-30** (2,943
  trading days, SPY calendar). The start is the first trading day
  with a 13:00 UTC GKG file (§3.1: the 15-minute archive begins
  2015-02-18 23:00 UTC; 2015-02-02 and 2015-02-10 are 404). The
  end matches #85/#86/#100's window end and avoids a partial
  final month.
- **Initial-history rule (Protocol W, adapted):** initial history
  = first **600 trading days** of the window, exactly as in
  #85/#86 and the framework_w tests. Signals are computed from
  the window start (first signal day 2015-05-14, the 60th trading
  day), but only entries on trading days with bar index ≥ 601
  count as OOS. **OOS starts 2017-07-07** (bar 601; bar 600 is
  2017-07-06). OOS = 2,343 trading days.
- **Protocol W blocks (entry-date assignment), fixed boundaries
  computed 2026-11-30 before any signal** (9 blocks over the OOS
  trading days, 260 days each, B9 263):

| Block | Dates | Trading days |
|---|---|---|
| B1 | 2017-07-07 → 2018-07-18 | 260 |
| B2 | 2018-07-19 → 2019-07-31 | 260 |
| B3 | 2019-08-01 → 2020-08-11 | 260 |
| B4 | 2020-08-12 → 2021-08-23 | 260 |
| B5 | 2021-08-24 → 2022-09-02 | 260 |
| B6 | 2022-09-06 → 2023-09-18 | 260 |
| B7 | 2023-09-19 → 2024-09-30 | 260 |
| B8 | 2024-10-01 → 2025-10-14 | 260 |
| B9 | 2025-10-15 → 2026-10-30 | 263 |

A trade belongs to the block containing its **entry** date. The
blocks span the 2018 vol shock (B1/B2), the COVID crash (B3),
the 2022 bear (B5/B6), and the 2023–26 bull (B7–B9) — the
regime spread the guardrail (§0) relies on.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Gate

Primary verdict under **Protocol W + Ruler v2**
(`design/ruler_v2.md`, revised C10 in force): 9 OOS blocks (§5),
all binding checks from ruler §1 apply — pooled OOS return > 0%;
beats random (seed 42 matched + 5-seed median reported, §6.2);
avg gross/trade > cost (0.05%); ≥ 30 pooled trades; max DD
≤ 15%; HHI ≤ 0.08 AND month/quarter close shares ≤ 25%/40% ex
window-end (denominator guard §2.2, marginal-exceedance
adjudication §2.3); literal C10 diagnostic only; net > 0 in
≥ 5/9 blocks; **t ≥ 2.0 on the mean per-trade NET OOS return —
binding and primary** (ruler §1.9); bootstrap 95% CI alongside
(10,000 resamples, seed 42); fragility F = 0 over V1–V6 (V4 =
tighter concentration HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%).
Per-trade net $ recorded for every trade. Sharpe reported as a
diagnostic, not binding. Month breadth ≥ 12 (§6.3) is an
additional binding bar.

**Gate-score tally convention (frozen here so the landing cannot
repeat the #91/#92/#95 tally corrections): count ALL NINE rows of
the Ruler v2 table — the 8 binding checks PLUS check 3, the
non-binding benchmark-vs-cash check, counted when it passes.**
A score of "9/9" means all 8 binding checks pass AND check 3
passes; a score of "8/9" with check 3 as the only miss is a
binding pass. The verdict line states the binding tally and the
check-3 result separately, so the two can never be confused.

### 6.2 Random baseline (check 2, frozen)

Matched random: the **same entry days** as the real OOS trades,
but each trade's direction assigned at random (50/50 long/short)
— seed 42 is the binding comparison; the 5-seed median over seeds
{42, 7, 123, 2024, 555} is reported so a seed artefact is visible.
This isolates the direction's edge (the tone rank's sign) given
the timing. The §8 placebo does the complementary job: it
isolates timing given the direction construction. The two controls
divide the labour explicitly; neither is a substitute for the
other.

### 6.3 Temporal spread — what is measured (ruler + test-specific)

The Ruler v2 concentration checks apply exactly as written. In
addition, this test reports:

1. **Month breadth (binding):** fewer than 12 distinct calendar
   months with trades → FAIL (the sample is one season, not a
   strategy). Expected to pass trivially (~110 distinct months
   in OOS).
2. **Largest calendar-month P&L share:** the ruler's (b) check
   (§6.1) is the binding read; the with-window-end figure is
   reported alongside as a diagnostic. Window-end: positions open
   at 2026-10-30 are force-closed at that close; the binding (b)/
   (c) exclude those forced closes per ruler §2 (F-13).
3. **C10 episode share, pooled** (diagnostic, ruler §2.1). With
   3-day holds and one position at a time, episodes are single
   trades by construction — the diagnostic is expected to be small
   and is reported to show that, not to adjudicate anything.
4. **Per-year P&L shares (diagnostic):** share of pooled net P&L
   from each calendar year of OOS, so a pass carried by one year
   (e.g. 2020 or 2022) is visible. No binding bar is set on it —
   the ruler's (b)/(c) and the §5.3 reading (§6.4) are the binding
   concentration reads, and inventing a further binding bar here
   would be tuning the gate to this test.
5. **Long/short split (diagnostic, load-bearing for §0):** OOS
   trade counts and pooled net $ for long vs short trades, and the
   mean `T_d` of long-signal days vs short-signal days. By
   construction the counts should be near-balanced; a large
   imbalance would falsify the §0 claim that the long-bias channel
   is removed, and the landing must say so.

### 6.4 §5.3 reading — pre-registered expectation

(Adapted from `design/positive_control.md` §5.3; read on this
test's own measures. Compound failures are read dimension by
dimension, never forced into a single row.)

- **Pass 9/9 (binding) + placebo clean → earns Protocol L
  second-window validation.** NOT paper. The paper bar (≥ 2
  protocols + second-window validation) sits above this test and
  is unchanged. A pass is the first evidence in this arsenal that
  aggregate news tone predicts market direction net of drift,
  long bias, and random timing.
- **Gate pass + placebo VOID → VOID, not a pass, not a fail.**
  The test is discarded as an artefact (the #86 precedent), even
  though the rank construction was designed to remove the bias
  channel. A void here would mean the tone-to-day assignment adds
  nothing over shuffled tone — the signal is timing luck in a
  balanced costume.
- **Fail on return or t (n ≥ 150) → NULL.** Aggregate news tone
  carries no tradeable edge at this power, on this design. The
  GDELT leg closes; the informational lens is left with no live
  leg (§0).
- **Fail on (b)/(c) concentration → read under ruler §2.3:**
  a marginal exceedance (≤ 5pp) goes to the block-shuffle anchor
  (§6.5); an exceedance > 5pp over its bar fails regardless of
  the anchor. With 3-day holds on one asset, a (b)/(c) fail means
  the return rode one month/quarter — a real clustering finding,
  not a structural artifact of overlapping multi-month positions
  (the #87/Control A2 shape is absent here by construction).
- **Fail on literal C10 alone, all other binding checks pass,
  AND (b)/(c) pass → the concentration reading goes to review
  per ruler §2.3; no verdict change, no re-score.** (Not
  expected: episodes are single trades here, §6.3.3.)
- **Fail on DD and/or blocks together with a concentration fail
  → compound failure, read the two dimensions independently.**
  The DD/blocks dimension is read as a window statement (OOS
  contains the COVID crash and the 2022 bear); the concentration
  dimension is read under the (b)/(c) rule above. Neither
  dimension licenses a general claim about the other.
- **Fail on beats-random (check 2) → the tone rank's direction
  adds nothing over chance direction on the same entry days.**
  Recorded as a failed direction claim, not as gate evidence
  about timing (timing is the placebo's job).

### 6.5 Block-shuffle anchor

Run ONLY to adjudicate a marginal concentration exceedance, per
ruler §2.3 (12-month blocks, 200 shuffles, same engine; 24-month
sensitivity; denominator guard applied to the anchor shares).
Reported with its guarded distribution (median, p95) alongside
the verdict when run. The anchor shuffles 12-month blocks of the
daily tone series (preserving local persistence, breaking the
calendar link) — the same construction as the control design's
§5.4, adapted to a daily tone series rather than a monthly
return series.

### 6.6 Fragility (Protocol R, ruler §4)

V1 cost stress 0.30%, V2 half costs, V3 DD 25%, V4 tighter
concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%), V5
6 blocks (≥ 4/6 positive), V6 random median of seeds
{42, 7, 123}. A pass with F > 0 is fragile and earns
second-window validation (Protocol L), not admission. A robust
pass needs base pass AND F = 0.

### 6.7 Falsification criteria — what kills it

- **t < 2.0 on mean per-trade net with n ≥ 150 pooled trades
  → NULL.** (§0.)
- **Any binding Ruler v2 check fails → FAIL**, labelled NULL
  or INCONCLUSIVE per ruler §6. The verdict line names the
  failing checks.
- **Month breadth < 12 → FAIL on temporal concentration**
  (§6.3.1), even if the ruler checks pass.
- **Thresholds are never lowered after seeing numbers** — not
  the quintile ranks, not the 60-day lookback, not the 3-day
  hold, not the $1,000 notional, not the 25%/40% bars.

## 7. Power — stated honestly

- **Expected trade count.** OOS = 2,343 trading days. Signals
  fire on ~40% of days by construction (top + bottom quintile
  of the trailing-60 rank). Holds are 3 trading days with no
  pyramiding, so the cycle is hold (3 days) + gap to the next
  signal after exit (~2.5 days at a 40% daily fire rate, geometric
  mean 1/0.4) ≈ 5.5 days per trade. **Expected pooled OOS trades
  ≈ 2,343 / 5.5 ≈ 420, stated as a range 350–450** (the rank
  induces mild negative autocorrelation in firing, which lengthens
  gaps slightly; the realised count is what it is and the verdict
  label follows ruler §6 on the realised count). At the expected
  count a fail is NULL, not INCONCLUSIVE.
- **Per-trade σ assumption.** A 3-trading-day hold on SPY: daily
  SPY σ ≈ 1.1–1.4%, so 3-day σ ≈ 1.9–2.4%. Central assumption
  **σ = 2.2%**; sensitivity at 1.8% and 3.0% below. (The realised
  per-trade σ is reported; if it differs materially, the report
  says so — it does not change the verdict, which rests on the
  realised t.)
- **Power arithmetic (ruler §5: n ≈ ((1.96 + 0.84)·σ/δ)²,
  two-sided α = 0.05, 80% power), for the canonical δ = 0.30%
  per-trade edge:**

| σ | n for 80% power at δ = 0.30% | Expected t at n = 420, δ = 0.30% | Detectable δ at 80% power, n = 420 |
|---|---|---|---|
| 1.8% | 282 | 3.41 | 0.25% |
| **2.2%** | **422** | **2.79** | **0.30%** |
| 3.0% | 784 | 2.05 | 0.41% |

- **Honest reading.** At the expected n ≈ 350–450 the design is
  **powered for the canonical 0.30% edge at central σ (2.2%)** —
  the expected t is ≈ 2.8 — but the margin is thin: at σ = 3.0%
  the detectable floor rises to ~0.41% and a true 0.30% edge
  would clear t ≥ 2.0 only in expectation (t ≈ 2.05). A NULL at
  this power rules out a ≥ ~0.3–0.4% per-trade edge (floor
  depending on realised σ), not a smaller edge. The report states
  the detectable-edge floor alongside the label so a NULL is not
  over-read. If the realised count falls below 150, the verdict
  is INCONCLUSIVE however the numbers read.

## 8. Placebo control — the deciding instrument (binding void)

**Tone-series shuffle placebo (binding).** The claim is an
informational-TIMING claim: the tone of the news flow on day `d`
predicts SPY's next 3 days. The placebo randomises only the
tone-to-day assignment and keeps everything else fixed:

- For each of 200 permutations (seed 42): permute the daily tone
  series `T_d` across the window's trading days (one
  `random.Random(42)` stream; the permutation is over trading
  days only — non-trading days carry no tone value and are not
  in the series). **Rebuild the signal from the shuffled series:**
  recompute the trailing-60 ranks on the shuffled `T_d`, re-derive
  long/short/no-trade days under the §4.2 quintile rule, and
  re-run the trades with the same prices, 3-day hold, sizing, and
  costs. Missing-batch days (§3.5) keep their missing status in
  every permutation (a day with no batch has no tone value to
  shuffle and produces no signal in any permutation).
- **VOID if any trigger fires:**
  - **V-1:** median placebo pooled OOS return ≥ 50% of the true
    pooled OOS return.
  - **V-2:** placebo t ≥ 2.0 in ≥ 5% of the 200 permutations.
- A void is neither a pass nor a fail — the test is discarded as
  an artefact and redesigned. The void supersedes the gate verdict
  (the #86/#90/#93 precedent). The placebo is computed on the OOS
  window only, mirroring the gate, and runs regardless of the gate
  outcome. It is reported in the result file with the permutation
  count, the seed, the median/p95 placebo return and t, and the
  share of permutations with t ≥ 2.0.

**Why this placebo can fire on return — the #98 disclosure,
honoured, and the #99 template followed.** A shuffle whose return
readout is vacuous by construction (e.g. permuting per-trade nets,
which preserves the pooled total exactly — the #98 defect) cannot
be the deciding instrument. This placebo does NOT permute nets:
it shuffles the tone values and **rebuilds** the trades, so entry
days and directions change, the SPY returns booked change, and
the pooled total changes. Both void triggers are therefore
operative on return as well as on t. Each permutation books genuine
3-day SPY holds on real entry days, so placebo returns are real
market returns — they can be positive, can exceed the real return,
and can clear t ≥ 2.0 by chance. If the real return is just market
drift over 3-day holds, the median placebo return will match it and
V-1 will fire — which is exactly what the guardrail (§0) requires
a positive to rule out. Note also what the shuffle preserves: the
~40% firing rate and the ~50/50 long/short balance (the rank rule
applied to a shuffled series fires at the same rates), so the
placebo cannot void the test by re-introducing the long bias #86's
shuffle exploited — it tests the tone assignment itself.

**Sign clarification (pre-registered, per #99 §8):** the return
trigger V-1 is defined for a positive true pooled OOS return. If
the true pooled OOS return is ≤ 0, V-1 is reported as not
applicable — there is no positive return for the placebo to
reproduce — and the t trigger V-2 remains the operative one. V-2
applies regardless of the sign of the true return.

**What the placebo does NOT test.** It preserves the firing rate
and the balance, so it does not test whether firing 40% of days is
the right rate — that is a construction choice, not a claim. It
tests the assignment: does it matter WHICH days the tone ranks
high or low, or would any 40% of days do as well?

## 9. Validation — BEFORE any signal is computed

- **Data verification log** (`news_gdelt_test101/data_verification_log.md`,
  written BEFORE any signal is computed): GKG file inventory
  (2,943 expected files, per-file fetch success/failure with HTTP
  status, retry count); format check on every file (27 tab-separated
  columns, tone field parseable — the check is per-file, cheap, and
  runs during the fetch reduction); thin-batch count (< 100 records);
  the §3.5 block rule evaluated (usable-batch share ≥ 95% or BLOCK);
  SPY price coverage through 2026-10-30 and sampled close checks vs
  the Yahoo chart API (spot-check first trading day of each year +
  10 random dates, |mirror − Yahoo| ≤ $0.02); trading-calendar
  construction (SPY bars); the 600-bar boundary and 9 block
  boundaries re-derived from the SPY file and matched to §5.
- **Format assertion (fixed pre-signal):** the design assumes the
  GKG 2.1 27-column format throughout the window (verified on
  2015-02-19, 2020, 2024, and 2026 files in the probe). If any
  fetched file has a different column count or an unparseable tone
  field, that file fails the format check and its day is a skipped
  day (§3.5) — columns are NOT re-pinned silently. If format
  failures exceed the §3.5 5% block threshold, the test BLOCKS.
- **Tone-table assertion (in-engine, before any trading numbers):**
  the daily tone table has one row per trading day with a usable
  batch; `T_d` is defined for every such day; the trailing-60 rank
  is defined from the 60th trading day onward (2015-05-14); no
  `T_d` value is ever used for a trade entered before its batch
  date. If any assertion fails, STOP and report — do not run.
- **No tone-to-position mapping, no returns, no backtest** is
  computed before the data verification log is written and the
  §3.5 block rule is evaluated.

## 10. Benchmark (check 3, non-binding)

- **Benchmark:** SPY buy-and-hold over the OOS window (ruler §3 —
  directional on the traded universe). Reported, never a fail on
  its own. The tally convention in §6.1 counts check 3 when it
  passes; the binding verdict never depends on it.
- **Diagnostic alongside:** cash, 0% — reported so a
  long/short-on-one-asset reading is visible. Neither can fail the
  test on its own.

## 11. Validation and the paper bar

- **Second-window validation (Protocol L) is required before any
  paper claim:** a pass on 2017–2026 alone is a candidate, not an
  admission.
- **Honest constraint, stated now (per #100 §11 precedent):**
  Protocol L's three default non-overlapping windows
  (2008–2013/2014–2019/2020–2026) cannot be taken straight from
  the design doc, because this test's data starts in February 2015
  (the GKG 15-minute archive begins 2015-02-18 23:00 UTC) — there
  is no 2008–2013 GKG window. The validation design is therefore
  settled AT LANDING TIME, before the validation run — the live
  options are (a) three non-overlapping sub-windows of 2015–2026
  fixed then, or (b) a forward window on post-2026 news once
  enough has accumulated. No validation window is fixed here, and
  none is run under this document.
- **The paper bar is unchanged:** pass under at least two
  protocols AND survive second-window validation. Nothing has
  cleared it.

## 12. Required outputs — what the run must record

- Data verification log, written BEFORE any signal is computed
  (§9): per-file fetch results, format checks, thin-batch count,
  block-rule evaluation, SPY coverage + sampled close checks,
  calendar + block boundaries re-derived.
- Daily tone table: trading day, batch timestamp, record count,
  `T_d` (mean AvgTone), mean PositiveScore, mean NegativeScore,
  ECON_STOCKMARKET-subset mean AvgTone + subset count, usable /
  skipped flag with reason.
- Per-trade list: entry date/open, exit date/close, direction,
  `T_d`, rank `r_d`, net $, net %. Per-trade net $ is mandatory
  (ruler §1.9).
- Signal list: every trading day with its rank, signal
  (long/short/none), traded/skipped status and skip reason
  (no-signal, already-held, missing price, missing batch).
- Temporal-spread report: C10 episode (pooled), largest-month /
  quarter close shares (with and ex window-end), month breadth,
  per-year P&L shares, long/short split (§6.3.5).
- Placebo results: permutation count, seed, median/p95 placebo
  return and t, share of permutations with t ≥ 2.0, void triggers
  evaluated.
- Random baseline: seed-42 return and t, 5-seed median.
- Summary `.md` + `.json` following the project's result-file
  conventions, and an ARSENAL.md entry as Test #101. (The parent
  handles the landing; the run agent writes the result files only.)
- Run log: verification steps, any skipped days/trades with
  reasons, any dropped items with reasons.

## 13. Decision log

- **2026-11-30 (design agent, before any signal):** test #101
  dispatched as Track B of the strategy improvement plan; user
  chose GDELT (free) over NewsAPI Business ($449/mo) the same
  turn. NewsAPI free key does not unblock a backtest (one-month
  history); DOC API is 429-blocked from this VM (verified twice)
  and covers ~3 months — excluded, not retried.
- **2026-11-30 (design agent, before any signal):** probe
  findings frozen into §3: GKG direct files verified HTTP 200
  (2.0–10.7 MB zipped, ~2 s/file, 27 columns, tone parseable
  100% on all sampled files); 15-minute archive begins
  2015-02-18 23:00 UTC (2015-02-02/02-10 are 404) — window
  starts 2015-02-19; precise publication timestamps unreliable
  (2013/2021 stamps in a 2024 file) — not used; per-ticker
  attribution NOT determinable (facebook 52 incidental mentions,
  JPMorgan 21 holdings-article mentions, exact legal names ~0
  hits) — test re-scoped pre-signal to market-level tone on SPY
  (§1). Probe computed no tone aggregate, no mapping, no returns.
- **2026-11-30 (design agent, before any signal):** signal frozen
  (§4): PRIMARY = mean AvgTone over ALL records in the 13:00 UTC
  batch (one file per trading day; 13:00 UTC chosen because it is
  pre-open year-round in both EST and EDT — 14:00 UTC rejected
  pre-signal as post-open in EDT); trailing-60 rank, long ≥ 49 /
  short ≤ 12; 3-day hold; SPY only; $1,000 notional; 0.05% costs;
  gross cap 150% enforced. GCAM not used. Diagnostics: mean
  Positive/NegativeScore, record count, ECON_STOCKMARKET-subset
  mean AvgTone.
- **2026-11-30 (design agent, before any signal):** window frozen
  (§5): 2015-02-19 → 2026-10-30 (2,943 trading days); initial
  history 600 bars; OOS from 2017-07-07; 9 blocks B1–B9 fixed
  with dates. First signal day 2015-05-14.
- **2026-11-30 (design agent, before any signal):** judging frozen
  (§6): Protocol W + Ruler v2, 9-row tally convention incl. check 3
  stated explicitly; month breadth ≥ 12 binding; §5.3 reading
  pre-registered; block-shuffle anchor only for marginal (b)/(c)
  exceedance; fragility V1–V6 with V4 tightened.
- **2026-11-30 (design agent, before any signal):** placebo frozen
  (§8): tone-series shuffle, 200 perms, seed 42, signals REBUILT
  from the shuffled series (never permuted nets — the #98 defect,
  fixed by construction per the #99 template); void triggers V-1
  (median placebo return ≥ 50% of true) and V-2 (placebo t ≥ 2.0
  in ≥ 5% of perms); sign clarification for non-positive true
  returns.
- **2026-11-30 (design agent, before any signal):** power stated
  honestly (§7): expected ~350–450 OOS trades; powered for the
  canonical 0.30% edge at central σ = 2.2% (expected t ≈ 2.79 at
  n = 420); detectable floor ~0.41% at σ = 3.0%. A NULL rules out
  a ≥ ~0.3–0.4% edge, not a smaller one.
- **2026-11-30 (design agent, before any signal):** paper path
  locked (§11): a pass earns Protocol L second-window validation;
  Protocol L windows defined at landing (default 2008–2013 window
  unavailable — GKG archive starts Feb 2015). Paper only after
  ≥ 2 protocols + second-window validation.

## 14. Deviations

- **2026-12-01 (run agent, BEFORE any signal computed, discovered
  during fetch): transport switched to curl for the final 68
  files.** The requests transport wedged twice on connections that
  never timed out despite (30, 60) timeouts and a 300s deadline:
  the chunk-7 stall, and a 2026-07-28+ file hung ~25 min in a
  socket poll while the same URL fetched in ~3s via curl. The
  fetcher was switched to curl as the transport (subprocess,
  `--max-time 120`, hard subprocess timeout 150s — enforced by
  the OS, so a wedged socket cannot stall a chunk). Same URL, same
  3-attempt/backoff rule, same sequential concurrency, same
  reduction and logging. Only the last 68 files (2026-07-28 →
  2026-10-30) use the curl transport. No signal, rank, or return
  was computed at any point during this correction; no threshold,
  rule, date, or window changes.

- **2026-12-01 (run agent, BEFORE any signal computed, discovered
  during fetch): transient transport-failure episode + recovery
  pass.** The main fetch's shared keep-alive `requests.Session`
  degraded after ~1,400 files (stale pooled connections: every
  request timing out at ~10s), producing a run of ~99 consecutive
  fetch-fails from 2020-10-19 onward plus 2 earlier timeouts
  (2017-03-28, 2017-06-21). The files verify fetchable immediately
  afterwards (curl and fresh-requests fetches, HTTP 200 in 2–4s;
  e.g. 2020-10-19 and 2021-03-10), while spot-checked 404s
  re-confirm as 404 — so the timeout failures are a transport
  episode in the fetcher, not the archive's state. The fetcher was
  fixed (fresh session per file, `Connection: close`, timeouts
  (30, 60), 300s overall deadline, same 3-attempt/backoff rule,
  same ≤4 concurrency) and a recovery pass (`recover_fetch.py`)
  re-fetched EXACTLY the dates logged with reason `fetch-fail`,
  replacing their rows in the fetch log / tone table. Thin-batch
  and genuine-404 days are NOT re-fetched and stay skipped per
  §3.5. The failure count reported in the verification log is the
  post-recovery count. No signal, rank, or return was computed at
  any point during this correction; no threshold, rule, date, or
  window changes.

- **2026-12-01 (run agent, BEFORE any signal computed, discovered
  during fetch): embedded-newline parsing.** One file in the first
  100 (2015-04-21, 2,593 physical lines) carries an article whose
  text field contains embedded newlines, splitting one logical row
  into fragments (2,589 of 2,593 physical lines are 27-column;
  tone parseable on 2,590). The fetch parser joins continuation
  lines — physical lines not beginning with a DocumentIdentifier
  `YYYYMMDDHHMMSS-<seq>` + tab — to the previous row before the
  column/tone/batch-timestamp checks. This is parsing of the
  stated 27-column format, not a re-pinning: the column layout is
  unchanged, and the joined file is checked against the same
  ≥99% thresholds. The day is usable if the joined file passes.
  No signal, rank, or return was computed at any point during
  this correction; no threshold, rule, date, or window changes.

- **2026-12-01 (run agent, BEFORE any signal computed, discovered
  during fetch): column-number correction.** The design's stated
  1-based column numbers for three fields are off by one against
  the actual GKG 2.1 files on this VM (verified on the
  2015-02-19 13:00 UTC file: 2,180 rows, all 27 columns):
  DATE is 1-based column **2**, not 1 (column 1 is the
  DocumentIdentifier, `YYYYMMDDHHMMSS-<seq>`); V1Tone is 1-based
  column **16**, not 15 (column 15 is V2Organizations); V1Themes
  is 1-based column **8**, not 7 (column 7 is V2Counts). The
  fields themselves are exactly as described — DATE is the uniform
  batch timestamp `YYYYMMDD130000`, V1Tone is comma-separated
  with AvgTone first, V1Themes is semicolon-separated — and the
  design's probe finding (tone parseable 100% on sampled files)
  is consistent only with the corrected columns. The run agent's
  first fetch attempt used the design's stated numbers, which
  failed the format check on 100/100 files (tone field read from
  the V2Organizations column); the fetch was stopped, the columns
  corrected, and the fetch restarted from scratch. The
  organisations columns (13/14) were as stated and are unchanged.
  No signal, rank, or return was computed at any point during
  this correction; no threshold, rule, date, or window changes.

- (None at freeze. Further deviations, if any, must be added here
  by the run agent BEFORE the run proceeds, with reasons. Any
  change to a threshold, rule, date, or window after the run starts
  is a new test, not a revision.)

---

*Design only. No test runs under this document until the run is
dispatched with this file as its brief. No signal has been computed
under this document — no tone-to-position mapping, no returns, no
backtest.*
