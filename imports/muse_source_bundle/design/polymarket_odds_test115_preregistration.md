# Test #115 — Polymarket Fed-odds chains as TLT timing: pre-registration

**Status: FROZEN 2026-12-01. Deviations: none at freeze.**
**Source:** pioneer ideation entry 2 (`arsenal/research/pioneer_ideation.md` §2); depth probe `arsenal/research/liquidation_polymarket_depth_probe.md` §2 (DEPTH OK).
**Guardrail:** if this comes back positive, it rules out that real-money prediction-market odds on Fed decisions carry no timing edge for Treasuries — i.e. that the rates market already prices everything the prediction market knows, at daily horizons.

## §0. The question, in one paragraph

Polymarket runs real-money markets on every FOMC decision: the price of "the Fed decreases rates by 25 bps after the [month] meeting" is a daily, tradeable probability of the next cut. The bond market prices the same public macro data — but through a different aggregation mechanism (order-book Treasuries vs crowd prediction markets). This test asks whether the daily *change* in the next meeting's implied 25bp-cut probability times TLT (long-duration Treasuries) at a one-day horizon. The input is prediction-market odds, not an asset price, and the mapping (cut odds → bond prices) is the most direct leg of hypothesis 2: cut probability up → yields down → TLT up. The election leg and the CPI leg were considered and are NOT run (see §6): the election leg fails the power gate as long/flat (~106 long trades < 150), and the CPI leg's monthly markets are thin ($11K–$98K/event) with 2-day gaps in 19-day series.

## §1. Data — verified live 2026-12-01/02 (see `polymarket_odds_test115/data/data_verification_log.md`)

### §1.1 Polymarket odds — Gamma discovery + CLOB history, no key, no signup

- **Discovery:** Gamma `/events` by tag (`fed-rates` tag 100196 + `interest-rates` tag 131, paginated, limit 100) plus direct slug lookup for the 2023 meetings (the tag was only published 2023-11-02, so the early-2023 events do not carry it). 224 distinct events enumerated; 28 monthly Fed decision events identified (see chain table §1.3).
- **Outcome rule (frozen, mechanical):** for each meeting, the market whose question matches `/decreas\w* interest rates by 25 bps/i` (strict regex — "25 bps" as a unit, so "75+ bps" and the year "2025" do not match). Yes token = `clobTokenIds[0]`. `clobTokenIds` is parsed as a list OR as a JSON-encoded string (old markets store it as a string — probe §2.1). If no market in a meeting matches, that meeting is excluded from the chain (frozen — it is not substituted).
- **History:** CLOB `/prices-history?market=<yes-token>&interval=1d&fidelity=1440`, chunked at ≤ 14 days per call (21d returns an error — probe §2.1). One point per day at ~00:00 UTC. `fidelity=1440` is mandatory (without it, `interval=1d` returns empty history for resolved markets).
- **Endpoint mechanics (probe-verified):** `/events` with `limit` > 50 needs `Accept-Encoding: gzip`; no 429 across ~200 probe requests and ~230 discovery requests; no key anywhere.

### §1.2 The chained series — construction (frozen)

For each calendar date D, let M(D) be the meeting with the smallest meeting date (event `endDate`) ≥ D such that its 25bp-decrease market has a price point at D. If that meeting has no point at D, try the next meeting by endDate; if no meeting has a point at D, there is **no signal that day (flat)**. The signal for trading day T uses the pair (p(M(D), D), p(M(D), D−1)) — **both points from the SAME meeting M(D)**. Differencing across meetings is forbidden: on roll days the new meeting's own day-over-day change is the signal (its market was already trading the day before as the second-nearest meeting). If either point is missing (gap, newly created market, history stopped before the event end), there is no signal that day (flat). No-signal days stay flat in every permutation (A1 and placebo) — a trade cannot be invented on a day with no published odds.

- **Thin-market treatment (frozen):** no volume filter. A price is a price; thin markets' prints are noisier, and that noise is part of the test, not a reason to select ex post. Gaps are handled by the no-signal rule above. The report breaks results down by year so a reader can see whether thin early-2023 markets drive anything.
- **History-stops-early quirk (probe §2.4):** some markets' history ends before the event end date. The chaining rule handles it mechanically (M(D) skips to the next meeting with a point). The build logs how often the fallback fires.

