# Test #116 — Stablecoin supply growth as crypto market timing

**Status: FROZEN 2026-12-01. BLOCKED at Stage-0 power gate — no run, no verdict,
no signal traded, no prices fetched.** The design shape below is frozen as it
would have run; the Stage-0 section (§3) records the block. No signal was
computed at any point (the Stage-0 analysis uses the supply series alone —
episode counts and durations — never a price or a return).

## §0 Hypothesis and guardrail

Stablecoins are the on-ramp: new money enters crypto by minting USDT/USDC and
leaves by redeeming them. Supply growth is a direct measure of capital inflow,
visible before that capital is deployed into BTC/ETH. The payer is the
market's slowness to price the inflow while it sits in stablecoins.

**What is new.** The input is a supply series (the money stock of crypto), not
a price series and not an exchange-flow series. #110 tested on-chain flows and
network metrics; stablecoin *supply* is a distinct series that #110 did not
use as its primary signal.

**Guardrail (answered before running).** If this comes back positive, what does
it rule out that we don't already know? It rules out that stablecoin supply
growth carries no timing edge for BTC/ETH — i.e. that inflows are fully
deployed (and priced) the moment they are minted. **Clean answer: yes.** The
guardrail passes; the block in §3 is power, not the idea.

**Total supply, not exchange balances.** The input is TOTAL USDT+USDC supply
(SplyCur), not stablecoins on exchanges. No free "stablecoins on exchanges"
metric exists (probe). The design says so plainly: the signal measures
minting, not dry powder sitting on venues.

## §1 Signal and construction (frozen as it would have run)

- **Universe:** BTC primary; ETH secondary (same signal, same dates).
- **Supply:** S(t) = USDT SplyCur + USDC SplyCur (USDC = 0 before 2018-08-03,
  by the data itself; first non-zero 2018-09-10).
- **Signal:** g(t) = S(t) / S(t−30) − 1 (trailing-30-day supply growth).
  top(t) = g(t) in the top quartile of the trailing-252-day history of g.
  **Long BTC when top(t), flat otherwise.** Binary, no threshold beyond the
  quartile, no smoothing, no magnitude filter.
- **Timing (point-in-time):** the supply print dated D is available next day
  (probe: next-day availability). Entry on the first trading day after the
  print; exit when top flips false or 30 days after entry, whichever comes
  first. Each entry is ONE trade (an episode trade).
- **Book:** $10,000, fully invested when long, cash when flat. No leverage.
- **Long-only default.** No short leg (the hypothesis is inflow timing; a
  short leg would be a different test — see §6).
- **Costs:** 0.10% per completed trade, charged at exit (crypto-spot rate,
  Ruler v2 §1). Check 4: mean gross/trade > 0.10%.

## §2 Data and point-in-time check (before any signal)

- **Primary source (signal):** CoinMetrics Community API,
  `v4/timeseries/asset-metrics`, metric SplyCur, assets USDT + USDC, no key,
  no signup. Fetch: 2 requests, USDT 4,440 rows (2014-10-06 → 2026-12-01),
  USDC 3,043 rows (2018-08-03 → 2026-12-01). Anchors exact vs the probe
  (USDT SplyCur 2016-01-01 = 951,600). Full log:
  `stablecoin_supply_test116/data_verification_log.md`.
- **Prices (NOT fetched):** BTC/ETH PriceUSD from the same source was the
  planned price input (the source #110/#113 used). No price was fetched,
  because the test blocked at Stage-0 before any run existed to need one.
- **Restatement check (SplyCur):** the SplyCur rows carry NO status-time
  field — only `asset`, `time`, `SplyCur`. The probe established that only
  Exchange-category metrics carry status fields, and the April 2026 full-history
  restatement #110 found was an Exchange-category (exchange-label /
  methodology) revision. SplyCur is chain-derived total supply, not
  Exchange-category: there is no restatement metadata to check, and no
  evidence of restatement. The absence of status metadata also means a silent
  methodology revision cannot be positively excluded from the API alone.
  Residual risk is disclosed, not eliminated. Mitigation (frozen): sampled
  SplyCur values are recorded in the verification log so a future re-fetch can
  detect revision. Moot for this test, which does not run.

## §3 Window, blocks, power — STAGE-0 POWER GATE (BLOCKED)

- **Window (as it would have run):** first signal 2015-07-15 (30-day growth +
  252-day quartile warm-up from 2014-10-06) → 2026-12-01 (last fetched supply
  date). All OOS by construction (rule pre-registered, not fitted).
- **Blocks:** 9 contiguous time blocks spanning the window (check 8: net
  return > 0 in ≥ 5 of 9) — frozen, never used.
