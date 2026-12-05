# Phase 2A Re-run Report — Portfolio Test #1, second run (core, P1–P3 + P6)

Pre-registration: `arsenal/design/phase2a_rerun_preregistration.md` (frozen 2026-12-04 10:15 UTC). One counted run; no tuning after seeing numbers. Two changes vs 2A, and only two: the RSP total-return benchmark (+159.29%) and the time-based K4/K3 release rule (K4 12 months in cash, K3 3 months paused). P4 (random book), P5 (placebo), P7 (fragility) were NOT run in this execution — separate later variation run under the same pre-registration. R1 stays ON; there is no R1 ablation in this re-run. This report never declares a full pass. The 2A verdict (FAILED) stands as judged regardless of this re-run's outcome.

## Headlines

- **Book return: 149.58%** vs benchmark 159.3% (P1: FAIL)
- **Monthly t: 2.3751** over 120 months (P2: PASS)
- **Max drawdown: 22.12%** (P3: PASS)
- **Contributor bar (P6): FAIL** — EY-LONG: corr 0.9534, real t 2.3751 vs flipped p95 0.8296 (pass); ROE-LONG: corr 0.8451, real t 2.3751 vs flipped p95 1.6827 (pass); VOL: corr 0.7437, real t 2.3751 vs flipped p95 2.456 (FAIL)
- **K1 latched: False** (latching = P3 fail by construction); **K4 stood down: ROE-LONG**

## Per-leg results

- **EY-LONG**: total 267.15%, monthly t 2.4305, max DD 27.87%, final equity $128,444.25 (n=120 months)
- **ROE-LONG**: total 130.95%, monthly t 2.4096, max DD 18.09%, final equity $80,794.27 (n=120 months)
- **VOL**: total 39.87%, monthly t 1.0602, max DD 32.28%, final equity $41,960.20 (n=120 months)

### VOL leg-level honest null (cash/breakeven, design §9)

- Monthly sleeve t: 1.0602 (bar ≥ 2.0); bootstrap 95% CI of mean monthly return: [-0.3336, 0.9456]% (bar: excludes zero). **FAILS** its leg-level null.
- Vol entries: 258, settlements: 258, realised P&L: $11,960.20, max-loss hits: 5, skips: 102.

## Cost reconciliation (design §3)

- QV fills: 6692; gross notional $3,569,978.37.
- Engine execution cost (adverse price-vs-mid + fees): $3,395.04 (of which fees $1,784.99).
- Backtest assumption (0.05% round-trip): $1,784.99.
- Divergence (engine − assumed): $1,610.05.

## Concentration / blocks (diagnostic)

- C10: best month 5.3% of positive monthly P&L, best quarter 8.52% (V4 bounds 20%/32% apply in P7).
- Blocks positive: 5/6 ([6.11, 29.03, 20.55, 40.66, -9.21, 18.4]).

## Kill-switch events and skips

- Events: 21.
  - {'kind': 'K4', 'leg': 'ROE', 'date': '2021-03-31', 'leg_12m_pct': 60.49, 'bench_12m_pct': 71.45, 'detail': 'leg trails benchmark by >= 10pp over trailing 12m'}
  - {'kind': 'flatten', 'algo': 'ROE-LONG', 'date': '2021-04-06', 'fills': 27}
  - {'kind': 'K4_release', 'leg': 'ROE', 'date': '2022-03-31', 'stood_down_date': '2021-03-31', 'months_in_cash': 12, 'rule': 'time-based: 12 months'}
  - {'kind': 'K4', 'leg': 'ROE', 'date': '2022-03-31', 'leg_12m_pct': 2.07, 'bench_12m_pct': 12.85, 'detail': 'leg trails benchmark by >= 10pp over trailing 12m'}
  - {'kind': 'flatten', 'algo': 'ROE-LONG', 'date': '2022-04-05', 'fills': 27}
  - {'kind': 'K3_release', 'date': '2022-07-05', 'rule': 'time-based: 3 months'}
  - {'kind': 'K3_release', 'date': '2022-10-04', 'rule': 'time-based: 3 months'}
  - {'kind': 'K3_release', 'date': '2023-01-03', 'rule': 'time-based: 3 months'}
  - {'kind': 'K4_release', 'leg': 'ROE', 'date': '2023-03-31', 'stood_down_date': '2022-03-31', 'months_in_cash': 12, 'rule': 'time-based: 12 months'}
  - {'kind': 'K3_release', 'date': '2023-04-04', 'rule': 'time-based: 3 months'}
  - {'kind': 'K3_release', 'date': '2023-07-05', 'rule': 'time-based: 3 months'}
  - {'kind': 'K4', 'leg': 'ROE', 'date': '2023-09-29', 'leg_12m_pct': 1.75, 'bench_12m_pct': 13.32, 'detail': 'leg trails benchmark by >= 10pp over trailing 12m'}
  - {'kind': 'flatten', 'algo': 'ROE-LONG', 'date': '2023-10-03', 'fills': 31}
  - {'kind': 'K3_release', 'date': '2023-10-03', 'rule': 'time-based: 3 months'}
  - {'kind': 'K3_release', 'date': '2024-01-02', 'rule': 'time-based: 3 months'}
  - {'kind': 'K3_release', 'date': '2024-04-02', 'rule': 'time-based: 3 months'}
  - {'kind': 'K3_release', 'date': '2024-07-02', 'rule': 'time-based: 3 months'}
  - {'kind': 'K4_release', 'leg': 'ROE', 'date': '2024-09-30', 'stood_down_date': '2023-09-29', 'months_in_cash': 12, 'rule': 'time-based: 12 months'}
  - {'kind': 'K4', 'leg': 'ROE', 'date': '2024-09-30', 'leg_12m_pct': -1.6, 'bench_12m_pct': 28.48, 'detail': 'leg trails benchmark by >= 10pp over trailing 12m'}
  - {'kind': 'flatten', 'algo': 'ROE-LONG', 'date': '2024-10-01', 'fills': 31}
  - {'kind': 'K3_release', 'date': '2024-10-01', 'rule': 'time-based: 3 months'}
