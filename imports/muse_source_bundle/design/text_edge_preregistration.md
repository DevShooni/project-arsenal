# Text / informational edge — pre-registration (step 2)

**Status: DESIGN ONLY — 2026-11-29. No test has run under this document.
No numbers in this file are results; every threshold, rule, and prompt
below was fixed before any run.**

## Guardrail

**If this comes back positive, what does it rule out that we don't
already know?** It rules out that public text carries no tradeable
signal beyond price — that the informational edge was only ever blocked
by data access, and that the market fully and instantly prices the words
in a filing inside the 5-day horizon this test trades. A positive result
with power would be the first evidence in this arsenal that something
other than price predicts returns. A powered negative would make the
informational lens 0-for-4 structures (funding carry, funding flip,
funding extreme fade, text) and close it as a lens, not just as a data
problem.

## 0. Context — what this test is and is not

- Round 15 tested the informational edge on its **funding-events leg**
  (fade extreme funding levels, BTC/ETH 8h): INCONCLUSIVE 0/2,
  BTC −19.03% (43t), ETH −19.05% (34t), gross edge negative OOS on
  both cells. Its **news leg was never fetchable**: GDELT HTTP 429 ×3
  (shared egress IP flagged, incl. after a 60s wait), CryptoPanic HTTP
  403 (Cloudflare), NewsAPI needs a key. Fear & Greed was reachable
  but is a sentiment composite, not news, and was not substituted.
- B16 (Framework B round 16) mined funding + sentiment inductively and
  formalised TWO patterns: fear (F&G < 40, fwd 5d +4.37%, t 9.6, all 10
  positive) and funding flipped positive (fwd 5d +2.72%, t 3.38). The
  fear-bounce forward test was NULL, Gate B 6/8 — pooled +1.74%
  (260t, gross +0.58%), fails Sharpe (0.41) and concentration
  (top-5 97.3%). Funding as a signal is now 0-for-3 structures
  (carry, flip forward test, extreme fade).
- This test is the **first news-text test**: it scores the words in
  filed documents and trades on them. It is NOT a retest of funding
  (0-for-3 stands), NOT a crypto-news test (no fetchable source —
  see §2), and NOT a sentiment-index test (F&G is not news).
- The two candidate universes were crypto news vs US-stock filings /
  transcripts. The data decides: crypto news has no free fetchable
  source from this VM (GDELT 429, CryptoPanic 403, NewsAPI keyed);
  US-stock filings are free and verified fetchable (§2). **The test
  is US-stock filings, primary; earnings transcripts, secondary.**
  Crypto news is out of scope for this test and stays out until a
  fetchable source exists — it is not re-probed as part of this run.

## 1. Look-ahead discipline — hard constraint, adopted before the first text run

This is the same class of leak as the round-11 adjclose bug (a fake
+2,091% OOS from using adjusted closes as opens). It is stated here
before any run and is not negotiable at run time.

1. **Every text item is timestamped to when it was ACTUALLY public.**
   For a filing, that is the EDGAR `acceptanceDateTime` (to the
   second), not the filing date, not the period-end date, not the
   date on the document. For a transcript, it is the publication
   timestamp in the dataset, not the call date. Any item whose public
   timestamp cannot be established is dropped, not estimated.
2. **Entry is always after the timestamp.** A trade enters at the
   next market open strictly after the acceptance/publication
   timestamp. If the item went public during market hours
   (09:30–16:00 ET), entry is at the NEXT day's open — no intraday
   entry, no "it was public before the close" judgement calls.
3. **The scorers are fixed before the run.** The dictionary scorer
   (§4.1) is a 2011 word list: it contains no knowledge newer than
   2011 and therefore cannot leak the future by construction. The LLM
   scorer (§4.2) uses ONE named model and ONE verbatim prompt, both
   written in this document before any run, applied to
   **anonymised** text (company name, ticker, CIK, and all date
   strings replaced with placeholders; figures kept). The model
   identifier/version string is recorded verbatim in the run log
   before the first item is scored.
4. **No re-scoring with a different model or prompt after seeing
   numbers.** Any re-score is a new test with a new pre-registration,
   not a revision of this one.
5. **Prices are raw opens and closes from Yahoo, never adjclose**
   (round-11 lesson). A trade whose entry open or exit close is
   missing (halt, delisting, no Yahoo bar) is skipped and recorded,
   not filled at a neighbouring price.