### §1.3 Chain table — 29 meetings with a 25bp-decrease market

| # | Meeting date | Event slug | 25bp-decrease market |
|---|---|---|---|
| 1 | 2023-03-22 | fed-interest-rates-march-2023 | Will the Fed decrease interest rates by 25 bps after its March meeting? |
| 2 | 2023-05-03 | fed-interest-rates-may-2023 | …after its May meeting? |
| 3 | 2023-06-14 | fed-interest-rates-june-2023 | …after its June meeting? |
| 4 | 2023-07-26 | fed-interest-rates-july-2023 | …after its July meeting? |
| 5 | 2024-01-31 | fed-interest-rates-january-2024 | …after its January meeting? |
| 6 | 2024-03-20 | fed-interest-rates-march-2024 | …after its 2024 March meeting? |
| 7 | 2024-05-01 | fed-interest-rates-may-2024 | Fed decreases interest rates by 25 bps after 2024 May meeting? |
| 8 | 2024-06-12 | fed-interest-rates-june-2024 | …after June 2024 meeting? |
| 9 | 2024-07-31 | fed-interest-rates-july-2024 | …after July 2024 meeting? |
| 10 | 2024-09-18 | fed-interest-rates-september-2024 | …after September 2024 meeting? |
| 11 | 2024-11-07 | fed-interest-rates-november-2024 | …after November 2024 meeting? |
| 12 | 2024-12-18 | fed-interest-rates-december-2024 | …after December 2024 meeting? |
| 13 | 2025-01-29 | fed-interest-rates-january-2025 | …after January 2025 meeting? |
| 14 | 2025-03-19 | fed-decision-in-march | …after March 2025 meeting? |
| 15 | 2025-05-07 | fed-decision-in-may-2025 | …after May 2025 meeting? |
| 16 | 2025-06-18 | fed-decision-in-june | …after June 2025 meeting? |
| 17 | 2025-07-30 | fed-decision-in-july | …after July 2025 meeting? |
| 18 | 2025-09-17 | fed-decision-in-september | …after September 2025 meeting? |
| 19 | 2025-10-29 | fed-decision-in-october | …after October 2025 meeting? |
| 20 | 2025-12-10 | fed-decision-in-december | Fed decreases interest rates by 25 bps after December 2025 meeting? |
| 21 | 2026-01-28 | fed-decision-in-january | …after January 2026 meeting? |
| 22 | 2026-03-18 | fed-decision-in-march-885 | Will the Fed decrease interest rates by 25 bps after the March 2026 meeting? |
| 23 | 2026-04-29 | fed-decision-in-april | …after the April 2026 meeting? |
| 24 | 2026-06-17 | fed-decision-in-june-825 | …after the June 2026 meeting? |
| 25 | 2026-07-29 | fed-decision-in-july-181 | …after the July 2026 meeting? |
| 26 | 2026-09-16 | fed-decision-in-september-762 | …after the September 2026 meeting? |
| 27 | 2026-10-29 | fed-decision-in-october-20260617190323537 | …after the October 2026 meeting? |
| 28 | 2026-12-10 | fed-decision-in-december-20260729232808632 | …after the December 2026 meeting? |
| 29 | 2027-01-28 | fed-decision-in-january-20260729233815502 | …after the January 2027 meeting? |

- **Excluded (no 25bp-decrease market — the hiking-era framing offered only "raise by 0/25 bps"):** 2023-09-20, 2023-11-01, 2023-12-13. Consequence, pre-registered: from the day after the 2023-07-26 meeting until the 2024-01-31 meeting's market is created (2023-12-08), there is no live 25bp-decrease market for any upcoming meeting — those are no-signal (flat) days, ~52 trading days.
- **Excluded (never the nearest meeting before the window ends 2026-12-31):** 2027-03-18, 2027-04-28. Meeting #29 (2027-01-28) contributes only its December 2026 prices, as the nearest meeting after 2026-12-10.
- **Excluded by construction:** the "cut by [date]?" cumulative markets (`fed-rate-cut-by` event), the "cut rates in 2023?" year market, dissent-combo markets, and all non-Fed rate events (ECB/BoJ/BoE/RBI/SARB/PBoC). Overlapping markets on the same underlying event count as ONE episode, not independent trades — the chain uses exactly one market per date.

### §1.4 Prices — TLT from Yahoo chart API