- Vol skips: 102.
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
  - {'ticker': 'QQQ', 'entry': '2022-07-05', 'expiry': '2022-08-19', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-07-05', 'expiry': '2022-08-19', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-08-02', 'expiry': '2022-09-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-08-02', 'expiry': '2022-09-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-08-02', 'expiry': '2022-09-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-09-06', 'expiry': '2022-10-21', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-09-06', 'expiry': '2022-10-21', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-09-06', 'expiry': '2022-10-21', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-10-04', 'expiry': '2022-11-18', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-10-04', 'expiry': '2022-11-18', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-11-01', 'expiry': '2022-12-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-11-01', 'expiry': '2022-12-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'IWM', 'entry': '2022-11-01', 'expiry': '2022-12-16', 'reason': 'K3 governor latched'}
  - {'ticker': 'SPY', 'entry': '2022-12-06', 'expiry': '2023-01-20', 'reason': 'K3 governor latched'}
  - {'ticker': 'QQQ', 'entry': '2022-12-06', 'expiry': '2023-01-20', 'reason': 'K3 governor latched'}
  - ... and 62 more (see numbers JSON).

## Verdict (core only)

- P1 beats benchmark: False
- P2 monthly t ≥ 2.0: True
- P3 drawdown ≤ 30%: True
- P6 contributor bar, every leg: False
- P4 beats random: NOT RUN
- P5 placebo clean: NOT RUN
- P7 fragility F = 0: NOT RUN

**Book verdict from this run: FAIL** — at least one core criterion failed, and any one fails = the book fails (§9). The variation run (P4/P5/P7) need not be run.

## Changes vs 2A (frozen before this run)

1. Benchmark: RSP total-return series (+159.29% over the window), frozen in the pre-registration §4 and in `data/rsp_benchmark_monthly.json`. The 2A benchmark (+271.61%) was survivorship-tilted (F-2A-1).
2. Governor release: time-based (K4 12 months in cash at full weight, K3 3 months paused), chosen by the user 2026-12-04 over the shadow-based rule. K1 unchanged (latched, no release). R1 stays ON.

- K4 releases in this run: 3; K3 releases: 10. Release events are in the event log (kind K4_release / K3_release).

Known properties of the time-based rule as chosen (recorded in the pre-registration §5 before the run): a re-entered QV leg may re-trip at the same month-end because its trailing-12m return includes its cash months; a released K3 governor may re-latch at the next mark while sleeve DD is still >= 25%.

## Equity curves (month-end, $)

