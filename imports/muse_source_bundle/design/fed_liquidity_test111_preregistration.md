# Test #111 — Fed liquidity as risk-asset timing: pre-registration

**Status: FROZEN 2026-12-01. Deviations: none at freeze.**
**Source:** pioneer ideation entry 4 (`arsenal/research/pioneer_ideation.md` §4).
**Guardrail:** if this comes back positive, it rules out that Fed liquidity flows carry no timing edge for risk assets — i.e. that the liquidity channel is fully priced at weekly horizons.

## §0. The question, in one paragraph

Risk assets are, to a first approximation, a claim on system liquidity. When the Treasury General Account is drawn down, cash leaves the Treasury's Fed account and enters the banking system; when the reverse-repo facility drains, money funds redeploy; when the Fed's balance sheet expands, reserves rise. These are dated, mechanical flows — not sentiment, not price. This test asks whether the weekly change in net liquidity (Fed assets minus TGA minus reverse repo) times SPY at a one-week horizon. The input is the Fed's own balance sheet, not an asset price. The record closed SPY/TLT rotation (a rates-allocation mechanism) but never tested liquidity levels and flows as a timing signal.

## §1. Data — verified live 2026-12-01 (see `fed_liquidity_test111/data/data_verification_log.md`)

| Series | FRED id | What | Frequency | First | Last | Missing |
|---|---|---|---|---|---|---|
| Fed balance sheet | WALCL | Total assets less eliminations, $M | Weekly, Wednesdays | 2002-12-18 | 2026-11-25 | 0 / 1,250 |
| TGA | WTREGEN | Treasury General Account, $M | Weekly, Wednesdays | 2002-12-18 | 2026-11-25 | 0 / 1,250 |
| Reverse repo | RRPONTSYD | ON RRP outstanding, $B | Daily, business days | 2003-02-07 | 2026-12-01 | 2,835 / 6,213 (blanks — see §1.1) |

- **Units:** WALCL and WTREGEN converted to $B (÷1,000). RRPONTSYD already $B.
- **Joint availability:** RRPONTSYD starts 2003-02-07, so the first weekly observation is Wednesday 2003-02-12. OOS window: first entry Monday 2003-02-24 → last exit Monday 2026-11-30.
- **Prices:** SPY daily OHLC from Yahoo chart API, 2003-01-02 → 2026-12-01, 6,017 bars, 0 missing opens, 1,128 Mondays all with opens. Entry/exit at Monday OPEN. Prices are split-adjusted, not dividend-adjusted (same as all prior tests; the ~0.025%/week dividend drag applies equally to the strategy and to the B&H benchmark, and check 3 is non-binding).

### §1.1 Reverse-repo blanks → 0 (pre-registered)

RRPONTSYD is blank on 2,835 of 6,213 days. The blanks are concentrated pre-2014 (2003–2013: ~95% blank; 2014 onward: ~12/year, i.e. holidays). An overnight reverse repo matures the next day, so a day with no operation has **zero outstanding balance**. Blank is therefore read as 0. This is economically forced, not a convenience fill, and it is registered here before any signal exists. Scale check: pre-2013 RRP max is $26B against WALCL of $700B+, so the RRP term is a rounding error before 2014 in any case; post-2014 it is daily and large (max $2,553.7B, 2022-12-30).

### §1.2 Point-in-time discipline — release dates, never reference dates

- WALCL: Wednesday value, published in the H.4.1 release Thursday ~4:30pm ET. Public by Friday.
- WTREGEN: Wednesday value, published in the Daily Treasury Statement Thursday. Public by Friday.
- RRPONTSYD: Wednesday value, NY Fed publishes ON RRP operation results the same afternoon. Public by Thursday.
- **Rule:** the signal for week *t* is computed Friday after the close from that week's Wednesday values. Entry is the following Monday's open. Every input is public before the signal is computed; nothing is keyed to a reference date.

## §2. Signal — ONE construction, frozen

Net liquidity for week *t* (all $B, Wednesday observations):

```
NL(t) = WALCL(t) − WTREGEN(t) − RRPONTSYD_Wed(t)
```

where RRPONTSYD_Wed(t) is the Wednesday daily value, blank → 0 per §1.1.

- **Signal:** ΔNL(t) = NL(t) − NL(t−1). **Long if ΔNL(t) > 0, flat (cash) if ΔNL(t) ≤ 0.** Binary, no threshold, no magnitude filter. Zero is flat.
- **Primary asset: SPY.** One primary only — BTC is NOT tested as primary (its window starts 2010 and the liquidity channel for equities is the stated mechanism).
- **Trade construction:** each long week is one trade. Enter Monday open, exit next Monday open, 0.05% round-trip cost charged at exit. If the signal stays long for consecutive weeks, the position is closed and re-entered each Monday — this overstates costs versus a real implementation that would hold through, so the test is a conservative lower bound on the implementable version. If Monday is a market holiday, entry/exit move to the first trading day of that week (Tuesday), using that day's open.
- **Book:** $10,000, fully invested when long, cash when flat. No leverage, no shorting (long-only default).