- **Power (STAGE-0 gate, computed from the supply series alone, no prices):**

  | Construction | Long days | Episodes (independent units) |
  |---|---|---|
  | Combined, trailing-252d quartile (frozen shape) | 1,245 / 4,158 (29.9%) | **54** (median 8d, max 205d) |
  | Combined, expanding quartile | 618 / 4,158 (14.9%) | **22** (median 9d, max 205d) |
  | USDT-only, trailing-252d quartile | 1,190 / 4,158 (28.6%) | **50** (median 7d, max 205d) |
  | USDT-only, expanding quartile | 584 / 4,158 (14.0%) | **15** (median 29d, max 205d) |

  An episode is the independent unit: the long/flat decision flips only at
  episode boundaries, and every trade inside one episode shares the same slow
  signal state. The top-quartile state persists — median episode 8–9 days,
  longest 205 days. The most generous honest count (54) is 36% of the 150
  bar. The block is not marginal.
- **Alternatives considered and their gate arithmetic (documented, not run):**
  - *1-day holds (each long day = one trade):* 1,245 / 618 long days by
    count — but NOT effectively independent. The #115 precedent counts daily
    trades because its signal (ΔP25) refreshed daily, a new draw each day;
    this signal is a 30-day growth ratio whose top-quartile state persists for
    weeks. Counting each long day would treat one slow decision as hundreds
    of independent ones. It also contradicts the frozen design shape's
    30-day hold. Rejected.
  - *Long/short (top + bottom quartile):* bottom-quartile episodes are 83
    (combined, trailing-252d); top + bottom = 137 < 150 — still fails, and
    it violates the long-only default and the hypothesis. Rejected.
  - *Cross-asset (BTC + ETH):* the same signal on the same dates — the
    cross-ticker episode rule (trades open on the same date across tickers
    are one episode) means ETH adds zero independent trades. Rejected.
  - *USDT-only window (2014–):* 50 / 15 episodes — fails on the longest
    available window. Rejected.
  - *7-day growth:* a different signal (weekly mint momentum, not 30-day
    inflow deployment) with its own mechanism and guardrail to state; not
    evaluated here, not a rescue of this test.
- **GATE: BLOCKED.** The frozen design shape cannot produce ≥ 150
  effectively-independent trades under any honest counting. Per the ruler,
  a run would be INCONCLUSIVE-scale (< 150) by construction, and running it
  would spend a test slot on a question the data cannot answer. **No run.
  No verdict.**

## §4 Costs and benchmark (frozen, never used)

- **Costs:** 0.10% per completed trade (crypto-spot rate, Ruler v2 §1).
  Check 4: mean gross/trade > 0.10%.
- **Benchmark (check 3, non-binding):** BTC buy-and-hold over the OOS window
  on the same price series; ETH buy-and-hold reported for the secondary leg.

## §5 Gate, placebo, fragility — Protocol W + Ruler v2 (frozen, never used)

- **Gate:** all nine ruler rows counted (`design/ruler_v2.md` §1). Binding:
  return > 0, beats-random, avg gross/trade > cost, ≥ 30 trades, max DD ≤
  15%, concentration (HHI ≤ 0.08 AND month-close ≤ 25% AND quarter-close ≤
  40%, ex window-end forced closes, §2.2 denominator guard, §2.3
  marginal-exceedance adjudication), blocks ≥ 5/9, t ≥ 2.0 on mean per-trade
  NET. Check 3 (beats B&H) reported, never a fail. Temporal spread is
  checked alongside asset spread (a strategy whose biggest hits cluster in
  the same week is not diversified, by the project's own evidence).
- **A1 (binding check 2):** shuffle the long/flat assignment across signal
  days, rebuild the trade list, compare pooled return. Seed 42 binding;
  5-seed median (seeds {42, 7, 123, 2024, 555}) also reported.
- **Placebo (200 perms):** shuffle the daily g(t) values across signal days,
  rebuild the binary signal and the trade list, compute pooled return + t per
  perm. Void triggers: **V-1** real pooled return ≤ placebo median pooled
  return; **V-2** median placebo pooled return ≥ 50% of true pooled return;
  **V-3** placebo t ≥ 2.0 in ≥ 5% of perms. A void on ANY trigger discards
  the test as an artefact — the void supersedes a gate pass (D-3 precedent:
  VOID requires all 8 binding checks to pass AND a placebo trigger).
- **Fragility (V1–V6):** V1 cost stress 0.30%; V2 half costs (0.05%); V3 DD
  limit 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤
  32%); V5 6 blocks (≥ 4/6 positive); V6 random median of seeds {42, 7,
  123}. F = number of variations flipping the verdict.
- **Verdict labels:** PASS (all binding checks + placebo clean + F = 0
  robust, F > 0 fragile); FAIL NULL if powered (≥ 150 trades); FAIL
  INCONCLUSIVE if < 150 trades; VOID if gate passes but placebo voids.
- **Paper bar (unchanged, above this ruler):** pass under at least two
  protocols AND survive second-window validation. Nothing has cleared it.

## §6 What is NOT in this test

- No 1-day-hold variant (not effectively independent; contradicts the
  30-day hold — see §3).
- No short leg, no long/short variant (different test; still fails the gate
  at 137 episodes).
- No cross-asset basket (same episodes; no independent trades added).
- No 7-day growth variant (different signal; needs its own design and
  guardrail — not run here).
- No exchange-balance variant ("stablecoins on exchanges" does not exist
  free; total supply is the input, stated in §0).
- No ETH primary (same signal, same episodes; ETH is secondary only).