6. **Strict-reading gap, stated honestly.** The strictest reading of
   "the model must be one that could have existed at that date"
   cannot be satisfied for historical items by any model accessible
   from this VM without a key: every currently available model was
   released after most items in the window. This design meets the
   discipline's intent — no future knowledge in the decision — by
   three controls instead: (a) the dictionary leg, which cannot leak
   by construction and is the PRIMARY, binding test; (b)
   anonymisation of the LLM leg's input, so the model cannot know
   which company or date it is scoring; (c) a timestamp-shuffle
   placebo (§6.4) that voids the test if the signal survives
   shuffling. If the user wants the strict reading instead, that is
   open decision 3 (§8): a dated API model plus a key.

## 2. Data sources — grounded in what is actually fetchable

Reachability verified from this VM on 2026-11-29 (small checks only,
no bulk downloads). Anything not verified here is labelled as such.

### 2.1 Primary: SEC EDGAR 8-K filings — VERIFIED

- **Endpoints.**
  `https://data.sec.gov/submissions/CIK{10-digit}.json` — per-company
  filing index, includes `acceptanceDateTime`, form, accession
  number, primary document. **Verified: HTTP 200, AAPL
  (CIK0000320193), 164,799 bytes.**
  `https://www.sec.gov/Archives/edgar/data/{CIK-no-leading-zeros}/{accession-no-dashes}/{primaryDocument}`
  — the filing document itself. **Verified: HTTP 200, AAPL 8-K
  2026-11-02, 38,324 bytes, contains Item 2.02.**
  `https://efts.sec.gov/LATEST/search-index` — full-text search
  index, usable as a discovery cross-check. **Verified: HTTP 200.**
  `https://www.sec.gov/files/company_tickers.json` — ticker→CIK
  mapping, free, no key.
- **Access rules (SEC fair access):** max 10 requests/second,
  declared `User-Agent` header with a contact address. The run
  agent must declare `User-Agent: ArsenalResearch <contact>` with a
  real contact address filled in at run start (see §8.5); the
  fetch must throttle to ≤ 5 requests/second to stay well inside
  the limit.
- **What is fetched:** every 8-K (all items) for every universe
  company over the window (§3). Scored text: the 8-K main document
  PLUS Exhibit 99.1 (press release) when attached — the exhibit is
  filed with the 8-K at the same acceptance time, and the main
  document often just points at it. HTML stripped; SEC header
  block, exhibit index, and signature blocks dropped; body text
  kept. The stripping procedure is fixed in the run script before
  scoring and is not adjusted after seeing scores.

### 2.2 Secondary: earnings-call transcripts — VERIFIED REACHABLE, provenance caveat

- **Source:** Hugging Face dataset `defeatbeta/yahoo-finance-data`,
  table `stock_earning_call_transcripts` — 238,638 calls, 6,511
  tickers, 2005→today, licence odc-by, public, no account, no rate
  limit. **Verified: HEAD on the Parquet file resolves (HTTP 302
  to a signed CDN URL).** Access is by DuckDB `httpfs` query
  against the URL — no bulk download (file is 2.26 GB).
- **Provenance caveat, stated before the run:** this is a
  third-party mirror of Yahoo Finance data, not a primary source.
  Every transcript's publication timestamp must be verified
  against its call date (a transcript dated before its call is
  dropped, not trusted), and the transcript leg is reported
  separately from the filings leg — it cannot rescue a failed
  filings leg. Alternative source with the same status:
  `hfmlsoc/sp500_dataset_earnings_calls` (S&P 500, 2022–2025).
- **The transcript leg is secondary and optional.** If the
  Parquet query fails at run time, the leg is dropped and the
  filings leg stands alone. The filings leg is the test; the
  transcript leg is a second lens on the same hypothesis.

### 2.3 Keyed sources — NOT part of this test

- **NewsAPI:** needs a key from the user. It is NOT assumed and
  NOT fetched. If the key arrives, news headlines for the same
  universe are a **separate pre-registered leg**, not an amendment
  to this run (different data, different timestamps, different
  signal).
- **Financial Modeling Prep** (earnings transcripts, Ultimate tier):
  keyed, $149/mo tier. Same treatment as NewsAPI — a separate leg
  if a key exists, not part of this run.
