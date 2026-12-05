# Phase 2A Replay Report — Portfolio Test #1 (core run, P1–P3 + P6)

Pre-registration: `arsenal/design/phase2a_replay_preregistration.md` (frozen 2026-12-04 03:41 UTC). One counted run; no tuning after seeing numbers. P4 (random book), P5 (placebo), P7 (fragility) were NOT run in this execution — separate later variation run under the same pre-registration. The R1 ablation is likewise deferred. This report never declares a full Phase 2A pass.

## Headlines

- **Book return: 58.1%** vs benchmark 271.61% (P1: FAIL)
- **Monthly t: 1.6849** over 120 months (P2: FAIL)
- **Max drawdown: 18.01%** (P3: PASS)
- **Contributor bar (P6): FAIL** — EY-LONG: corr 0.9439, real t 1.6849 vs flipped p95 0.7231 (pass); ROE-LONG: corr 0.4274, real t 1.6849 vs flipped p95 2.1626 (FAIL); VOL: corr 0.805, real t 1.6849 vs flipped p95 1.71 (FAIL)
- **K1 latched: False** (latching = P3 fail by construction); **K4 stood down: ROE-LONG, EY-LONG**

## Per-leg results

- **EY-LONG**: total 133.6%, monthly t 2.0368, max DD 27.87%, final equity $81,723.29 (n=120 months)
- **ROE-LONG**: total 11.29%, monthly t 0.7498, max DD 8.13%, final equity $38,934.53 (n=120 months)
- **VOL**: total 26.51%, monthly t 0.8053, max DD 32.28%, final equity $37,952.20 (n=120 months)

### VOL leg-level honest null (cash/breakeven, design §9)

- Monthly sleeve t: 0.8053 (bar ≥ 2.0); bootstrap 95% CI of mean monthly return: [-0.4111, 0.866]% (bar: excludes zero). **FAILS** its leg-level null.
- Vol entries: 248, settlements: 248, realised P&L: $7,952.20, max-loss hits: 5, skips: 112.

## Cost reconciliation (design §3)

- QV fills: 3388; gross notional $1,240,238.99.
- Engine execution cost (adverse price-vs-mid + fees): $1,179.30 (of which fees $620.12).
- Backtest assumption (0.05% round-trip): $620.12.
- Divergence (engine − assumed): $559.18.

## Concentration / blocks (diagnostic)

- C10: best month 7.8% of positive monthly P&L, best quarter 12.36% (V4 bounds 20%/32% apply in P7).
- Blocks positive: 4/6 ([6.11, 21.73, 11.15, 21.12, -9.09, 0.0]).

## Kill-switch events and skips

- Events: 4.
  - {'kind': 'K4', 'leg': 'ROE', 'date': '2017-01-31', 'leg_12m_pct': 16.37, 'bench_12m_pct': 27.49, 'detail': 'leg trails benchmark by >= 10pp over trailing 12m'}
  - {'kind': 'flatten', 'algo': 'ROE-LONG', 'date': '2017-02-17', 'fills': 15}
  - {'kind': 'K4', 'leg': 'EY', 'date': '2021-02-26', 'leg_12m_pct': 36.12, 'bench_12m_pct': 46.7, 'detail': 'leg trails benchmark by >= 10pp over trailing 12m'}
  - {'kind': 'flatten', 'algo': 'EY-LONG', 'date': '2021-03-02', 'fills': 40}
