# Test #113 — GitHub developer activity → token returns

**Status: FROZEN 2026-12-01.** Pre-registered before any signal exists. Deviations D-1–D-4 recorded below, all before any signal. No deviations at freeze beyond those four.
**Verdict rule:** see §6. Run once. No tuning after seeing numbers.

## Guardrail

If this comes back positive, it rules out that developer activity carries no leading information for token returns — i.e. that dev momentum is fully priced the moment it happens.

## §0 The route change — D-1, frozen here (read first)

The coordinator brief specified LOCAL GIT CLONES as the data route (the GitHub REST API is rate-limited from this VM unauthenticated — 403, shared egress IP exhausted the 60/hr anonymous quota — but shallow `git clone --depth 1` worked in the ideation pass).

**That route is not usable by this coordinator.** A live clone test (`git clone --filter=blob:none --no-checkout` of litecoin-project/litecoin) succeeded technically — 32 MB in 63 s, `git log` parsed 4 commits / 3 authors over 2025-10-01 → 2026-01-01 — but the cloned content failed a system execution-risk check, and the instruction attached to it prohibits running, cloning, checking out, or processing that content, with no exceptions to be made on the coordinator's own authority. The clone was removed unprocessed (`rm -rf`, verified gone). No git command was run on any other repo, and no cloned content was read, moved, or used.

**Frozen replacement route (D-1): Santiment GraphQL, `dev_activity` + `dev_activity_contributors_count`, no key, no signup.** Verified live from this VM at design time (see §1): full daily history back to 2018-01-01 for 21 of 22 tested slugs, keyless, on the SANAPI FREE plan. The hypothesis is unchanged — developer activity as the input — only the pipe changed: Santiment's pre-computed aggregation of public GitHub events instead of raw `git log` counts parsed locally.

**Disclosed limitation of the replacement:** Santiment's `dev_activity` is a proprietary aggregation of public GitHub development events (their event filter is not public). The values are a function of the public commit history, so a value dated D reflects events dated D — the timing is inherently point-in-time — but the exact filter could have changed over time, and a filter change would restate history. Two mitigations, both frozen: (a) the signal is a 90-day *growth ratio* (§3), which cancels any filter change that scales all values equally; (b) the verification log records Santiment's values on the frozen anchors (§9a) so a future re-fetch can detect restatement. The residual risk — a filter change that alters the *time profile* of the series — is disclosed, not hidden. No other keyless route was found: GitHub REST is rate-limited, a free personal access token is a user-created credential (noted as the unblock for the clone/API route, DO NOT create one), and GH Archive would require scanning ~78,000 hourly files (2018–2026, order 10 TB) to extract ~34 repos.

## §1 Sources, universe, metrics

- **Primary source (signal + ranking): Santiment GraphQL**, `https://api.santiment.net/graphql` (POST, no key, SANAPI FREE plan). No signup, no spending, no accounts, no API keys. Verified live 2026-12-01: `dev_activity` daily for bitcoin 2018-01-01 = 12.0 through 2026-10-29 = 146.0; `dev_activity_contributors_count` daily for bitcoin 2018-01-01 = 9.0; `marketcap_usd` daily for bitcoin 2018-01-01 = $229,119,155,396, tron = $3,398,826,510, sui 2024-01-01 = $927,424,889, aptos 2024-01-01 = $3,056,402,861. One transient `RemoteDisconnected` on the first python attempt — retried with curl, succeeded; the fetch script retries transient failures with backoff (see §9).
- **Prices: CoinMetrics Community API**, `https://community-api.coinmetrics.io/v4/timeseries/asset-metrics`, metrics `PriceUSD` only (D-2). Free, no key, no signup. Documented limit 10 req / 6 s; observed 403s under rapid sequential calls from this VM — fetch paced at ≥ 8 s between requests with retry-on-403 and resume from checkpoint (see §9). Terms CC BY-NC 4.0, no persistence restriction found. Verified live: BTC PriceUSD 2018-01-01 = $13,464.65; ETH = $756.07; XRP = $2.01; LTC = $224.82; ADA = $0.737.
- **Cross-check only: CoinGecko markets endpoint** (`/coins/markets`, 200 live 2026-12-01, top 30 by market cap). CoinGecko does NOT serve price history keyless beyond 365 days: `/market_chart?days=max` → **401**, `days=365` → 200 (366 points) — verified live (D-2). CoinGecko is not used for any series in this test.
- **Ranking (D-3): Santiment `marketcap_usd`, NOT CoinMetrics `CapMrktCurUSD`.** CoinMetrics market cap is null on the free tier for several mid-caps (verified: trx, sui, inj, imx, grt, apt return PriceUSD but `CapMrktCurUSD: null` on 2024-01-01; uni/mkr/icp return values). Santiment `marketcap_usd` returned values for every slug tested. Ranking by it is point-in-time (value dated D, used at D).