- **Source:** Yahoo Finance chart endpoint (`query1.finance.yahoo.com/v8/finance/chart/TLT`), daily bars with explicit `period1`/`period2` (the `range=max` form returns monthly bars — probe lesson from #108). Entry/exit at daily OPEN. Prices are split-adjusted, not dividend-adjusted (same as all prior tests; the dividend drag applies equally to the strategy and to the B&H benchmark, and check 3 is non-binding).
- **Verification (build step, before any signal):** bar count and date range over the window, 0 missing opens on trading days, opens positive and sane (TLT ~$80–$105 in 2023–2026; any daily move > 5% flagged and checked). Recorded in `data/data_verification_log.md`.

### §1.5 Point-in-time discipline — timestamps, never reference dates

- Each daily odds point is stamped ~00:00 UTC on its calendar date D: it is the market price at the start of D, public before the US market opens on D (09:30 ET = 13:30/14:30 UTC). The signal for trading day T (calendar date D) uses p(M(D), D) and p(M(D), D−1), both known by 00:00 UTC on D. Entry is TLT's open on T — the first open strictly after the odds points' timestamps ("odds as published at date D, trade at the next open"). Nothing is keyed to a meeting's outcome or to a reference date; the meeting date only selects WHICH market is nearest, never what its price was after the fact.

## §2. Signal — ONE construction, frozen

For trading day T (calendar date D), with M = M(D) per §1.2:

```
ΔP25(T) = p(M, D) − p(M, D−1)
```

- **Signal:** **long TLT if ΔP25(T) > 0, flat (cash) if ΔP25(T) ≤ 0** (zero is flat). Binary, no threshold, no magnitude filter, no smoothing.
- **Mechanism (pre-registered direction):** a rising implied probability of a 25bp cut means easier expected policy → lower yields → higher long-bond prices. The direction is the standard rates relationship; it is frozen here, not fitted.
- **Primary asset: TLT only.** One primary only — SPY is NOT tested as primary (its response to cut odds is ambiguous: cuts mean easier money but also signal a weakening economy; TLT is the direct rates play). No BTC primary.
- **Trade construction:** each long day is one trade. Enter at TLT's open on T, exit at the open on the next trading day, 0.05% round-trip cost charged at exit. If the signal stays long for consecutive days, the position is closed and re-entered each day — this overstates costs versus a real implementation that would hold through, so the test is a conservative lower bound on the implementable version. If T is a market holiday, there is no trade that day (entry/exit move to trading days only).
- **Book:** $10,000, fully invested when long, cash when flat. No leverage, no shorting (long-only default — the zero-sum belief-shift argument for a short leg belongs to the election leg, not this one).

## §3. Window, blocks, power — STAGE 0 POWER GATE (passed before the run)

- **OOS:** first chained price point (the 2023-03-22 meeting's 25bp-decrease market; exact first date is a data fact recorded at build — expected early March 2023) → last signal day 2026-12-31. The brief's Feb 2023 start is the earliest the probe found any Fed odds; the monthly-meeting chain's first price is the binding start, and it is determined by data availability, frozen as a rule here before any signal exists. All of the window is OOS (no in-sample fitting — the rule is pre-registered, not fitted).
- **Blocks:** 9 contiguous, roughly equal-length time blocks spanning the OOS window (~5 months each). Check 8: net return > 0 in ≥ 5 of 9.
- **Power (STAGE 0 gate, computed from the probe's depth data before any signal):**
  - Trading days in window (Mar 2023 → Dec 2026): ~965.
  - Less the no-signal hole (2023-09-21 → 2023-12-07, no live 25bp-decrease market): ~52 trading days → ~913 signal days.
  - Less gap days (thin early markets carry occasional 2–3 day gaps; ≤ ~3%): ~885 signal days.
  - Long days ≈ 50% (the sign of a daily probability change is roughly balanced): **~440 pooled long trades maximum feasible**.
  - Stress: even at a 50% haircut for unforeseen missing markets/gaps, ~220 pooled trades — still ≥ 150.
  - **GATE: PASSES (≥ 150 effectively-independent pooled trades).** Overlapping markets on the same meeting are never double-counted (exactly one market per date, §1.2); sequential daily trades are the pooled trades, per the arsenal's standing practice (#101: 496 daily trades from one tone series; #111: 673 weekly trades from one liquidity series).
  - TLT daily σ ≈ 1.0%. Detectable edge at 80% power: δ ≈ 2.8 × 0.010 / √440 ≈ 0.13%/trade. A true 0.30% edge reaches expected t ≈ 6.3 at n ≈ 440 — the design is well powered for the 0.30% bar. Realised n and σ are reported at landing; < 150 pooled trades would be INCONCLUSIVE-scale (not expected).
  - Alternatives considered and their gate arithmetic (documented, not run): election leg long/flat ≈ 106 long trades (212 trading days Jan–Nov 2024, ~50% long) < 150 → FAILS the gate as long/flat; CPI chain long/flat ≈ 325 long trades → passes on count but the monthly markets are thin ($11K–$98K/event) with 2-day gaps in 19-day series — weakest data, not the primary.

## §4. Costs and benchmark

- **Costs:** 0.05% round-trip per completed trade, charged at exit (TLT is an ETF; 0.05% per Ruler v2 §1 — the 0.10% rate is for crypto). Check 4: mean gross/trade > 0.05%.
- **Benchmark (check 3, non-binding):** TLT buy-and-hold over the OOS window on the same price series.

## §5. Gate, placebo, fragility — Protocol W + Ruler v2

- **Gate:** all nine ruler rows counted (`design/ruler_v2.md` §1). Binding: return > 0, beats-random, avg gross/trade > cost, ≥ 30 trades, max DD ≤ 15%, concentration (HHI ≤ 0.08 AND month-close ≤ 25% AND quarter-close ≤ 40%, ex window-end forced closes, §2.2 denominator guard, §2.3 marginal-exceedance adjudication), blocks ≥ 5/9, t ≥ 2.0 on mean per-trade NET. Check 3 (beats B&H) reported, never a fail.
- **A1 (binding check 2):** signal permutation — shuffle the long/flat assignment across signal days only (no-signal days stay flat in every perm), rebuild the trade list, compare pooled return. Seed 42 is binding; 5-seed median (seeds {42, 7, 123, 555, 2026}) also reported.
- **Placebo (binding void, 200 perms):** shuffle the daily ΔP25 values across signal days only (no-signal days stay flat), rebuild the binary signal and the trade list, compute pooled return + t per perm. Void triggers: **V-1** real pooled return ≤ placebo median pooled return; **V-2** median placebo pooled return ≥ 50% of true pooled return; **V-3** placebo t ≥ 2.0 in ≥ 5% of perms. A void on ANY trigger discards the test as an artefact (neither pass nor fail) — the void supersedes a gate pass.
- **Fragility (Protocol R, V1–V6):** V1 cost stress 0.30%; V2 half costs (0.025%); V3 DD limit 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%); V5 6 blocks (≥ 4/6 positive); V6 random median of seeds {42, 7, 123}. F = number of variations flipping the verdict. A pass with F > 0 is fragile and earns second-window validation, not admission.
- **Verdict labels:** PASS (all binding checks + placebo clean + F = 0 robust, F > 0 fragile); FAIL NULL if powered (≥ 150 trades); FAIL INCONCLUSIVE if < 150 trades; VOID if gate passes but placebo voids.
- **Paper bar (unchanged, above this ruler):** pass under at least two protocols AND survive second-window validation. Nothing has cleared it.

## §6. What is NOT in this test

- No election leg (fails the power gate as long/flat; a long/short election variant would be a different test, with the short leg justified in writing pre-signal — not run here).
- No CPI leg (thin monthly markets; weakest data). No BTC/SPY primary. No "expected cut size" variant (25×P25 + 50×P50 …) — the signal is P(25bp decrease) only. No level rule (long when P25 > 0.50) — the signal is the daily CHANGE, nothing else. No threshold, no smoothing, no z-score, no regime filter.
- No dividend adjustment (see §1.4). No look-ahead: the signal uses only odds points stamped before the entry open.

## §7. Deviations

*None at freeze.*

### Post-freeze code fix (pre-run, design unchanged)

- **D-0:** `build_chained` in `run_test115.py` crashed on `min()` over an empty points dict — the Mar 2023 meeting's 25bp-decrease market has 0 daily history points (created on the meeting day, 2023-03-22). Fixed to skip empty point dicts when computing the chain start. No design change (the design already states the Mar 2023 meeting contributes nothing); the single counted run is post-fix.