## §3. Window, blocks, power

- **OOS:** first signal week 2003-02-19 (first ΔNL), first entry Monday 2003-02-24; last entry Monday 2026-11-23, exit Monday 2026-11-30. ~1,240 signal weeks.
- **Blocks:** 9 contiguous, roughly equal-length time blocks spanning the OOS window (~2.6 years each). Check 8: net return > 0 in ≥ 5 of 9.
- **Power (stated before the run):** expected ~600–650 long trades (roughly half of ~1,240 weeks long). Weekly SPY σ ≈ 2.2%. Detectable edge at 80% power: δ ≈ 2.8 × 0.022 / √600 ≈ 0.25%/trade. A true 0.30% edge reaches expected t ≈ 2.0 at n ≈ 600 — the design is powered for the 0.30% bar. Realised n and σ are reported at landing; <150 pooled trades would be INCONCLUSIVE-scale (not expected).

## §4. Costs and benchmark

- **Costs:** 0.05% round-trip per completed trade, charged at exit. Check 4: mean gross/trade > 0.05%.
- **Benchmark (check 3, non-binding):** SPY buy-and-hold over the OOS window on the same price series.

## §5. Gate, placebo, fragility — Protocol W + Ruler v2

- **Gate:** all nine ruler rows counted (`design/ruler_v2.md` §1). Binding: return > 0, beats-random, avg gross/trade > cost, ≥ 30 trades, max DD ≤ 15%, concentration (HHI ≤ 0.08 AND month-close ≤ 25% AND quarter-close ≤ 40%, ex window-end forced closes, §2.2 denominator guard, §2.3 marginal-exceedance adjudication), blocks ≥ 5/9, t ≥ 2.0 on mean per-trade NET. Check 3 (beats B&H) reported, never a fail.
- **A1 (binding check 2):** entry-date permutation — shuffle the weekly long/flat signal sequence, rebuild the trade list, compare pooled return. Seed 42 is binding; 5-seed median (seeds {42, 7, 123, 555, 2026}) also reported.
- **Placebo (binding void, 200 perms):** shuffle the ΔNL series, rebuild signals and trades, compute pooled return + t per perm. Void triggers: **V-1** real pooled return ≤ placebo median pooled return; **V-2** median placebo pooled return ≥ 50% of true pooled return; **V-3** placebo t ≥ 2.0 in ≥ 5% of perms. A void on ANY trigger discards the test as an artefact (neither pass nor fail) — the void supersedes a gate pass.
- **Fragility (Protocol R, V1–V6):** V1 cost stress 0.30%; V2 half costs (0.025%); V3 DD limit 25%; V4 tighter concentration (HHI ≤ 0.06, month ≤ 20%, quarter ≤ 32%); V5 6 blocks (≥ 4/6 positive); V6 random median of seeds {42, 7, 123}. F = number of variations flipping the verdict. A pass with F > 0 is fragile and earns second-window validation, not admission.
- **Verdict labels:** PASS (all binding checks + placebo clean + F = 0 robust, F > 0 fragile); FAIL NULL if powered (≥ 150 trades); FAIL INCONCLUSIVE if < 150 trades; VOID if gate passes but placebo voids.
- **Paper bar (unchanged, above this ruler):** pass under at least two protocols AND survive second-window validation. Nothing has cleared it.

## §6. What is NOT in this test

- No TGA-drawdown-alone variant as a co-primary (the brief allows one construction; net liquidity is it). A TGA-only run would be a different test.
- No BTC primary. No threshold, no smoothing, no z-score, no regime filter — the signal is the sign of ΔNL, nothing else.
- No dividend adjustment (see §1). No look-ahead: the signal uses only Wednesday values public by Friday.

## §7. Deviations

*None at freeze.*

### Post-freeze code fix (pre-verdict, design unchanged)

- **D-0:** `build_weekly` initially included 8 pre-joint-availability weeks (2002-12-25–2003-02-05) with RRP imputed 0 where the RRPONTSYD series did not yet exist (it starts 2003-02-07). Fixed to start at Wednesday 2003-02-12 per §1. The first run's numbers (which used those 8 weeks) were discarded; the single counted run is the post-fix run. The design was correct; the code deviated from it.