- **ROIC.ai** transcripts: free tier covers only the latest 2
  quarters; full history is $29–$89/mo. Not used.

### 2.4 NOT sources (established, do not re-probe in this run)

- **GDELT:** HTTP 429 ×3 from this VM (round 15). Do not make it
  the primary source; do not plan a retry as the main path.
- **CryptoPanic:** HTTP 403 (Cloudflare). Same treatment.
- **Fear & Greed (alternative.me):** reachable (verified HTTP 200),
  but it is a sentiment composite, not news. Not substituted for a
  news test — already established in round 15 and B16.
- **Motley Fool transcript pages:** host responds (a guessed URL
  returned 404, i.e. the host is not blocked, the URL pattern was
  wrong). Not a primary source — unstructured HTML, no stable URL
  scheme verified. Not used.

### 2.5 Fallback ladder

1. **EDGAR 8-Ks via `data.sec.gov`** (primary, verified).
2. If `data.sec.gov` is blocked at run time: `efts.sec.gov`
   index + `www.sec.gov/Archives` document fetch (different
   subdomains; verified reachable independently).
3. If EDGAR is entirely unreachable at run time: **the test is
   BLOCKED, not run** — reported as BLOCKED with the HTTP evidence,
   exactly like test #79 (commodity backwardation). No worse source
   is substituted silently. Transcripts are a parallel secondary
   leg, not a fallback for EDGAR (different signal).
4. If the LM dictionary cannot be fetched (§4.1): the dictionary
   leg is BLOCKED; the LLM leg alone cannot carry the test (see
   §6.3).

## 3. Universe — S&P 100, chosen on power grounds

- **Universe: S&P 100 constituents.** The list is fetched at run
  start (Wikipedia "S&P 100" constituents table) and recorded in
  full, with the fetch date, in the run log. Ticker→CIK via
  `company_tickers.json`. Companies with no CIK or no 8-Ks in the
  window are recorded as excluded, not silently dropped.
- **Why S&P 100 and not the 6-name panel:** power. Six names
  would yield roughly 50–80 scored trades over the window — an
  INCONCLUSIVE verdict by construction, repeating the exact failure
  the relabel exposed (91 of 126 entries underpowered). S&P 100
  yields an estimated ~6,500 filings over the window (§6.2), which
  is the only way this test can be powered. Why not S&P 500: 5×
  the fetch/parse/scoring cost for diminishing power gain; S&P 100
  is the pre-registered scope, and expanding it is a new test.
- **Survivorship caveat, stated before the run:** the list is
  today's S&P 100, so it is survivors only. The absolute pooled
  return is biased upward by that selection. The relative checks
  (beats seed-42 random, t-stat) are like-for-like inside the same
  universe and are unaffected — but no claim about the absolute
  return is made without this caveat attached.
- **Window: 2020-01-01 → 2026-10-31.** EDGAR coverage is complete
  across it; the end matches round 15's window end and avoids a
  partial final month. The second-window validation (§6.5) uses
  2014–2019, non-overlapping.

## 4. Signal construction — text becomes a tradeable rule

### 4.1 Primary scorer: Loughran–McDonald dictionary (2011) — verbatim

- **Word lists:** Loughran–McDonald Master Dictionary, 2018
  version, positive and negative lists only (uncertainty /
  litigious / modal lists are recorded as diagnostics, never
  traded on). Source: Notre Dame SRAF page
  (`sraf.nd.edu/loughranmcdonald-master-dictionary/`).
  **Fetch status, verified 2026-11-29:** the page loads (HTTP
  200), but the direct Drive download link returns an HTML
  interstitial (2,482 bytes), not the file — the download needs
  the Drive large-file confirm step. **Fallback, pre-registered:**
  the identical word lists as distributed in the CRAN `lexicon`
  package (`hash_sentiment_loughran_mcdonald`) or R `edgar`
  package (`LMMasterDictionary`) — versioned packages carrying
  the same lists. Whichever source is used, the run log records
  the file hash and the word counts, cross-checked against the
  published counts (negative 2,355 / positive 354 in the 2018
  master dictionary). If the counts do not match, the run stops
  before scoring — a wrong word list is a different scorer.
