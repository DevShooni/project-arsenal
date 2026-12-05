# Positive control for Ruler v2 / Protocol W — pre-registration

**Status: DESIGN ONLY. No test has run under this document. Nothing here was
tuned on numbers, because there are no numbers yet. Control A (the primary
control) was BLOCKED on data; the block is RESOLVED 2026-11-30 by a free
public source (§2.5) — no purchase, no key, no signup — and Control A now
awaits only the user's go-ahead and confirmation of the cost basis (§4.1.1,
flagged). Control B (the follow-up) is running per the §9 override.**

**Guardrail — one sentence.** If this control passes, it rules out that
Ruler v2 cannot say yes to a real, documented premium; if it fails in the
specific patterns §6 pre-registers, it rules in — or out — the claim that
the gate's concentration half, rather than the premium, killed test #87.

## 0. Context — what this is and what #87 showed

**What it is.** A positive control for the gate. Every test in this
arsenal so far has carried a negative control — a placebo, a random
baseline — to prove a passing result isn't noise. Nothing has ever run
a known-good control to prove the gate itself can say "yes" when
something real is in front of it. Zero admissions in 85 tests could
mean the market has no edge at our scale, or it could mean the bar is
set where no real, modest, noisy premium can clear it. Right now there
is no way to tell those two stories apart. This design is the test
that would tell them apart.

**What #87 showed, and why the control's shape follows from it.**
Test #87 (pooled 40-market 12-month trend + FX carry, three risk
splits, `step3_test87/results/test87.md`, ARSENAL.md "## Test #87")
failed in all three variants, all powered NULLs — but the failure
mode is specific, and the control is built around it:

- Return/significance mostly PASSED: 87a t = 2.45, 87c t = 2.07 (only
  87b failed t, at 1.15, and that on the same signals — the
  stand-down churn manufactures trades and dilutes the mean).
- EPISODE concentration failed in all three (85–99% vs the 25% bar),
  the §5 temporal bars failed in all three, and drawdown failed
  marginally in two (−15.61%, −16.33% vs the 15% bar).
- The FX carry leg failed significance outright (t 0.47–0.96).

So the open question is NOT mainly "can the gate pass a strategy
with a positive return" — #87 mostly did that. It is "does the
gate's concentration/clustering half reject real premia, or is #87's
clustering failure real?" The control must be able to answer that
question. An index-return replication could not: HHI and episode
checks need a trade list and do not transfer to a single continuous
index position, so it could only test the return/significance half —
the half #87 mostly passed. That is why §1 requires a TRADE-LIST
replication, and why §6 confronts the C10 measurement question
head-on instead of letting the literal check stand unexamined.

**What this is not.** Not another price-structure variant. Not a
re-test of #87 (its trend leg already is the MOP rule on a 40-market
ETF panel, 2010–2026). Not a re-scoring of a saved trade list. Not
an admission attempt — the control tests the RULER, not an algo, and
its verdict is about the gate, not about MOP.

## 1. The control — two parts, and what is not the control

### 1.1 Control A (primary): MOP trade-list replication, 1985–2009

The canonical Moskowitz–Ooi–Pedersen (2012) 12-month time-series
momentum rule — the same rule as #87's trend leg — replicated as a
trade-list backtest with per-trade net $ accounting, on MOP's own
universe and window: 58 liquid futures and forward contracts,
January 1985 – December 2009, the window in which MOP document the
premium (combined Sharpe ≈ 1.0; the effect present in every asset
contract examined). This window is chosen because it is where the
premium is KNOWN to have worked. That is what separates "premium
decayed after 2009" from "bar too strict": if the replication passes
the gate in the window where the premium is documented, the gate can
say yes; if it fails there, the failure mode (§6) says which half of
the gate is implicated.

**Two pre-registered variants (same universe, same window, same
signals — they differ in one rule each, and the difference is the
point):**