- Vol skips: 112.
  - {'ticker': 'SPY', 'entry': '2014-12-02', 'expiry': '2015-01-16', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'QQQ', 'entry': '2014-12-02', 'expiry': '2015-01-16', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'IWM', 'entry': '2014-12-02', 'expiry': '2015-01-16', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'SPY', 'entry': '2015-11-03', 'expiry': '2015-12-18', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'SPY', 'entry': '2016-02-02', 'expiry': '2016-03-18', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'QQQ', 'entry': '2016-02-02', 'expiry': '2016-03-18', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'IWM', 'entry': '2016-02-02', 'expiry': '2016-03-18', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'SPY', 'entry': '2018-11-06', 'expiry': '2018-12-21', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'QQQ', 'entry': '2018-11-06', 'expiry': '2018-12-21', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'IWM', 'entry': '2018-11-06', 'expiry': '2018-12-21', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'QQQ', 'entry': '2018-12-04', 'expiry': '2019-01-18', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'SPY', 'entry': '2019-09-03', 'expiry': '2019-10-18', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'QQQ', 'entry': '2019-09-03', 'expiry': '2019-10-18', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'IWM', 'entry': '2019-09-03', 'expiry': '2019-10-18', 'reason': 'no chain rows quoted on entry date'}
  - {'ticker': 'SPY', 'entry': '2020-03-31', 'expiry': '2020-05-15', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'QQQ', 'entry': '2020-03-31', 'expiry': '2020-05-15', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'IWM', 'entry': '2020-03-31', 'expiry': '2020-05-15', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'IWM', 'entry': '2020-05-05', 'expiry': '2020-06-19', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'QQQ', 'entry': '2022-02-28', 'expiry': '2022-04-14', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'SPY', 'entry': '2022-05-03', 'expiry': '2022-06-17', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-05-03', 'expiry': '2022-06-17', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-05-03', 'expiry': '2022-06-17', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-05-31', 'expiry': '2022-07-15', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'QQQ', 'entry': '2022-05-31', 'expiry': '2022-07-15', 'reason': 'R1 ban: max loss last expiry'}
  - {'ticker': 'IWM', 'entry': '2022-05-31', 'expiry': '2022-07-15', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-07-05', 'expiry': '2022-08-19', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-07-05', 'expiry': '2022-08-19', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-07-05', 'expiry': '2022-08-19', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-08-02', 'expiry': '2022-09-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-08-02', 'expiry': '2022-09-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-08-02', 'expiry': '2022-09-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-09-06', 'expiry': '2022-10-21', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-09-06', 'expiry': '2022-10-21', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-09-06', 'expiry': '2022-10-21', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-10-04', 'expiry': '2022-11-18', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-10-04', 'expiry': '2022-11-18', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-10-04', 'expiry': '2022-11-18', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-11-01', 'expiry': '2022-12-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-11-01', 'expiry': '2022-12-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-11-01', 'expiry': '2022-12-16', 'reason': 'K3 governor latched'}
  - ... and 72 more (see numbers JSON).

## Verdict (core only)

- P1 beats benchmark: False
- P2 monthly t ≥ 2.0: False
- P3 drawdown ≤ 30%: True
- P6 contributor bar, every leg: False
- P4 beats random: NOT RUN
- P5 placebo clean: NOT RUN
- P7 fragility F = 0: NOT RUN

**Book verdict from this run: FAIL** — at least one core criterion failed, and any one fails = the book fails (§9). The variation run (P4/P5/P7) need not be run.

## Deviations and findings

### D-1 — K4 look-ahead bug (fixed before this counted run)

Run 1 of this replay (preserved as `phase2a_replay_numbers_run1_voided.json` / `phase2a_replay_report_run1_voided.md`) is VOIDED. Its K4 check took the trailing-12m benchmark as the last 12 of the FULL 120-month list — a look-ahead. At the 2015-12-31 check it used 2024's +15.84% (verified independently) instead of 2015's +0.09%, and stood down both QV legs in year 1 (EY trailed by 10.31pp vs 2024 but only 5.44pp vs 2015; ROE 19.36pp vs 2024 but only 3.61pp vs 2015). The fix aligns the benchmark slice to the check date (`bench_monthly[n-12:n]`, n = len(months)-1). No frozen parameter changed. All four harnesses re-run after the fix: driver 87/87, engine 26/26, options-data 54/54, sleeve 82/82. Precedent: #111 D-0 (code fix, first run discarded, single counted run post-fix).

### F-2A-1 — the frozen benchmark is survivorship-tilted

The frozen benchmark compounds to +271.61% over 2015–2024, but the actual equal-weight S&P 500 (RSP, Yahoo, verified live 2026-12-04) returned +116.3% price / +156.2% total over the same window. The frozen definition is an equal-weight mean over the retrospective price-file universe (655 files, 555 names priced on 2014-12-31), not the S&P 500 as it was. The benchmark was computed exactly as frozen (independent recompute matches), so P1 is judged against it as frozen — but P1 as frozen is nearly unwinnable and K4's trailing comparisons inherit the same bias. Recorded for the next pre-registration: the benchmark needs a point-in-time universe or a published EW index series. Not a reason to change this run's benchmark — that would be tuning after seeing numbers.

## Equity curves (month-end, $)

Months: 2014-12-31, 2015-01-30, 2015-02-27, 2015-03-31, 2015-04-30, 2015-05-29, 2015-06-30, 2015-07-31, 2015-08-31, 2015-09-30, 2015-10-30, 2015-11-30, 2015-12-31, 2016-01-29, 2016-02-29, 2016-03-31, 2016-04-29, 2016-05-31, 2016-06-30, 2016-07-29, 2016-08-31, 2016-09-30, 2016-10-31, 2016-11-30, 2016-12-30, 2017-01-31, 2017-02-28, 2017-03-31, 2017-04-28, 2017-05-31, 2017-06-30, 2017-07-31, 2017-08-31, 2017-09-29, 2017-10-31, 2017-11-30, 2017-12-29, 2018-01-31, 2018-02-28, 2018-03-29, 2018-04-30, 2018-05-31, 2018-06-29, 2018-07-31, 2018-08-31, 2018-09-28, 2018-10-31, 2018-11-30, 2018-12-31, 2019-01-31, 2019-02-28, 2019-03-29, 2019-04-30, 2019-05-31, 2019-06-28, 2019-07-31, 2019-08-30, 2019-09-30, 2019-10-31, 2019-11-29, 2019-12-31, 2020-01-31, 2020-02-28, 2020-03-31, 2020-04-30, 2020-05-29, 2020-06-30, 2020-07-31, 2020-08-31, 2020-09-30, 2020-10-30, 2020-11-30, 2020-12-31, 2021-01-29, 2021-02-26, 2021-03-31, 2021-04-30, 2021-05-28, 2021-06-30, 2021-07-30, 2021-08-31, 2021-09-30, 2021-10-29, 2021-11-30, 2021-12-31, 2022-01-31, 2022-02-28, 2022-03-31, 2022-04-29, 2022-05-31, 2022-06-30, 2022-07-29, 2022-08-31, 2022-09-30, 2022-10-31, 2022-11-30, 2022-12-30, 2023-01-31, 2023-02-28, 2023-03-31, 2023-04-28, 2023-05-31, 2023-06-30, 2023-07-31, 2023-08-31, 2023-09-29, 2023-10-31, 2023-11-30, 2023-12-29, 2024-01-31, 2024-02-29, 2024-03-28, 2024-04-30, 2024-05-31, 2024-06-28, 2024-07-31, 2024-08-30, 2024-09-30, 2024-10-31, 2024-11-29, 2024-12-31

Book: 99,933.43, 98,683.76, 102,556.62, 101,888.50, 102,259.67, 103,619.92, 102,226.49, 104,887.10, 99,421.48, 98,185.03, 104,368.72, 104,371.59, 101,732.29, 95,749.34, 95,969.04, 101,105.48, 101,583.19, 103,339.04, 103,593.97, 106,500.31, 106,043.05, 106,762.61, 106,065.92, 109,991.97, 111,118.93, 114,261.56, 116,535.31, 117,063.46, 117,973.07, 118,694.08, 119,296.60, 120,234.69, 120,489.91, 122,488.24, 123,417.92, 125,548.92, 126,457.45, 130,017.81, 127,942.66, 127,864.15, 129,089.67, 130,716.96, 130,836.34, 134,195.69, 135,224.20, 134,461.76, 125,040.22, 127,177.96, 119,755.28, 127,566.28, 129,211.85, 130,745.80, 134,069.33, 127,001.82, 134,012.70, 136,129.86, 133,070.26, 135,411.79, 137,978.13, 140,872.20, 143,479.94, 143,889.13, 133,968.65, 117,976.84, 130,180.00, 133,798.53, 137,306.79, 140,796.07, 146,018.57, 143,547.08, 145,686.85, 156,369.61, 160,077.99, 162,685.05, 165,921.85, 168,573.69, 169,537.89, 170,659.09, 171,591.29, 172,072.49, 173,782.89, 171,792.89, 174,932.09, 175,184.29, 176,080.49, 166,503.69, 165,181.69, 165,401.69, 160,201.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89, 157,989.89

EY-LONG: 34,984.22, 34,581.33, 36,646.46, 35,916.69, 36,290.09, 37,136.46, 36,319.13, 37,689.21, 36,011.33, 34,957.16, 38,368.47, 38,222.89, 36,919.48, 34,418.92, 35,634.87, 37,740.59, 37,510.91, 38,173.84, 37,553.09, 39,559.55, 39,682.30, 40,127.22, 39,737.04, 41,881.58, 42,497.57, 44,009.63, 45,574.10, 45,787.39, 46,396.80, 46,831.55, 47,254.50, 47,715.34, 47,984.33, 49,632.97, 49,968.05, 52,110.14, 52,653.27, 55,440.39, 53,984.24, 53,344.33, 53,573.53, 54,761.10, 54,518.02, 57,384.73, 58,067.29, 56,892.46, 53,193.83, 55,016.98, 49,068.52, 53,738.01, 55,401.30, 56,481.61, 59,335.90, 53,254.09, 58,092.95, 59,780.89, 56,392.90, 58,742.51, 60,687.14, 63,070.02, 65,059.31, 64,971.70, 58,996.03, 46,928.53, 55,853.10, 58,586.70, 61,064.88, 63,434.35, 67,648.88, 64,855.35, 64,835.73, 74,136.29, 76,794.16, 78,253.61, 80,308.30, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29, 81,723.29

ROE-LONG: 34,984.18, 33,740.09, 35,181.33, 34,586.16, 34,549.08, 34,701.76, 33,774.20, 34,665.72, 33,037.63, 32,322.39, 34,669.54, 34,640.03, 33,752.31, 32,824.01, 32,514.13, 35,155.24, 35,524.06, 35,919.02, 36,800.94, 37,358.20, 36,435.43, 36,379.49, 35,750.40, 37,045.17, 37,210.37, 38,196.27, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53, 38,934.53

VOL: 30,000.00, 30,401.20, 30,781.40, 31,445.80, 31,485.80, 31,854.00, 32,212.20, 32,617.40, 30,463.60, 31,001.80, 31,433.00, 31,621.80, 31,177.00, 28,627.20, 27,954.20, 28,348.40, 28,694.60, 29,399.00, 29,399.00, 29,745.20, 30,091.40, 30,426.60, 30,752.80, 31,248.00, 31,596.20, 32,245.60, 32,245.60, 32,563.80, 32,870.00, 33,162.20, 33,344.40, 33,826.60, 33,817.80, 34,170.00, 34,771.40, 34,771.40, 35,143.60, 35,924.00, 35,324.00, 35,892.20, 36,891.40, 37,337.60, 37,705.80, 38,205.00, 38,556.20, 38,970.40, 33,254.60, 33,573.60, 32,102.40, 35,245.80, 35,245.80, 35,708.00, 36,181.20, 35,203.40, 37,379.60, 37,814.80, 38,154.00, 38,154.00, 38,782.20, 39,301.40, 39,927.60, 40,432.80, 36,499.00, 32,588.20, 35,873.20, 36,774.00, 37,812.20, 38,939.40, 39,960.60, 40,288.80, 42,456.00, 43,852.20, 44,908.40, 46,063.60, 47,259.80, 48,536.00, 49,500.20, 50,621.40, 51,553.60, 52,034.80, 53,745.20, 51,755.20, 54,894.40, 55,146.60, 56,042.80, 46,466.00, 45,144.00, 45,364.00, 40,164.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20, 37,952.20

Benchmark monthly (%): -1.81, 6.12, -0.28, 0.13, 1.45, -1.79, 1.28, -5.44, -3.46, 6.63, 0.28, -2.32, -6.02, 1.44, 8.32, 1.03, 1.91, -0.24, 4.82, 0.62, 0.27, -2.85, 5.40, 0.95, 3.32, 3.37, 0.09, 0.80, 1.02, 1.54, 1.37, -0.39, 3.61, 2.00, 3.82, 0.92, 4.93, -3.62, -0.48, 0.36, 2.75, 0.73, 2.90, 2.88, -0.26, -7.78, 2.52, -10.12, 10.09, 4.44, 0.67, 3.91, -7.05, 7.69, 1.09, -3.67, 2.68, 1.09, 3.91, 2.82, -0.76, -8.60, -19.46, 15.93, 6.43, 2.04, 4.88, 5.54, -2.64, -0.21, 16.87, 4.70, 3.46, 6.26, 7.56, 4.80, 1.93, 0.75, 0.56, 2.70, -3.85, 5.72, -2.74, 5.15, -4.96, -0.52, 2.87, -7.09, 0.62, -10.19, 9.64, -2.91, -9.63, 10.10, 6.50, -5.50, 8.80, -3.08, -0.95, -0.36, -2.68, 8.22, 4.29, -3.35, 2.70, -4.83, 9.50, 7.71, -1.00, 4.91, 5.64, -5.28, 3.46, -0.90, 4.86, 1.54, 2.60, -1.12, 7.28, -6.17

Run time: 21.0s. Numbers: `phase2a_replay_numbers.json`.

## Diagnostics — variation run (P4/P5/P7 + R1 ablation)

Run under the same frozen pre-registration; the counted core run was NOT re-run and its verdict stands. Diagnostic only.

### P4 — Beats random

- Seed-42 random book: **90.11%** (t 1.86, DD 24.44%) vs real **58.10%** — **FAIL**
- 5-seed median (seeds 42/7/123/2024/99): **49.60%**; 3-seed median (42/7/123): **29.64%**
- Per-seed random returns: 42: 90.11%, 7: 25.80%, 123: 29.64%, 2024: 69.09%, 99: 49.60%
- Leg-level random twins (seed 42, single-leg runs):
  - EY-LONG: real 133.60% vs twin 65.50% — beats twin
  - ROE-LONG: real 11.29% vs twin 203.44% — LOSES to twin

### P5 — Placebo (200 perms, seeds 0..199)

- Median placebo book return: **50.82%** (upper median; real 58.10%; V-2 threshold 29.05%) — **V-2 FIRES**
- Placebo monthly t ≥ 2.0 in **42/200 perms (share 0.210; V-3 threshold 0.05)** — **V-3 FIRES**
- Placebo: **VOIDED**

### P7 — Fragility

- **F = 1**
- V1_cost_stress: flips_verdict=False {'book_return_pct': 56.08}
- V2_half_costs: flips_verdict=False {'book_return_pct': 58.9}
- V3_dd_bar_25: flips_verdict=False {'book_return_pct': 58.1, 'k1_latched': False}
- V4_tight_concentration: flips_verdict=False {'concentration': {'month_share_pct': 7.8, 'quarter_share_pct': 12.36}}
- V5_blocks_6: flips_verdict=False {'n_positive': 4, 'block_returns': [6.11, 21.73, 11.15, 21.12, -9.09, 0.0]}
- V6_random_median_42_7_123: flips_verdict=True {'median_random_return_pct': 29.64, 'random_returns_pct': [25.8, 29.64, 90.11]}

### R1 ablation (diagnostic, not binding; R1 stays in the design)

- R1 disabled: book **61.22%** (t 1.78, DD 16.86%) vs R1 on +58.10% (t 1.68, DD 18.01%)
- VOL entries 257 (vs 248 with R1), R1 skips 0, realised P&L $11,078.80 (vs $7,952.20 with R1), max-loss hits 12 (vs 12 with R1)