### Seed list (frozen — 34 assets, CoinMetrics code → Santiment slug)

| Code | Slug | Code | Slug |
|---|---|---|---|
| btc | bitcoin | near | near-protocol |
| eth | ethereum | uni | uniswap |
| xrp | xrp | avax | avalanche |
| bnb | binance-coin | dot | polkadot-new |
| sol | solana | trx | tron |
| doge | dogecoin | xmr | monero |
| ada | cardano | zec | zcash |
| link | chainlink | hype | hyperliquid |
| xlm | stellar | sui | sui |
| bch | bitcoin-cash | apt | aptos |
| ltc | litecoin | atom | cosmos |
| aave | aave | etc | ethereum-classic |
| algo | algorand | icp | internet-computer |
| xtz | tezos | hbar | hedera-hashgraph |
| eos | eos | vet | vechain |
| mkr | maker | grt | the-graph |
| inj | injective-protocol | imx | immutable-x |

Notes: `apt` is the CoinMetrics code for Aptos ("aptos" → HTTP 400). `dot` maps to Santiment slug `polkadot-new` ("polkadot" returns null). `avax`/`dot`/`near` returned 0 rows for 2018-01-01 → 2018-01-03 on CoinMetrics — valid codes, pre-launch (all three launched 2020); they enter when their data starts, per the mechanical rule below. No stablecoin is in the seed list (usdt, usdc, dai, usde, usds, rlusd, xaut all excluded by construction — pegged prices make them untradeable as a signal). Checked at design time and excluded for no Santiment slug: filecoin, render-token, arbitrum, optimism, polygon, starknet (all returned null / "not an existing slug").

### Universe rule (mechanical, per month-end D)

1. Rank the 34 seed assets by Santiment `marketcap_usd` on D. Take the top 30.
2. Eligibility (all must hold): (i) `dev_activity` history ≥ 180 days before D; (ii) `dev_activity_contributors_count` history ≥ 180 days before D; (iii) CoinMetrics `PriceUSD` available on D+1 and D+31 (checked at build; a missing price skips that trade, recorded as a skip).
3. If fewer than 10 assets are eligible at D, the month is skipped (counted as a skip, not a trade).

## §2 Timing / point-in-time

- Santiment daily values are dated by the GitHub event date. A value dated D reflects commits dated D and is final once day D ends; the signal uses data through month-end D and enters at the D+1 close, so no look-ahead: the signal uses only values dated ≤ D, which are knowable before the D+1 close.
- Crypto trades 24/7, so "close" is the CoinMetrics daily `PriceUSD` (00:00 UTC reference). Entry and exit both at daily closes. The brief's "first trading day after month-end" is D+1 for a 24/7 market — frozen as D+1.
- OOS window: signal dates (month-ends) 2018-01-31 → 2026-10-31. Entries run D+1; exits run to their natural close past the window end (last cohort exits 2026-12-01). There are **no window-end forced closes** by design.

## §3 The signal (ONE construction, frozen here)

At each month-end D, for each eligible asset:

- **Dev-activity growth:** `g_dev = mean(dev_activity, D−89..D) / mean(dev_activity, D−179..D−90) − 1`. Each 90-day window must contain ≥ 80 valid (non-null) daily values. If the prior-90-day mean is 0 (no activity in the base window), the asset is **ineligible that month** — growth off a zero base is undefined, and young chains with zero prior activity are exactly the ones whose growth would be infinite.
- **Contributor growth:** `g_con = mean(dev_activity_contributors_count, D−89..D) / mean(dev_activity_contributors_count, D−179..D−90) − 1`, same validity rules.
- **Score:** `s = (z(g_dev) + z(g_con)) / 2`, where z is the cross-sectional z-score across eligible assets that month (sample sd, ddof=1). Both components are required — an asset missing either score is ineligible that month.
- **Trade:** long the top decile by s: `k = max(2, ceil(0.10 × n_eligible))`. Ties broken by CoinMetrics asset code, alphabetical ascending (deterministic). **Long-only** (ground-zero design: the short leg keeps killing everything; no short in this test).
- **Size:** $1,000 per position. Max 10 concurrent (cohorts are monthly with 30-day holds, so at most ~2 cohorts overlap).
- **Entry:** D+1 close. **Exit:** D+31 close (30-day hold, 30 daily returns).
- **Expected n:** ~105 month-ends × 2–3 positions ≈ 210–315 trades. At realised per-trade σ ≈ 8% (monthly crypto holds), n = 250 → detectable edge at 80% power δ = 2.8σ/√n ≈ 1.4%/trade; t ≥ 2.0 implies δ = 2σ/√n ≈ 1.0%/trade. This test can only detect large edges — stated before the run.