| Variant | Exit rule | What it isolates |
|---|---|---|
| A1 — verbatim MOP | Hold 1 month, then re-evaluate (MOP's 1-month holding period); unchanged signal = close + reopen (a roll, costed as a trade, §4) | "Can the gate pass the published premium, as published?" |
| A2 — #87 exit rule | Hold until the signal flips (the #87 exit rule); no fixed hold, no max-hold | "Does #87's episode failure reproduce on the documented premium's own universe and window, when the exit rule matches #87?" |

A1 and A2 are both judged under the same gate and both reported.
Neither is chosen after seeing numbers. The hold-rule difference
matters for the episode reading and is stated here, not discovered
later: a 1-month hold overlaps less than a 157-day mean hold, so an
A1 episode pass does not by itself prove #87 would pass with
1-month holds, and an A2 episode fail is the variant that speaks
directly to #87's failure mode. §6's interpretation table is written
against both variants.

### 1.2 Control B (follow-up, NOT part of the primary control): MOP rule, futures universe, 2010–2026

Same 12-month rule, same sizing stack as #87 (§4), hold-until-flip
exit, on a Yahoo-fetchable front-month futures universe (§3),
2010-01-01 → 2026-11-27 — the same window as #87. Its purpose is
narrow and structural: does the literal-C10 failure reproduce on a
second, independent universe with #87's engine rules? If B fails
episode the same structural way #87 did, that is evidence the
literal check is miscalibrated for always-invested trend systems
(two universes, same shape). If B passes episode, #87's failure is
about its ETF panel/window, not the check. B is pre-registered here
so it cannot be promoted to "the control" after the fact: its window
is one where the premium is known to have been weak (the 2011–2019
trend winter), so a B fail cannot distinguish decay from bar
strictness — which is exactly what the primary control is for. B
runs only on the user's go-ahead (§8, item 2), and only after
Control A's data question is resolved one way or the other.

### 1.3 What is NOT the control (pre-registered rejections)

- **An index-return replication is not the control.** Running the
  AQR monthly TSMOM factor series (§2.3) through the gate tests
  return/significance/DD/blocks only — HHI and episode need a trade
  list. That series is used as a supplementary diagnostic (§6.5),
  labelled as such, never as the control.
- **A cash-index proxy for 1985–2009 is not the control.** Yahoo
  cash indices (^GSPC etc.) go back far enough, but they are not
  futures: no roll, no financing, no leverage/vol-targeting basis,
  different instrument. Substituting them and calling the result
  "MOP" would test a different strategy. Rejected here, with
  reasons, so no future run reintroduces it quietly.
- **A re-run of #87's trend leg is not the control.** #87 already
  is that test, on its own universe and window. Control B differs
  from #87 in universe (futures, not ETFs); Control A differs in
  universe AND window.

## 2. Data sources — grounded in what is actually fetchable (probed 2026-11-30)

Control A was BLOCKED on data; the block is resolved in §2.5. This section
names the exact gap as it stood, with probe results, so the block was a
finding, not an assumption.

### 2.1 What was probed (Yahoo Finance daily bars, from this VM, 2026-11-30)

`query2.finance.yahoo.com/v8/finance/chart/{SYM}`, 1980-01-01 →
2010-01-01 window. First-bar dates returned:

| Series | First bar | Covers 1985–2009? |
|---|---|---|
| GC=F (gold front-month) | 2000-08-30 | No — starts 2000 |
| CL=F (WTI front-month) | 2000-08-23 | No — starts 2000 |
| ES=F (S&P 500 front-month) | 2000-09-18 | No — starts 2000 |
| SI=F, NG=F | 2000-08-30 | No — starts 2000 |
| EURUSD=X, GBPUSD=X | 2003-12-01 | No — starts 2003 |
| ^GSPC (cash index) | 1980-01-02 | Yes — but a cash index, not a future (§1.3) |

Yahoo's front-month continuous futures series start in 2000, its FX
series in 2003. Its ETFs do not exist before 1993 (SPY) and most not
until 1996–2007. **Yahoo cannot supply a 58-instrument futures panel
for 1985–2009.** The same probe that established this also
establishes Control B's feasibility: the same series cover
2010–2026 in full.

### 2.2 What else was checked — and why each fails for Control A

- **Nasdaq Data Link / Quandl CHRIS** (the free continuous-futures
  source): **deprecated September 2024; API returns 410 Gone; no
  free successor.** Established by test #79's probe and confirmed by
  the 2026-11-29 review. Not a source.
- **Databento CME Globex MDP 3.0:** history from **6 June 2010
  only**. Covers all five of #87's commodities and the CME/CBOT/
  NYMEX/COMEX complex, but it does not cover 1985–2009. It cannot
  unblock Control A. (It remains the recorded source for #87's Leg
  2b if that is ever unblocked.)
- **FRED (fredgraph.csv, no key):** spot prices and yields (WTI
  spot from 1986, FX spot, Treasury yields) — not futures
  continuous contracts. A futures panel cannot be built from FRED:
  no roll, no front/second-month curve, no contract prices. Not a
  source for Control A.
- **CME DataMine / purchased historical futures data:** not probed
  (paid; no agent signs up or purchases). This is the named unblock
  path — see §2.4. Its coverage for 1985+ across all 58 contracts
  is NOT verified and must be verified in the data verification log
  before any signal is computed, if it is ever pursued.

### 2.3 AQR data library — monthly factor returns (supplementary diagnostic ONLY)

AQR publishes monthly excess returns for long/short TSMOM factors
based on the 12-month rule with a 1-month holding period, for equity
indices, currencies, commodities and developed government bond
futures on the same 58 underlying instruments, starting January 1985
and updated monthly (aqr.com data library, "Time Series Momentum:
Factors, Monthly"). This is an **aggregated factor return series,
not contract prices** — it cannot produce a trade list and therefore
cannot serve Control A. It is usable for the supplementary diagnostic
in §6.5 only. Download mechanics from this VM were NOT verified (the
dataset page is JS-driven; the file is an Excel download) — the run
agent must verify the direct download and record the file URL and
checksum in the verification log, or the supplementary diagnostic is
BLOCKED on access and reported as such.

### 2.4 The gap, stated exactly — and the unblock

**Control A is BLOCKED: no source fetchable from this VM supplies
daily continuous futures prices for MOP's 58 instruments over
1985–2009.** The missing piece is specifically 1985–2000
continuous-futures history: every free source starts in 2000 or
later, the one free source that used to cover it (CHRIS) is
deprecated, and the one keyed source verified (Databento) starts in
June 2010. This design does not fabricate, proxy, or substitute a
different universe and call it the same control. **Unblock (a human
step, not a code step):** the user provides access to a keyed or
purchased continuous-futures dataset covering 1985–2009 for the MOP
universe (e.g. CME DataMine historical). No agent signs up, requests
a key, or purchases anything. If the source's coverage is verified
below the §3 minimums, BLOCKED stands.

**Superseded 2026-11-30 — see §2.5.** The unblock arrived as a free
public source, not a purchase: `trendfollowing` 1.4.0 (Sepp & Lucic
2026) ships a back-adjusted continuous-futures panel covering
1985–2009 for the MOP universe. The truncated Yahoo 2000–2009
fallback is no longer needed and is NOT used. §2.5 names the source,
§3.3 pins the mapping, §3.4 fixes the panel-entry rule.

### 2.5 Control A data source — `trendfollowing` 1.4.0 (unblock, 2026-11-30)

**The source.** `trendfollowing` 1.4.0 (Sepp & Lucic, *The Science and
Practice of Trend-Following Systems*, working paper July 2026; SSRN
3167787 / arXiv:2607.19497; LGT Bank Zurich / Marex / Imperial
College). Installed from PyPI (`pip install trendfollowing`, the
wheel includes the data); repository
github.com/ArturSepp/TrendFollowingSystems, MIT-licensed; docs at
trendfollowingsystems.readthedocs.io, chapter
`docs/futures_universe_and_costs.md`. Free — no signup, no payment,
no key. Loaded via `trendfollowing.universe.load_data()` →
`(prices, volume_costs, benchmark_prices, descriptive_df,
group_order)`.

**The panel (verified from the installed package, 2026-11-30).**
Daily prices of 84 back-adjusted continuous futures, 17,487 business
days, 1959-07-02 → 2026-07-10. Classes: Equities 21, Bonds 16, STIR
4, FX 10, Energy 7, Metals 6, Agriculture 20. Earliest starts by
class: Agriculture Jul 1959, Bonds/Equities Jan 1962, FX Sep 1971,
Metals Jan 1975, Energy Jul 1986, STIR Jun 1989. Live-contract
counts verified against the panel: 43 on 1985-08-22, 52 on
1987-09-29, 71 on 1996-07-24, 81 on 2014-08-26.

**Construction.** Front and second contracts stitched at rolls
before first notice; the price level is adjusted at each roll so
relative returns carry no roll jumps and equal the excess returns of
the held contract (Carver 2023); non-USD returns converted to USD.
The docs state it plainly: "Price levels of a continuous series are
an accounting device: compare their returns, not their levels."
Provenance: Bloomberg-sourced (regeneration needs Bloomberg + a
private package; tickers are Bloomberg generic format, e.g.
`ES1 Index`, `GC1 Comdty`). The run agent records the package
version and file checksums in the verification log; the packaged
bytes, not a re-download, define the data.

**Return verification (spot-checked from this VM, 2026-11-30, Yahoo
chart API).** ES1 vs Yahoo ES=F: 6,515 overlapping daily return
pairs, median |difference| 0.01 bp, p90 0.24 bp; largest divergences
on roll/volatility dates (2020-03-23, 2020-03-20, 2001-09-24,
2009-03-23, 2020-06-22). GC1 vs Yahoo GC=F: 6,476 pairs, median
|difference| 0.19 bp, p90 3.21 bp; largest on gold roll dates
(1 Aug 2022–2025). Levels do NOT match Yahoo (e.g. ES=F 1467.50 vs
ES1 1652.53 on 2000-09-18) — back-adjustment by construction,
expected. Internal consistency also verified: the shipped
USD-returns file equals price-derived returns exactly for ES1 and
GC1 (median |diff| 0.0). **The design judges on returns, never on
levels.**

**Cost panel.** The package ships `tf_system_data_volume_costs.csv`,
implementing the Hurst et al. (2017) Exhibit B1 schedule (§4.1.1);
verified against the schedule (ES1 34 bp, TY1 6 bp, CL1 58 bp
one-way pre-1993; 6 / 1 / 10 bp from 2003).

**Benchmarks shipped.** 60/40 Equity/Bond (ES1 + TY1, quarterly
rebalance) and the SG Trend Index (Bloomberg NEIXCTAT) from
31 December 1999 — see §6.5 for the coverage consequence for A.

**What this does NOT do.** It does not supply the AQR construction
tabs (§3.3 discrepancy), it does not identify MOP's 3 phantom
instruments, and it does not backfill the package's own late starts
(energy before Jul 1986, WTI before Jan 1989 — §3.4). The truncated
Yahoo 2000–2009 fallback is no longer needed and is not used.

## 3. Universe

### 3.1 Control A — MOP's 58 instruments (verification required, not asserted)

The universe is the 58 liquid futures and forward contracts in
Moskowitz–Ooi–Pedersen (2012), "Time Series Momentum" (Journal of
Financial Economics 104(2), 228–250), spanning country equity
indices, currencies, commodities and sovereign bonds. **The exact
instrument list is NOT asserted in this design from memory** — class
breakdowns circulating in secondary write-ups disagree with each
other (one sums to 73, not 58), so the run agent must verify the
exact list against the paper's appendix and the AQR dataset file's
construction tabs, and record the verified list in the data
verification log BEFORE any signal is computed. A market qualifies
only if it has a continuous daily price series covering its panel
entry with ≥ 252 trading days of history before entry (the #87
rule). **Minimums (pre-registered gates on the run itself):** ≥ 40
of the 58 instruments must qualify, spanning all four asset
classes, or the run is BLOCKED (data failure, not a thinner test on
a subset that is no longer MOP). No instrument is replaced after
seeing its returns. The mapped set and the recomputed minimum are in
§3.3.

### 3.2 Control B — Yahoo front-month futures universe, 2010–2026

Target: the front-month Yahoo `=F` series corresponding to MOP's
four classes — equity index futures (ES=F, NQ=F, YM=F, RTY=F),
bond futures (ZB=F, ZN=F, ZF=F, ZT=F), commodity futures (GC=F,
SI=F, HG=F, CL=F, NG=F, ZC=F, ZS=F, ZW=F, SB=F, KC=F, CT=F, LE=F,
HE=F), FX futures (6E=F, 6J=F, 6B=F, 6A=F, 6C=F). The exact
qualifying set is determined at fetch time (a series qualifies only
with ≥ 252 bars before panel entry and a complete 2010–2026 record
allowing no backfill) and recorded before any P&L is computed.
**Minimum: ≥ 25 markets must qualify** or B does not proceed — the
futures universe is narrower than #87's 40-market ETF panel, but 25
still exceeds the 3–12-asset lens and supports the structural
question B exists to answer. No symbol is replaced after seeing its
returns.

### 3.3 Control A — MOP-58 → package-84 mapping (pinned 2026-11-30)

The mapping below is verified against MOP's appendix (JFE 104(2),
Appendix A) and Table 1, and against the installed package's
descriptive file and prices panel (first-valid dates read from the
panel, not asserted). Tickers are Bloomberg generic format as
shipped. "Genuine futures launch" is the exchange launch of the
future itself — the package series routinely starts earlier (cash
backfill) or later (data availability); §3.4 states which of those
the panel entry follows.

**Equities — 7 of 9 map.**

| MOP instrument | Package ticker | Package first valid | Genuine futures launch | Status |
|---|---|---|---|---|
| S&P 500 (US) | ES1 Index | 1962-01-02 | Apr 1982 (CME) | Backfilled 1962–1982; entry per §3.4 |
| FTSE 100 (UK) | Z 1 Index | 1983-12-30 | May 1984 (LIFFE) | Backfilled ~5 mo |
| TOPIX (JP) | TP1 Index | 1962-01-04 | Sep 1988 (TSE) | Backfilled 1962–1988 |
| DAX (GER) | GX1 Index | 1962-01-02 | Nov 1990 (DTB) | Backfilled 1962–1990 |
| CAC 40 (FR) | CF1 Index | 1987-07-09 | Nov 1988 (MATIF) | Backfilled ~16 mo |
| AEX (NL) | EO1 Index | 1983-01-03 | 1988 (EOE) | Backfilled 1983–1988 |
| ASX SPI 200 (AUS) | XP1 Index | 1992-05-29 | 2000 (SFE) | Backfilled 1992–2000 |
| FTSE/MIB (IT) | — | — | 1994 (MIF) | MISSING from package |
| IBEX 35 (ESP) | — | — | 1992 (MEFF) | MISSING from package |

**Bonds — 12 of 13 map.**

| MOP instrument | Package ticker | Package first valid | Genuine futures launch | Status |
|---|---|---|---|---|
| US 2y Note | TU1 Comdty | 1962-01-01 | Jun 1990 (CBOT) | Backfilled |
| US 5y Note | FV1 Comdty | 1962-01-05 | May 1988 (CBOT) | Backfilled |
| US 10y Note | TY1 Comdty | 1962-01-05 | May 1982 (CBOT) | Backfilled |
| US Long Bond | US1 Comdty | 1962-01-05 | Aug 1977 (CBOT) | Backfilled 1962–1977 |
| Euro Schatz (2y) | DU1 Comdty | 1992-04-06 | Nov 1997 (Eurex) | Backfilled 1992–1997 |
| Euro Bobl (5y) | OE1 Comdty | 1991-10-08 | Oct 1991 (DTB) | Genuine (≈ launch) |
| Euro Bund (10y) | RX1 Comdty | 1962-03-01 | Nov 1990 (DTB) | Backfilled |
| Euro Buxl (30y) | UB1 Comdty | 1992-04-06 | Sep 2005 (Eurex) | Backfilled 1992–2005 |
| Canada 10y | CN1 Comdty | 1962-03-01 | Sep 1989 (Montreal) | Backfilled |
| Japan 10y | JB1 Comdty | 1985-10-22 | Oct 1985 (TSE) | Genuine (≈ launch) |
| Long Gilt (UK 10y) | G 1 Comdty | 1962-03-01 | Nov 1982 (LIFFE) | Backfilled |
| Australia 10y | XM1 Comdty | 1987-09-22 | Dec 1984 (SFE) | Package starts late (availability); entry 1987-09-22 |
| Australia 3y | — | — | 1988 (SFE) | MISSING from package |

**Commodities — 21 of 24 map.**

| MOP instrument | Package ticker | Package first valid | Genuine futures launch | Status |
|---|---|---|---|---|
| WTI Crude | CL1 Comdty | 1989-01-04 | Mar 1983 (NYMEX) | Package starts late; entry 1989-01-04 |
| Brent Crude | CO1 Comdty | 1988-06-27 | Jun 1988 (IPE) | Genuine (≈ launch) |
| Heating Oil | HO1 Comdty | 1986-07-02 | Nov 1978 (NYMEX) | Package starts late; entry 1986-07-02 |
| Gas Oil | QS1 Comdty | 1989-07-05 | Apr 1981 (IPE) | Package starts late; entry 1989-07-05 |
| Unleaded Gasoline / RBOB | XB1 Comdty | 2005-10-05 | Dec 1984 unleaded; Oct 2005 RBOB (NYMEX) | XB1 is the RBOB series; genuine from Oct 2005 |
| Natural Gas | NG1 Comdty | 1990-04-05 | Apr 1990 (NYMEX) | Genuine (≈ launch) |
| Gold | GC1 Comdty | 1975-01-06 | Dec 1974 (COMEX) | Genuine (≈ launch) |
| Silver | SI1 Comdty | 1975-01-06 | 1963 (COMEX) | Package starts late; entry 1975-01-06 |
| Platinum | PL1 Comdty | 1986-04-03 | 1956 (NYMEX) | Package starts late; entry 1986-04-03 |
| Copper | HG1 Comdty | 1988-12-08 | 1933 (COMEX) | Package starts late; entry 1988-12-08 |
| Aluminum | — | — | 1978 (LME) | MISSING from package |
| Nickel | — | — | 1979 (LME) | MISSING from package |
| Zinc | — | — | 1915 (LME) | MISSING from package |
| Corn | C 1 Comdty | 1959-07-03 | 19th c. (CBOT) | Genuine |
| Wheat | W 1 Comdty | 1959-07-03 | 19th c. (CBOT) | Genuine |
| Soybeans | S 1 Comdty | 1959-07-03 | 1936 (CBOT) | Genuine |
| Soy Meal | SM1 Comdty | 1964-01-03 | 1951 (CBOT) | Genuine |
| Soy Oil | BO1 Comdty | 1964-01-03 | 1950 (CBOT) | Genuine |
| Cotton | CT1 Comdty | 1967-06-16 | 1870 (NYCE) | Genuine |
| Coffee | KC1 Comdty | 1972-08-18 | 1882 (CSCE) | Genuine |
| Cocoa | CC1 Comdty | 1965-01-05 | 1925 (CSCE) | Genuine |
| Sugar | SB1 Comdty | 1972-01-04 | 1914 (CSCE) | Genuine |
| Live Cattle | LC1 Comdty | 1972-01-04 | Nov 1964 (CME) | Genuine |
| Lean Hogs | LH1 Comdty | 1986-04-03 | Feb 1966 (CME) | Package starts late; entry 1986-04-03 |

**Currencies — 9 of 9 in Table 1 map (12 claimed — see discrepancy below).**

| MOP instrument | Package ticker | Package first valid | Genuine futures launch | Status |
|---|---|---|---|---|
| AUD/USD | AD1 Curncy | 1978-05-02 | CME listing — pin in log | Entry per §3.4 / log |
| CAD/USD | CD1 Curncy | 1971-09-01 | May 1972 (IMM) | Backfilled Sep 1971–May 1972 |
| EUR/USD (DEM spliced) | EC1 Curncy | 1978-05-02 | May 1972 (IMM, DEM); EUR Jan 1999 | Package starts late; entry 1978-05-02 |
| JPY/USD | JY1 Curncy | 1971-09-01 | May 1972 (IMM) | Backfilled |
| NZD/USD | NV1 Curncy | 1978-05-02 | CME listing — pin in log | Entry per §3.4 / log |
| NOK/USD | NO1 Curncy | 1971-09-01 | CME listing — pin in log (CFTC cert. Mar 2002) | Entry per §3.4 / log |
| SEK/USD | SE1 Curncy | 1971-09-01 | CME listing — pin in log (CFTC cert. Mar 2002) | Entry per §3.4 / log |
| CHF/USD | SF1 Curncy | 1971-09-01 | May 1972 (IMM) | Backfilled |
| GBP/USD | BP1 Curncy | 1971-09-01 | May 1972 (IMM) | Backfilled |

**Counts.** Mapped: **49** (equities 7, bonds 12, commodities 21,
currencies 9). Confirmed missing from the package: **6** (FTSE/MIB,
IBEX 35, Australia 3y, Aluminum, Nickel, Zinc). Lumber is NOT a MOP
instrument (it appears in neither Appendix A.4 nor Table 1) — no
mapping gap there.

**The 58-vs-55 discrepancy (OPEN — resolved by the run agent,
pre-committed path).** The paper claims 58 instruments everywhere,
but Table 1 and Appendix A enumerate 55 (24 + 9 + 13 + 9); a
secondary summary claims 12 currency pairs (24 + 12 + 9 + 13 = 58).
Three instruments are therefore claimed but unlisted in the paper
itself. The AQR construction tabs (§2.3) are the designated
tiebreaker and were NOT accessible in text form when this amendment
was written (JS-driven page; no download link exposed).
Pre-committed resolution, before any signal is computed: (a) if the
AQR tabs identify the 3 additional instruments, extend the mapping
to 58 (mapped count rises to at most 52); (b) if the tabs agree with
Table 1 (55), the control runs on the verified 55 with the
discrepancy recorded as a §6.4 deviation — the control tests 55 of
the claimed 58, labelled as such; (c) if the tabs CONTRADICT MOP's
appendix (different instruments, not just additional ones), the run
is BLOCKED on the discrepancy per §8 item 4. No agent picks a list.

**Minimum recomputed.** §3.1's minimum is restated against the
verified universe: ≥ 40 instruments must qualify, spanning all four
asset classes, whether the denominator is 58 or 55. Mapped 49 ≥ 40,
all four classes represented. Under the §3.4 genuine-launch rule all
49 qualify within the window (latest entry ≈ Sep 2006, Buxl/RBOB).
The minimum stands as written; no re-justification is needed, and
it holds under every branch of the discrepancy resolution above.

### 3.4 Panel-entry rule — genuine futures only, never backfilled

**The rule (adopted).** A mapped contract enters the traded panel
only at its genuine futures launch, never on backfilled history.
Panel-entry date for contract *i* = max(package first-valid date,
genuine futures launch date) + 252 trading days of genuine history
(the §3.1 bar, applied to genuine bars only). Any package data
before the genuine launch is cash-index/cash-FX backfill (Bloomberg
generic series are backfilled with the underlying before the future
existed — the 1962-01 cluster across ES1/GX1/TU1/FV1/TY1/US1/RX1/
CN1/G 1 is the tell) and is NEVER traded, NEVER used for the 252d
signal, and NEVER used for the 63d vol estimate. This follows §1.3,
which already rejects cash-index proxies: MOP themselves used
MSCI/JPM index returns before futures existed, but the control is a
futures replication and does not inherit MOP's backfill.

**Why this rule, and what it costs.** The alternative — trading the
package series from their first-valid dates — would trade S&P 500
"futures" from 1962, twenty years before the future existed, and
Bund "futures" from 1962, twenty-eight years early. That is not a
replication of a tradable strategy; it is a cash-index backtest
wearing a futures ticker. The cost of the rule is a thinner early
panel: at window start (Jan 1985) only contracts with genuine
launches before ~1984 are tradable, and the first OOS block
(≈ May 1987) runs on a subset of the 49. The benefit is that every
trade in the control is a trade that could actually have been put
on. The rule is recorded before any signal is computed; the run
agent pins each contract's exact panel-entry date (and each FX
minor's launch date, where marked "pin in log") in the data
verification log.

**Energy treatment.** The package's energy class starts Jul 1986
(HO1 first valid 1986-07-02) although WTI futures existed from Mar
1983 and heating oil from Nov 1978 — the Jul 1986 start is a
package data-availability choice, not the market's start. Treatment:
the energy leg is ABSENT for the first 18 months of the window (Jan
1985 – Jun 1986); HO1 enters Jul 1986 (tradable ≈ Jul 1987 after
252 bars); Brent Jun 1988, WTI Jan 1989, gasoil Jul 1989, natural
gas Apr 1990, RBOB Oct 2005. The control's energy leg is therefore
thinner than MOP's in the 1980s (MOP had WTI from Mar 1983, gasoil
from Oct 1984, heating oil from Dec 1978). Recorded as a source
limitation, not fixed — no data is invented. The first OOS block
runs with essentially no energy exposure; the §5.3 readings are made
with that in mind.