Months: 2014-12-31, 2015-01-30, 2015-02-27, 2015-03-31, 2015-04-30, 2015-05-29, 2015-06-30, 2015-07-31, 2015-08-31, 2015-09-30, 2015-10-30, 2015-11-30, 2015-12-31, 2016-01-29, 2016-02-29, 2016-03-31, 2016-04-29, 2016-05-31, 2016-06-30, 2016-07-29, 2016-08-31, 2016-09-30, 2016-10-31, 2016-11-30, 2016-12-30, 2017-01-31, 2017-02-28, 2017-03-31, 2017-04-28, 2017-05-31, 2017-06-30, 2017-07-31, 2017-08-31, 2017-09-29, 2017-10-31, 2017-11-30, 2017-12-29, 2018-01-31, 2018-02-28, 2018-03-29, 2018-04-30, 2018-05-31, 2018-06-29, 2018-07-31, 2018-08-31, 2018-09-28, 2018-10-31, 2018-11-30, 2018-12-31, 2019-01-31, 2019-02-28, 2019-03-29, 2019-04-30, 2019-05-31, 2019-06-28, 2019-07-31, 2019-08-30, 2019-09-30, 2019-10-31, 2019-11-29, 2019-12-31, 2020-01-31, 2020-02-28, 2020-03-31, 2020-04-30, 2020-05-29, 2020-06-30, 2020-07-31, 2020-08-31, 2020-09-30, 2020-10-30, 2020-11-30, 2020-12-31, 2021-01-29, 2021-02-26, 2021-03-31, 2021-04-30, 2021-05-28, 2021-06-30, 2021-07-30, 2021-08-31, 2021-09-30, 2021-10-29, 2021-11-30, 2021-12-31, 2022-01-31, 2022-02-28, 2022-03-31, 2022-04-29, 2022-05-31, 2022-06-30, 2022-07-29, 2022-08-31, 2022-09-30, 2022-10-31, 2022-11-30, 2022-12-30, 2023-01-31, 2023-02-28, 2023-03-31, 2023-04-28, 2023-05-31, 2023-06-30, 2023-07-31, 2023-08-31, 2023-09-29, 2023-10-31, 2023-11-30, 2023-12-29, 2024-01-31, 2024-02-29, 2024-03-28, 2024-04-30, 2024-05-31, 2024-06-28, 2024-07-31, 2024-08-30, 2024-09-30, 2024-10-31, 2024-11-29, 2024-12-31

Book: 99,933.43, 98,683.76, 102,556.62, 101,888.50, 102,259.67, 103,619.92, 102,226.49, 104,887.10, 99,421.48, 98,185.03, 104,368.72, 104,371.59, 101,732.29, 95,749.34, 95,969.04, 101,105.48, 101,583.19, 103,339.04, 103,593.97, 106,500.31, 106,043.05, 106,762.61, 106,065.92, 109,991.97, 111,118.93, 114,261.56, 116,971.41, 117,202.52, 118,571.08, 120,473.46, 121,233.62, 122,819.84, 123,068.28, 126,837.83, 127,717.96, 131,467.44, 133,779.28, 140,338.00, 136,352.80, 136,534.86, 136,827.30, 139,954.44, 139,333.64, 144,236.12, 146,594.17, 146,056.72, 133,416.10, 137,403.29, 126,363.67, 137,648.08, 142,352.77, 144,482.67, 149,171.80, 138,769.39, 149,292.09, 152,143.47, 148,067.11, 150,890.91, 156,213.02, 160,749.17, 164,945.01, 163,664.32, 148,173.12, 128,460.80, 147,779.59, 154,098.06, 159,558.06, 165,715.38, 173,880.26, 170,509.18, 170,854.08, 188,669.36, 196,895.15, 198,155.42, 202,782.74, 213,441.03, 220,572.90, 222,897.10, 224,383.10, 227,299.91, 232,010.75, 226,298.97, 234,682.41, 235,312.39, 242,595.16, 226,889.93, 224,180.06, 225,319.41, 210,975.31, 212,279.02, 200,311.96, 210,589.46, 206,419.88, 197,241.68, 207,518.15, 213,228.32, 206,510.01, 216,381.40, 211,151.40, 209,933.24, 210,646.88, 205,271.98, 218,330.81, 227,000.32, 224,719.70, 215,999.54, 210,588.96, 219,404.38, 226,685.38, 228,981.21, 235,364.25, 243,908.12, 238,349.07, 245,134.71, 244,858.85, 248,680.38, 249,078.25, 250,717.48, 249,286.49, 255,823.39, 249,413.72