## §4 Execution, sizing, costs

- **Book:** $10,000. Position notionals are fixed ($1,000) and do not compound with equity — same convention as prior tests.
- **Costs:** **0.10% of position notional per trade, charged once at exit (D-4).** Disclosure: the coordinator brief listed "Costs 0.05%"; Ruler v2 §1 check 4 assigns **0.10% to crypto spot** (0.05% is the equities/FX/futures rate). The ruler's asset-class rate governs — charging the equities rate on crypto would understate the asset class's realistic cost. The brief's 0.05% is tested as fragility variation V2 (half costs). Gross return = price return over the hold; net return = gross − 0.10%.
- **Equity curve:** daily mark-to-market. Each open position is marked at each day's PriceUSD close; equity = $10,000 + realised net $ + open MTM $. Max drawdown is computed on this daily series. Final equity must equal $10,000 + pooled net $ (asserted in verification).

## §5 OOS window, blocks, warm-up

- **OOS window:** signal dates 2018-01-31 → 2026-10-31 (entries). Warm-up is inside the window: the first signal date is 2018-01-31, but eligibility (180 days of dev history) binds per asset — BTC/ETH and the other early assets have Santiment history from 2015+, so the first cohorts are small by construction and are reported as such, not backfilled.
- **Blocks (Protocol W):** 9 equal calendar spans over 2018-01-01 → 2026-10-30, trades bucketed by ENTRY date. Block boundaries are computed in the engine and reported.
- **Power (pre-run statement):** see §3. **< 150 pooled trades = INCONCLUSIVE-scale, not a fudge.**

## §6 Gate, A1, placebo, fragility, verdict

- **Gate:** Ruler v2, all nine rows counted. Check 1 pooled return > 0. Check 2 beats random (A1, binding seed 42). Check 3 beats benchmark — benchmark is **EW buy-and-hold of the eligible universe** (per-date formation, equal weight among eligible assets at month start, monthly rebalanced, 2018-01-31 → 2026-10-31); non-binding. Check 4 avg gross/trade > 0.10% (the charged cost). Check 5 ≥ 30 pooled trades. Check 6 max DD ≤ 15% (daily-MTM equity curve). Check 7 concentration: HHI ≤ 0.08 AND largest month-close share ≤ 25% AND largest quarter-close share ≤ 40% (both excluding window-end forced closes — none exist by design), denominator guard §2.2 (|pooled| < $500 → shares not adjudicable, check 7 not read). Literal C10 (episode share) is a reported diagnostic only. Check 8 ≥ 5 of 9 blocks positive. Check 9 t ≥ 2.0 on mean per-trade NET.
- **A1 (random ablation, binding check 2):** seeds {42, 7, 123, 2024, 555}. Each seed re-runs the engine with the signal replaced by random assignment preserving per-month counts: each month, a random same-count set of longs drawn from that month's eligible set. Per seed report pooled_ret, t, n, gate_score. Binding comparison is seed 42; the 5-seed median is reported so a seed artefact is visible.
- **Placebo:** 200 permutations, seed 42. Within each month, permute the scores across eligible assets and rebuild trades with the same rules; compute pooled return + t per perm. Void triggers V-1 (real pooled return ≤ median placebo), V-2 (median placebo ≥ 50% of real), V-3 (≥ 5% of perms with t ≥ 2.0). Any trigger fires → VOID.
- **Fragility V1–V6 (ruler §4):** V1 cost 0.30%, V2 half costs (0.05%), V3 DD limit 25%, V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%), V5 6 blocks (≥ 4/6 positive), V6 random median of seeds {42, 7, 123} (median A1 pooled return < A0 pooled return). **F = number of variations whose pass/fail differs from the base verdict** (either direction).
- **Verdict labels:** PASS if all 8 binding checks pass AND placebo does not void (FRAGILE if F > 0 — earns second-window validation, not admission). VOID if placebo voids (regardless of gate tally). FAIL NULL if powered (n ≥ 150) and any binding check fails. FAIL INCONCLUSIVE if n < 150. The paper bar (≥ 2 protocols + second-window validation) sits above this ruler and nothing has cleared it.

## §7 Benchmarks and diagnostics reported