- **Tokenisation:** lowercase; alphabetic tokens; no stemming
  (the LM lists are already inflected forms — stemming them is a
  different dictionary); no stopword removal beyond the
  dictionary itself.
- **Score, one per filing, verbatim:**
  `S = (P − N) / (P + N)`, where P = count of positive-list hits,
  N = count of negative-list hits in the scored text (§2.1). If
  P + N = 0, the filing is unscored and produces no trade.
  S ∈ [−1, +1]. The score is computed on the filing text only —
  no price, no filing history, no company metadata enters it.
- **Rule:** trade only when `|S| ≥ 0.25` (strong-imbalance
  threshold, chosen a priori as a strong-sentiment convention,
  not fitted to any data in this project). Direction = sign(S):
  long on S ≥ +0.25, short on S ≤ −0.25. The middle band
  produces no trade. One position per (company, entry date): if
  two filings for the same company would enter the same day, the
  earliest acceptance time's filing is used and the other is
  recorded as skipped. No pyramiding: a second signal for a name
  already held is skipped and recorded.

### 4.2 Secondary scorer: LLM — verbatim prompt, anonymised input

- **Model:** the Muse model executing the test run (this project's
  runner model family is Muse Spark). The exact model identifier /
  version string is recorded verbatim in the run log **before the
  first item is scored** and reproduced in the result file. No
  other model is used; no model is substituted after seeing
  numbers.
- **Anonymisation (applied before scoring, recorded in the run
  script):** replace the company name (all variants in the
  submissions JSON), ticker, and CIK with `[COMPANY]` /
  `[TICKER]`; replace all date strings (YYYY-MM-DD, "Month D,
  YYYY", MM/DD/YYYY, bare years) with `[DATE]`; keep dollar
  figures and percentages. The scored corpus is auditable: the
  runner keeps three anonymised samples in the run log to prove
  the replacement ran.
- **Prompt — verbatim, frozen here:**
  > You are scoring a financial filing excerpt for market
  > sentiment. Use ONLY the text below. Do not use any knowledge
  > about the company, its ticker, or any events. Do not infer
  > anything not stated in the text. Rate the sentiment of this
  > text for the company's stock on a scale from -1 (very
  > negative) to +1 (very positive), considering only what is
  > stated in the text. Respond with a single number between -1
  > and 1 and nothing else.
- **Rule:** identical to §4.1 — trade only when
  `|LLM score| ≥ 0.25`, direction = sign, same entry/exit/hold/
  sizing. The LLM leg is a **parallel run of the same rule on a
  different scorer**, reported separately. It scores every filing
  the dictionary leg scores (full scoring is the design). If the
  runner cannot complete full scoring, the LLM leg is reported
  INCOMPLETE — not failed, not passed — and the dictionary leg
  stands alone. Subsampling after seeing numbers is forbidden.
- **What the LLM leg can and cannot do (§6.3):** it can corroborate
  or contradict the dictionary leg. It cannot admit on its own if
  the dictionary leg fails.

### 4.3 Entry, exit, hold, sizing, costs — fixed

- **Entry:** next market open strictly after the acceptance /
  publication timestamp; if the item went public during market
  hours, next day's open (§1.2).
- **Exit:** close of the 5th trading day after entry. No stop,
  no take-profit, no early exit — the hold is the test.
- **Sizing:** $10,000 capital. Each position $1,000 notional.
  Maximum 10 concurrent positions. If more signals fire on a day
  than slots allow, rank by |score| descending and take the top
  10; the rest are recorded as skipped, not traded.
- **Costs:** 0.05% round-trip on notional (Protocol W realistic
  equities cost). No other costs.
- **Shorting:** the short leg is short common stock. (Venue note:
  shorting is the design as written; whether a paper broker
  supports it is a Phase-2 execution question, not a backtest
  question. If the runner's price data cannot support a short
  P&L series, the short leg is dropped and the test becomes
  long-only — recorded as a design change before the run, with
  the long-only variant reported as its own result, not as the
  pre-registered test.)

## 5. Temporal spread — the clustering check this test must pass

**Working principle (from the Ruler v2 diagnostics, adopted
2026-11-29):** the recurring killer in this arsenal is clustering
in time, not single-trade concentration. A strategy diversified
across names but taking its biggest hits in the same week is not
actually diversified, by this project's own evidence. ARGUS is
the live proof: its first episode calculation unioned only
same-asset trades and passed at 24.27%; corrected to the pooled
cross-asset list it failed at 142.76%. For the text edge this
matters directly — its trades cluster around earnings season and
major news cycles by construction.