EY-LONG: 34,984.22, 34,581.33, 36,646.46, 35,916.69, 36,290.09, 37,136.46, 36,319.13, 37,689.21, 36,011.33, 34,957.16, 38,368.47, 38,222.89, 36,919.48, 34,418.92, 35,634.87, 37,740.59, 37,510.91, 38,173.84, 37,553.09, 39,559.55, 39,682.30, 40,127.22, 39,737.04, 41,881.58, 42,497.57, 44,009.63, 45,574.10, 45,787.39, 46,396.80, 46,831.55, 47,254.50, 47,715.34, 47,984.33, 49,632.97, 49,968.05, 52,110.14, 52,653.27, 55,440.39, 53,984.24, 53,344.33, 53,573.53, 54,761.10, 54,518.02, 57,384.73, 58,067.29, 56,892.46, 53,193.83, 55,016.98, 49,068.52, 53,738.01, 55,401.30, 56,481.61, 59,335.90, 53,254.09, 58,092.95, 59,780.89, 56,392.90, 58,742.51, 60,687.14, 63,070.02, 65,059.31, 64,971.70, 58,996.03, 46,928.53, 55,853.10, 58,586.70, 61,064.88, 63,434.35, 67,648.88, 64,855.35, 64,835.73, 74,136.29, 76,794.16, 78,253.61, 80,308.30, 86,181.78, 90,711.84, 91,928.81, 92,488.01, 94,932.56, 97,960.39, 94,248.41, 99,499.54, 99,895.04, 106,292.25, 100,174.70, 98,796.90, 99,803.91, 90,749.17, 94,277.82, 82,317.01, 92,062.81, 87,905.56, 78,736.05, 88,493.24, 94,214.64, 87,503.42, 96,910.19, 91,698.72, 90,565.03, 90,356.12, 87,190.09, 94,516.13, 100,584.14, 98,825.98, 94,618.40, 90,161.63, 98,991.29, 106,277.00, 108,305.71, 114,712.22, 123,268.54, 118,184.37, 124,190.61, 123,925.69, 127,473.87, 127,886.54, 129,610.95, 128,255.61, 134,826.48, 128,444.25

ROE-LONG: 34,984.18, 33,740.09, 35,181.33, 34,586.16, 34,549.08, 34,701.76, 33,774.20, 34,665.72, 33,037.63, 32,322.39, 34,669.54, 34,640.03, 33,752.31, 32,824.01, 32,514.13, 35,155.24, 35,524.06, 35,919.02, 36,800.94, 37,358.20, 36,435.43, 36,379.49, 35,750.40, 37,045.17, 37,210.37, 38,196.27, 39,360.26, 39,067.06, 39,528.76, 40,713.43, 40,871.71, 41,523.34, 41,522.19, 43,296.92, 43,253.57, 44,875.50, 46,279.53, 49,278.79, 47,376.94, 47,639.68, 46,709.78, 48,213.35, 47,476.59, 49,023.52, 50,358.84, 50,584.79, 47,369.79, 49,223.21, 45,610.34, 49,089.95, 52,164.97, 52,764.98, 54,134.96, 50,806.86, 54,324.42, 55,075.13, 54,069.32, 54,555.37, 57,315.27, 58,967.81, 60,561.27, 58,877.15, 53,320.10, 49,607.34, 56,729.54, 59,438.85, 61,391.97, 64,073.07, 67,024.83, 66,132.31, 64,347.43, 71,495.62, 76,014.19, 74,673.04, 76,081.66, 79,615.01, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,302.67, 81,266.23, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,226.28, 81,189.91, 81,735.43, 79,554.80, 85,296.72, 87,644.00, 87,155.25, 82,649.99, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,367.66, 81,331.30, 80,794.27, 80,794.27, 80,794.27

VOL: 30,000.00, 30,401.20, 30,781.40, 31,445.80, 31,485.80, 31,854.00, 32,212.20, 32,617.40, 30,463.60, 31,001.80, 31,433.00, 31,621.80, 31,177.00, 28,627.20, 27,954.20, 28,348.40, 28,694.60, 29,399.00, 29,399.00, 29,745.20, 30,091.40, 30,426.60, 30,752.80, 31,248.00, 31,596.20, 32,245.60, 32,245.60, 32,563.80, 32,870.00, 33,162.20, 33,344.40, 33,826.60, 33,817.80, 34,170.00, 34,771.40, 34,771.40, 35,143.60, 35,924.00, 35,324.00, 35,892.20, 36,891.40, 37,337.60, 37,705.80, 38,205.00, 38,556.20, 38,970.40, 33,254.60, 33,573.60, 32,102.40, 35,245.80, 35,245.80, 35,708.00, 36,181.20, 35,203.40, 37,379.60, 37,814.80, 38,154.00, 38,154.00, 38,782.20, 39,301.40, 39,927.60, 40,432.80, 36,499.00, 32,588.20, 35,873.20, 36,774.00, 37,812.20, 38,939.40, 39,960.60, 40,288.80, 42,456.00, 43,852.20, 44,908.40, 46,063.60, 47,259.80, 48,536.00, 49,500.20, 50,621.40, 51,553.60, 52,034.80, 53,745.20, 51,755.20, 54,894.40, 55,146.60, 56,042.80, 46,466.00, 45,144.00, 45,364.00, 40,164.20, 37,952.20, 37,952.20, 38,492.60, 38,492.60, 38,492.60, 39,024.00, 39,024.00, 39,024.00, 39,496.40, 39,496.40, 39,496.40, 39,890.80, 39,890.80, 39,890.80, 40,154.20, 40,154.20, 40,154.20, 40,530.60, 40,530.60, 40,530.60, 40,810.00, 40,810.00, 40,810.00, 40,348.40, 41,150.40, 41,150.40, 41,441.80, 41,441.80, 41,441.80, 41,960.20, 41,960.20, 41,960.20