- EW buy-and-hold of the eligible universe (per §6 check 3) — diagnostic only.
- Monthly-portfolio t (t-stat of monthly net portfolio returns, $ basis / $10,000).
- Turnover: monthly mean (notional traded / $10,000).
- Top-5 share of winners' gross (diagnostic), HHI, episode share + date + dollars (diagnostic), month/quarter close shares with and without window-end (no forced closes exist; both figures coincide — report both anyway).
- Bootstrap 95% CI on mean per-trade net return (10,000 resamples, seed 42).
- Per-month decomposition: n_eligible, k longs, mean score of longs, skipped months with reasons.

## §8 Edge cases / missing data (frozen)

- Missing daily Santiment values: a 90-day window with < 80 valid days → that component not computed for that asset that month. Null marketcap_usd on D → asset unranked that month (cannot be top-30; recorded).
- PriceUSD missing on entry/exit date → use the next available close within 3 days, else skip the trade (recorded as a skip).
- PriceUSD ≤ 0 or null → asset excluded that date. A month with < 10 eligible assets → skipped (counted).
- No position is ever resized, averaged, or re-entered mid-hold. No stop-loss, no take-profit, no early exit. The ONLY exit is the scheduled D+31 close.

## §9 Build order

1. Fetch panels (Santiment: one query per slug, three metrics, 2017-07-01 → 2026-12-01, to cover the 180-day warm-up; CoinMetrics: one request per asset, PriceUSD, 2018-01-01 → 2026-12-01), save raw JSON + built panel CSVs. Pace Santiment at ≥ 1 s between requests, CoinMetrics at ≥ 8 s, retry transient failures (incl. HTTP 403/429/RemoteDisconnected) with exponential backoff up to 5 attempts, resume from per-asset checkpoint files — never re-fetch completed assets.
2. Data verification log (anchors §9a, coverage per asset-metric, missing rates, slug-resolution outcomes, CoinMetrics code-resolution outcomes, Santiment-vs-CoinMetrics price cross-check on 5 dates).
3. Smoke run on the first 2 years of signal dates (discarded, verifies the engine end-to-end).
4. ONE full run. Independent recomputation of every headline number from the saved CSVs.
5. Report + ARSENAL.md entry. Parent does the landing (index row, frontier, grading).

### §9a Verification anchors (all checked live 2026-12-01)

- Santiment dev_activity BTC 2018-01-01 = 12.0, 2018-01-02 = 31.0, 2026-10-01 = 183.0, 2026-10-29 = 146.0.
- Santiment dev_activity_contributors_count BTC 2018-01-01 = 9.0.
- Santiment marketcap_usd BTC 2018-01-01 = $229,119,155,396; TRX 2018-01-01 = $3,398,826,510.
- CoinMetrics BTC PriceUSD 2018-01-01 = $13,464.65; ETH = $756.07; XRP = $2.01; LTC = $224.82; ADA = $0.737.
- CoinGecko markets top 30 fetched 2026-12-01 (BTC $1.201T, ETH $202.9B); market_chart days=max → 401, days=365 → 200 (366 points).
- GitHub REST API 403 rate-limited (ideation pass). Git clone of litecoin-project/litecoin succeeded technically (32 MB, 63 s; git log parsed 4 commits / 3 authors, 2025-10-01 → 2026-01-01) but the cloned content failed an execution-risk check and was removed unprocessed — see §0 / D-1.
- Santiment breadth, Jan 2018 (30 of 31 days returned; Jan 31 absent, interval end exclusive): data for 21 of 22 tested slugs; polkadot → null (use polkadot-new, works); filecoin / render-token / arbitrum / optimism / polygon / starknet → null ("not an existing slug").
- CoinMetrics CapMrktCurUSD null on free tier for trx / sui / inj / imx / grt / apt (2024-01-01) — see D-3. CoinMetrics "aptos" → HTTP 400; valid code is "apt".

## Deviations

- **D-1 (pre-signal):** data route changed from local git clones to Santiment GraphQL `dev_activity` + `dev_activity_contributors_count` — clone route prohibited by a system execution-risk check on the cloned content (§0). Hypothesis unchanged. Santiment's proprietary event filter disclosed as a limitation.
- **D-2 (pre-signal):** prices from CoinMetrics `PriceUSD`, not CoinGecko — CoinGecko `market_chart?days=max` returns 401 without a key, so it cannot serve 2018–2026 history keyless. CoinMetrics verified with full history; CoinGecko markets used only as a cross-check of the current ranking.
- **D-3 (pre-signal):** ranking by Santiment `marketcap_usd`, not CoinMetrics `CapMrktCurUSD` — the latter is null on the free tier for several mid-caps (trx, sui, inj, imx, grt, apt).
- **D-4 (pre-signal):** costs 0.10% per Ruler v2's crypto-spot rate; the brief's 0.05% is fragility variation V2 (half costs).