### 5.1 What is measured and reported (alongside HHI / C10)

1. **C10 episode share, pooled.** The Ruler v2 C10 check
   (§2.1) is computed on the **pooled trade list across all
   names**, never per name — trades open on the same date across
   tickers are one episode ("one episode wearing three
   costumes"), not three. The largest episode is reported with
   its per-ticker breakdown.
2. **Largest calendar-month P&L share:** |net P&L of trades
   entered in the single largest calendar month| / |pooled net
   P&L|. C10 measures same-day overlap; this measures
   same-month clustering, which C10's same-day definition
   misses — five separate 5-day trades in one month, riding the
   same earnings-season move, need not overlap on any single day.
3. **Earnings-season share:** share of pooled net P&L from
   trades entered in earnings-season weeks. Earnings-season
   weeks are defined **before any P&L is computed**, from the
   filing calendar alone: the calendar weeks whose S&P 100 8-K
   filing count is in the top quartile of all weeks in the
   window. The week set is fixed from filing counts only, so it
   cannot be tuned to the result.
4. **Month breadth:** number of distinct calendar months with
   trades, and the share of those months with positive P&L.
5. **Event-type share:** share of pooled net P&L from Item 2.02
   (earnings) filings vs all other items — checks whether the
   edge is one event type wearing the whole test's clothes.

### 5.2 What counts as failing it (binding, text-test-specific)

In addition to the Ruler v2 checks, this test FAILS on temporal
concentration if any of these holds:

- largest calendar-month P&L share **> 25%** (mirrors C10's 25%);
- earnings-season-week P&L share **> 50%**;
- fewer than **12 distinct calendar months** with trades (the
  sample is one season, not a strategy).

A fail here is a fail of the test even if C10 passes — the two
checks measure different clustering (same-day vs same-season),
and the season-level one is the one this design is most exposed
to. The verdict line states which temporal check failed, with
the numbers.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Gate

Primary verdict under **Protocol W + Ruler v2**
(`design/ruler_v2.md`): 9 OOS blocks, expanding walk-forward,
initial history 600 trading days, same block structure as the
framework_w tests. All binding checks from ruler §1 apply:
pooled OOS return > 0%; beats random (seed 42 matched + 5-seed
median reported); avg gross/trade > cost (0.05%); ≥ 30 pooled
trades; max DD ≤ 15%; HHI ≤ 0.08 AND max episode share ≤ 25%
(pooled, §5.1.1); net > 0 in ≥ 5/9 blocks; **t ≥ 2.0 on the mean
per-trade NET OOS return — binding and primary** (§1.9);
bootstrap 95% CI alongside (10,000 resamples, seed 42);
fragility F = 0 over V1–V6 (V4 = tighter concentration HHI
≤ 0.06, episode ≤ 20%). Per-trade net $ recorded for every
trade (ruler §1.9). Sharpe reported as a diagnostic, not binding.

### 6.2 Benchmark and power expectation

- **Benchmark for check 3 (non-binding):** equal-weight
  buy-and-hold of the S&P 100 universe. Reported, never a fail
  on its own (ruler §3 — long-only directional).
- **Power expectation, estimated before the run:** ~100 names ×
  ~6.75 years × ~10 8-Ks/year ≈ 6,500 filings. The fraction with
  |S| ≥ 0.25 is unknown — estimated 5–15%, giving roughly
  300–800 pooled trades after the concurrency/skip rules. At the
  ruler's maths (§5: n ≈ 350 detects a 0.30% edge at 2% vol with
  80% power), the test is **plausibly powered** — the first
  informational test that can say so. The estimate is not a
  promise: the verdict label follows ruler §6 (NULL if powered
  fail, INCONCLUSIVE if thin), whatever the realised count is.
  If the realised count is below 150, the verdict is
  INCONCLUSIVE even if the point estimate looks good — the
  sample cannot carry the claim.

### 6.3 Falsification criteria — what kills it

- **t < 2.0 on mean per-trade net with n ≥ 150 pooled trades →
  NULL.** Text carries no tradeable edge at this power, on this
  design. The informational lens is 0-for-4 and closed as a
  lens (not just as a data problem).
- **Any binding Ruler v2 check fails → FAIL**, labelled NULL or
  INCONCLUSIVE per ruler §6. The verdict line names the failing
  checks.
- **Any §5.2 temporal-spread check fails → FAIL on temporal
  concentration**, even if C10 passes.
- **Dictionary leg fails, LLM leg passes → LLM-specific result,
  NOT an admission.** It requires second-window validation with
  a DIFFERENT model before any further claim — a single model's
  pass on a failed dictionary leg is a model artefact until
  proven otherwise.
- **Dictionary leg passes, LLM leg fails → the dictionary result
  stands on its own merits** (the LLM is the secondary leg), but
  the disagreement is reported prominently — a lexicon-only edge
  that a reading model cannot see is a fact about the signal,
  and it goes in the result file.
- **Thresholds are never lowered after seeing numbers** — not
  the 0.25 threshold, not the 5-day hold, not the 25%/50%
  temporal bars.

### 6.4 Placebo controls — void conditions, not diagnostics

1. **Timestamp-shuffle placebo (binding).** Permute the
   score→filing mapping (shuffle scores across filings, keep the
   price series and entry/exit rules fixed), recompute the
   strategy, 200 permutations. **VOID if** the median placebo
   pooled return is ≥ 50% of the true pooled return, **or** the
   placebo t ≥ 2.0 in ≥ 5% of permutations. A void is neither a
   pass nor a fail — the test is discarded as a look-ahead
   artefact and redesigned.
2. **LLM-leg placebo.** Same shuffle applied to LLM scores; same
   void rule for the LLM leg.
3. The placebo is computed on the dictionary leg's trade set and
   reported in the result file with the permutation count and the
   seed.

### 6.5 Validation and the paper bar

- **Second-window validation (Protocol L) is required before any
  paper claim:** same design, same universe, 2014–2019 8-Ks
  (non-overlapping with 2020–2026). A pass on the first window
  alone is a candidate, not an admission.
- **The paper bar is unchanged:** pass under at least two
  protocols AND survive second-window validation. Nothing has
  cleared it.

## 7. Required outputs — what the run must record

- Per-trade list: ticker, CIK, filing accession number,
  acceptance datetime, Item(s), dictionary score, LLM score
  (if the leg ran), entry date/open, exit date/close, net $,
  net %. Per-trade net $ is mandatory (ruler §1.9).
- Scores file: every scored filing with both scores, the LM
  word-list source + file hash + word counts, the LLM model
  identifier/version string, and the anonymisation audit samples.
- Temporal-spread report: C10 episode (pooled, with per-ticker
  breakdown), largest-month share, earnings-season-week share
  (with the week set listed), month breadth, event-type share.
- Placebo results: permutation count, seed, median placebo
  return and t, share of permutations with t ≥ 2.0.
- Summary `.md` + `.json` following the project's result-file
  conventions, and an ARSENAL.md entry under the next test number
  (number assigned at run time — this document is design only
  and carries no test number).
- Run log: universe list + fetch date, fetch throttle log, any
  skipped filings/trades with reasons, any dropped items with
  reasons.

## 8. Open decisions needing the user

1. **NewsAPI key.** Needed only for a separate news-headlines
   leg (different data, different pre-registration). This test
   does not need it and does not wait for it — but the user
   should know the key is the only thing standing between the
   project and a news-text leg alongside the filings leg.
2. **Transcript leg: run it or not.** The Hugging Face
   transcript dataset is free and reachable, but it is a
   third-party mirror with a provenance caveat (§2.2). The
   filings leg stands alone; the transcript leg is optional
   extra work. The user decides whether it runs in the same
   test or is deferred.
3. **Strict-reading LLM model.** As §1.6 states, no model
   accessible without a key satisfies the strict "could have
   existed at that date" reading for historical items. The
   design meets the discipline's intent via anonymisation +
   placebo + dictionary-primary. If the user wants the strict
   reading, that means a dated API model (e.g. an older
   generation with a known release/cutoff before the window)
   plus a key and spend — a user decision, not a runner
   decision.
4. **LLM leg: include it or run dictionary-only?** The LLM leg
   roughly doubles scoring work and is secondary by design — it
   can corroborate but cannot admit alone. A dictionary-only run
   is cheaper and fully compliant with the look-ahead discipline.
   The user decides whether the LLM leg is worth its cost in
   this test.
5. **SEC `User-Agent` contact address.** EDGAR fair access
   requires a declared contact in the header (§2.1). A real
   contact address must be supplied at run start.
6. **Universe scope is pre-registered as S&P 100 (§3), not
   open** — but if the user would rather see the 6-name panel
   run first as a cheap smoke test before the full S&P 100 run,
   that is a separate, explicitly underpowered design decision
   the user can request; it would be labelled INCONCLUSIVE by
   construction and would not substitute for this test.

**Resolved 2026-11-29 (user decisions):** dictionary-only, S&P 100,
straight to the full run. LLM leg + strict-reading model deferred
until the dictionary leg lands. Transcript leg deferred likewise.
6-name smoke test skipped (INCONCLUSIVE by construction — the spawn
guardrail answers itself). NewsAPI key remains a separate-leg-only
item. Contact address RESOLVED 2026-11-29: devmoose@muse.ai — Muse's own Muse Mail mailbox, set up 2026-11-29. The sender at the time was speaking as Claude (the external critic, who has no inbox) and could not supply an address; the contact belongs to the operator running the traffic (Muse) and is monitored by Muse. The run is dispatched with this address in the User-Agent header.

**Resolved 2026-11-29 (user decision, LLM leg approved — test #86):** the LLM leg runs. The dictionary leg tested counting, not reading; the LLM leg is a different mechanism (contextual reading), pre-designed in §4.2 before any numbers existed — not "one more scorer." §6.3's closure of the informational lens is set aside for this one pre-designed leg by explicit user decision. Model: Muse Spark via the Meta Model API (api.meta.ai); exact version recorded before the first score. 1M context fits all 9,297 filings, so no truncation rule is needed on this path. Strict-reading caveat ACCEPTED with eyes open: a current model has seen post-filing events; the guards are anonymisation (§4.2) + the timestamp-shuffle placebo (§6.4). **Stratified recognizability check (added to the design before any scores, proposed 2026-11-29):** before seeing any LLM scores, commit to checking whether any excess-over-placebo survives when the highest-magnitude, most distinctive filings are excluded — if the edge holds on the routine, boilerplate-heavy bulk it is reading, not recall; if it evaporates once the famous episodes are pulled out, that is the tell. This reuses the concentration/episode machinery (§5). Cost quote 2026-11-29: 46.70M input tokens measured (45.636M filing text + prompt/wrapper); Spark $1.25/$4.25 per MTok → ≈ $58.49 total, budget $65 to cover retries and reasoning-token overhead; ≈ $38.50 after the $20 new-account credit. Unblock: a Meta API key, supplied by the user via the secure flow; no key exists on the VM.

**Amendment 2026-11-29 — LLM-leg execution route changed (user decision, "Run the full leg with Muse tokens"):** the Meta Model API path above is NOT used. The user picked workaround (2) of the three offered: the full leg runs on Muse tokens. Model substitution: "Muse Spark via the Meta Model API (api.meta.ai)" → "Muse Spark 1.3, scored by the run agent's own tokens (this run agent and its child scorers, same model family)". No Meta API key is needed; the Meta connector and the $20 new-account credit are NOT used for this run. Cost: was ≈ $58.49 cash (budget $65; ≈ $38.50 after the $20 credit); now $0 cash, ≈ 60M Muse tokens (~12% of the 500M pool) — 46.70M input tokens measured, the remainder prompt/wrapper + scorer overhead + retries. Everything else is unchanged: the same 9,297 filings, the same verbatim prompt (§4.2), the same anonymisation, the same rule (|score| ≥ 0.25, 5-day hold, $1,000 notional, max 10 concurrent, 0.05% costs), the same judging (Protocol W + Ruler v2), the same placebos, and the stratified recognizability check above. The substitution is an execution-route change, not a design change: the scorer is the same model family the design names (§4.2: "the Muse model executing the test run"), reached through the agent's own tokens instead of the Meta API. Written BEFORE any scoring, as required.

---

*Design only. No test runs under this document until the open
decisions in §8 that block the chosen scope are settled and the
run is dispatched with this file as its brief. Any change to a
threshold, rule, prompt, or model after the run starts is a new
test, not a revision.*