**Contracts whose package series starts AFTER genuine launch**
(CL1, HO1, QS1, XM1, GC1, SI1, PL1, HG1, LH1, EC1, AD1, NV1) enter
at the package start + 252 bars. That is a data-availability delay,
not backfill, and no adjustment is made.

## 4. Signal construction — the rules, fixed before running

### 4.1 The signal (all variants, both controls)

Trailing 252-trading-day price return, computed on raw closes (for
futures: the continuous front-month close series) at the month-end
close. `r_252d > 0` → long; `r_252d < 0` → short; `= 0` → flat. No
threshold, no z-score, no cross-sectional rank — the signal is the
sign of each market's own 12-month return. This is MOP's rule and
test #87's Leg 1 rule, identical by design: the control tests the
gate, so the signal is held constant and the universe/window are the
variables.

**Rebalance:** first trading day of each calendar month, on the
close. Positions are entered at that close.

**Exits — the two variants (§1.1):**

- **A1 / verbatim MOP:** exit 1 month after entry (at the next
  monthly rebalance). An unchanged signal at re-evaluation closes
  the old trade and opens a new one — a roll, costed as a trade
  (see costs below). A flipped signal closes one trade and opens
  the next in the opposite direction.
- **A2 / B — hold until flip:** positions are held until the signal
  flips — no fixed hold, no max-hold cap (the #87 exit rule). A
  flip closes one trade and opens the next. Trade accounting is
  round-trip (entry → exit), per-trade net $ and net % recorded
  (Ruler v2 §1.9).

**Costs — Control B:** 0.05% round-trip on traded notional (Protocol W realistic
futures cost, Ruler v2 §1 check 4). **Costs — Control A:** the package's
Hurst, Ooi & Pedersen (2017) Exhibit B1 schedule (§2.5, §4.1.1), one-way
by asset class and period, charged per trade from the shipped cost
panel. Two conventions, pre-registered
because they differ by variant:

- **A1:** every monthly reopen pays 0.05% on its notional — a roll
  is a genuine exit/re-entry in a futures account (spread +
  commission), and the net-weight-change convention would wrongly
  price it at zero when the signal is unchanged.
- **A2 / B:** costs on net weight change only (the #87 convention)
  — a market whose signal does not change pays nothing that month.

**Window-end convention (same as #87, pre-registered):** positions
open at the window's last close are force-closed at that close. The
largest-month diagnostic is reported both WITH and WITHOUT
window-end exits (§6, §7), so a repeat of #87's window-end artifact
is measured, not hidden.

#### 4.1.1 Cost basis for Control A — Hurst schedule (RECOMMENDED; user to confirm before any run)

**Recommendation: Control A uses the package's Hurst, Ooi &
Pedersen (2017) Exhibit B1 schedule as its cost basis, not the
design's flat 0.05%.** One-way costs by asset class and period:
pre-1993 equities 34 bp / bonds 6 bp / FX 18 bp / commodities 58 bp;
1993–2002 11 / 2 / 6 / 19 bp; from 2003 6 / 1 / 3 / 10 bp. Costs
are charged per trade from the shipped cost panel
(`volume_costs.csv`, verified to implement the schedule — §2.5), on
notional turned over: A1 pays on every monthly reopen (a roll is a
genuine exit/re-entry); A2 pays on net weight change only (§4.1).

**Reasoning.** (1) Period-correct: the schedule is from the same
research lineage as MOP (Hurst, Ooi & Pedersen 2017) and is
calibrated to exactly this universe and window — 1985 costs were an
order of magnitude above today's, and the design's flat 0.05%
round-trip (2.5 bp one-way) is a 2010–2026 realistic cost. Applying
it to 1985 trades would overstate early net performance; the
package's own docs warn exactly this ("a backtest that applies
today's costs to the 1970s overstates early net performance").
(2) The control tests the premium as it actually traded, and as it
actually traded it paid those costs. (3) The schedule ships
ready-made in the cost panel — no estimation, no new assumptions.
**Trade-off, stated:** comparability with Control B weakens on
costs (B keeps flat 0.05% on 2010–2026, where the Hurst post-2003
rates are themselves stricter than 0.05% — 12 bp round-trip on
equities vs 5 bp). The signal, sizing stack, and gate remain the
held-constant parts; costs are a window property, like the universe.
(4) The schedule is harsher than flat 0.05% in every period and
class — so a control pass under Hurst costs is a stronger statement
than one under flat costs, and a fail cannot be blamed on
cheap-cost flattery.

**How the gate reads it.** Check 4 (avg gross/trade > cost) uses
the trade-weighted mean round-trip cost from the cost panel,
computed per variant and reported — the check's "cost" is the
test's cost basis, and under a time-varying schedule that basis is
the mean cost actually paid. Fragility V1 (cost stress 0.30% flat)
and V2 (half costs) apply as written: V1 overrides the schedule
with flat 0.30% round-trip; V2 halves the Hurst schedule.
**Sensitivity (reported, not a verdict input):** the gate scores are
also computed under flat 0.05% round-trip and reported as one extra
line per variant, so the B comparison stays readable without making
flat costs the verdict basis.

**FLAG — user to confirm before any run.** This changes the cost
basis the design pre-registered (flat 0.05%). If the user prefers
flat 0.05% for A (maximum B comparability), that is a one-line
change to this section before the run — but it must be his call,
made before any signal is computed, not after seeing numbers.

### 4.2 Sizing — stated explicitly (same stack as #87, for comparability)

1. **NO performance-based sizing anywhere.** No Kelly fraction, no
   trailing-mean scaling, no trailing-Sharpe allocation, no "turn
   the sleeve up after it wins." Hard ban, same as #87 §4.4, same
   reasons (ARGUS: Kelly wrong-foots mean-reverting sleeves and
   goes to zero off too few trades).
2. **Per-market sizing:** inverse-63d-vol position sizing per
   market (risk-parity within the portfolio), portfolio vol target
   10% annualised, applied by scaling positions to trailing-63d
   realised vol (clamped [0.25, 2.0], the #87 scalar). Sizing is
   set by volatility — a state variable — never by the
   portfolio's own recent P&L.
3. **Deviation from MOP's own sizing, recorded:** MOP's
   construction also scales positions to equal ex-ante volatility;
   this control uses #87's inverse-63d-vol rule with a 10%
   annualised target instead, for comparability with #87. This is
   a sizing-rule difference, not a signal difference, and it is
   stated here so a future reader does not mistake this replication
   for a verbatim MOP backtest in every dimension. The signal,
   universe and window are the replicated parts; the sizing stack
   and the gate are the #87 parts. That is deliberate: the control
   tests the gate as applied to #87's engine, so the engine is
   held constant.
4. **Hard caps (verbatim from #87 §4.4):** single-market position
   ≤ 10% of portfolio capital; portfolio gross exposure ≤ 150%.
5. **Drawdown stand-down (portfolio level only):** halve all
   positions at −10% portfolio drawdown; move to cash for 20
   calendar days at −15% (latched: fires only on a NEW crossing
   below −15%, then falls back to the halve rule — the #87 reading,
   fixed before that run's numbers were read). Applied at
   portfolio level, never per market. **Disclosed interaction
   (from #87):** the stand-down manufactures trades under the
   hold-until-flip rule (every cash trigger closes and re-opens
   all positions, splitting one economic position into two
   near-zero-mean trades and diluting the t-stat — 87b's t fell
   to 1.15 on the same signals). The rule stays as written; the
   control reports pooled trade counts per variant so the same
   effect is visible if it recurs. It is not tuned after seeing
   #87's numbers — the rule predates them.

**Capital:** $10,000, single book (same as #87, for comparability).
Fractional positions, never rounded to whole shares or contracts.
Returns are scale-invariant.

**Benchmark (non-binding, Ruler v2 §3):** equal-weight buy-and-hold
of the traded panel. Reported, never a fail on its own. Cash (0%)
is also reported.

## 5. Temporal spread and the C10 measurement question — the interpretation rule, fixed before the run

### 5.1 Why this section exists

#87's report shows the literal C10 (Ruler v2 §2.1: for each date,
the set of trades open on that date, summed at their FULL net P&L,
over pooled net P&L) is structural at 85–99% for an always-invested
system holding ~40 overlapping multi-month positions (mean hold 157
days). On any date in 2015, ~43 open trades carried 85–99% of the
pooled total — by construction, not by accident. At the same time,
#87's cleaner month/quarter-close measures ALSO failed, even after
removing the window-end forced-close artifact (largest month
28.27% / 87.23% / 26.38% vs the 25% bar, ex-artifact) — so #87's
clustering failure is real, not only the artifact. Both facts are
true at once: the literal check is structurally near-100% for this
design class, AND #87 fails the cleaner measures too. The control
must be able to separate those two facts. This section writes the
separation rule BEFORE the run, so it cannot be chosen after seeing
which measure flatters the result.

### 5.2 The three measures (all reported, per variant)

- **(a) Literal C10** (Ruler v2 §2.1, applied literally): largest
  |sum of net P&L of trades open on any one date| / |pooled net
  P&L|. Binding check 7, bar ≤ 25%, exactly as built. The control
  does not re-define it.
- **(b) Largest calendar-month close share:** |net P&L of trades
  closing in a single calendar month| / |pooled net P&L|. Bar ≤ 25%
  (the #87 §5 bar). Reported both WITH and WITHOUT window-end
  exits (the §4.1 convention).
- **(c) Largest calendar-quarter close share:** same, per quarter.
  Bar ≤ 40% (the #87 §5 bar).

Also reported (same as #87 §5): months with trades (binding ≥ 24),
largest asset-class P&L share (binding ≤ 50%, classes as in §3),
top-3 months' combined share, and the largest episode with its
per-market breakdown. HHI ≤ 0.08 (check 7, with C10) is reported
alongside; #87's HHI passed easily (0.0055–0.0108) while C10
failed, and the same split is expected here — it is the point.

### 5.3 The interpretation rule (fixed now — the control's verdict table)

Read per variant (A1, A2, B separately — a variant's reading does
not carry to the others):

| Outcome | What it licenses us to conclude |
|---|---|
| **Pass: gate 9/9 (all binding checks, incl. literal C10 ≤ 25%)** | The gate CAN say yes to a real, documented premium. #87's NULLs are about the premium/window, not the bar. "Closed" claims going forward earn more weight. This is the control passing. |
| **Fail on literal C10 alone, all other checks pass, AND (b)+(c) pass** | Evidence the literal C10 is MISCALIBRATED for always-invested multi-hold systems: the check as defined cannot be passed by this design class even when the P&L is spread across months and quarters. Licenses a RULER REVIEW of C10's definition/bar for this design class — not a verdict change, not a re-score of #87, not a silent amendment. #87's verdict stands under the ruler as written; the review (user's decision, §8 item 3) decides whether a pre-registered revision is warranted for FUTURE tests, and any revision is itself pre-registered before any test runs under it. |
| **Fail on literal C10 alone, all other checks pass, AND (b) or (c) fail** | The clustering failure is REAL: the P&L really is carried by clustered periods, and the gate is doing its job. #87's failure stands as a premium finding, not a bar finding. The literal check and the cleaner measures agree — no miscalibration is indicated. (b)/(c) "fail" here means fail against the §5.4 block-shuffle anchor, not only against the fixed 25%/40% bars: a (b)/(c) fail that sits within the block-shuffle distribution goes to review, not to this row. |
| **Fail on literal C10 AND on DD/blocks together** | Compound failure — read the two dimensions independently. The concentration dimension is read under rows 2–3 (literal C10 vs (b)/(c), with (b)/(c) anchored to the §5.4 block-shuffle placebo): it licenses a miscalibration review or a real-clustering reading on its own conditions, regardless of the DD fail. The drawdown/blocks dimension is read as a window statement only (for Control A, a window containing the 1987 crash and the 2008 crisis): it licenses no conclusion about the concentration half. The variant carries two separate readings; a compound failure licenses neither a general "gate vindicated" nor a general "gate miscalibrated" claim. |
| **Fail on return or t (replication shows no edge)** | Control VOID as a positive control. Its premise — "MOP worked in this window" — fails in our replication (universe/data deviation, or the premium does not reproduce as specified). A void control calibrates NOTHING about the gate: it cannot distinguish "bar too strict" from "no edge to pass." Record the divergence analysis (which markets, which window, what differs from the paper) and do not use the result to judge the gate. |
| **Fail on DD or blocks, passing episode + t** | Partial: the gate's return/significance/concentration halves CAN say yes; the DD/block bars are implicated only for that window (which includes the 1987 crash and the 2008 crisis for Control A). Record as such — it does not license a general claim about the bar. |
| **Fail on beats-random (check 2)** | The signal adds nothing over chance selection through the same sizing stack. The replication is not a positive control in that variant — record as a failed replication, not as gate evidence. |

**Three guardrails on this table, also fixed now:**

- The table is read on the variant's OWN measures. An A1 pass does
  not rescue an A2 fail, and vice versa. The variant that speaks to
  #87's failure mode is A2 (same exit rule); A1 speaks to the
  published premium.
- No outcome in this table changes any past verdict. #87's NULLs,
  B22's, #72's — all stand under the ruler as written when they
  were judged. A miscalibration finding licenses a review of the
  ruler for the future, never a retroactive re-score.
- Compound failures (literal C10 + DD/blocks) are read dimension by
  dimension per the compound row above — never forced into a single
  row, and never read as a general verdict on the gate.

### 5.4 The month/quarter anchor: block-shuffle placebo (not the single-month shuffle)

The single-month time-shuffle placebo (§6.5) is NOT the null for
measures (b) and (c). It shuffles individual months of each
market's 252d-return series — but consecutive months of that series
share eleven of twelve months of overlapping data, so the series is
heavily autocorrelated by construction, and that autocorrelation is
exactly what produces the real signal's ~157-day mean hold.
Shuffling individual months destroys the persistence: the shuffled
signal flips sign far more often, producing many more, much shorter
trades — changing the hold-length and trade-frequency structure
that (b) and (c) count. A genuine trend signal could cluster its
closes more than its own single-month-shuffled self purely from
persistence, which under a shuffle anchor would misread as
"clustering is real." The single-month shuffle stays the null for
the return-timing void check (§6.4/§6.5) only, where it belongs.

Instead, (b) and (c) are anchored to a BLOCK-SHUFFLE placebo,
fixed now:

- Partition each market's monthly 252d-return series into
  contiguous 12-month blocks, shuffle the blocks, run the identical
  engine, 200 shuffles. The blocks preserve the local run-length
  structure a genuine trend signal naturally has, while breaking
  the link between a given run and the actual calendar window it
  landed in — which is the real question: does it matter WHEN in
  history this persistence occurred, not whether persistence exists
  at all.
- Record the distribution of largest-month and largest-quarter
  close shares across the 200 block-shuffles (median, p95), per
  variant, WITH and WITHOUT window-end exits.
- Interpretation, fixed now: if the variant's (b)/(c) shares sit
  within the block-shuffle distribution (≤ p95), the lumpiness is
  consistent with the archetype's own persistence and does NOT by
  itself license the "clustering is real" reading in §5.3 — the
  concentration finding goes to review alongside the literal-C10
  finding. If (b)/(c) sit above the block-shuffle p95, the
  clustering exceeds what the archetype's own persistence produces,
  and the "clustering is real" reading stands.
- Sensitivity (reported, not binding): the same distribution under
  24-month blocks. If the reading flips between 12- and 24-month
  blocks, the reading is "sensitive to block length" and goes to
  review, not to vindication.

## 6. Test protocol — Protocol W + Ruler v2

### 6.1 Window, clock, capital

- **Control A:** 1985-01-01 → 2009-12-31, daily bars. Expanding
  walk-forward: 600-bar initial history (≈ 2.4 years, so OOS starts
  ≈ 1987-05), 9 OOS blocks (Protocol W). The 252d signal needs 252
  bars; the 600-bar history satisfies it before the first OOS block.
  (OOS therefore includes the 1987 crash, the 2000–02 bear and the
  2008 crisis — the DD/block readings in §5.3 are read with that in
  mind.)
- **Control B:** 2010-01-01 → 2026-11-27, same walk-forward (OOS
  from ≈ 2012-05, 9 blocks) — the #87 window and clock, so B is
  directly comparable to #87.
- **Clock:** trading days (daily bars). Monthly rebalance on the
  first trading day of each calendar month, on the close.
- **Capital:** $10,000, single book, restarted per control (not per
  fold — Protocol W is one expanding book, not restarted folds).
  Per-trade net $ and net % recorded for every trade (Ruler v2
  §1.9).

### 6.2 Gate — Ruler v2's nine checks, applied exactly as built

The gate is Ruler v2 §1 (Gate W's eight checks + t ≥ 2.0 binding and
primary). It is applied to each variant separately (A1, A2, B) —
same checks, same thresholds, same ruler. Benchmarks (non-binding,
Ruler v2 §3): equal-weight B&H of the traded panel; cash 0% also
reported. **Fragility (Ruler v2 §4):** V1–V6 computed per variant
(V1 cost stress 0.30% flat; V2 half costs; V3 DD limit 25%; V4
tighter concentration HHI ≤ 0.06, episode ≤ 20%; V5 6 blocks,
≥ 4/6 positive; V6 random median of seeds {42, 7, 123}). A pass with
F > 0 is fragile and earns second-window validation (Protocol L),
not admission — for the CONTROL, a fragile pass still licenses
"the gate can say yes," but weakly; record F alongside the verdict.

**What the control can and cannot speak to (pre-registered):** as a
trade-list backtest it can speak to all nine checks — that is the
point of requiring a trade list (§1). It cannot speak to the paper
bar (two protocols + second-window validation): the control is a
gate diagnostic, not an admission attempt, and no second-window
validation is triggered by its outcome in either direction. Protocol
L is not run as part of the control.

### 6.3 Power expectation — stated before the run

Detecting a 0.30% per-trade edge at ~2% per-trade vol needs ≈ 350
trades at 80% power (Ruler v2 §5). Expected OOS trade counts:

- **A1 (1-month holds):** ~10,000–17,000 round-trips (58 markets ×
  ~25 years × ~12 rolls/year, fewer where the signal is flat — a
  flat signal still rolls monthly under §4.1). Powered with a wide
  margin; the per-trade mean will be small and the t-stat is read
  with the roll-cost convention (§4.1) in mind.
- **A2 (hold-until-flip):** ~1,500–3,000 round-trips (scaling #87's
  901 trend trades on 40 markets over 14.5 years by 58/40 markets
  and 25/14.5 years). Powered with margin.
- **B:** ~1,000–2,000 round-trips. Powered with margin.
- If any variant lands below 150 pooled trades, the verdict is
  INCONCLUSIVE by the ruler's flagging rule and the control cannot
  calibrate the bar on that variant — the bar is not lowered and
  the variant is not re-run on a shorter window to manufacture
  trades. (Not expected if the §3 minimums are met; the flag is
  stated so a thin outcome is labelled, not interpreted.)

### 6.4 Falsification criteria — what kills the control as a diagnostic

- **Data minimums not met → BLOCKED.** Control A: fewer than 40
  of 58 instruments qualify, or any asset class unrepresented.
  Control B: fewer than 25 markets qualify. A data failure is
  reported as BLOCKED, not a thinner test. (Control A was BLOCKED on
  the §2.4 gap; unblocked 2026-11-30 via §2.5 and now awaiting the
  user's go-ahead.)
- **Replication deviates materially from MOP → the control tests
  the deviation, not MOP.** A deviation in universe (different
  instruments), signal (different lookback), or rebalance (different
  clock) must be recorded in the data verification log before any
  P&L is computed, and the write-up labels the result as a test of
  the deviation. Sizing-stack differences from MOP are already
  recorded in §4.2 and do not count as deviation for this rule.
- **Replication shows no edge (return/t fail) → control VOID**
  (§5.3). The premise fails; nothing about the gate follows.
- **Shuffle placebo voids (real ≤ shuffle median) → calibration
  weakened, not voided.** The replication's edge is long-bias, not
  timing (the #87 placebo shape: real +64.05% vs shuffle median
  +53.43%). Record the caveat alongside the verdict; the control's
  reading on the gate is about the documented premium as traded,
  and a timing-void replication is a weaker positive than a
  timing-clean one. The A1 no-signal ablation (§6.5) is the second
  witness: if A1 matches the replication's return, the sizing
  stack is doing the work and the control is weakened the same way.
- **A pass with F > 0 → fragile pass.** Licenses "the gate can say
  yes" weakly only; record F and the flipping variations.

### 6.5 Placebo controls — void conditions, not diagnostics

- **Time-shuffled signal placebo.** Shuffle each market's 252d-return
  series in time (breaks the signal-timing link, keeps the return
  distribution), run the identical engine, 200 shuffles. **Void
  condition:** if the real replication's return does not exceed the
  shuffle-placebo median, the signal's timing adds nothing — see
  §6.4 for how a void is read (weakened, not voided as a control).
- **Random-selection placebo.** Same engine, random signals each
  rebalance, seed 42 + 5-seed median pooled. This is also the
  gate's random baseline (check 2).
- **A1 no-signal ablation (pre-registered, ARGUS-style).** Random
  signals through the IDENTICAL sizing stack (inverse-vol, vol
  target, stand-down), seed 42 + 5-seed median. If A1 matches the
  real replication's return, the signal adds nothing and the sizing
  stack is doing the work — the verdict is weakened as in §6.4.

**Supplementary diagnostic (NOT the control): AQR monthly factor
series.** Run checks 1, 2, 6, 8 and 9 (return, beats-random on
monthly returns, DD, block consistency, t-stat on monthly excess
returns) on the AQR monthly TSMOM factor series, January 1985 –
December 2009. Two fixes, applied in the A run's script before the
run and recorded here for the next control (user: "Apply both fixes
to the control design", 2026-11-29): (1) file parsing — the monthly
file's header is at row 17 and the original file's at row 10, and
the column names carry literal quotes, so columns are read
positionally; (2) check 2's null is random-sign (coin-flip signs on
the monthly returns), not a time-shuffle — a time-shuffle is
degenerate for cumulative returns. Checks 4, 5 and 7 (avg gross/trade, trade count,
HHI/episode) do not apply — there is no trade list — and are
reported as NOT APPLICABLE, never as passes. Interpretation rule,
fixed now: if the factor series passes the applicable checks, that
corroborates the return/significance half of the gate on the
documented premium in its own window; if it fails DD or blocks,
that is the same partial reading as §5.3's DD/block row (the bars
are strict even for the documented premium in a window containing
the 1987 and 2008 crashes); it says NOTHING about the concentration
half, and it is never cited as the control passing or failing. If
the file cannot be downloaded and verified (§2.3), the diagnostic
is BLOCKED on access and omitted, not approximated from memory.

**Supplementary diagnostic (NOT the control): live trend-following
index concentration.** Attempt to fetch published monthly returns
for a long-running trend-following composite (SG Trend Index first
choice) covering the control window (1985–2009 for A; 2010–2026
for B). Compute its largest-month and largest-quarter shares of
total return over the window and report them alongside (b)/(c).
Interpretation, fixed now: if the live index shows similar
month/quarter concentration to the control, that is outside
evidence trend-following is lumpy by nature — it does not depend on
getting any placebo construction right. If the control is far
lumpier than the live index, that supports the clustering reading.
Caveat, stated now: the index is monthly returns, not trade closes
— the quantities are analogous, not identical — so this is a
directional reference, never a binding check and never a substitute
for the §5.4 block-shuffle anchor. If the series cannot be
downloaded and verified, the diagnostic is BLOCKED on access and
omitted, not approximated from memory.

**Coverage for Control A:** the package ships SG Trend from
31 December 1999 only (§2.5), so for A the diagnostic covers
1999–2009, not the full 1985–2009 window. Compute the shares over
that sub-window and report them with the coverage stated; do not
extrapolate to 1985–1999. The index reports funded returns
including interest income while the control's contracts are excess
returns, so comparisons modestly favour the index (docs,
"Benchmarks").

### 6.6 Validation and the paper bar

- **No second-window validation is triggered by any outcome.** A
  control pass does not admit MOP (it is not an algo under test);
  a control fail does not reject MOP (it is a statement about the
  gate, read per §5.3).
- **The paper bar is untouched.** Nothing in this design admits
  anything to paper, and no control outcome lowers any bar.

## 7. Required outputs — what the run must record

- **Data verification log:** exact instrument list (verified
  against MOP's appendix / the AQR construction tabs for A — see §3.3
  for the pre-pinned mapping and the open 58-vs-55 discrepancy, which
  the log must resolve before any signal is computed; fetched set for
  B), bar counts, first/last dates, panel-entry dates per the §3.4
  genuine-launch rule, excluded instruments with the reason,
  qualifying-market counts vs the §3 minimums, `trendfollowing`
  version and file checksums (A). Written before any signal is computed.
- **Per-trade lists (per variant):** entry date, exit date, market,
  direction, notional, gross $, net $ (after all costs), net % —
  per Ruler v2 §1.9, so the t-stat is computed on net, not gross.
  Every row tagged with its variant (`A1`, `A2`, `B`).
- **Per-variant decomposition:** per-market P&L table; carry
  decomposition does not apply (no carry leg in this control).
- **Gate scores:** Ruler v2's nine checks per variant; fragility
  V1–V6 (F count); bootstrap 95% CI on mean per-trade net (10,000
  resamples, seed 42).
- **Concentration and temporal spread, per variant:** HHI, literal
  C10 (pooled, maximal simultaneously-open sets), largest month /
  quarter close shares (WITH and WITHOUT window-end exits),
  months with trades, largest asset-class share, top-3 months'
  combined share, largest episode with per-market breakdown.
- **Placebos and ablation:** shuffle-placebo distribution, random
  baselines (seed 42 + 5-seed median), A1 no-signal ablation.
- **Month/quarter anchor (§5.4):** block-shuffle (12-month blocks,
  200 shuffles) distribution of largest-month/quarter close shares
  per variant (median, p95), plus the 24-month-block sensitivity;
  SG Trend Index concentration shares, or its BLOCKED-on-access
  record.
- **Supplementary diagnostic:** AQR factor-series checks (§6.5),
  or its BLOCKED-on-access record.
- **ARSENAL.md entry** as the positive control, with the §5.3
  reading per variant stated plainly (control pass / fail /
  void, and which conclusion each outcome licenses). Dashboard
  Test Log updated in the batch of 10, in the existing format —
  not by this run.

## 8. Open decisions needing the user

1. **Control A data — RESOLVED 2026-11-30 (see §2.5, §9).** The unblock
   is the free public `trendfollowing` 1.4.0 package — no keyed or
   purchased dataset, no human signup or payment. The remaining
   decisions before Control A runs are the user's go-ahead and the
   cost-basis confirmation (§4.1.1, flagged).
2. **Control B timing — run now, or wait for Control A?** B is
   feasible from Yahoo today. It can run on your go-ahead now, or
   wait until Control A's data question is resolved. The default
   pre-registered here is: wait for Control A's resolution first,
   so the follow-up does not run ahead of the control it follows —
   overridable by your word.
3. **C10 ruler review — who decides?** If the control's §5.3 table
   lands on the "miscalibrated" row, the review is triggered, not
   the change: whether C10's definition or bar is revised, and to
   what, is your decision. No agent amends the ruler unilaterally,
   and no revision applies retroactively to any past verdict.
4. **MOP instrument-list verification — the paper's appendix and
   the AQR dataset construction tabs are the sources of truth.**
   The run agent verifies the 58-instrument list against them
   before fetching. If the sources disagree with each other, the
   run is BLOCKED on the discrepancy until it is resolved — the
   agent does not pick a list.

## 9. Amendment log (pre-run changes — nothing here follows a run)

- **2026-11-29 — §5.3 compound-failure row + §5.4 block-shuffle
  anchor + §6.5 live-index diagnostic (applied by Moose; the user
  delegated the call: "use your intuition").** (1) §5.3 gains a
  compound-failure row: C10 + DD/blocks failing together is read
  dimension by dimension (Claude's review caught that 87a/87b
  match no row as written; Moose verified against the table).
  (2) §5.4 adds the block-shuffle placebo as the anchor for
  month/quarter shares (b)/(c). Moose's first proposal — anchor
  (b)/(c) to the existing single-month shuffle — was withdrawn
  before application: Claude caught that shuffling individual
  months of the autocorrelated 252d-return series destroys the
  persistence the measures count, which would misread genuine
  trend persistence as real clustering. The single-month shuffle
  stays the null for the return-timing void check only. (3) §6.5
  gains the SG Trend Index concentration diagnostic as outside,
  directional evidence. No numbers from any control run were seen
  before these amendments; Control A is still BLOCKED on data and
  no control has run.
- **2026-11-29 — §8 item 2 default overridden by the user ("Run B
  now").** Control B runs now, in parallel with Control A remaining
  BLOCKED on data (the unblock path — CSI / Pinnacle / CME DataMine
  — still needs the user's choice; no agent signs up or purchases
  anything). Re-run of B after A lands only if A's results change
  B's design (e.g. A exposes a flaw in the rule or universe);
  otherwise the same backtest reproduces the same numbers and no
  re-run is warranted. Recorded before B's run started.
- **2026-11-30 — Control A unblocked by a free public source (§2.5,
  §3.3, §3.4, §4.1.1; user delegated design-fix decisions: "use your
  intuition").** (1) §2.5 names `trendfollowing` 1.4.0 as Control A's
  data source (84 back-adjusted continuous futures, 1959–2026,
  Bloomberg-sourced, MIT; panel shape, live counts, construction,
  and return verification all spot-checked from the installed
  package this session — ES1 vs Yahoo ES=F median |diff| 0.01 bp
  on 6,515 pairs, GC1 vs Yahoo GC=F 0.19 bp on 6,476 pairs; levels
  do not match by construction). §2.4's paid-unblock path is
  superseded; the truncated Yahoo 2000–2009 fallback is no longer
  needed and is not used. (2) §3.3 pins the MOP-58 → package-84
  mapping contract by contract: 49 map, 6 confirmed missing
  (FTSE/MIB, IBEX 35, Australia 3y, Aluminum, Nickel, Zinc);
  lumber is not a MOP instrument. The paper claims 58 but Table 1
  + Appendix enumerate 55 — the 3 phantom instruments are OPEN,
  with a pre-committed resolution path against the AQR tabs
  (extend / run on verified 55 as a labelled deviation / BLOCKED
  only on contradiction). Minimum recomputed: 49 ≥ 40, all four
  classes, holds under every branch. (3) §3.4 adopts the
  genuine-launch panel-entry rule (never backfilled; MOP's own
  pre-futures index backfill is not inherited) and records the
  energy treatment (leg absent Jan 1985 – Jun 1986; WTI not in the
  package until Jan 1989). (4) §4.1.1 recommends the Hurst (2017)
  Exhibit B1 cost schedule for A with reasoning, and FLAGS it for
  user confirmation before any run; check 4's bar and the flat-0.05%
  sensitivity line are defined. (5) §6.5 SG diagnostic covers
  1999–2009 only for A (package ships SG Trend from 1999-12-31).
  §8 item 1 marked resolved. No numbers from any control run were
  seen before this amendment; Control B is running, Control A
  awaits the user's go-ahead + cost-basis confirmation.
- **2026-11-29 — Cost basis: user decision, run authorized ("run A
  in parallel hursts costs and with flat cost").** §4.1.1's plan
  (Hurst primary, flat 0.05% as one extra non-binding line per
  variant) is SUPERSEDED: Control A runs as FOUR variants, each
  judged independently — A1-Hurst, A1-Flat, A2-Hurst, A2-Flat (A1 =
  verbatim MOP 1-month holds; A2 = hold-until-flip; Hurst =
  Exhibit B1 schedule per §4.1.1, check 4's bar = trade-weighted
  mean round-trip cost; Flat = 0.05% round-trip, check 4's bar =
  0.05%). Each variant is a separate algo by the user's
  definition. Recorded before the run started. (Control B has since
  landed: FAIL 4/9, NULL, §5.3 VOID.)
- **2026-11-29 — Flat-cost full runs REDACTED (user delegated:
  "you can redact the flat cost if you dont see it necessary").**
  Moose's call: drop A1-Flat and A2-Flat as full runs; Control A
  runs as TWO variants (A1-Hurst, A2-Hurst). Reasons recorded:
  costs do not change the signals or the sizing (both price/vol
  based), so the flat trade list is near-identical to the Hurst
  one — only net $ per trade differs (plus possible stand-down
  divergence); §4.1.1's flat-0.05% gate-score line per variant
  already answers the exact question the flat run was meant to
  answer (did costs drive the verdict? how does it compare to B?).
  A full flat run would double the run for a number the line
  already gives. The flat line is RETAINED (not dropped).
  Recorded before any signal was computed; the run agent was
  corrected in the same turn.
- **2026-11-29 — Both AQR-diagnostic fixes applied to the design
  (user: "Apply both fixes to the control design").** The two
  pre-run fixes from the A run's script (control_a.md §(4)) are
  now recorded in §6.5: (1) file parsing — monthly header row 17,
  original-file header row 10, columns read positionally (names
  carry literal quotes); (2) check 2's null is random-sign
  (coin-flip signs), not a time-shuffle (degenerate for cumulative
  returns). Design-only amendment — no verdict, no re-score, no
  re-run; the A run's numbers are unchanged.