Benchmark monthly (%): -2.92, 5.73, -0.96, 0.41, 0.72, -2.27, 0.97, -5.46, -3.02, 6.99, 0.30, -2.48, -5.56, 0.99, 7.98, 1.25, 1.36, -0.06, 4.14, 0.16, 0.10, -2.44, 5.24, 1.12, 2.01, 3.13, 0.02, 0.66, 0.56, 1.16, 1.60, -1.00, 2.93, 1.09, 3.80, 1.24, 4.38, -4.39, -0.92, 0.37, 1.45, 0.97, 3.10, 1.96, 0.17, -7.25, 2.61, -9.55, 9.81, 3.67, 0.84, 3.59, -6.93, 7.55, 0.84, -3.27, 3.27, 1.23, 3.40, 2.70, -1.88, -8.87, -18.00, 14.42, 4.75, 1.46, 4.99, 4.27, -2.51, -0.56, 14.30, 4.15, -0.82, 6.09, 6.05, 4.67, 1.92, 0.03, 1.29, 2.37, -3.80, 5.30, -2.64, 6.27, -4.37, -0.89, 2.67, -6.51, 1.00, -9.38, 8.65, -3.48, -9.16, 9.65, 6.64, -4.70, 7.42, -3.38, -0.85, 0.36, -3.81, 7.65, 3.50, -3.20, -5.08, -4.14, 9.18, 6.82, -0.85, 4.05, 4.47, -4.82, 2.84, -0.51, 4.46, 2.49, 2.27, -1.60, 6.43, -6.27

Run time: 19.1s. Numbers: `phase2a_rerun_numbers.json`.

## Diagnostics — variation run (P4/P5/P7 + R1 ablation)

Run under the same frozen re-run pre-registration; the counted re-run core was NOT re-run and its verdict stands. Diagnostic only.

### P4 — Beats random

- Seed-42 random book: **124.47%** (t 1.94, DD 24.68%) vs real **149.58%** — **PASS**
- 5-seed median (seeds 42/7/123/2024/99): **124.47%**; 3-seed median (42/7/123): **67.36%**
- Per-seed random returns: 42: 124.47%, 7: 67.36%, 123: 41.09%, 2024: 157.68%, 99: 142.97%
- Leg-level random twins (seed 42, single-leg runs):
  - EY-LONG: real 267.15% vs twin 149.18% — beats twin
  - ROE-LONG: real 130.95% vs twin 220.86% — LOSES to twin

### P5 — Placebo (200 perms, seeds 0..199)

- Median placebo book return: **105.28%** (upper median; real 149.58%; V-2 threshold 74.79%) — **V-2 FIRES**
- Placebo monthly t ≥ 2.0 in **91/200 perms (share 0.455; V-3 threshold 0.05)** — **V-3 FIRES**
- Placebo: **VOIDED**

### P7 — Fragility

- **F = 0**
- V1_cost_stress: flips_verdict=False {'book_return_pct': 134.76}
- V2_half_costs: flips_verdict=False {'book_return_pct': 151.35}
- V3_dd_bar_25: flips_verdict=False {'book_return_pct': 149.58, 'k1_latched': False}
- V4_tight_concentration: flips_verdict=False {'concentration': {'month_share_pct': 5.3, 'quarter_share_pct': 8.52}}
- V5_blocks_6: flips_verdict=False {'n_positive': 5, 'block_returns': [6.11, 29.03, 20.55, 40.66, -9.21, 18.4]}
- V6_random_median_42_7_123: flips_verdict=False {'median_random_return_pct': 67.36, 'random_returns_pct': [41.09, 67.36, 124.47]}

### R1 ablation (diagnostic, not binding; R1 stays in the design)

- R1 disabled: book **154.86%** (t 2.45, DD 21.10%) vs R1 on +149.58% (t 2.38, DD 22.12%)
- VOL entries 272 (vs 258 with R1), R1 skips 0, realised P&L $17,237.80 (vs $11,960.20 with R1), max-loss hits 12 (vs 5 with R1)
