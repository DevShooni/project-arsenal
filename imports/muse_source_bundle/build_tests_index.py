#!/usr/bin/env python3
"""Build the Project: Arsenal foundation index.

Regenerates two machine-readable files from the record on disk:
  - tests_index.json : one entry per test (+ project_docs + non-test items)
  - findings.json    : standing findings, linked both ways to tests

RULES (see tests_index_README.md):
  - The index is REGENERATED, never hand-edited. To land a new test, add
    one row to REGISTRY below (and, if it establishes one, one row to
    FINDINGS), then re-run this script. Numbers are extracted mechanically
    from each test's own .json at generation time; verdicts/titles are
    curated from ARSENAL.md and never relabelled here.
  - Deterministic: no timestamps. Same inputs -> byte-identical outputs.
  - Never fabricate a number. A field the source files do not carry is
    null, and the verification report at the end lists every gap.

Usage:  python3 build_tests_index.py [--check]
  --check runs verification only (paths, JSON parse, ARSENAL.md
  cross-check, count reconciliation) without writing outputs.
"""
import json
import re
import sys
from pathlib import Path

WS = Path.home() / "workspace"
ARSENAL_DIR = WS / "projects" / "ai-trading" / "arsenal"
ARSENAL_MD = ARSENAL_DIR / "ARSENAL.md"
OUT_INDEX = ARSENAL_DIR / "tests_index.json"
OUT_FINDINGS = ARSENAL_DIR / "findings.json"
GENERATOR_VERSION = 29

# ---------------------------------------------------------------------------
# Registry. One row per test, curated from ARSENAL.md. `headline` carries the
# numbers exactly as ARSENAL.md states them (strings kept verbatim where the
# file states a range or a per-cell split); `numbers` below is filled
# mechanically from the test's own .json by the extractors.
# Paths are relative to `root` ("projects/ai-trading" for all tests;
# arsenal tests live under "arsenal/..." within that root).
# ---------------------------------------------------------------------------
REGISTRY = json.loads(r"""[
    {
        "id": "BASE-01",
        "test_number": null,
        "title": "H1 momentum (EMA12>EMA48, long-only) \u2014 BTC/ETH 15m/1m/5m (framework baseline)",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window (30-day for 1m/5m)",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "No formal NULL/INCONCLUSIVE label in file \u2014 'momentum has no gross edge (best +0.22%/trade < 0.30% costs)'",
        "verdict_formal": false,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "momentum",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.22% best (BTC 15m 30-day)",
            "max_drawdown_pct": null,
            "return_pct": "-37.66% (BTC 15m) to -84.56% (BTC 1m, 30-day)",
            "t_stat": null,
            "trades": "16\u2013599"
        },
        "paths": {
            "report_md": "backtest_h1_results.md",
            "numbers_json": "backtest_regime_switching.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": [
                "backtest_h1_timeframes.json",
                "backtest_h2_results.json"
            ]
        },
        "data_files": [
            "backtest_h1_timeframes.md"
        ],
        "notes": ""
    },
    {
        "id": "BASE-02",
        "test_number": null,
        "title": "H2 momentum (trending-up only) \u2014 BTC/ETH 15m (framework baseline)",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "No formal NULL/INCONCLUSIVE label in file \u2014 'Filtering (H2) helps only by trading less'",
        "verdict_formal": false,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "momentum",
            "regime",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.055% (BTC 15m); -0.005% (ETH 15m)",
            "max_drawdown_pct": null,
            "return_pct": "-14.88% (BTC 15m); -13.84% (ETH 15m); -1.29% (BTC 15m 30-day, best prior cell)",
            "t_stat": null,
            "trades": "45/48 (15m); 16 (30-day)"
        },
        "paths": {
            "report_md": "backtest_h2_results.md",
            "numbers_json": "backtest_regime_switching.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": [
                "backtest_h2_results.json"
            ]
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "BASE-03",
        "test_number": null,
        "title": "H1 mean reversion (z \u00b11.5) \u2014 BTC/ETH 15m/1h, incl. long-window and 30-day false lead (framework baseline)",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window (30-day for the false lead)",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "No formal NULL/INCONCLUSIVE label in file \u2014 'the simple z-rule fails everywhere'; 30-day 1h lead (+3.0%/+1.8%, 15/17t) did not hold on the long window (64t)",
        "verdict_formal": false,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.507% (BTC 1h 30-day); +0.124% (BTC 1h long window)",
            "max_drawdown_pct": null,
            "return_pct": "-58.11% (BTC 15m); +3.02% (BTC 1h 30-day false lead); -11.12% (BTC 1h long window)",
            "t_stat": null,
            "trades": "15\u20131,032 (15m 257/259; 1h long window 64/64; 30-day 15/17)"
        },
        "paths": {
            "report_md": "backtest_1h_meanrev_long.md",
            "numbers_json": "backtest_regime_switching.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": [
                "backtest_1h_meanrev_long.json",
                "backtest_h1_timeframes.json"
            ]
        },
        "data_files": [
            "backtest_h1_timeframes.md"
        ],
        "notes": ""
    },
    {
        "id": "BASE-04",
        "test_number": null,
        "title": "H2 mean reversion (ranging only) \u2014 BTC/ETH 15m (framework baseline)",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "No formal NULL/INCONCLUSIVE label in file \u2014 'the simple z-rule fails everywhere'",
        "verdict_formal": false,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "regime",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.035% (BTC 15m); -0.006% (ETH 15m)",
            "max_drawdown_pct": null,
            "return_pct": "-21.29% (BTC 15m); -20.96% (ETH 15m)",
            "t_stat": null,
            "trades": "71/76"
        },
        "paths": {
            "report_md": "backtest_h2_results.md",
            "numbers_json": "backtest_regime_switching.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "BASE-05",
        "test_number": null,
        "title": "US-session-only H2 momentum (13:30\u201320:00 UTC) \u2014 BTC/ETH 15m (framework baseline)",
        "family": "event_driven",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "No formal NULL/INCONCLUSIVE label in file \u2014 'timing wins on total return only by trading less'; BTC rests on 12 trades",
        "verdict_formal": false,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "timing",
            "trend",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.117% (BTC); -0.067% (ETH)",
            "max_drawdown_pct": null,
            "return_pct": "-4.96% (BTC 15m); -6.58% (ETH 15m)",
            "t_stat": null,
            "trades": "12/18"
        },
        "paths": {
            "report_md": "backtest_abstract_timing.md",
            "numbers_json": "backtest_abstract_timing.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "BASE-06",
        "test_number": null,
        "title": "Regime-switching (regime chooses rule/direction/size) \u2014 BTC/ETH 15m/1h (framework baseline)",
        "family": "event_driven",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL on 15m (249/251t) / INCONCLUSIVE on 1h (63/65t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "regime",
            "trend",
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.007% (BTC 15m); -0.024% (ETH 15m)",
            "max_drawdown_pct": null,
            "return_pct": "-48.32% (BTC 15m); -51.00% (ETH 15m); -23.91% (BTC 1h); -22.35% (ETH 1h)",
            "t_stat": null,
            "trades": "249/251 (15m); 63/65 (1h)"
        },
        "paths": {
            "report_md": "backtest_regime_switching.md",
            "numbers_json": "backtest_regime_switching.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R01-01",
        "test_number": null,
        "title": "HMM \u2014 3-state hidden Markov model, BTC/ETH 1h/15m",
        "family": "volatility",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "FALSIFIED on second window (round 2) \u2014 NULL (15m) / INCONCLUSIVE (1h); 0-for-8 cells across two windows",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-regime",
            "trend"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.339% (BTC 1h)",
            "max_drawdown_pct": null,
            "return_pct": "+3.04% (BTC 1h, round 1); -70.68% to -75.33% (15m)",
            "t_stat": "\u2248 0.3 (margin t, BTC 1h round 1)",
            "trades": "97 (BTC 1h); 94 (ETH 1h); 342/365 (15m)"
        },
        "paths": {
            "report_md": "arsenal/volatility/hmm/hmm_window2.md",
            "numbers_json": "arsenal/volatility/hmm/hmm.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": [
                "arsenal/volatility/hmm/hmm_window2.json"
            ]
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R01-02",
        "test_number": null,
        "title": "OU \u2014 Ornstein-Uhlenbeck, |z| \u2265 2.5, vol-scaled, BTC/ETH 15m/1h",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE in all 4 cells (4\u201317t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "Fitted OU half-life \u2248 1,895 bars (15m, ~20 days) / 468 bars (1h, ~19 days)",
            "gross_pct_per_trade": "-0.659% to -3.682%",
            "max_drawdown_pct": null,
            "return_pct": "-12.43% to -18.20%",
            "t_stat": null,
            "trades": "4\u201317"
        },
        "paths": {
            "report_md": "arsenal/mean_reversion/ou/ou.md",
            "numbers_json": "arsenal/mean_reversion/ou/ou.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R01-03",
        "test_number": null,
        "title": "Volatility breakout \u2014 Donchian-20 + ATR stop, BTC/ETH 15m/1h",
        "family": "breakout",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE in all 4 cells (12\u201392t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "breakout",
            "vol-regime"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.033% (BTC 15m); +0.070% (ETH 1h) best",
            "max_drawdown_pct": null,
            "return_pct": "-22.17% (BTC 15m) to -4.20% (ETH 1h)",
            "t_stat": null,
            "trades": "12\u201392"
        },
        "paths": {
            "report_md": "arsenal/breakout/vol_breakout/vol_breakout.md",
            "numbers_json": "arsenal/breakout/vol_breakout/vol_breakout.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R01-04",
        "test_number": null,
        "title": "BTC\u2013ETH cointegration \u2014 spread |z| \u2265 2.0, 15m/1h",
        "family": "pairs_relative_value",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 120-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE in both cells (130/28t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "pairs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "Spread not stationary in-sample (ADF -1.62 / -1.76 vs -2.86 critical; half-life 759 bars 15m / 223 bars 1h)",
            "gross_pct_per_trade": "+0.083% (15m); +0.238% (1h)",
            "max_drawdown_pct": null,
            "return_pct": "-24.67% (15m); -1.81% (1h)",
            "t_stat": null,
            "trades": "130 (15m); 28 (1h)"
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/btc_eth_cointegration/btc_eth_cointegration.md",
            "numbers_json": "arsenal/pairs_relative_value/btc_eth_cointegration/btc_eth_cointegration.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R02-01",
        "test_number": null,
        "title": "HMM window 2 \u2014 exact round-1 code, Apr 3\u2013Aug 1 2026, BTC/ETH 1h/15m",
        "family": "volatility",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (15m: 274/325t) / INCONCLUSIVE (1h: 86/94t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-regime",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.065% (BTC 1h)",
            "max_drawdown_pct": null,
            "return_pct": "-27.32% (BTC 1h); -53.90% to -66.51% (15m)",
            "t_stat": null,
            "trades": "86 (BTC 1h); 94 (ETH 1h); 274/325 (15m)"
        },
        "paths": {
            "report_md": "arsenal/volatility/hmm/hmm_window2.md",
            "numbers_json": "arsenal/volatility/hmm/hmm_window2.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R02-02",
        "test_number": null,
        "title": "Spectral dominant-cycle \u2014 BTC/ETH 15m/1h",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (15m: 626/652t) / INCONCLUSIVE (1h: 110t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "power"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.020% (BTC 15m); spectrum is white noise (peak share <0.6%)",
            "max_drawdown_pct": null,
            "return_pct": "-87.79% (BTC 15m); -22.09% (BTC 1h)",
            "t_stat": null,
            "trades": "626/652 (15m); 110 (1h)"
        },
        "paths": {
            "report_md": "arsenal/trend_following/spectral_hurst/spectral_hurst.md",
            "numbers_json": "arsenal/trend_following/spectral_hurst/spectral_hurst.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": "",
        "numbers_json_subkey": "spectral_dominant_cycle"
    },
    {
        "id": "R02-03",
        "test_number": null,
        "title": "Hurst-regime-gated \u2014 R/S on log price (flawed estimator), BTC/ETH 15m/1h",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NOT admitted (mechanical pass on ETH 1h only; estimator flawed)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "vol-regime"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "R/S applied to log price (integrated series), H \u2248 1.0 everywhere \u2014 gate never bound; mechanical pass first flagged in the Round 1 section",
            "gross_pct_per_trade": "+0.391% (ETH 1h)",
            "max_drawdown_pct": null,
            "return_pct": "+3.18% (ETH 1h); -57.06% to -58.82% (15m)",
            "t_stat": null,
            "trades": "46 (ETH 1h); 246 (15m)"
        },
        "paths": {
            "report_md": "arsenal/trend_following/spectral_hurst/spectral_hurst.md",
            "numbers_json": "arsenal/trend_following/spectral_hurst/spectral_hurst.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": "",
        "numbers_json_subkey": "hurst_regime_gated"
    },
    {
        "id": "R02-04",
        "test_number": null,
        "title": "H1 mean reversion, 4h \u2014 BTC/ETH/SOL, 240-day window",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 240-day window (Apr 3\u2013Nov 29 2026, split Sep 18)",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "PROVISIONAL (second window required) \u2014 then WITHDRAWN in round 3",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.596% / +0.689% / +0.656%",
            "max_drawdown_pct": null,
            "return_pct": "+9.76% / +11.33% / +10.71% (BTC/ETH/SOL)",
            "t_stat": null,
            "trades": "35/31/33"
        },
        "paths": {
            "report_md": "arsenal/trend_following/slow_tf/slow_tf.md",
            "numbers_json": "arsenal/trend_following/slow_tf/slow_tf.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R02-05",
        "test_number": null,
        "title": "H2 momentum, 4h/daily \u2014 BTC/ETH/SOL",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (0\u20136t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "trend"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.292% / -0.683% / +1.651%",
            "max_drawdown_pct": null,
            "return_pct": "-0.34% / -5.31% / +7.90% (4h)",
            "t_stat": null,
            "trades": "6/5/6"
        },
        "paths": {
            "report_md": "arsenal/trend_following/slow_tf/slow_tf.md",
            "numbers_json": "arsenal/trend_following/slow_tf/slow_tf.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R02-06",
        "test_number": null,
        "title": "H1 mean reversion, daily \u2014 BTC/ETH/SOL",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (0\u20136t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-2.6% to -7.8%",
            "max_drawdown_pct": null,
            "return_pct": "0% to -28.5%",
            "t_stat": null,
            "trades": "0\u20136"
        },
        "paths": {
            "report_md": "arsenal/trend_following/slow_tf/slow_tf.md",
            "numbers_json": "arsenal/trend_following/slow_tf/slow_tf.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R02-07",
        "test_number": null,
        "title": "Lead-lag (BTC\u2194ETH, lag 1) \u2014 15m/1h",
        "family": "pairs_relative_value",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (ETH-leads-BTC 15m 1,149t; BTC-leads-ETH 1h 288t) / INCONCLUSIVE (0-trade cells)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "pairs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "Lag-1 cross-corr \u2248 0 (contemporaneous 0.82\u20130.84)",
            "gross_pct_per_trade": "-0.011% (ETH\u2192BTC 15m); -0.097% (BTC\u2192ETH 1h)",
            "max_drawdown_pct": null,
            "return_pct": "-97.24% (ETH\u2192BTC 15m); -68.82% (BTC\u2192ETH 1h, best active cell)",
            "t_stat": null,
            "trades": "1,149 (ETH\u2192BTC 15m); 288 (BTC\u2192ETH 1h)"
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/leadlag_flow/leadlag_flow.md",
            "numbers_json": "arsenal/pairs_relative_value/leadlag_flow/leadlag_flow.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R02-08",
        "test_number": null,
        "title": "Order-flow proxy (CLV + volume) \u2014 BTC/ETH 15m/1h",
        "family": "pairs_relative_value",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (15m: 542/533t) / INCONCLUSIVE (1h: 127/123t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "microstructure"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.028% best",
            "max_drawdown_pct": null,
            "return_pct": "-77.27% (BTC 15m); -78.72% (ETH 15m)",
            "t_stat": null,
            "trades": "542/533 (15m); 127/123 (1h)"
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/leadlag_flow/leadlag_flow.md",
            "numbers_json": "arsenal/pairs_relative_value/leadlag_flow/leadlag_flow.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R03-01",
        "test_number": null,
        "title": "4h H1 mean reversion, rising window (Jan 26\u2013Sep 22) \u2014 second-window validation, BTC/ETH/SOL 4h",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (35/31/33t) \u2014 provisional admissions withdrawn",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.216% / -0.176% / -0.314%",
            "max_drawdown_pct": null,
            "return_pct": "-16.24% / -14.74% / -19.10% (BTC/ETH/SOL)",
            "t_stat": null,
            "trades": "33/30/32"
        },
        "paths": {
            "report_md": "arsenal/mean_reversion/slow_tf_window2/meanrev_4h_window2.md",
            "numbers_json": "arsenal/mean_reversion/slow_tf_window2/meanrev_4h_window2.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R03-02",
        "test_number": null,
        "title": "Corrected Hurst, R/S on returns \u2014 BTC/ETH 15m/1h \u00d7 2 windows",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE all 8 (max 123t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "power"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.179% best (BTC 1h w1)",
            "max_drawdown_pct": null,
            "return_pct": "-4.72% (BTC 1h w1, best gross)",
            "t_stat": null,
            "trades": "max 123"
        },
        "paths": {
            "report_md": "arsenal/trend_following/hurst_corrected/hurst_corrected.md",
            "numbers_json": "arsenal/trend_following/hurst_corrected/hurst_corrected_rs.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R03-03",
        "test_number": null,
        "title": "Corrected Hurst, DFA on returns \u2014 BTC/ETH 15m/1h \u00d7 2 windows",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (BTC 15m w1, 154t) / INCONCLUSIVE (other 7 cells, \u2264132t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "power"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.253% best (BTC 1h w1)",
            "max_drawdown_pct": null,
            "return_pct": "-0.85% (BTC 1h w1, 15t)",
            "t_stat": null,
            "trades": "154 (BTC 15m w1)"
        },
        "paths": {
            "report_md": "arsenal/trend_following/hurst_corrected/hurst_corrected.md",
            "numbers_json": "arsenal/trend_following/hurst_corrected/hurst_corrected_dfa.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R03-04",
        "test_number": null,
        "title": "Vol-of-vol gated mean reversion \u2014 BTC/ETH 15m/1h",
        "family": "volatility",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE all 4 (29\u2013145t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "vol-regime"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.092% best (ETH 15m)",
            "max_drawdown_pct": null,
            "return_pct": "-27.19% (BTC 15m) to -14.01% (BTC 1h)",
            "t_stat": null,
            "trades": "29\u2013145"
        },
        "paths": {
            "report_md": "arsenal/volatility/volofvol/volofvol.md",
            "numbers_json": "arsenal/volatility/volofvol/volofvol.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R03-05",
        "test_number": null,
        "title": "US stocks daily, mean reversion + momentum \u2014 AAPL/MSFT/NVDA/SPY (3y window)",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE all 8 (trade-starved, 11\u201319t, not falsified on edge)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "momentum",
            "power"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+2.033% (AAPL momentum); +1.130% (AAPL meanrev)",
            "max_drawdown_pct": null,
            "return_pct": "+24.62% (AAPL momentum, 14t); +15.35% (AAPL meanrev, 19t)",
            "t_stat": null,
            "trades": "11\u201319"
        },
        "paths": {
            "report_md": "arsenal/trend_following/stocks/stocks.md",
            "numbers_json": "arsenal/trend_following/stocks/stocks.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R04-01",
        "test_number": null,
        "title": "US stocks daily 6y, H1 rules \u2014 AAPL/MSFT/NVDA/SPY/AMZN/GOOGL \u00d7 momentum/mean reversion",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 6y window 2020-01-02\u20132026-11-27",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "PROVISIONAL (1/12, AMZN 1d mean reversion; in-sample sign flip) \u2014 then WITHDRAWN in round 5",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "momentum"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+1.299% (AMZN meanrev); +1.651% (GOOGL momentum)",
            "max_drawdown_pct": null,
            "return_pct": "+38.89% (AMZN meanrev); +37.76% (GOOGL momentum, 27t)",
            "t_stat": null,
            "trades": "41 (AMZN meanrev)"
        },
        "paths": {
            "report_md": "arsenal/trend_following/stocks_long/stocks_long.md",
            "numbers_json": "arsenal/trend_following/stocks_long/stocks_long.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R04-02",
        "test_number": null,
        "title": "Funding-rate carry \u2014 annualised > +50%, 72h hold, BTC/ETH perp, 365 days",
        "family": "pairs_relative_value",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "UNTESTABLE (trade-starved, not falsified on edge)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "funding-rates",
            "carry"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "Threshold never fired in-sample or OOS on either asset",
            "gross_pct_per_trade": null,
            "max_drawdown_pct": null,
            "return_pct": "0.00%",
            "t_stat": null,
            "trades": "0"
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/funding_carry/funding_carry.md",
            "numbers_json": "arsenal/pairs_relative_value/funding_carry/funding_carry.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R04-03",
        "test_number": null,
        "title": "BTC-dominance rotation \u2014 daily / 4h, BTC vs 50/50 ETH/SOL",
        "family": "pairs_relative_value",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (4h, 216t) / INCONCLUSIVE (daily, 36t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "rotation",
            "pairs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.864% (daily); -0.145% (4h)",
            "max_drawdown_pct": null,
            "return_pct": "-27.78% (daily); -27.94% (4h)",
            "t_stat": null,
            "trades": "36 (daily); 216 (4h)"
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/rotation/rotation.md",
            "numbers_json": "arsenal/pairs_relative_value/rotation/rotation.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R04-04",
        "test_number": null,
        "title": "Vol term-structure fade (TS > 1.5, 8-bar hold) \u2014 BTC/ETH 15m/1h",
        "family": "volatility",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE all 4 (10\u201349t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-regime",
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.368% best (BTC 1h, 10t); +0.202% (BTC 15m)",
            "max_drawdown_pct": null,
            "return_pct": "-4.90% (BTC 15m); +0.60% (BTC 1h, 10t)",
            "t_stat": null,
            "trades": "10\u201349"
        },
        "paths": {
            "report_md": "arsenal/volatility/vol_term_structure/vol_term_structure.md",
            "numbers_json": "arsenal/volatility/vol_term_structure/vol_term_structure.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R05-01",
        "test_number": null,
        "title": "AMZN 1d mean reversion, second window (2014\u20132019, non-overlapping)",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (33t) \u2014 round-4 provisional withdrawn",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.346%",
            "max_drawdown_pct": null,
            "return_pct": "-1.45%",
            "t_stat": null,
            "trades": "33"
        },
        "paths": {
            "report_md": "arsenal/trend_following/stocks_long_window2/amzn_window2.md",
            "numbers_json": "arsenal/trend_following/stocks_long_window2/amzn_window2.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R05-02",
        "test_number": null,
        "title": "Funding-rate carry v2 \u2014 +30% annualised, 72h hold, Jan 2023\u2013Jun 2024, BTC/ETH perp",
        "family": "pairs_relative_value",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (11/12t; 3/5 gate checks, <30 trades, loses to B&H)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "funding-rates",
            "carry"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.322% (BTC); +0.310% (ETH)",
            "max_drawdown_pct": null,
            "return_pct": "+0.24% (BTC); +0.12% (ETH); at true 0.60% two-leg cost -3.02% / -3.42%",
            "t_stat": null,
            "trades": "11/12"
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/funding_carry_v2/funding_carry_v2.md",
            "numbers_json": "arsenal/pairs_relative_value/funding_carry_v2/funding_carry_v2.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R06-01",
        "test_number": null,
        "title": "Signed trade-flow imbalance (OFI5 \u2265 0.30, 5-min hold) \u2014 BTC/ETH 1m, 30-day window",
        "family": "microstructure",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, 30-day window",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL both cells (859/1,199t)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "microstructure"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.007% (BTC); +0.001% (ETH)",
            "max_drawdown_pct": null,
            "return_pct": "-92.89% (BTC); -97.24% (ETH)",
            "t_stat": null,
            "trades": "859/1,199"
        },
        "paths": {
            "report_md": "arsenal/microstructure/order_flow_imbalance/order_flow_imbalance.md",
            "numbers_json": "arsenal/microstructure/order_flow_imbalance/order_flow_imbalance.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R07-01",
        "test_number": null,
        "title": "FX majors daily 6y \u2014 H1 mean reversion + momentum, EURUSD/GBPUSD/USDJPY/AUDUSD/USDCAD/USDCHF",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs kept for comparability, $10k, 70/30 split, window 2020-01-02\u20132026-11-27",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (all 12 cells; 0/12)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "momentum",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.247% best (GBPUSD meanrev); +0.205% (AUDUSD meanrev)",
            "max_drawdown_pct": null,
            "return_pct": "-2.54% (GBPUSD meanrev, best) to -15.63% (USDCHF meanrev)",
            "t_stat": null,
            "trades": "24\u201345"
        },
        "paths": {
            "report_md": "arsenal/trend_following/fx_majors/fx_majors.md",
            "numbers_json": "arsenal/trend_following/fx_majors/fx_majors.json",
            "script_py": "arsenal/trend_following/fx_majors/fx_majors.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R08-01",
        "test_number": null,
        "title": "US stocks intraday 1h 2y \u2014 H1 mean reversion + momentum, AAPL/MSFT/NVDA/SPY/AMZN/GOOGL",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs kept for comparability, $10k, 70/30 split, window 2024-11-29\u20132026-11-27",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (all 12 cells; 0/12)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "momentum"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.225% best (NVDA meanrev); +0.162% (MSFT momentum)",
            "max_drawdown_pct": null,
            "return_pct": "-9.20% to -25.32%",
            "t_stat": null,
            "trades": "39\u201384"
        },
        "paths": {
            "report_md": "arsenal/trend_following/stocks_intraday/stocks_intraday.md",
            "numbers_json": "arsenal/trend_following/stocks_intraday/stocks_intraday.json",
            "script_py": "arsenal/trend_following/stocks_intraday/stocks_intraday.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R09-01",
        "test_number": null,
        "title": "GBPUSD 1d mean reversion, second window (2014\u20132019) \u2014 realistic FX costs",
        "family": "mean_reversion",
        "protocol": "Realistic-FX-cost gate, 0.05% round-trip costs (pre-registered), $10k, 70/30 split, window 2014-01-02\u20132019-12-31",
        "gate": "Realistic-FX-cost gate 0.05%",
        "verdict": "ADMITTED (0.05% gate) \u2014 then WITHDRAWN in round 10",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "costs",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "Top-5 trades 155.0% of gross P&L",
            "gross_pct_per_trade": "+0.185%",
            "max_drawdown_pct": "-4.1% (OOS)",
            "return_pct": "+5.00%",
            "t_stat": null,
            "trades": "39"
        },
        "paths": {
            "report_md": "arsenal/trend_following/fx_gbpusd_window2/gbpusd_window2.md",
            "numbers_json": "arsenal/trend_following/fx_gbpusd_window2/gbpusd_window2.json",
            "script_py": "arsenal/trend_following/fx_gbpusd_window2/gbpusd_window2.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R10-01",
        "test_number": null,
        "title": "GBPUSD 1d mean reversion, third window (2008\u20132013) \u2014 realistic FX costs",
        "family": "mean_reversion",
        "protocol": "Realistic-FX-cost gate, 0.05% round-trip costs (pre-registered), $10k, 70/30 split, window 2008-01-02\u20132013-12-31",
        "gate": "Realistic-FX-cost gate 0.05%",
        "verdict": "INCONCLUSIVE (38t) \u2014 round-9 admission withdrawn",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "costs",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "Five best trades +8.41% gross while other 33 netted -12.29%",
            "gross_pct_per_trade": "-0.102%",
            "max_drawdown_pct": "-6.51% (OOS)",
            "return_pct": "-5.86%",
            "t_stat": null,
            "trades": "38"
        },
        "paths": {
            "report_md": "arsenal/trend_following/fx_gbpusd_window3/gbpusd_window3.md",
            "numbers_json": "arsenal/trend_following/fx_gbpusd_window3/gbpusd_window3.json",
            "script_py": "arsenal/trend_following/fx_gbpusd_window3/gbpusd_window3.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R11-01",
        "test_number": null,
        "title": "Overnight gap fade \u2014 US stocks daily, AAPL/MSFT/NVDA/SPY/AMZN/GOOGL",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, window 2020-01-02\u20132026-11-27",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (NVDA 257t; AMZN 165t; GOOGL 155t) / INCONCLUSIVE (AAPL 89t; MSFT 116t; SPY 52t) \u2014 0/6 cells",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "timing"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.318% best (AAPL); +0.083% to +0.318% OOS across cells",
            "max_drawdown_pct": null,
            "return_pct": "-0.15% (AAPL) to -48.49% (NVDA)",
            "t_stat": null,
            "trades": "52\u2013257"
        },
        "paths": {
            "report_md": "arsenal/mean_reversion/gap_fade/gap_fade.md",
            "numbers_json": "arsenal/mean_reversion/gap_fade/gap_fade.json",
            "script_py": "arsenal/mean_reversion/gap_fade/gap_fade.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R12-01",
        "test_number": null,
        "title": "Cross-sectional idiosyncratic-move fade \u2014 US stocks daily, AAPL/MSFT/NVDA/SPY/AMZN/GOOGL",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, window 2020-01-02\u20132026-11-27",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "NULL (NVDA 176t) / INCONCLUSIVE (other 5 cells, 31\u2013135t) \u2014 0/6 cells",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "+0.244% best (NVDA); -0.248% to +0.244% across cells",
            "max_drawdown_pct": null,
            "return_pct": "-2.66% (SPY) to -51.52% (GOOGL)",
            "t_stat": null,
            "trades": "31\u2013176"
        },
        "paths": {
            "report_md": "arsenal/mean_reversion/xsec_idio_fade/xsec_idio_fade.md",
            "numbers_json": "arsenal/mean_reversion/xsec_idio_fade/xsec_idio_fade.json",
            "script_py": "arsenal/mean_reversion/xsec_idio_fade/xsec_idio_fade.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R13-01",
        "test_number": null,
        "title": "Commodities daily 6y \u2014 H1 mean reversion + momentum, GOLD/SILVER/OIL/COPPER/NATGAS",
        "family": "trend_following",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, window 2020-01-02\u20132026-11-27",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "PROVISIONAL \u2014 NATGAS 1d mean reversion (1/10 cells); INCONCLUSIVE other 9 cells \u2014 then WITHDRAWN in round 14",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "momentum",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "NATGAS top-5 trades 85.2% of OOS gross P&L",
            "gross_pct_per_trade": "+2.307% (NATGAS meanrev); +1.748% (GOLD momentum)",
            "max_drawdown_pct": null,
            "return_pct": "+103.30% (NATGAS meanrev); +40.71% (GOLD momentum, 26t, trade-starved)",
            "t_stat": null,
            "trades": "41 (NATGAS meanrev); 26 (GOLD momentum)"
        },
        "paths": {
            "report_md": "arsenal/trend_following/commodities/commodities.md",
            "numbers_json": "arsenal/trend_following/commodities/commodities.json",
            "script_py": "arsenal/trend_following/commodities/commodities.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R14-01",
        "test_number": null,
        "title": "NATGAS 1d mean reversion, second window (2014\u20132019)",
        "family": "mean_reversion",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, window 2014-01-02\u20132019-12-31",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (37t) \u2014 round-13 provisional withdrawn",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "OOS top-5 -67.4% of gross P&L; IS top-5 62.0%",
            "gross_pct_per_trade": "-1.259%",
            "max_drawdown_pct": "-53.6% (OOS)",
            "return_pct": "-47.41%",
            "t_stat": null,
            "trades": "37"
        },
        "paths": {
            "report_md": "arsenal/trend_following/commodities/natgas_window2.md",
            "numbers_json": "arsenal/trend_following/commodities/natgas_window2.json",
            "script_py": "arsenal/trend_following/commodities/natgas_window2.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R15-01",
        "test_number": null,
        "title": "Funding-rate extreme fade \u2014 BTC/ETH 8h, |z| > 2, 24h hold",
        "family": "event_driven",
        "protocol": "Protocol 1, 5-check gate, 0.30% round-trip costs, $10k, 70/30 split, window 2021-01-01\u20132026-10-31",
        "gate": "5-check gate, 0.30% costs",
        "verdict": "INCONCLUSIVE (43/34t) \u2014 0/2 cells",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "funding-rates",
            "sentiment",
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.165% (BTC); -0.216% (ETH)",
            "max_drawdown_pct": null,
            "return_pct": "-19.03% (BTC); -19.05% (ETH)",
            "t_stat": null,
            "trades": "43/34"
        },
        "paths": {
            "report_md": "arsenal/event_driven/funding_extreme_fade/funding_extreme_fade.md",
            "numbers_json": "arsenal/event_driven/funding_extreme_fade/funding_extreme_fade.json",
            "script_py": "arsenal/event_driven/funding_extreme_fade/funding_extreme_fade.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R16-01",
        "test_number": null,
        "title": "Kalman trend \u2014 local-linear-trend state-space MLE, BTC/ETH 1h",
        "family": "trend_following",
        "protocol": "Protocol W (walk-forward, initial history 600 bars, 9 OOS blocks, 0.10% round-trip costs) + Protocol 1 re-score at 0.30%; $10k; window 2025-01-01\u20132026-11-29",
        "gate": "Gate W 8 checks + pre-registered significance check (t \u2265 2.0)",
        "verdict": "INCONCLUSIVE 0/4 (t < 2.0 all cells)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": "ETH top-5 197.09% of gross P&L; Gate W 5/8 (ETH); BTC passes only the 3 vacuous checks (Gate W 3/8)",
            "gross_pct_per_trade": "+0.257% (ETH)",
            "max_drawdown_pct": "-26.82% (ETH)",
            "return_pct": "+7.96% (ETH); 0.00% (BTC, 0 trades)",
            "t_stat": "0.65 (ETH); \u2014 (BTC, no trades)",
            "trades": "127 (ETH); 0 (BTC)"
        },
        "paths": {
            "report_md": "arsenal/trend_following/kalman/kalman.md",
            "numbers_json": "arsenal/trend_following/kalman/kalman.json",
            "script_py": "arsenal/trend_following/kalman/kalman.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "R16-02",
        "test_number": null,
        "title": "Fitted OU with tradeability gate \u2014 OLS AR(1), half-life < 120 bars to trade, BTC/ETH 1h",
        "family": "mean_reversion",
        "protocol": "Protocol W (walk-forward, initial history 600 bars, 9 OOS blocks, 0.10% round-trip costs) + Protocol 1 re-score at 0.30%; $10k; window 2025-01-01\u20132026-11-29",
        "gate": "Gate W 8 checks + pre-registered significance check (t \u2265 2.0)",
        "verdict": "INCONCLUSIVE 0/4 (t < 2.0 all cells)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "concentration_note": null,
            "gross_pct_per_trade": "-0.597% (BTC); -3.595% (ETH)",
            "max_drawdown_pct": "-17.86% (BTC); -51.58% (ETH)",
            "return_pct": "-9.03% (BTC); -45.93% (ETH)",
            "t_stat": "-0.34 (BTC); -1.71 (ETH)",
            "trades": "11 (BTC); 15 (ETH); gate open 1/9 blocks only"
        },
        "paths": {
            "report_md": "arsenal/mean_reversion/ou_fitted/ou_fitted.md",
            "numbers_json": "arsenal/mean_reversion/ou_fitted/ou_fitted.json",
            "script_py": "arsenal/mean_reversion/ou_fitted/ou_fitted.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-01",
        "test_number": null,
        "title": "Vol-targeted cross-sectional momentum portfolio",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "portfolio"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 11.31,
            "return_pct": 7.57,
            "sharpe": 0.5,
            "t_stat": null,
            "trades": 46,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/xsec_momentum_b.md",
            "numbers_json": "arsenal/framework_b/results/xsec_momentum_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-02",
        "test_number": null,
        "title": "Inductive: oversold-bounce portfolio",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 2/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 10.81,
            "return_pct": 3.72,
            "sharpe": 0.4,
            "t_stat": null,
            "trades": 84,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/oversold_bounce_b.md",
            "numbers_json": "arsenal/framework_b/results/oversold_bounce_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": [
                "arsenal/framework_b/results/discovery_round2.json"
            ]
        },
        "data_files": [
            "arsenal/framework_b/results/discovery_round2.md"
        ],
        "notes": ""
    },
    {
        "id": "B-03",
        "test_number": null,
        "title": "Inductive: cross-sectional loser reversal, 20d",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 3/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 11.96,
            "return_pct": 4.85,
            "sharpe": 0.35,
            "t_stat": null,
            "trades": 46,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/loser_reversal_b.md",
            "numbers_json": "arsenal/framework_b/results/loser_reversal_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-04",
        "test_number": null,
        "title": "Mean-reversion mirror (126d)",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 3/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 12.7,
            "return_pct": 5.21,
            "sharpe": 0.38,
            "t_stat": null,
            "trades": 40,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/mirror_b.md",
            "numbers_json": "arsenal/framework_b/results/mirror_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-05",
        "test_number": null,
        "title": "Defensive minimum-variance portfolio",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 3/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "risk-control"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 14.32,
            "return_pct": 0.98,
            "sharpe": 0.14,
            "t_stat": null,
            "trades": 39,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/minvar_b.md",
            "numbers_json": "arsenal/framework_b/results/minvar_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-06",
        "test_number": null,
        "title": "Fresh inductive discovery, up-moves lens",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NO PATTERN FORMALISED",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/discovery_round4.md",
            "numbers_json": "arsenal/framework_b/results/discovery_round4.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-07",
        "test_number": null,
        "title": "20d-high breakout portfolio (weekly)",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 3/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "breakout"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 11.67,
            "return_pct": -18.78,
            "sharpe": -0.92,
            "t_stat": null,
            "trades": 90,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/breakout_b.md",
            "numbers_json": "arsenal/framework_b/results/breakout_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-08",
        "test_number": null,
        "title": "Fresh inductive discovery, falling-regime window (2026 H1)",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NO PATTERN FORMALISED",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/discovery_round5.md",
            "numbers_json": "arsenal/framework_b/results/discovery_round5.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-09",
        "test_number": null,
        "title": "Daily-entry 20d-high breakout portfolio",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 5/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "breakout",
            "costs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 8.75,
            "return_pct": -13.14,
            "sharpe": 0.54,
            "t_stat": null,
            "trades": 277,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/breakout_daily_b.md",
            "numbers_json": "arsenal/framework_b/results/breakout_daily_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-10",
        "test_number": null,
        "title": "Cross-sectional momentum, diversifier ETFs",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 4/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "portfolio"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 9.01,
            "return_pct": 39.6,
            "sharpe": 1.47,
            "t_stat": null,
            "trades": 33,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/momentum_diversifiers_b.md",
            "numbers_json": "arsenal/framework_b/results/momentum_diversifiers_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-11",
        "test_number": null,
        "title": "4h cross-sectional momentum, crypto-only",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 6/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 8.58,
            "return_pct": 15.02,
            "sharpe": 1.06,
            "t_stat": null,
            "trades": 104,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/momentum_4h_b.md",
            "numbers_json": "arsenal/framework_b/results/momentum_4h_b.json",
            "script_py": null,
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-12",
        "test_number": null,
        "title": "4h momentum with hard 20-day max-hold",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 5/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 8.58,
            "return_pct": 7.6,
            "sharpe": 0.76,
            "t_stat": null,
            "trades": 104,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/momentum_4h_maxhold_b.md",
            "numbers_json": "arsenal/framework_b/results/momentum_4h_maxhold_b.json",
            "script_py": "arsenal/framework_b/test_momentum_4h_maxhold_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-13",
        "test_number": null,
        "title": "Short-side test of 20d-momentum reversal, 4h",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 3/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 12.8,
            "return_pct": -17.17,
            "sharpe": -1.18,
            "t_stat": null,
            "trades": 81,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/momentum_4h_short_b.md",
            "numbers_json": "arsenal/framework_b/results/momentum_4h_short_b.json",
            "script_py": "arsenal/framework_b/test_momentum_4h_short_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-14",
        "test_number": null,
        "title": "4h momentum, expanded 10-asset crypto panel",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 6/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "concentration",
            "breadth"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 10.84,
            "return_pct": 3.34,
            "sharpe": 0.53,
            "t_stat": null,
            "trades": 260,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/momentum_4h_expanded_b.md",
            "numbers_json": "arsenal/framework_b/results/momentum_4h_expanded_b.json",
            "script_py": "arsenal/framework_b/test_momentum_4h_expanded_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-15",
        "test_number": null,
        "title": "Volatility-expansion bounce, expanded 10-asset 4h panel",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 6/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 4.11,
            "return_pct": 13.14,
            "sharpe": 1.37,
            "t_stat": null,
            "trades": 103,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/vol_expansion_b.md",
            "numbers_json": "arsenal/framework_b/results/vol_expansion_b.json",
            "script_py": "arsenal/framework_b/test_vol_expansion_b.py",
            "design_md": null,
            "extra_jsons": [
                "arsenal/framework_b/results/discovery_round12.json"
            ]
        },
        "data_files": [
            "arsenal/framework_b/results/discovery_round12.md",
            "arsenal/framework_b/discovery_round12.py"
        ],
        "notes": ""
    },
    {
        "id": "B-16",
        "test_number": null,
        "title": "Deep-below-trend bounce, expanded 10-asset 4h panel",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 4/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 12.42,
            "return_pct": -23.11,
            "sharpe": -1.12,
            "t_stat": null,
            "trades": 266,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/deep_below_trend_b.md",
            "numbers_json": "arsenal/framework_b/results/deep_below_trend_b.json",
            "script_py": "arsenal/framework_b/test_deep_below_trend_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-17",
        "test_number": null,
        "title": "Oversold bounce, expanded 10-asset 4h panel",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 4/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 10.82,
            "return_pct": -9.21,
            "sharpe": 0.03,
            "t_stat": null,
            "trades": 470,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/oversold_bounce_4h_b.md",
            "numbers_json": "arsenal/framework_b/results/oversold_bounce_4h_b.json",
            "script_py": "arsenal/framework_b/test_oversold_bounce_4h_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-18",
        "test_number": null,
        "title": "Fresh inductive discovery, commodities daily panel",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NO pattern formalised",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/discovery_round15.md",
            "numbers_json": "arsenal/framework_b/results/discovery_round15.json",
            "script_py": "arsenal/framework_b/discovery_round15.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-19",
        "test_number": null,
        "title": "Inductive discovery on funding rates + sentiment + fear-bounce forward test",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 6/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "funding-rates",
            "sentiment"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 3.59,
            "return_pct": 1.74,
            "sharpe": 0.41,
            "t_stat": null,
            "trades": 260,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/fear_bounce_b.md",
            "numbers_json": "arsenal/framework_b/results/fear_bounce_b.json",
            "script_py": "arsenal/framework_b/discovery_round16.py",
            "design_md": null,
            "extra_jsons": [
                "arsenal/framework_b/results/discovery_round16.json"
            ]
        },
        "data_files": [
            "arsenal/framework_b/results/discovery_round16.md"
        ],
        "notes": ""
    },
    {
        "id": "B-20",
        "test_number": null,
        "title": "Funding-flip portfolio, expanded 10-asset 4h panel",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 4/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "funding-rates"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 14.6,
            "return_pct": -13.3,
            "sharpe": 0.14,
            "t_stat": null,
            "trades": 744,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/funding_flip_b.md",
            "numbers_json": "arsenal/framework_b/results/funding_flip_b.json",
            "script_py": "arsenal/framework_b/test_funding_flip_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-21",
        "test_number": null,
        "title": "Sector + international discovery, 12-asset ETF panel",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NO pattern formalised",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/discovery_sectors_b.md",
            "numbers_json": "arsenal/framework_b/results/discovery_sectors_b.json",
            "script_py": "arsenal/framework_b/discovery_sectors_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-22",
        "test_number": null,
        "title": "Portfolio-level test: three failed hunts as sleeves",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 7/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -4.15,
            "return_pct": 10.05,
            "sharpe": 1.1,
            "t_stat": null,
            "trades": 467,
            "variants": {
                "sleeve_A_round7": {
                    "max_drawdown_pct": -8.58,
                    "return_pct": 15.02,
                    "sharpe": 1.06,
                    "trades": 104
                },
                "sleeve_B_round12": {
                    "max_drawdown_pct": -4.11,
                    "return_pct": 13.14,
                    "sharpe": 1.37,
                    "trades": 103
                },
                "sleeve_C_round16": {
                    "max_drawdown_pct": -3.59,
                    "return_pct": 1.74,
                    "sharpe": 0.41,
                    "trades": 260
                }
            }
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/portfolio_sleeves_b.md",
            "numbers_json": "arsenal/framework_b/results/portfolio_sleeves_b.json",
            "script_py": "arsenal/framework_b/test_portfolio_sleeves_b.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-23",
        "test_number": 72,
        "title": "Portfolio-level test #72: two sleeves, fear dropped",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 7/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -5.77,
            "return_pct": 14.3,
            "sharpe": 1.1423,
            "t_stat": null,
            "trades": 207,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/portfolio_sleeves_2way_b_design.md",
            "numbers_json": "arsenal/framework_b/results/portfolio_sleeves_2way_b.json",
            "script_py": "arsenal/framework_b/test_portfolio_sleeves_2way_b.py",
            "design_md": "arsenal/framework_b/portfolio_sleeves_2way_b_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/portfolio_sleeves_2way_b.md"
        ],
        "notes": ""
    },
    {
        "id": "B-24",
        "test_number": 77,
        "title": "FX majors discovery, 6-pair panel (test #77)",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NO pattern formalised",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/discovery_fx_b_design.md",
            "numbers_json": "arsenal/framework_b/results/discovery_fx_b.json",
            "script_py": "arsenal/framework_b/discovery_fx_b.py",
            "design_md": "arsenal/framework_b/discovery_fx_b_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/discovery_fx_b.md"
        ],
        "notes": ""
    },
    {
        "id": "B-25",
        "test_number": 76,
        "title": "Portfolio-level test #76: two sleeves + 30% take-profit per position",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 6/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "concentration",
            "sizing"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -5.77,
            "return_pct": 11.32,
            "sharpe": 0.9514,
            "t_stat": null,
            "trades": 207,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/portfolio_sleeves_2way_capped_b_design.md",
            "numbers_json": "arsenal/framework_b/results/portfolio_sleeves_2way_capped_b.json",
            "script_py": "arsenal/framework_b/test_portfolio_sleeves_2way_capped_b.py",
            "design_md": "arsenal/framework_b/portfolio_sleeves_2way_capped_b_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/portfolio_sleeves_2way_capped_b.md"
        ],
        "notes": ""
    },
    {
        "id": "B-26",
        "test_number": 79,
        "title": "Commodity backwardation / roll yield (test #79)",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B (not run)",
        "verdict": "BLOCKED, no data",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "carry"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/commodity_backwardation_b.md",
            "numbers_json": "arsenal/framework_b/results/commodity_backwardation_b.json",
            "script_py": null,
            "design_md": "arsenal/ground_zero.md",
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "B-27",
        "test_number": 78,
        "title": "FX carry, ground-zero proposal 4 (test #78)",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B binding 4/7, full 5/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "carry",
            "funding-rates"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -3.26,
            "return_pct": 5.81,
            "sharpe": 0.87,
            "t_stat": null,
            "trades": 90,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/fx_carry_b_design.md",
            "numbers_json": "arsenal/framework_b/results/fx_carry_b.json",
            "script_py": "arsenal/framework_b/test_fx_carry_b.py",
            "design_md": "arsenal/framework_b/results/fx_carry_b_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/fx_carry_b.md",
            "arsenal/framework_b/data/fx_carry_rates.csv",
            "arsenal/framework_b/data/ecb_dfr.csv"
        ],
        "notes": ""
    },
    {
        "id": "B-DISC-08",
        "test_number": null,
        "title": "Fresh inductive discovery on the 4h panel",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NO PATTERN FORMALISED",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/discovery_round8.md",
            "numbers_json": "arsenal/framework_b/results/discovery_round8.json",
            "script_py": "arsenal/framework_b/discovery_round8.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "W-01",
        "test_number": null,
        "title": "Overnight gap fade, US stocks daily",
        "family": "framework_w",
        "protocol": "Protocol W",
        "gate": "Gate W",
        "verdict": "NULL (5 cells) / INCONCLUSIVE (SPY, 110t) \u2014 0/6",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "timing"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": {
                "AAPL": {
                    "max_drawdown_pct": -17.47,
                    "return_pct": 27.58,
                    "trades": 205,
                    "verdict": "NULL (5/8)"
                },
                "AMZN": {
                    "max_drawdown_pct": -19.95,
                    "return_pct": 41.69,
                    "trades": 361,
                    "verdict": "NULL (5/8)"
                },
                "GOOGL": {
                    "max_drawdown_pct": -23.81,
                    "return_pct": 26.01,
                    "trades": 310,
                    "verdict": "NULL (5/8)"
                },
                "MSFT": {
                    "max_drawdown_pct": -16.67,
                    "return_pct": 27.91,
                    "trades": 240,
                    "verdict": "NULL (5/8)"
                },
                "NVDA": {
                    "max_drawdown_pct": -41.43,
                    "return_pct": -22.32,
                    "trades": 566,
                    "verdict": "NULL (2/8)"
                },
                "SPY": {
                    "max_drawdown_pct": -8.27,
                    "return_pct": 7.09,
                    "trades": 110,
                    "verdict": "INCONCLUSIVE (4/8)"
                }
            }
        },
        "paths": {
            "report_md": "arsenal/framework_w/gap_fade_w.md",
            "numbers_json": "arsenal/framework_w/gap_fade_w.json",
            "script_py": "arsenal/framework_w/gap_fade_w.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "W-02",
        "test_number": null,
        "title": "NATGAS 1d mean reversion, the live lead",
        "family": "framework_w",
        "protocol": "Protocol W",
        "gate": "Gate W 6/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "second-window"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -54.59,
            "return_pct": 113.11,
            "sharpe": null,
            "t_stat": null,
            "trades": 95,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_w/natgas_w.md",
            "numbers_json": "arsenal/framework_w/natgas_w.json",
            "script_py": "arsenal/framework_w/natgas_w.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "W-03",
        "test_number": null,
        "title": "GOLD 1d momentum, the secondary lead",
        "family": "framework_w",
        "protocol": "Protocol W",
        "gate": "Gate W 5/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -13.18,
            "return_pct": 77.82,
            "sharpe": null,
            "t_stat": null,
            "trades": 67,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_w/gold_w.md",
            "numbers_json": "arsenal/framework_w/gold_w.json",
            "script_py": "arsenal/framework_w/gold_w.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "GZ-01",
        "test_number": null,
        "title": "Market-neutral momentum, 10-asset 4h",
        "family": "ground_zero",
        "protocol": "Protocol B (Gate B adaptation, check 3 non-binding)",
        "gate": "Gate B binding 3/7, full Gate B 4/8",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "portfolio"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -4.77,
            "return_pct": -6.64,
            "sharpe": 0.33,
            "t_stat": null,
            "trades": 573,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/market_neutral_momentum_b.md",
            "numbers_json": "arsenal/framework_b/results/market_neutral_momentum_b.json",
            "script_py": "arsenal/framework_b/test_market_neutral_momentum_b.py",
            "design_md": "arsenal/ground_zero.md",
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "GZ-02",
        "test_number": null,
        "title": "No-signal risk control, 7-asset daily",
        "family": "ground_zero",
        "protocol": "Protocol B (check 3 non-binding)",
        "gate": "Gate B 2/8; binding 7-check FAIL",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "risk-control"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": 13.71,
            "return_pct": 4.69,
            "sharpe": 0.27,
            "t_stat": null,
            "trades": 21,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/results/nosignal_control_b.md",
            "numbers_json": "arsenal/framework_b/results/nosignal_control_b.json",
            "script_py": "arsenal/framework_b/test_nosignal_control_b.py",
            "design_md": "arsenal/ground_zero.md",
            "extra_jsons": [
                "arsenal/rescoring/gz02/rescore_gz02.json"
            ]
        },
        "data_files": [],
        "notes": "Re-scored 2026-11-30 under Gate R (5/10 FAIL) and Gate C (4/10 FAIL) from the same saved trades \u2014 both INCONCLUSIVE (n = 21 < 150, underpowered). Neither gate is vacuous; the re-scoring queue is closed. Report: arsenal/rescoring/gz02/rescore_gz02.md."
    },
    {
        "id": "GZ-03",
        "test_number": null,
        "title": "Overnight drift, US stocks daily",
        "family": "ground_zero",
        "protocol": "Protocol W",
        "gate": "Gate W",
        "verdict": "NULL (NVDA, t = 2.57; portfolio line) / INCONCLUSIVE (other 5 cells) \u2014 0/6",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "timing"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -33.17,
            "return_pct": -1.99,
            "sharpe": null,
            "t_stat": null,
            "trades": 1127,
            "variants": {
                "AAPL": {
                    "gate": "Gate W 1/8",
                    "max_drawdown_pct": -66.39,
                    "return_pct": -62.22,
                    "trades": 1127
                },
                "AMZN": {
                    "gate": "Gate W 5/8",
                    "max_drawdown_pct": -33.85,
                    "return_pct": 24.64,
                    "t_stat": 1.72
                },
                "GOOGL": {
                    "gate": "Gate W 2/8",
                    "return_pct": -38.91,
                    "t_stat": 0.4
                },
                "MSFT": {
                    "gate": "Gate W 2/8",
                    "return_pct": -14.03
                },
                "NVDA": {
                    "gate": "Gate W 6/8",
                    "max_drawdown_pct": -54.2,
                    "return_pct": 212.12,
                    "t_stat": 2.57,
                    "verdict": "NULL"
                },
                "SPY": {
                    "gate": "Gate W 3/8",
                    "return_pct": -19.55
                },
                "portfolio_eqwt": {
                    "gate": "Gate W 5/8",
                    "max_drawdown_pct": -33.17,
                    "return_pct": -1.99,
                    "trades": 1127
                }
            }
        },
        "paths": {
            "report_md": "arsenal/framework_w/overnight_drift_w.md",
            "numbers_json": "arsenal/framework_w/overnight_drift_w.json",
            "script_py": "arsenal/framework_w/overnight_drift_w.py",
            "design_md": "arsenal/ground_zero.md",
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "GZ-04v2",
        "test_number": null,
        "title": "Short 30-delta SPY strangle, corrected pre-registration",
        "family": "volatility",
        "protocol": "Protocol W",
        "gate": "Gate W 5/7",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-premium",
            "options"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -124.73,
            "return_pct": 27.59,
            "sharpe": null,
            "t_stat": 0.23,
            "trades": 94,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/volatility/short_strangle/short_strangle_v2.md",
            "numbers_json": "arsenal/volatility/short_strangle/short_strangle_v2.json",
            "script_py": "arsenal/volatility/short_strangle/short_strangle_v2.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "GZ-04v3",
        "test_number": null,
        "title": "Short 30-delta SPY strangle with 200% loss cap",
        "family": "volatility",
        "protocol": "Protocol W",
        "gate": "Gate W 2/7",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-premium",
            "options"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -100.82,
            "return_pct": -3.9,
            "sharpe": null,
            "t_stat": -0.04,
            "trades": 94,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/volatility/short_strangle/short_strangle_v3_loss_cap.md",
            "numbers_json": "arsenal/volatility/short_strangle/short_strangle_v3_loss_cap.json",
            "script_py": "arsenal/volatility/short_strangle/short_strangle_v3_loss_cap.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "GZ-04v4",
        "test_number": null,
        "title": "Short 30-delta SPY strangle with 21-DTE exit",
        "family": "volatility",
        "protocol": "Protocol W",
        "gate": "Gate W 2/7",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-premium",
            "options"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -92.4,
            "return_pct": -33.05,
            "sharpe": null,
            "t_stat": -0.61,
            "trades": 94,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/volatility/short_strangle/short_strangle_v4_21dte.md",
            "numbers_json": "arsenal/volatility/short_strangle/short_strangle_v4_21dte.json",
            "script_py": "arsenal/volatility/short_strangle/short_strangle_v4_21dte.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "GZ-04v5",
        "test_number": 71,
        "title": "Delta-hedged short 30-delta SPY strangle (test #71)",
        "family": "volatility",
        "protocol": "Protocol W",
        "gate": "Gate W 2/7",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-premium",
            "options"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -77.75,
            "return_pct": -32.96,
            "sharpe": null,
            "t_stat": -0.69,
            "trades": 94,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/volatility/short_strangle/short_strangle_v5_delta_hedged_design.md",
            "numbers_json": "arsenal/volatility/short_strangle/short_strangle_v5_delta_hedged.json",
            "script_py": "arsenal/volatility/short_strangle/short_strangle_v5_delta_hedged.py",
            "design_md": "arsenal/volatility/short_strangle/short_strangle_v5_delta_hedged_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/volatility/short_strangle/short_strangle_v5_delta_hedged.md"
        ],
        "notes": ""
    },
    {
        "id": "GZ-04v6",
        "test_number": 73,
        "title": "Put-write only (test #73)",
        "family": "volatility",
        "protocol": "Protocol W",
        "gate": "Gate W 6/7",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-premium",
            "options"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -80.94,
            "return_pct": 172.63,
            "sharpe": null,
            "t_stat": 1.53,
            "trades": 94,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/volatility/short_strangle/put_write_design.md",
            "numbers_json": "arsenal/volatility/short_strangle/put_write.json",
            "script_py": "arsenal/volatility/short_strangle/put_write.py",
            "design_md": "arsenal/volatility/short_strangle/put_write_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/volatility/short_strangle/put_write.md"
        ],
        "notes": ""
    },
    {
        "id": "FITTED-PAIRS",
        "test_number": null,
        "title": "Johansen cointegration + error-correction (BTC/ETH and AAPL/MSFT)",
        "family": "ground_zero",
        "protocol": "Protocol W",
        "gate": "Gate W",
        "verdict": "NULL (BTC/ETH, t = 2.06) / INCONCLUSIVE (AAPL/MSFT, 0 trades) \u2014 0/2",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "pairs"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -6.66,
            "return_pct": 2.99,
            "sharpe": null,
            "t_stat": 2.06,
            "trades": 94,
            "variants": {
                "AAPL_MSFT": {
                    "gate": "Gate W 2/8",
                    "return_pct": 0.0,
                    "t_stat": null,
                    "trades": 0,
                    "verdict": "INCONCLUSIVE"
                },
                "BTC_ETH": {
                    "gate": "Gate W 6/8",
                    "max_drawdown_pct": -6.66,
                    "return_pct": 2.99,
                    "t_stat": 2.06,
                    "trades": 94,
                    "verdict": "NULL"
                }
            }
        },
        "paths": {
            "report_md": "arsenal/pairs_relative_value/fitted_pairs/fitted_pairs.md",
            "numbers_json": "arsenal/pairs_relative_value/fitted_pairs/fitted_pairs.json",
            "script_py": "arsenal/pairs_relative_value/fitted_pairs/fitted_pairs.py",
            "design_md": null,
            "extra_jsons": []
        },
        "data_files": [],
        "notes": ""
    },
    {
        "id": "T070",
        "test_number": 70,
        "title": "ARGUS (Adaptive Regime-Governed Unified Sleeves)",
        "family": "tailored",
        "protocol": "Protocol W (primary); Protocol 2 / Gate B comparison; Gates R/C diagnostics",
        "gate": "Gate W 4/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "sizing",
            "vol-regime",
            "vol-premium",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 142.76,
            "hhi": 0.0269,
            "max_drawdown_pct": -3.12,
            "return_pct": -1.49,
            "sharpe": -0.21,
            "t_stat": -1.1,
            "trades": 150,
            "variants": {
                "A1_no_regime": {
                    "return_pct": -1.49
                },
                "A2_equal_weight": {
                    "return_pct": -0.52
                },
                "A3_no_Kelly": {
                    "max_drawdown_pct": -12.97,
                    "return_pct": -26.53,
                    "sharpe": -2.11,
                    "trades": 987
                },
                "sleeve_F_standalone": {
                    "max_drawdown_pct": -5.29,
                    "return_pct": 4.07,
                    "sharpe": 0.33
                },
                "sleeve_M_standalone": {
                    "max_drawdown_pct": -67.04,
                    "return_pct": -66.36,
                    "sharpe": -2.81
                },
                "sleeve_V_standalone": {
                    "max_drawdown_pct": -1.04,
                    "return_pct": 2.13,
                    "sharpe": 0.6
                }
            }
        },
        "paths": {
            "report_md": "arsenal/tailored/argus/argus_full.md",
            "numbers_json": "arsenal/tailored/argus/argus_full.json",
            "script_py": "arsenal/tailored/argus/argus_full.py",
            "design_md": "arsenal/design/tailored_algo.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/design/tailored_algo.md"
        ],
        "notes": ""
    },
    {
        "id": "T074",
        "test_number": 74,
        "title": "GARCH vol-regime filter on H1 momentum",
        "family": "trend",
        "protocol": "Protocol W",
        "gate": "Gate W 1/8 pooled",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-regime",
            "momentum"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -48.94,
            "return_pct": -25.74,
            "sharpe": -0.36,
            "t_stat": -0.28,
            "trades": 26,
            "variants": {
                "BTC_filtered": {
                    "return_pct": -15.96,
                    "t_stat": -0.54,
                    "trades": 13
                },
                "ETH_filtered": {
                    "return_pct": -11.63,
                    "t_stat": -0.03,
                    "trades": 13
                },
                "unfiltered": {
                    "max_drawdown_pct": -53.98,
                    "return_pct": -38.38,
                    "sharpe": -0.61,
                    "t_stat": -0.59,
                    "trades": 31
                }
            }
        },
        "paths": {
            "report_md": "arsenal/trend_following/garch_filter/design.md",
            "numbers_json": "arsenal/trend_following/garch_filter/garch_filter.json",
            "script_py": "arsenal/trend_following/garch_filter/garch_filter.py",
            "design_md": "arsenal/trend_following/garch_filter/design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/trend_following/garch_filter/garch_filter.md"
        ],
        "notes": ""
    },
    {
        "id": "T075",
        "test_number": 75,
        "title": "Trailing-window OU mean reversion",
        "family": "ground_zero",
        "protocol": "Protocol W",
        "gate": "Gate W 1/8",
        "verdict": "NULL (ETH, t = -2.96) / INCONCLUSIVE (BTC, t = -1.92), Gate W 1/8",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": {
                "BTC": {
                    "max_drawdown_pct": -71.61,
                    "return_pct": -69.8,
                    "t_stat": -1.92,
                    "trades": 108
                },
                "ETH": {
                    "max_drawdown_pct": -95.34,
                    "return_pct": -94.97,
                    "t_stat": -2.96,
                    "trades": 103
                }
            }
        },
        "paths": {
            "report_md": "arsenal/mean_reversion/ou_trailing/design.md",
            "numbers_json": "arsenal/mean_reversion/ou_trailing/ou_trailing.json",
            "script_py": "arsenal/mean_reversion/ou_trailing/ou_trailing.py",
            "design_md": "arsenal/mean_reversion/ou_trailing/design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/mean_reversion/ou_trailing/ou_trailing.md"
        ],
        "notes": ""
    },
    {
        "id": "T080",
        "test_number": 80,
        "title": "H1 rules on sector/international ETFs daily",
        "family": "trend",
        "protocol": "Protocol 1",
        "gate": "Protocol 1 5-check gate per cell",
        "verdict": "INCONCLUSIVE 0/24",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "mean-reversion",
            "momentum",
            "power"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": -3.01,
            "sharpe": null,
            "t_stat": null,
            "trades": 372,
            "variants": {
                "note": "return_pct -3.01% is the stated mean OOS return across cells (descriptive only); 372 is pooled OOS trades across 24 cells; every cell 10-21 trades, all fail trade-count check"
            }
        },
        "paths": {
            "report_md": "arsenal/framework_b/sector_h1_design.md",
            "numbers_json": "arsenal/framework_b/results/sector_h1.json",
            "script_py": "arsenal/framework_b/sector_h1.py",
            "design_md": "arsenal/framework_b/sector_h1_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/sector_h1.md"
        ],
        "notes": ""
    },
    {
        "id": "T081",
        "test_number": 81,
        "title": "B discovery on US stocks 1h",
        "family": "framework_b",
        "protocol": "Protocol B (discovery only)",
        "gate": "Gate B (formalisation bar, not passed)",
        "verdict": "NULL \u2014 zero qualifiers under the pre-registered bar",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "discovery"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/discovery_stocks_1h_b_design.md",
            "numbers_json": "arsenal/framework_b/results/discovery_stocks_1h_b.json",
            "script_py": "arsenal/framework_b/discovery_stocks_1h_b.py",
            "design_md": "arsenal/framework_b/discovery_stocks_1h_b_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/discovery_stocks_1h_b.md"
        ],
        "notes": ""
    },
    {
        "id": "T082",
        "test_number": 82,
        "title": "SPY/TLT flight-to-safety rotation",
        "family": "trend",
        "protocol": "Protocol W",
        "gate": "Gate W 5/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "flight-to-safety",
            "rotation"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -19.82,
            "return_pct": 8.87,
            "sharpe": null,
            "t_stat": 0.55,
            "trades": 94,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_w/rotation_spy_tlt_design.md",
            "numbers_json": "arsenal/framework_w/results/rotation_spy_tlt.json",
            "script_py": "arsenal/framework_w/rotation_spy_tlt.py",
            "design_md": "arsenal/framework_w/rotation_spy_tlt_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_w/tlt_1d_bars_6y.csv",
            "arsenal/framework_w/results/rotation_spy_tlt.md"
        ],
        "notes": ""
    },
    {
        "id": "T083",
        "test_number": 83,
        "title": "Sector cross-sectional momentum portfolio",
        "family": "framework_b",
        "protocol": "Protocol B",
        "gate": "Gate B 4/8",
        "verdict": "INCONCLUSIVE",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "momentum",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -14.08,
            "return_pct": 16.26,
            "sharpe": 0.8,
            "t_stat": 1.94,
            "trades": 59,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/framework_b/sector_momentum_portfolio_b_design.md",
            "numbers_json": "arsenal/framework_b/results/sector_momentum_portfolio_b.json",
            "script_py": "arsenal/framework_b/test_sector_momentum_portfolio_b.py",
            "design_md": "arsenal/framework_b/sector_momentum_portfolio_b_design.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/framework_b/results/sector_momentum_portfolio_b.md"
        ],
        "notes": ""
    },
    {
        "id": "T084",
        "test_number": 84,
        "title": "Put-write retest with defined-risk sizing (put spreads, SPY+QQQ+IWM pooled)",
        "family": "volatility",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 6/9",
        "verdict": "NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "vol-premium",
            "options",
            "sizing",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 59.45,
            "hhi": 0.0053,
            "max_drawdown_pct": -50.63,
            "return_pct": 73.23,
            "sharpe": null,
            "t_stat": 2.2,
            "trades": 282,
            "variants": {
                "IWM": {
                    "return_pct": 17.12,
                    "t_stat": 0.39
                },
                "QQQ": {
                    "return_pct": 97.28,
                    "t_stat": 1.52
                },
                "SPY": {
                    "return_pct": 105.31,
                    "t_stat": 1.66
                }
            }
        },
        "paths": {
            "report_md": "arsenal/volatility/short_strangle/put_write_defined_risk_design.md",
            "numbers_json": "arsenal/volatility/short_strangle/put_write_defined_risk.json",
            "script_py": "arsenal/volatility/short_strangle/put_write_defined_risk.py",
            "design_md": "arsenal/volatility/short_strangle/put_write_defined_risk_design.md",
            "extra_jsons": [
                "arsenal/volatility/short_strangle/validation_qqq_iwm.json",
                "arsenal/volatility/short_strangle/validation_qqq_iwm_run1.json"
            ]
        },
        "data_files": [
            "arsenal/volatility/short_strangle/put_write_defined_risk.md",
            "arsenal/volatility/short_strangle/validate_qqq_iwm.py"
        ],
        "notes": ""
    },
    {
        "id": "T085",
        "test_number": 85,
        "title": "Text/informational edge (dictionary-only LM scorer, S&P 100 8-K filings)",
        "family": "text",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 3/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "text"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 18.81,
            "hhi": 0.0019,
            "max_drawdown_pct": -61.28,
            "return_pct": -51.93,
            "sharpe": null,
            "t_stat": -2.36,
            "trades": 1994,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/design/text_edge_preregistration.md",
            "numbers_json": "arsenal/event_driven/text_edge/text_edge_85.json",
            "script_py": null,
            "design_md": "arsenal/design/text_edge_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/event_driven/text_edge/text_edge_85.md",
            "arsenal/event_driven/text_edge/text_edge_85_trades.csv"
        ],
        "notes": ""
    },
    {
        "id": "T086",
        "test_number": 86,
        "title": "Text/informational edge \u2014 LLM leg (Muse Spark 1.3 on Muse tokens, S&P 100 8-K filings)",
        "family": "text",
        "protocol": "Protocol W + Ruler v2 (pre-registered, \u00a74.2; \u00a78 amendment: Muse tokens, Meta API not used)",
        "gate": "Ruler v2 9/9",
        "verdict": "VOID \u2014 placebo",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "text"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 13.77,
            "hhi": 0.0028,
            "max_drawdown_pct": -11.30,
            "return_pct": 55.45,
            "sharpe": null,
            "t_stat": 2.71,
            "trades": 1267,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/test86/text_edge_86.md",
            "numbers_json": "arsenal/test86/text_edge_86.json",
            "script_py": "arsenal/test86/step4_llm.py",
            "design_md": "arsenal/design/text_edge_preregistration.md",
            "extra_jsons": [
                "arsenal/test86/llm_scores.jsonl"
            ]
        },
        "data_files": [
            "arsenal/test86/text_edge_86.md",
            "arsenal/test86/text_edge_86_trades.csv"
        ],
        "notes": "Unpinned 2026-11-29 by user tap; full run on Muse tokens (~60M), $0 cash, Meta API not used. First test to pass the gate 9/9 and be voided by its own placebo (median placebo +28.53% = 51.5% of true; placebo t >= 2.0 in 27.0% of perms). Stratified recognizability check survives both cuts, but the \u00a76.3 void rule has no excess escape clause, so the verdict stands. Informational lens stays closed (0-for-4 structures); #86 is VOID \u2014 placebo, not a fifth structure fail and not a pass."
    },
    {
        "id": "T087",
        "test_number": 87,
        "title": "Step 3 Phase A: pooled trend (40 markets, 252d) + FX carry (11 currencies, 3+3)",
        "family": "trend",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2",
        "verdict": "FAIL \u2014 NULL in all three risk-split variants",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "carry",
            "breadth",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": null,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": null,
            "variants": {
                "87a_50_50": {
                    "episode_share": 98.71,
                    "gate": "Ruler v2 7/9",
                    "hhi": 0.0066,
                    "max_drawdown_pct": -15.61,
                    "return_pct": 51.94,
                    "sharpe": null,
                    "t_stat": 2.45,
                    "trades": 1951
                },
                "87b_60_40_trend": {
                    "episode_share": 85.17,
                    "gate": "Ruler v2 6/9",
                    "hhi": 0.0055,
                    "max_drawdown_pct": -16.33,
                    "return_pct": 31.96,
                    "sharpe": null,
                    "t_stat": 1.15,
                    "trades": 2135
                },
                "87c_40_60_carry": {
                    "episode_share": 91.35,
                    "gate": "Ruler v2 8/9",
                    "hhi": 0.0057,
                    "max_drawdown_pct": -14.85,
                    "return_pct": 48.35,
                    "sharpe": null,
                    "t_stat": 2.07,
                    "trades": 1951
                },
                "carry_leg_87a": {
                    "return_pct": 4.64,
                    "t_stat": 0.91,
                    "trades": 1050
                },
                "trend_leg_87a": {
                    "max_drawdown_pct": -23.78,
                    "return_pct": 99.25,
                    "t_stat": 2.35,
                    "trades": 901
                }
            }
        },
        "paths": {
            "report_md": "arsenal/design/step3_preregistration.md",
            "numbers_json": "arsenal/step3_test87/results/test87.json",
            "script_py": "arsenal/step3_test87/run_test87.py",
            "design_md": "arsenal/design/step3_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/step3_test87/fetch_data.py",
            "arsenal/step3_test87/data_verification_log.md",
            "arsenal/step3_test87/results/test87.md"
        ],
        "notes": ""
    },
    {
        "id": "T088",
        "test_number": 88,
        "title": "Factor premia at breadth \u2014 value (B/M), quality (ROE), low-vol (S&P 500, 2010\u20132026)",
        "family": "factor",
        "protocol": "Protocol W + Ruler v2 (pre-registered, design/factor_breadth_preregistration.md \u00a78)",
        "gate": "Ruler v2 8/9",
        "verdict": "FAIL \u2014 NULL in both variants",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "factor",
            "value",
            "quality",
            "low-vol",
            "breadth"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 12.67,
            "hhi": 0.0002,
            "max_drawdown_pct": -8.33,
            "return_pct": 55.04,
            "sharpe": null,
            "t_stat": 3.76,
            "trades": 24145,
            "variants": {
                "F-a": {
                    "episode_share": 12.67,
                    "gate": "Ruler v2 8/9",
                    "hhi": 0.0002,
                    "max_drawdown_pct": -8.33,
                    "return_pct": 55.04,
                    "sharpe": null,
                    "t_stat": 3.76,
                    "trades": 24145
                },
                "F-b": {
                    "episode_share": 48.67,
                    "gate": "Ruler v2 6/9",
                    "hhi": 0.0002,
                    "max_drawdown_pct": -10.41,
                    "return_pct": 11.59,
                    "sharpe": null,
                    "t_stat": 0.76,
                    "trades": 18720
                }
            }
        },
        "paths": {
            "report_md": "arsenal/factor_breadth/results/report.md",
            "numbers_json": "arsenal/factor_breadth/results/numbers.json",
            "script_py": "arsenal/factor_breadth/scripts/run_factor_breadth.py",
            "design_md": "arsenal/design/factor_breadth_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/factor_breadth/results/report.md",
            "arsenal/factor_breadth/results/trades_F-a.csv",
            "arsenal/factor_breadth/results/trades_F-b.csv"
        ],
        "notes": "317 names qualify at entry (>=300 minimum \u2014 NOT blocked). F-a 8/9 fails beats-random (real +55.04% vs random +56.31%) + Financials 63.5% sector bar; F-b 6/9 fails beats-random, episode 48.67%, t=0.76. Low-vol leg passes 9/9 (+147.98%, t=10.04) but is market beta \u2014 return identical to the time-shuffle median; value VOID and quality VOID on placebo. Factor-premia lens (value, quality, low-vol at breadth, 2010\u20132026) closed as tested. Pre-signal entry-filter corrections: shares from latest 10-K or 10-Q; market-cap price corrected for split adjustment (NVDA 40x); 39 names re-resolved to 2010 CIK."
    },
    {
        "id": "T089",
        "test_number": 89,
        "title": "Two-sleeve portfolio \u2014 MOP trend (A2) + defined-risk put-write (#84 \u00d7 1/6), one $10k book, 2015\u20132024",
        "family": "portfolio",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 6/8",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "trend",
            "vol-premium",
            "contributor"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 43.27,
            "hhi": 0.0033,
            "max_drawdown_pct": -30.30,
            "return_pct": 40.24,
            "sharpe": null,
            "t_stat": 2.31,
            "trades": 1229,
            "variants": {
                "trend": {
                    "contributor": "NOT A CONTRIBUTOR",
                    "episode_share": 9.62,
                    "gate": null,
                    "hhi": 0.0095,
                    "max_drawdown_pct": -18.27,
                    "return_pct": 1.42,
                    "sharpe": null,
                    "t_stat": 0.21,
                    "trades": 879
                },
                "vol": {
                    "contributor": "CONTRIBUTOR \u2014 portfolio-only",
                    "episode_share": 55.07,
                    "gate": null,
                    "hhi": 0.0045,
                    "max_drawdown_pct": -49.15,
                    "return_pct": 79.06,
                    "sharpe": null,
                    "t_stat": 2.32,
                    "trades": 350
                }
            }
        },
        "paths": {
            "report_md": "arsenal/portfolio_test89/results/report.md",
            "numbers_json": "arsenal/portfolio_test89/results/numbers.json",
            "script_py": "arsenal/portfolio_test89/run_portfolio_test89.py",
            "design_md": "arsenal/design/portfolio_test89_preregistration.md",
            "extra_jsons": [
                "arsenal/portfolio_test89/results/contributor_correlations.json"
            ]
        },
        "data_files": [
            "arsenal/portfolio_test89/results/report.md",
            "arsenal/portfolio_test89/results/trades_pooled.csv",
            "arsenal/portfolio_test89/results/trades_trend.csv",
            "arsenal/portfolio_test89/results/trades_vol.csv"
        ],
        "notes": "First portfolio test. Combined book FAIL 6/8 NULL \u2014 fails DD -30.30% + concentration (month 35.49%, quarter 55.91%, ex window-end; both >5pp over bar, fail per \u00a72.3 regardless of anchor). Passes beats-random (+40.24% vs +35.27%), t=2.31, blocks 7/9, F=0. Vol sleeve first labelled CONTRIBUTOR (portfolio-only); trend sleeve NOT A CONTRIBUTOR. Rescue hypothesis ruled out. D-1: vol at 1/6 of #84's spread position. D-2: timing placebo/anchor by re-simulation, not literal permutation (degenerate) \u2014 decided before judging, verdict impact none."
    },
    {
        "id": "T090",
        "test_number": 90,
        "title": "Post-earnings announcement drift (PEAD) \u2014 long top-quintile / short bottom-quintile day-0 reactions, 20-day hold, S&P 100 8-K Item 2.02",
        "family": "event",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 7/9",
        "verdict": "VOID \u2014 placebo",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "event",
            "earnings",
            "pead"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 40.79,
            "hhi": 0.0095,
            "max_drawdown_pct": -11.42,
            "return_pct": 28.50,
            "sharpe": 1.54,
            "t_stat": 1.54,
            "trades": 417,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/pead_test90/results/report.md",
            "numbers_json": "arsenal/pead_test90/results/numbers.json",
            "script_py": "arsenal/pead_test90/run_pead_test90.py",
            "design_md": "arsenal/design/pead_test90_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/pead_test90/results/report.md",
            "arsenal/pead_test90/results/trades.csv",
            "arsenal/pead_test90/results/events.csv"
        ],
        "notes": "Gate 7/9 (fails concentration month 37.28%/quarter 46.88% + t=1.54) but VOID per \u00a77.5: surprise-shuffle placebo median +17.40% (61% of true) and t>=2.0 in 11.5% of perms \u2014 both triggers fired. Mechanism: traded events drift up on average (longs +$3,572.65, shorts -$722.66; all-long +$5,791.24) \u2014 ranking adds little; event-direction carry, the #86 shape in price form. PEAD NOT closed as a lens by this run (void, not a fail); redesign needs a market-neutral construction or unconfounded surprise measure \u2014 a new pre-registration, not a re-run."
    },
    {
        "id": "T091",
        "test_number": 91,
        "title": "PEAD redesign \u2014 drift separation by cross-sectional demeaning (same 417 trades as #90)",
        "family": "event",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 6/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "event",
            "earnings",
            "pead"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 93.97,
            "hhi": 0.0099,
            "max_drawdown_pct": -21.40,
            "return_pct": 8.90,
            "sharpe": 0.51,
            "t_stat": 0.51,
            "trades": 417,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/pead_test91/results/report.md",
            "numbers_json": "arsenal/pead_test91/results/numbers.json",
            "script_py": "arsenal/pead_test91/run_pead_test91.py",
            "design_md": "arsenal/design/pead_test91_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/pead_test91/results/report.md",
            "arsenal/pead_test91/results/trades.csv",
            "arsenal/pead_test91/results/events.csv",
            "arsenal/pead_test91/results/cohorts.csv"
        ],
        "notes": "Redesign of #90: cross-sectional demeaning separates ranking from drift (same 417 trades, same events). Powered NULL 6/9 \u2014 fails DD -21.40%, concentration (month 77.32%, quarter 106.52%), t=0.51. (Landing correction 2026-11-30: numbers.json gate_score said 5/9, counting binding passes only; the report table and the #86/#90 convention count all nine ruler rows including the benchmark-vs-cash pass, so 6/9. Verdict unchanged.) Placebo NOT void (median -1.85%, t>=2.0 in 2.5%) \u2014 the demeaning worked as a control; with the confound removed there is no edge left. Ranking separates the legs by only 0.61pp against a 1.30% mean drift. PEAD closes as a lens. Caveat (recorded, not a re-score): linearised short leg understates true short P&L by ~$1,700 in aggregate (short-return convexity) \u2014 verdict stands under the frozen design."
    },
    {
        "id": "T092",
        "test_number": 92,
        "title": "Pairs trading at breadth \u2014 up to 50 disjoint cointegrated pairs, S&P 500 317-name panel",
        "family": "pairs",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 2/9",
        "verdict": "VOID \u2014 placebo",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "pairs",
            "cointegration",
            "event"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": 0.0010,
            "max_drawdown_pct": -11.00,
            "return_pct": -2.87,
            "sharpe": null,
            "t_stat": -0.47,
            "trades": 3225,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/pairs_test92/results/report.md",
            "numbers_json": "arsenal/pairs_test92/results/numbers.json",
            "script_py": "arsenal/pairs_test92/scripts/run_pairs_test92.py",
            "design_md": "arsenal/design/pairs_breadth_test92_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/pairs_test92/results/report.md",
            "arsenal/pairs_test92/results/trades.csv",
            "arsenal/pairs_test92/results/formations.csv",
            "arsenal/pairs_test92/results/books.csv",
            "arsenal/pairs_test92/results/equity_curve.csv"
        ],
        "notes": "Third placebo void (#86, #90). Pairs at breadth: cointegration-screened pairs -2.87% while the identical machinery on randomly paired names makes +0.66% (median) and on random entries +3.03% \u2014 the screen is anti-informative, not merely uninformative. 79% of trades exit on max-hold, the same exit signature as the single pairs. Gate 2/9 (report states 4/9 \u2014 tally corrected at landing: the report splits concentration into HHI + shares as two slots and counts the denominator-guarded shares as a pass; per design \u00a76.2 / Ruler v2 check 7 is one check and is not read when the guard binds; binding passes are trade count + drawdown only; benchmark vs cash 0% fails). Episode share not adjudicable (|pooled| $287 < $500 guard). Pairs NOT closed as a lens (void); the guardrail is answered in the negative direction \u2014 failure reproduces at breadth. A redesign would need a different screen (persistence, half-life), new pre-registration."
    },
    {
        "id": "T093",
        "test_number": 93,
        "title": "Turn-of-month calendar effect \u2014 SPY long-only, last trading day + first 3 trading days, 1993\u20132026",
        "family": "calendar",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 8/9",
        "verdict": "VOID \u2014 placebo",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "calendar",
            "turn-of-month",
            "seasonality"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 7.78,
            "hhi": 0.0075,
            "max_drawdown_pct": -13.52,
            "return_pct": 102.00,
            "sharpe": null,
            "t_stat": 2.43,
            "trades": 377,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/turn_of_month_test93/results/report.md",
            "numbers_json": "arsenal/turn_of_month_test93/results/numbers.json",
            "script_py": "arsenal/turn_of_month_test93/run_turn_of_month_test93.py",
            "design_md": "arsenal/design/turn_of_month_test93_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/turn_of_month_test93/results/report.md",
            "arsenal/turn_of_month_test93/results/trades.csv",
            "arsenal/turn_of_month_test93/results/equity_curve.csv",
            "arsenal/turn_of_month_test93/data/SPY.csv"
        ],
        "notes": "Fourth placebo void (#86, #90, #92). Turn-of-month on SPY long-only, 1993\u20132026: +102.00%, t = 2.43, 8/9 \u2014 all 8 binding checks pass (blocks 9/9, concentration all pass) \u2014 but VOID on placebo V-3: random 4-day holds clear t >= 2.0 in 13.0% of perms (bar 5%) because SPY drifts up +1,245.63% over 31 years; the test cannot separate TOM timing from being long a rising asset. Fragile even absent the void (F = 1; V1 cost stress 0.30% flips it to +7.75%, t = 0.18). Calendar NOT closed as a lens; the open thread is a drift-neutral redesign (long TOM / short rest-of-month), new pre-registration."
    },
    {
        "id": "T094",
        "test_number": 94,
        "title": "The vol book \u2014 defined-risk put-write engineered into a book (two tenors + stand-down + vol targeting), one $10k book, 2015\u20132024",
        "family": "portfolio",
        "protocol": "Protocol W + Ruler v2 (book level)",
        "gate": "not computable",
        "verdict": "INCONCLUSIVE \u2014 degenerate",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "volatility",
            "put-write"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": null,
            "max_drawdown_pct": -14.37,
            "return_pct": null,
            "sharpe": null,
            "t_stat": null,
            "trades": 0,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/vol_book_test94/results/report.md",
            "numbers_json": "arsenal/vol_book_test94/results/numbers.json",
            "script_py": "arsenal/vol_book_test94/run_vol_book_test94.py",
            "design_md": "arsenal/design/vol_book_test94_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/vol_book_test94/results/report.md",
            "arsenal/vol_book_test94/results/trades_history.csv",
            "arsenal/vol_book_test94/results/trades_pooled.csv",
            "arsenal/vol_book_test94/results/equity_curve.csv"
        ],
        "notes": "INCONCLUSIVE \u2014 degenerate: the pre-registered drawdown stand-down deadlocked on 2016-01-08 and the book traded 0 OOS trades (73 history trades, all entered <= 2016-01-05; 639 cells skipped by stand-down, 576 OOS). Live series -5.33%, max DD -14.37% (2016-02-11), final equity $9,467.38 vs peak $10,740.83. Design flaw, not a code bug: 'block ALL new entries until equity recovers to within -5% of peak' with no release valve permanently locks out a monthly book after its first 10% drawdown. The guardrail is UNANSWERED \u2014 the vol premium was never tested OOS; the book track at this construction is neither resolved nor closed. A fixed design is a new pre-registration, not a repair."
    },
    {
        "id": "T095",
        "test_number": 95,
        "title": "The vol book, second attempt \u2014 #94's design with a pre-registered stand-down release valve (two tenors + stand-down + vol targeting), one $10k book, 2015\u20132024",
        "family": "portfolio",
        "protocol": "Protocol W + Ruler v2 (book level)",
        "gate": "Ruler v2 6/9",
        "verdict": "VOID \u2014 placebo",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "volatility",
            "put-write"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 83.16,
            "hhi": 0.0030,
            "max_drawdown_pct": -37.12,
            "return_pct": 32.53,
            "sharpe": null,
            "t_stat": 1.69,
            "trades": 544,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/vol_book_v2_test95/results/report.md",
            "numbers_json": "arsenal/vol_book_v2_test95/results/numbers.json",
            "script_py": "arsenal/vol_book_v2_test95/run_vol_book_test95.py",
            "design_md": "arsenal/design/vol_book_v2_test95_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/vol_book_v2_test95/results/report.md",
            "arsenal/vol_book_v2_test95/results/trades_pooled.csv",
            "arsenal/vol_book_v2_test95/results/trades_tenor_a.csv",
            "arsenal/vol_book_v2_test95/results/trades_tenor_b.csv",
            "arsenal/vol_book_v2_test95/results/equity_curve.csv"
        ],
        "notes": "Fifth placebo void (#86, #90, #92, #93). Vol book v2 (release valve fixed #94's deadlock \u2014 7 stand-down episodes, 6 released via time): +32.53%, t = 1.69, 544 trades, DD -37.12%, concentration month 49.92% / quarter 78.85%. Gate 6/9 under the all-nine-rows convention (report states 5/8 binding \u2014 5 of 8 binding pass; benchmark vs cash passes). Placebo VOID on both triggers: median +28.45% (87.5% of true) and placebo t >= 2.0 in 9.5% of perms; random skips reproduce the drawdown too (median placebo DD -35.40%). The risk system's timing adds nothing over random skip/halve months. The valve fixed the deadlock, not the book. A third attempt would need a different mechanism, not a different valve \u2014 new pre-registration."
    },
    {
        "id": "T096",
        "test_number": 96,
        "title": "Turn-of-month, drift-neutral redesign \u2014 SPY monthly pair book: long TOM window + short rest-of-month at duration-matched notional, 1993\u20132026",
        "family": "calendar",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 6/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "calendar",
            "turn-of-month",
            "seasonality"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 14.23,
            "hhi": 0.0093,
            "max_drawdown_pct": -19.82,
            "return_pct": 55.73,
            "sharpe": null,
            "t_stat": 1.22,
            "trades": 377,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/turn_of_month_neutral_test96/results/report.md",
            "numbers_json": "arsenal/turn_of_month_neutral_test96/results/numbers.json",
            "script_py": "arsenal/turn_of_month_neutral_test96/run_turn_of_month_neutral_test96.py",
            "design_md": "arsenal/design/turn_of_month_neutral_test96_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/turn_of_month_neutral_test96/results/report.md",
            "arsenal/turn_of_month_neutral_test96/results/pairs.csv",
            "arsenal/turn_of_month_neutral_test96/results/equity_curve.csv"
        ],
        "notes": "Drift-neutral redesign of #93 (long TOM + short rest-of-month at duration-matched notional). Powered NULL 6/9 \u2014 fails beats-random (seed-42 random timing +71.17% vs real +55.73%), DD -19.82%, t = 1.22. Placebo CLEAN (median -6.80%, t >= 2.0 in 1.0% of perms vs #93's 13.0%) \u2014 the construction removed the confound, so the NULL is licensed. #93's +102%/t=2.43 was market drift: the long leg alone reproduces #93's +$10,199.93; the short leg takes back $4,626.92. Calendar closes as a lens. Caveat: NULL rules out a timing edge >= ~0.32%/month at 80% power; a 0.14%/month edge is not ruled out but fails beats-random and carries a -19.82% DD."
    },
    {
        "id": "T097",
        "test_number": 97,
        "title": "Pairs redesign \u2014 persistence + half-life screen on #92's breadth book, S&P 500 317-name panel",
        "family": "pairs",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 8/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "pairs",
            "cointegration",
            "mean-reversion"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 17.84,
            "hhi": 0.0237,
            "max_drawdown_pct": -14.16,
            "return_pct": 30.49,
            "sharpe": null,
            "t_stat": 1.18,
            "trades": 173,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/pairs_redesign_test97/results/report.md",
            "numbers_json": "arsenal/pairs_redesign_test97/results/numbers.json",
            "script_py": "arsenal/pairs_redesign_test97/scripts/run_pairs_test97.py",
            "design_md": "arsenal/design/pairs_redesign_test97_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/pairs_redesign_test97/results/report.md",
            "arsenal/pairs_redesign_test97/results/trades.csv",
            "arsenal/pairs_redesign_test97/results/formations.csv",
            "arsenal/pairs_redesign_test97/results/books.csv",
            "arsenal/pairs_redesign_test97/results/survivors.csv",
            "arsenal/pairs_redesign_test97/results/equity_curve.csv"
        ],
        "notes": "Pairs redesign (persistence + half-life screen on #92's book). Powered NULL 8/9 \u2014 only t fails (1.18, CI includes zero). +30.49%, 173 trades, DD -14.16%, blocks 6/9, HHI 0.0237, month 17.84% / quarter 26.51%. Placebo NO void (median +24.61%, real at 79.5th pct) but A1 seed-42 shuffle +31.07% vs real +30.49% \u2014 a random pairing through the identical stack matches the real book, so the pairing adds nothing. Persistence is the binding screen (2,304 agreement survivors -> 24 both-halves, 1.0%; book 24 pair-blocks vs #92's 430; block 7 stood aside); half-life removes nothing (99.3% pass the 2\u201320 band; 0 of 24 persistent pairs fail it) and max-hold exits are still 79%, identical to #92. Return rides on three pair-blocks (80% of pooled), two single-pair blocks with the full $10,000 on one pair \u2014 pair-level concentration invisible to trade-level HHI. Guardrail answered: the pairs failure was not (only) the screen. Pairs closes as a lens; no further screen change queued."
    },
    {
        "id": "T098",
        "test_number": 98,
        "title": "The vol book, third attempt \u2014 a DIFFERENT MECHANISM: iron condors (two-sided vol-premium expression), one $10k book, 2015\u20132024",
        "family": "portfolio",
        "protocol": "Protocol W + Ruler v2 (book level)",
        "gate": "Ruler v2 2/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "volatility",
            "iron-condor"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 71.79,
            "hhi": 0.0048,
            "max_drawdown_pct": -31.01,
            "return_pct": -16.21,
            "sharpe": null,
            "t_stat": -1.57,
            "trades": 538,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/vol_book_v3_test98/results/report.md",
            "numbers_json": "arsenal/vol_book_v3_test98/results/numbers.json",
            "script_py": "arsenal/vol_book_v3_test98/run_vol_book_test98.py",
            "design_md": "arsenal/design/vol_book_v3_test98_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/vol_book_v3_test98/results/report.md",
            "arsenal/vol_book_v3_test98/results/trades_pooled.csv",
            "arsenal/vol_book_v3_test98/results/trades_tenor_a.csv",
            "arsenal/vol_book_v3_test98/results/trades_tenor_b.csv",
            "arsenal/vol_book_v3_test98/results/equity_curve.csv"
        ],
        "notes": "Iron condors: every #95 put spread plus a short call vertical (30/10 delta), 1/12 per leg per cell so spread density matches #84/#95. Powered NULL 2/9 \u2014 return -16.21%, t = -1.57, 538 trades, DD -31.01%, concentration month 43.93% / quarter 64.16%. The offset WAS real (put/call monthly corr -0.43; failure months shrank 56-59%) but the call leg alone is -28.69%, t = -3.89, significantly negative EV \u2014 short-call premium is overwhelmed by upward drift in a bull market. The put leg alone at half size is +12.47% (t = 1.29), consistent with #84's put economics. Placebo disclosure: the call-leg pairing shuffle's return/DD readouts are vacuous by construction (permutation preserves pooled total and daily sums) \u2014 the does-NOT-void conclusion rests on the t-trigger alone (0.0% reach t >= 2.0); the verdict does not rest on the placebo (gate fails decisively on return/t at 538 powered trades). Combined with #94/#95, the book track CLOSES for the put-write family at this density. The term-structure expression (short front / long back) remains the untested candidate since it does not short upside."
    },
    {
        "id": "T099",
        "test_number": 99,
        "title": "Term-structure volatility: diagonal put calendar spreads (short front-month vol, long back-month vol), one $10k book, 2015\u20132024",
        "family": "portfolio",
        "protocol": "Protocol W + Ruler v2 (book level)",
        "gate": "Ruler v2 5/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "portfolio",
            "volatility",
            "term-structure"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": 0.0098,
            "max_drawdown_pct": -4.17,
            "return_pct": -0.20,
            "sharpe": null,
            "t_stat": -0.06,
            "trades": 352,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/term_structure_vol_test99/results/report.md",
            "numbers_json": "arsenal/term_structure_vol_test99/results/numbers.json",
            "script_py": "arsenal/term_structure_vol_test99/run_term_structure_vol_test99.py",
            "design_md": "arsenal/design/term_structure_vol_test99_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/term_structure_vol_test99/results/report.md",
            "arsenal/term_structure_vol_test99/results/trades_pooled.csv",
            "arsenal/term_structure_vol_test99/results/trades_tenor_a.csv",
            "arsenal/term_structure_vol_test99/results/trades_tenor_b.csv",
            "arsenal/term_structure_vol_test99/results/equity_curve.csv"
        ],
        "notes": "Term-structure vol: diagonal put calendars (short front-month vol, long back-month vol). Powered NULL 5/9 \u2014 return -0.20%, t = -0.06, 352 trades. The term structure is flat at entry (slope -0.0012): front leg alone +19.04% (t = 2.67), back leg alone -19.25% (t = -4.28) \u2014 they cancel to the cent. Front/back monthly corr -0.94; failure months shrank 82-92% vs #95; DD -4.17% is the shallowest of any vol book and concentration/blocks pass \u2014 the first vol-book test to pass the tail checks, and it passes them because the hedge works, not because the book makes money. Placebo does NOT void and is genuine this time (back-tenor shuffle rebuilds legs from snapshots; median -2.71%, t >= 2.0 in 0.0% of perms) \u2014 the #98 vacuous-readout disclosure is fixed by construction. Concentration shares are denominator artifacts (|pooled| $20.31 < $500, guard binds) \u2014 W7 judged on HHI alone. Per the pre-registered guardrail the vol thread CLOSES: the premium is real but unbankable in every expression tried."
    },
    {
        "id": "T100",
        "test_number": 100,
        "title": "Index reconstitution drift (S&P 500 additions/deletions, announcement\u2192effective window, long additions / short feasible deletions, 2010\u20132026)",
        "family": "event_driven",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 9/9",
        "verdict": "PASS \u2014 9/9, FRAGILE (F = 1) \u2014 WITHDRAWN (Protocol L)",
        "verdict_formal": true,
        "date": "2026-11-30",
        "root": "projects/ai-trading",
        "topics": [
            "event_driven",
            "index_reconstitution",
            "corporate_actions"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 15.75,
            "hhi": 0.0098,
            "max_drawdown_pct": -6.66,
            "return_pct": 29.01,
            "sharpe": null,
            "t_stat": 2.07,
            "trades": 366,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/index_reconstitution_test100/results/report.md",
            "numbers_json": "arsenal/index_reconstitution_test100/results/numbers.json",
            "script_py": "arsenal/index_reconstitution_test100/scripts/run_test100.py",
            "design_md": "arsenal/design/index_reconstitution_test100_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/index_reconstitution_test100/results/report.md",
            "arsenal/index_reconstitution_test100/results/trades_pooled.csv",
            "arsenal/index_reconstitution_test100/results/trades_long.csv",
            "arsenal/index_reconstitution_test100/results/trades_short.csv",
            "arsenal/index_reconstitution_test100/results/events.csv",
            "arsenal/index_reconstitution_test100/results/equity_curve.csv",
            "arsenal/index_reconstitution_test100/results/placebo.csv"
        ],
        "notes": "FIRST gate pass not voided by its own placebo. Index reconstitution drift: +29.01%, t = 2.07, 366 trades (262 long / 104 short), DD -6.66%, blocks 6/9, HHI 0.0098, month 15.75% / quarter 19.74%. FRAGILE F = 1 \u2014 V1 (0.30% costs) flips it to 8/9 (t = 1.42). Placebo does NOT void but narrowly: median +4.26% vs real +29.01%, t >= 2.0 in 4.5% of perms vs the 5% bar. The pass is carried by the short side (deletions +16.11%, t = 2.32, 9/9) while long additions alone FAIL 7/9 (t = 1.06, month concentration 31.09%). Back-loaded: B9 is 55.3% of pooled; 2010\u20132019 nets -$58.37. Power: realised sigma 7.32% vs the design's 3% assumption \u2014 detectable edge at 80% power is 1.07%/trade, above the realised mean edge (+0.79%); t = 2.07 is a marginal clear. Borrow was assumed, not verified \u2014 the first Phase-2 check before any paper claim. NOT admitted \u2014 earns Protocol L second-window validation. Gate tally note: the engine's 9 checks include month_breadth_ge_12 in place of the benchmark row; benchmark vs cash also passes (+29.01% vs 0%), so the all-nine-rows tally is 9/9 either way. PROTOCOL L VALIDATION (2026-12-01): WITHDRAWN. Three sub-windows (W1 2010\u20132015, W2 2015\u20132021, W3 2021\u20132026): W1 -$79.81 (-0.80%, t = -0.12, 77 trades) \u2014 sign flip (mean gross -0.05% vs pooled +0.84%) and its placebo voids on all three triggers; W2 +$1,022.89 (+10.23%, t = 1.31, 139 trades) \u2014 trio passes, placebo voids on V-3 (6.5%); W3 +$1,957.62 (+19.58%, t = 2.02, 150 trades) \u2014 trio passes, placebo voids on V-3 (6.5%). Pooled Gate C passes and the reproduction is exact (366 trades, 0 mismatches). Per F-06 the recorded PASS verdict stands; what is withdrawn is the paper-path status \u2014 no paper, and the index-reconstitution drift lens (this construction) is closed. Borrow check: 15 of 104 short trades VERIFIED (14.4% by count, 1.05% by short-leg P&L) \u2014 historical borrowability is unverifiable from free sources."
    },
    {
        "id": "T101",
        "test_number": 101,
        "title": "News sentiment on GDELT (market-level tone, SPY, trailing-60 AvgTone rank, 3-day hold, 2015\u20132026)",
        "family": "informational",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 2/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "informational",
            "news",
            "gdelt",
            "sentiment"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": 0.0074,
            "max_drawdown_pct": -3.25,
            "return_pct": -0.83,
            "sharpe": null,
            "t_stat": -0.21,
            "trades": 496,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/news_gdelt_test101/results/report.md",
            "numbers_json": "arsenal/news_gdelt_test101/results/numbers.json",
            "script_py": "arsenal/news_gdelt_test101/engine.py",
            "design_md": "arsenal/design/news_gdelt_test101_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/news_gdelt_test101/results/report.md",
            "arsenal/news_gdelt_test101/results/trades.csv",
            "arsenal/news_gdelt_test101/results/signal_log.csv",
            "arsenal/news_gdelt_test101/daily_tone.csv",
            "arsenal/news_gdelt_test101/fetch_log.csv"
        ],
        "notes": "Aggregate news tone (GDELT GKG mean AvgTone, 13:00 UTC batch, trailing-60 rank, 3-day hold, SPY only): -0.83%, t = -0.21, 496 OOS trades, DD -3.25%, blocks 3/9, HHI 0.0074, month breadth 112. Placebo CLEAN (median -2.27%, t >= 2.0 in 0.0% of perms) \u2014 the NULL is licensed. Per-ticker attribution was shown not determinable pre-signal (GKG organisation fields incidental), so the design re-scoped to market-level tone pre-signal. Long 260 (+$374.78) vs short 236 (-$458.03) \u2014 balanced by construction; the long-bias channel that voided #86 is absent. Beats-random fails (seed-42 -0.37%; 5-seed median -1.46%). F = 0. Power: realised sigma 1.77% at n = 496 \u2192 detectable edge 0.223%/trade; a true 0.30% edge would have cleared t = 3.77. The GDELT leg closes; informational lens now 0-for-2 powered fails (#85, #101) with one void (#86). Gate tally note: c7 concentration is null \u2014 denominator guard binds (|pooled| $83.25 < $500), so the (b)/(c) shares are artefacts, reported not read; tally 2/9 from the nine checks (c5, c6 true)."
    },
    {
        "id": "T102",
        "test_number": 102,
        "title": "Supervised ML on cross-sectional fundamental + price features, stocks at breadth (GBM ranker, monthly, 2015\u20132026)",
        "family": "fundamental",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 4/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "fundamental",
            "machine_learning",
            "cross_sectional",
            "stocks"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 154.08,
            "hhi": 0.0006,
            "max_drawdown_pct": -15.75,
            "return_pct": 2.93,
            "sharpe": null,
            "t_stat": -0.01,
            "trades": 7084,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/ml_fundamentals_test102/results/report.md",
            "numbers_json": "arsenal/ml_fundamentals_test102/results/numbers.json",
            "script_py": "arsenal/ml_fundamentals_test102/scripts/run_test102.py",
            "design_md": "arsenal/design/ml_fundamentals_test102_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/ml_fundamentals_test102/results/report.md",
            "arsenal/ml_fundamentals_test102/results/trades_pooled.csv",
            "arsenal/ml_fundamentals_test102/results/trades_a1_seed42.csv",
            "arsenal/ml_fundamentals_test102/results/trades_a2.csv",
            "arsenal/ml_fundamentals_test102/results/equity_curve.csv",
            "arsenal/ml_fundamentals_test102/results/placebo.csv"
        ],
        "notes": "Supervised ML (GBM) on point-in-time fundamentals + price features, monthly cross-sectional ranker, long top decile / short bottom decile, 142 OOS months Jan 2015\u2013Oct 2026: +2.93% (+$601.13), t = -0.01, 7,084 trades, DD -15.75%, blocks 4/9, HHI 0.0006, month-close 52.53% / quarter-close 56.58%. Placebo CLEAN (median -7.14%, t >= 2.0 in 0.0%) \u2014 the NULL is licensed. A1 (deciding check): random twin seed-42 +1.70%, 5-seed median -15.79% \u2014 nearly as good as the real model. A2 (hand-built quality-only ROE sort): +39.04%, t = 1.84, gate 6/9 \u2014 the hand rule beats the GBM decisively; ML adds nothing over hand-built quality. Per-leg: long top decile +273.93% (t 6.08) vs short bottom decile -82.63% (t -5.95) \u2014 ranking works long-only, the short leg gives it all back. F = 0. Power: NULL rules out >= ~0.38%/trade. Turnover 2.01/mo \u2014 rankings unstable month-to-month. The supervised-ML-on-fundamentals lens closes as run. Valuation family never tested (shares cut under D-4). Episode share 154.08% is a denominator artefact of the near-zero pooled total, diagnostic only."
    },
    {
        "id": "T104",
        "test_number": 104,
        "title": "Valuation via per-share features, stocks at breadth (GBM ranker, monthly, 2015\u20132026)",
        "family": "fundamental",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 7/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "fundamental",
            "machine_learning",
            "cross_sectional",
            "stocks",
            "valuation"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": null,
            "hhi": 0.0003,
            "max_drawdown_pct": -6.94,
            "return_pct": 2.4,
            "sharpe": null,
            "t_stat": 0.21,
            "trades": 11662,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/valuation_pershare_test104/results/report.md",
            "numbers_json": "arsenal/valuation_pershare_test104/results/numbers.json",
            "script_py": "arsenal/valuation_pershare_test104/scripts/run_test104.py",
            "design_md": "arsenal/design/valuation_pershare_test104_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/valuation_pershare_test104/results/report.md",
            "arsenal/valuation_pershare_test104/results/trades_pooled.csv",
            "arsenal/valuation_pershare_test104/results/trades_a1_seed42.csv",
            "arsenal/valuation_pershare_test104/results/trades_a2.csv",
            "arsenal/valuation_pershare_test104/results/equity_curve.csv",
            "arsenal/valuation_pershare_test104/results/placebo.csv"
        ],
        "notes": "Valuation via per-share features only (earnings yield from TTM diluted EPS / price, EPS growth, EY change; no shares anywhere per the D-4 ban; dividend yield cut pre-freeze at 49.76% coverage), GBM ranker identical to #102, monthly cross-sectional, 142 OOS months Jan 2015\u2013Oct 2026: +2.40% (+$327.80), t = 0.21, 11,662 trades, DD -6.94%, blocks 5/9, HHI 0.0003, concentration not read (denominator guard binds: |pooled| $327.80 < $500). Placebo CLEAN (median -6.25%, t >= 2.0 in 0.5%) \u2014 the NULL is licensed. A1 (deciding check): seed-42 -12.19%, 5-seed median -1.21% \u2014 but seeds 7 (+9.69%) and 555 (+13.51%) beat the model outright. A2 (hand-built V1 earnings-yield sort): +21.45%, t = 1.42, gate 7/9 \u2014 the hand rule beats the GBM decisively; ML adds nothing over hand-built value, second time. Per-leg: long +225.39% (t 7.27) vs short -79.07% (t -6.93) \u2014 dollar-neutral zeroes the book again. F = 0 (V4 vacuous: check 7 not read in base either). Power: NULL rules out >= ~0.27%/trade. Turnover 2.01/mo. The valuation family closes as run; ML-on-fundamentals now 0-for-2."
    },
    {
        "id": "T105",
        "test_number": 105,
        "title": "Insider purchases: Form 4 code-P buys by officers/directors, 90-trading-day hold, 2015\u20132026",
        "family": "insider",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 7/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-03",
        "root": "projects/ai-trading",
        "topics": [
            "insider",
            "form-4",
            "officers",
            "directors",
            "stocks"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 24.14,
            "hhi": 0.0088,
            "max_drawdown_pct": -28.07,
            "return_pct": 114.64,
            "sharpe": null,
            "t_stat": 3.62,
            "trades": 326,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/insider_purchases_test105/results/report.md",
            "numbers_json": "arsenal/insider_purchases_test105/results/numbers.json",
            "script_py": "arsenal/insider_purchases_test105/scripts/run_test105.py",
            "design_md": "arsenal/design/insider_purchases_test105_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/insider_purchases_test105/results/report.md",
            "arsenal/insider_purchases_test105/results/trades_pooled.csv",
            "arsenal/insider_purchases_test105/results/trades_a1_seed42.csv",
            "arsenal/insider_purchases_test105/results/trades_a2.csv",
            "arsenal/insider_purchases_test105/results/equity_curve.csv",
            "arsenal/insider_purchases_test105/results/placebo.csv"
        ],
        "notes": "Insider purchases (Form 4 code-P, officers/directors only; staleness cap 10 calendar days; $10,000 dollar floor; entry at close of filing date + 1 trading day; 90-trading-day hold; $1,000/position; max 10 concurrent), 142 OOS months Jan 2015\u2013Oct 2026: pooled +114.64% (+$11,464.28), mean net +3.52%/trade, t = 3.62, 326 trades, DD -28.07%, blocks 7/9, HHI 0.0088, month/quarter close 12.85% (Jul 2020), episode 24.14% (guard does not bind). Gate 7/9 (fails benchmark, non-binding vs EW B&H +157.25%, and DD, binding). Placebo VOIDS on V-2 (median +112.22% = 98% of real) and V-3 (t >= 2.0 in 95.0% of 200 perms); no gate pass to void at 7/9, so FAIL NULL stands per the #106/#111 precedent. A1 (deciding check): seed-42 +67.93% (5/9), 5-seed median +128.72% \u2014 4 of 5 random-name seeds beat the real signal. A2 date-shuffle: +125.60%, t = 3.39, 7/9 \u2014 neither the insider's identity nor the timing matters. F = 0. Power: NULL rules out >= ~2.72%/trade. Monthly-portfolio t = 1.97 (position-level significance only, per the design). D-1 pre-signal deviation (Stage D, before any signal): a timezone-suffixed transaction date (\"2012-10-11-04:00\") crashed the build; the parser now normalises it to the ISO date and 40 rows of 1,347,127 (0.003%) were excluded as missing data under frozen \u00a73 rule 8; no frozen rule changed. The 10-concurrent cap is the binding constraint (3,898 cap-skips; ~27 trades/year), so the test effectively samples ~10 positions at a time, earliest-filing first. No second-window validation (fail, not a pass). No contributor-bar case. The insider/Form 4 family closes as run."
    },
    {
        "id": "T106",
        "test_number": 106,
        "title": "Mechanical chart patterns (H&S, inverse H&S, double top/bottom), stocks at breadth (2015\u20132026)",
        "family": "technical",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 4/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "technical",
            "chart_patterns",
            "stocks",
            "breadth"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 18.92,
            "hhi": 0.0019,
            "max_drawdown_pct": -86.72,
            "return_pct": -70.61,
            "sharpe": null,
            "t_stat": -1.8,
            "trades": 1988,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/chart_patterns_test106/results/report.md",
            "numbers_json": "arsenal/chart_patterns_test106/results/numbers.json",
            "script_py": "arsenal/chart_patterns_test106/scripts/run_test106.py",
            "design_md": "arsenal/design/chart_patterns_test106_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/chart_patterns_test106/results/report.md",
            "arsenal/chart_patterns_test106/results/trades_pooled.csv",
            "arsenal/chart_patterns_test106/results/trades_a1_seed42.csv",
            "arsenal/chart_patterns_test106/results/equity_curve.csv",
            "arsenal/chart_patterns_test106/results/placebo.csv",
            "arsenal/chart_patterns_test106/results/completions.csv"
        ],
        "notes": "Mechanical chart patterns defined from Edwards & Magee / Murphy with stated tolerance bands (H&S short, inverse H&S long, double top short, double bottom long; triangles cut pre-signal, no textbook-fixed tolerance band; no volume conditions), completion = close beyond neckline/valley, entry open t+1, fixed 20-day hold, $1,000/position, max 10 concurrent, S&P 500 universe per completion date, 2015\u20132026: -70.61% (-$7,060.62), t = -1.80, 1,988 trades, DD -86.72%, blocks 4/9, HHI 0.0019, month/quarter close 14.88% / 19.00%, episode 18.92% (diagnostic, guard does not bind), month breadth 195. Placebo CLEAN (median -4.56%, t >= 2.0 in 0.0%) \u2014 the NULL is licensed. A1 (deciding check): seed-42 -78.69% (check 2 passes), but 5-seed median -5.69% with seeds spanning -78.69% to +70.70%. Per-pattern: HS 2/9 (-8.06%, t -0.97, 92 trades); IHS 7/9 (+6.70%, t 0.63, 137; fails concentration, one month 84.6%); DT 3/9 (-125.98%, t -4.69, 897); DB 7/9 (+56.74%, t 2.27, 862; fails its own random twin +90.25% and DD -15.92%). Long leg +63.44% (t 2.34) vs random long +172.88% \u2014 drift, not timing. Short leg -134.04% (t -4.76) \u2014 shorting textbook reversals into a 17-year bull market loses systematically. F = 0. Power: NULL rules out >= ~0.55%/trade (design stated 0.5%, not 0.30%). 13,995 completions (HS 786, IHS 855, DT 6,493, DB 5,861) -> 10,366 candidates -> 1,988 traded (slot skips 8,372). The chart-pattern lens closes as run; the last untested TA family is now closed."
    },
    {
        "id": "T108",
        "test_number": 108,
        "title": "Buyback announcements (rule-based classifier on 8-K + EX-99.1), S&P 500, 20-day hold (2015\u20132026)",
        "family": "text",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 8/9",
        "verdict": "VOID \u2014 placebo",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "text",
            "buyback",
            "announcements",
            "stocks"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 19.39,
            "hhi": 0.0091,
            "max_drawdown_pct": -3.24,
            "return_pct": 9.22,
            "sharpe": null,
            "t_stat": 2.89,
            "trades": 367,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/buyback_announcements_test108/results/report.md",
            "numbers_json": "arsenal/buyback_announcements_test108/results/numbers.json",
            "script_py": "arsenal/buyback_announcements_test108/scripts/stage_e_engine.py",
            "design_md": "arsenal/design/buyback_announcements_test108_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/buyback_announcements_test108/results/report.md",
            "arsenal/buyback_announcements_test108/results/trades_pooled.csv",
            "arsenal/buyback_announcements_test108/results/trades_a1_seed42.csv",
            "arsenal/buyback_announcements_test108/results/trades_a2.csv",
            "arsenal/buyback_announcements_test108/results/equity_curve.csv",
            "arsenal/buyback_announcements_test108/results/placebo.csv"
        ],
        "notes": "Buyback announcements via rule-based classifier on 8-K body + EX-99.1 text (NEW = initiations + increases pooled), entry close of first trading day after filing, 20-day hold, $200/position, max 50 concurrent, $10k, 0.05% at exit, OOS Jan 2015\u2013Oct 2026, Item 2.02 filings excluded entirely (\\u00a74), $10M floor, stale dedupe S1+S2: gate 8/9, all 8 binding checks pass, only the non-binding benchmark check fails (vs EW B&H +157.25%). Pooled +9.22% (+$922.34), t = 2.89, 367 trades, DD -3.24%, blocks 7/9, HHI 0.0091, month/quarter close 16.46% / 21.87%, episode 19.39% (2020-04-02, guard does not bind). Placebo VOIDS on all three triggers (median +9.39% > true +9.22%; median >= 50% of true; t >= 2.0 in 76.5% of 200 perms) \u2014 the sixth gate pass voided by its own placebo (#86, #90, #92, #93, #95, now #108). A1 (deciding check): seed-42 +8.74% (check 2 passes by 0.48pp only), 5-seed median +8.74%, every random-date seed positive with t >= 2.17 \u2014 timing carries almost nothing. Name-shuffle median +11.79% beats the signal outright \u2014 selection carries nothing either. F = 1 (only V1 0.30% cost stress flips, check 2). Classifier validation: round 1 BLOCKED at design (precision 77.3% < 80% bar); D-3 revision (structure-aware splitter, verb-noun proximity 25 words, scoped disqualifiers) then round 2 on a fresh seed-99 sample PASSED (precision 15/18 = 83.3%, recall 15/18 = 83.3%). Phase 1 funnel: 33,550 classified filings, NEW 11,839 -> earnings exclusion -7,502 (63.4% of NEW, \\u00a74 load-bearing) -> floor -869 -> dedupe -265 -> 3,203 -> no CIK -2,337 -> not-member -220 -> no-entry-price -127 -> 370 usable OOS events, PIT violations 0. Stage D interrupted twice by external runtime restarts and resumed cleanly from per-filing checkpoints. The buyback-announcements lens closes as run; a future variant would need a different mechanism, not a different classifier threshold."
    },
    {
        "id": "T110",
        "test_number": 110,
        "title": "On-chain crypto: activity momentum (A) + MVRV mean-reversion (B) + exchange flows (C, diagnostic), 12 assets, 2015\u20132026",
        "family": "crypto",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 1/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "crypto",
            "onchain",
            "momentum",
            "mvrv",
            "flows"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 33.8,
            "hhi": 0.0018,
            "max_drawdown_pct": -370.89,
            "return_pct": -381.8,
            "sharpe": null,
            "t_stat": -2.37,
            "trades": 3303,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/onchain_crypto_test110/results/report.md",
            "numbers_json": "arsenal/onchain_crypto_test110/results/numbers.json",
            "script_py": "arsenal/onchain_crypto_test110/scripts/run_test110.py",
            "design_md": "arsenal/design/onchain_crypto_test110_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/onchain_crypto_test110/results/report.md",
            "arsenal/onchain_crypto_test110/results/trades_pooled.csv",
            "arsenal/onchain_crypto_test110/results/trades_legA.csv",
            "arsenal/onchain_crypto_test110/results/trades_legB.csv",
            "arsenal/onchain_crypto_test110/results/trades_legC.csv",
            "arsenal/onchain_crypto_test110/results/equity_curve.csv",
            "arsenal/onchain_crypto_test110/results/placebo.csv"
        ],
        "notes": "On-chain crypto (CoinMetrics Community API, free, no key): legs A+B pooled, leg C diagnostic-only and excluded from the book and the verdict (restatement handling pre-registered in design \\u00a70). Leg A activity momentum (AdrActCnt/TxCnt growth, cross-sectional): -32.12%, t -0.24, 2,826 trades \u2014 flat. Leg B MVRV mean-reversion (CapMVRVCur z-score): -349.67%, t -2.75, 477 trades \u2014 significantly negative, the killer. Leg C exchange flows (FlowIn-FlowOut, BTC+ETH only): -13.72%, t -0.52, 379 trades, diagnostic. Pooled (A+B): -381.80% (-$38,179.51), mean net -1.12%/trade, t -2.37, CI [-2.06%, -0.23%], DD -370.89%, final equity -$28,179.51 \u2014 the book goes negative; gate 1/9 (only trade count passes), blocks 3/9, HHI 0.0018, month/quarter close 35.22% / 36.08%, episode 33.80% (2021-04-13, -$12,905.96; guard does not bind). Costs 0.10% per Ruler v2 \\u00a71 (crypto-spot rate; the brief said 0.05%, the ruler governs; V2 half-cost still fails at -358.22%). A1 (deciding check): seed-42 -358.60%, 5-seed median -380.76% \u2014 the real book loses to random. Placebo CLEAN (median -415.59%, t >= 2.0 in 0.0%) \u2014 the NULL is licensed. F = 0. EW buy-and-hold of the 12-asset universe +1,053,935% (BTC alone 244x). Per direction (pooled): longs +$37,532 (+1.63%/trade, 1,667 trades) vs shorts -$75,711 (-3.92%/trade, 1,636 trades) \u2014 unclaimed, same-window post-hoc like #102/#104. Worst trade: short DOGE Jan 2021, -$5,851 (-585% on $1,000). S1 NOT COMPUTABLE per the frozen fallback (repo charts exist but the local checkout carries no data files; cloned content failed an execution-risk check \u2014 loading its CSVs into a comparison script is prohibited without authorization; corroboration from plain viewing of SOURCES.md: BTC netflow differed from its PIT twin on 30/30 days, mean 232%, max 1,150%, one sign flip). S2: revised-history period -18.26% (361 trades) vs as-published +4.54% (18 trades, too thin). Engine bug fixed pre-verdict (leg C skipped before Oct 2017 by a stray continue; full run repeated; A0 pooled numbers byte-identical; leg C 288 -> 379 trades). Power: realised \\u03c3 27.21% means the NULL rules out >= ~1.3%/trade, not 0.30%. The on-chain crypto lens closes as run \u2014 the first new-data lens of the ground-zero redesign."
    },
    {
        "id": "T111",
        "test_number": 111,
        "title": "Fed liquidity as risk-asset timing (weekly change in net liquidity -> SPY, 1-week hold, 2003\u20132026)",
        "family": "macro",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 7/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "macro",
            "liquidity",
            "fed",
            "spy"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 7.81,
            "hhi": 0.0052,
            "max_drawdown_pct": -41.56,
            "return_pct": 169.17,
            "sharpe": null,
            "t_stat": 2.64,
            "trades": 673,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/fed_liquidity_test111/results/report.md",
            "numbers_json": "arsenal/fed_liquidity_test111/results/numbers.json",
            "script_py": "arsenal/fed_liquidity_test111/scripts/run_test111.py",
            "design_md": "arsenal/design/fed_liquidity_test111_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/fed_liquidity_test111/results/report.md",
            "arsenal/fed_liquidity_test111/results/trades_pooled.csv",
            "arsenal/fed_liquidity_test111/results/equity_curve.csv",
            "arsenal/fed_liquidity_test111/results/placebo.csv"
        ],
        "notes": "Fed liquidity as risk-asset timing: weekly change in net liquidity NL = WALCL - WTREGEN - RRPONTSYD (FRED CSVs, no key), long SPY if dNL > 0, flat otherwise, 1-week holds, entry Monday after the Friday release, $10k, 0.05% per trade, OOS Feb 2003\u2013Nov 2026, 1,241 signal weeks, 673 long weeks (54.2%): gate 7/9 (7/8 binding \u2014 fails DD only, -41.56% vs 15% bar; non-binding benchmark check also fails vs SPY B&H +765.76%). Pooled +169.17% (+$16,916.68), t = 2.64, blocks 8/9, HHI 0.0052, month/quarter close 18.28% / 16.39%, episode 7.81% (guard does not bind; no two trades ever overlap). A1 (deciding check): seed-42 +$5,936.72, 5-seed median +$8,420.03 \u2014 real beats every random twin. Placebo VOIDS on V-2 (median $9,822.89 = 58.1% of true) and V-3 (t >= 2.0 in 31.0% of 200 perms); no gate pass to void at 7/9, so FAIL NULL stands per the #106 precedent (placebo median cross-check: stored $9,822.89 is the upper median of the 200 perms; standard median $9,786.22; V-2 fires either way). F = 0. Power: NULL rules out >= ~0.27%/trade. D-0 code fix (pre-verdict): 8 pre-joint-availability weeks with RRP imputed 0 removed; first run discarded, single counted run post-fix. Interpretation: the mechanism is backwards in crises \u2014 net liquidity expands as the Fed's response to stress, so the rule is long into falling markets (2008: long 32/53 weeks, -$4,306.78; the -41.56% drawdown is the 2007\u20132008 crash ridden long); the 2022 mirror proves it the other way (QT made dNL negative, flat 28/52 weeks, +$1,638.44 while SPY fell). The +169% is mostly drift: random weekly timing banks 58% of it. The Fed-liquidity lens closes as run (pioneer ideation entry 4, 0-for-1 powered NULL); a TGA-only variant, longer hold, or different asset would be a different test, not a rescue."
    },
    {
        "id": "T112",
        "test_number": 112,
        "title": "Crowded shorts: FINRA short-interest DTC top decile + \u22655% SI decline \u2192 long, 20-day hold, 2018\u20132026",
        "family": "shorts",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 7/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "short-interest",
            "squeeze",
            "finra",
            "dtc"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 23.37,
            "hhi": 0.0024,
            "max_drawdown_pct": -25.56,
            "return_pct": 70.07,
            "sharpe": null,
            "t_stat": 3.32,
            "trades": 1586,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/crowded_shorts_test112/results/report.md",
            "numbers_json": "arsenal/crowded_shorts_test112/results/numbers.json",
            "script_py": "arsenal/crowded_shorts_test112/scripts/engine.py",
            "design_md": "arsenal/design/crowded_shorts_test112_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/crowded_shorts_test112/results/report.md",
            "arsenal/crowded_shorts_test112/results/trades_pooled.csv",
            "arsenal/crowded_shorts_test112/results/placebo.csv",
            "arsenal/crowded_shorts_test112/results/equity_curve.csv",
            "arsenal/crowded_shorts_test112/results/formations.csv"
        ],
        "notes": "Crowded shorts / short-interest covering (FINRA bi-monthly SI, DTC top decile + >=5% SI decline -> long, 20-day hold, $500/trade, $10k book, 0.05% costs, OOS 2018-01-01..2026-10-30, 212 settlements, 211 with eligible). Pooled +70.07% (+$7,006.81), mean net +0.884%/trade, t = 3.32, CI [+0.358%, +1.396%], DD -25.56% (peak convention, binding; book-based -31.51%), final equity $17,006.81. Gate 7/9 (passes return, beats-random, avg gross +0.934%, trade count, concentration, blocks 6/9, t; fails DD and the non-binding benchmark, EW B&H +103.14%). Concentration: HHI 0.00236, month-close 22.49% (2020-03), quarter-close 29.37% (2020Q1), episode 23.37% (2020-03-11, -$1,637.31 \\u2014 trades open on one date, the ruler's definition), guard does not bind. A1: seed-42 +$6,120.91, 5-seed median +$6,120.91 (range +$5,315 to +$9,684) \\u2014 random names with the same trigger earn +53\\u201397%, the rank adds nothing over the trigger. Placebo fires V-2 (median +66.29% = 94.6% of real) and V-3 (t >= 2.0 in 92.5% of 200 perms). Verdict FAIL NULL per design D-3 (amended BEFORE any run: VOID requires all 8 binding checks to pass AND a placebo trigger; at 7/9 there is no pass to void) \\u2014 the placebo void is recorded and is the decisive evidence against the rank. F = 0 (all six variations fail on the same DD check). \\u00a78 item 8 daily short-volume diagnostic: 20 trigger dates, 145/145 tickers, post-publication short-volume ratio 57.85% vs trailing 55.29% (+1.31pp) \\u2014 short volume does not fall after publication, so the covering interpretation is not supported by flow. D-5 data defect fixed pre-run (SI panel silently dropped ~11,600 rows from four 2018 files \\u2014 unterminated quote in the 'ELEMENTS \"Dogs of the Dow\"' name row; parser fixed to QUOTE_NONE, panel rebuilt to 4,023,934 rows, Stage D items 3/4 re-verified unchanged). Post-run V6 fragility bug fixed (first full run reported F = 1 from a check-2-only comparison; fixed to the frozen \\u00a74 definition, re-ran, reproduced run 1 exactly except F: 1 -> 0; first re-run attempt killed by an unexplained SIGTERM at 264 s, relaunched detached, completed 398 s). Decline-trigger-alone variant named in \\u00a76/D-3 as a separate future test, NOT run here and NOT dispatched at landing \\u2014 the trigger's return is already measured by A1 (median +$6,121), so a standalone trigger test would re-measure it, and the DD failure would likely carry over. The crowded-shorts lens closes as run (pioneer ideation entry 5)."
    },
    {
        "id": "T113",
        "test_number": 113,
        "title": "GitHub dev activity (Santiment) \u2192 token returns: monthly cross-sectional growth ranker, long-only top decile, 2018\u20132026",
        "family": "crypto",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 5/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "crypto",
            "github",
            "dev-activity",
            "momentum"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 37.39,
            "hhi": 0.0311,
            "max_drawdown_pct": -25.72,
            "return_pct": 162.04,
            "sharpe": null,
            "t_stat": 1.99,
            "trades": 286,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/github_dev_activity_test113/results/report.md",
            "numbers_json": "arsenal/github_dev_activity_test113/results/numbers.json",
            "script_py": "arsenal/github_dev_activity_test113/scripts/run_test113.py",
            "design_md": "arsenal/design/github_dev_activity_test113_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/github_dev_activity_test113/results/report.md",
            "arsenal/github_dev_activity_test113/results/trades_pooled.csv",
            "arsenal/github_dev_activity_test113/results/placebo.csv",
            "arsenal/github_dev_activity_test113/results/a1.csv",
            "arsenal/github_dev_activity_test113/results/equity_curve.csv"
        ],
        "notes": "GitHub dev activity -> token returns (Santiment GraphQL dev_activity + dev_activity_contributors_count, keyless; prices CoinMetrics PriceUSD). Route change D-1 (pre-signal, frozen in design \\u00a70): the brief's local-git-clone route was unusable \\u2014 a live clone test succeeded technically but the cloned content failed an execution-risk check and was removed unprocessed; same hypothesis, different pipe (Santiment's proprietary aggregation of public GitHub events; filter not public, disclosed limitation, mitigated by the 90-day growth-ratio signal and frozen anchors). D-2 prices CoinMetrics (CoinGecko market_chart?days=max is 401 keyless); D-3 ranking by Santiment marketcap_usd (CoinMetrics market cap null for several mid-caps on the free tier); D-4 costs 0.10% per the ruler's crypto rate (brief's 0.05% is V2). Monthly cross-sectional growth ranker, long-only top decile, 106 months, 0 skipped, 13 trade skips (MKR/EOS series ends). Pooled +162.04% (+$16,204.34), mean net +5.67%/trade, t = 1.99 (misses 2.0 by 0.007), DD -25.72%, HHI 0.0311, month/quarter close 32.88% / 38.13%, episode 37.39% (2021-04-01, +$6,059; guard does not bind), blocks 5/9, monthly t 1.82. Gate 5/9 (passes return, beats-random seed 42, avg gross, trade count, blocks; fails DD, concentration \\u2014 month 32.88% vs 25%, exceedance +7.88pp > 5pp so it fails regardless of anchor \\u2014 and t; benchmark non-binding, EW B&H +531.91%). A1: seed-42 +64.79%; 5-seed median +150.33% (seeds 123 +178.91% t 2.51 and 2024 +257.77% t 2.44 beat the real book outright) \\u2014 the ranking adds ~12pp over the random median, inside noise. Placebo fires V-2 (median +131.20% = 81% of real) and V-3 (t >= 2.0 in 43.5% of 200 perms) \\u2014 the +162% is universe drift, not timing: the universe itself rose 5.3x and 2021 carries 69% of the pooled total. F = 0 (V2 half-costs clears t at 2.01 but DD/concentration still fail \\u2014 no flip). Verdict label CONFIRMED at landing: FAIL NULL per the #106/#111 precedent \\u2014 design \\u00a76 said 'VOID if placebo voids, regardless of gate tally', but at 5/9 there is no pass to void; the placebo void is recorded and is the decisive evidence against the signal. Power: realised \\u03c3 56.9% means the NULL rules out >= ~9%/trade. Engine bugs fixed pre-verdict (DatetimeIndex misalignment, a shadowed loop variable overwriting the t-stat, a numpy bool in the gate dict; panel and signal rules untouched; smoke re-run clean, then one full run). The GitHub-dev-activity lens closes as run (pioneer ideation entry 3)."
    },
    {
        "id": "T115",
        "test_number": 115,
        "title": "Polymarket Fed odds \u2192 TLT: daily change in next-meeting 25bp-cut probability, long-only, 1-day hold, 2023\u20132026",
        "family": "macro",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2 2/9",
        "verdict": "FAIL \u2014 NULL",
        "verdict_formal": true,
        "date": "2026-12-01",
        "root": "projects/ai-trading",
        "topics": [
            "polymarket",
            "prediction-markets",
            "fed",
            "tlt",
            "rates"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 20.44,
            "hhi": 0.0133,
            "max_drawdown_pct": -23.24,
            "return_pct": -17.52,
            "sharpe": null,
            "t_stat": -1.25,
            "trades": 269,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/polymarket_odds_test115/results/report.md",
            "numbers_json": "arsenal/polymarket_odds_test115/results/numbers.json",
            "script_py": "arsenal/polymarket_odds_test115/scripts/run_test115.py",
            "design_md": "arsenal/design/polymarket_odds_test115_preregistration.md",
            "extra_jsons": []
        },
        "data_files": [
            "arsenal/polymarket_odds_test115/results/report.md",
            "arsenal/polymarket_odds_test115/results/trades_pooled.csv",
            "arsenal/polymarket_odds_test115/results/equity_curve.csv",
            "arsenal/polymarket_odds_test115/results/placebo.csv"
        ],
        "notes": "Polymarket Fed odds -> TLT timing (daily change in the next meeting's implied 25bp-cut probability, long TLT if dP25 > 0, flat otherwise, 1-day holds, $10k, 0.05% round-trip, long-only). 29 Fed meetings chained (Mar 2023\u2013Jan 2027), 2,765 daily odds points (223 CLOB calls, 0 errors), TLT 982 bars (2023-01-03 \u2192 2026-12-01); window realised end Dec 1, 2026 (last TLT bar). Pooled -17.52% (-$1,751.82), mean net -0.065%/trade, t = -1.25, CI [-0.167%, +0.039%], DD -23.24%, final equity $8,248.18. Gate 2/9 (corrected in generator v28 from the stored 1/8 binding: only trade count passes among binding checks; check 3 passes but is NON-BINDING (strategy -17.52% vs TLT B&H -24.15% by being flat 66% of days in a bond bear market, not timing; random timing also beats B&H) \\u2014 the stored numbers.json gate_score '1/8 binding' counts binding passes only; the nine-row count is 2/9 (checks 3 and 5). Fails return, beats-random, avg gross (-0.015% < 0.05%), DD, concentration, blocks (2/9), t. Concentration: HHI 0.0133 passes (gross-dollar winners per the engine, not net-dollar), month-close 42.46% (Oct 2024, -$743.83), quarter-close 47.50%, episode 20.44%, guard does not bind. A1: seed-42 -$1,109.06, 5-seed median -$1,126.99 \\u2014 the real signal LOSES to random timing. Placebo CLEAN (median -$1,755.76, t >= 2.0 in 0.0%) \\u2014 the NULL is licensed; placebo median uses the upper-median convention (standard median -$1,775.20, ~$19 difference, no effect). F = 0. Power: realised \\u03c3 0.854% at n = 269 (33.8% long fraction) \\u2192 NULL rules out >= ~0.15%/trade; the realised n clears the Stage-0 power gate (>= 150). Per-year: 2023 +$467, 2024 -$1,521, 2025 +$39, 2026 -$737; worst meeting Nov 2024 -$877.62 (50% of |pooled|) \\u2014 post-election fiscal repricing, a driver the cut-odds signal cannot see. D-0 pre-run code fix (engine crashed on min() over the empty Mar 2023 points dict; fixed to skip empty markets; design unchanged; single counted run post-fix). The Polymarket-odds lens closes as run (pioneer ideation entry 2, Fed leg; the election and CPI legs were considered at design time and not run)."
    },
    {
        "id": "CTRL-B",
        "test_number": null,
        "title": "Positive Control — Variant B: MOP 12-month trend, Yahoo front-month futures, 2010–2026",
        "family": "trend",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2",
        "verdict": "FAIL — NULL, §5.3 reading VOID (control calibrates nothing about the gate)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "breadth",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 2397.2,
            "hhi": 0.009,
            "max_drawdown_pct": -30.11,
            "return_pct": 1.04,
            "sharpe": null,
            "t_stat": 0.0068,
            "trades": 704,
            "variants": null
        },
        "paths": {
            "report_md": "arsenal/control_b/results/control_b.md",
            "numbers_json": "arsenal/control_b/results/control_b.json",
            "script_py": "arsenal/control_b/run_control_b.py",
            "design_md": "arsenal/design/positive_control.md",
            "extra_jsons": [
                "arsenal/control_b/results/aqr_tsmom_monthly.csv"
            ]
        },
        "data_files": [
            "arsenal/control_b/data_verification_log.md",
            "arsenal/control_b/results/control_b_trades_B.csv"
        ],
        "notes": "Control B calibrates nothing about the gate (VOID on t and on the timing placebo: real +1.04% vs shuffle median +10.81%). 25/26 markets qualified. AQR TSMOM verified alongside: 1985–2009 +5,402.77% Sharpe 1.41; 2010–2026 +105.92% Sharpe 0.40."
    },
    {
        "id": "CTRL-A",
        "test_number": null,
        "title": "Positive Control — Variant A: MOP 12-month trend, trendfollowing 1.4.0 back-adjusted futures, 1985–2009",
        "family": "trend",
        "protocol": "Protocol W + Ruler v2",
        "gate": "Ruler v2",
        "verdict": "FAIL — NULL per variant: A1-Hurst FAIL 5/9, §5.3 VOID; A2-Hurst FAIL 8/9, §5.3 miscalibration-review row (literal C10 alone)",
        "verdict_formal": true,
        "date": "2026-11-29",
        "root": "projects/ai-trading",
        "topics": [
            "trend",
            "breadth",
            "concentration"
        ],
        "status": "completed",
        "cross_ref": null,
        "headline": {
            "episode_share": 30.8,
            "hhi": 0.0059,
            "max_drawdown_pct": -8.46,
            "return_pct": 172.29,
            "sharpe": null,
            "t_stat": 6.2743,
            "trades": 1170,
            "variants": {
                "A1-Hurst": {
                    "max_drawdown_pct": -67.48,
                    "return_pct": -38.11,
                    "t_stat": -1.9462,
                    "trades": 11146
                },
                "A2-Hurst": {
                    "max_drawdown_pct": -8.46,
                    "return_pct": 172.29,
                    "t_stat": 6.2743,
                    "trades": 1170
                }
            }
        },
        "paths": {
            "report_md": "arsenal/control_a/results/control_a.md",
            "numbers_json": "arsenal/control_a/results/control_a.json",
            "script_py": "arsenal/control_a/run_control_a.py",
            "design_md": "arsenal/design/positive_control.md",
            "extra_jsons": [
                "arsenal/control_a/data/data_verification.json"
            ]
        },
        "data_files": [
            "arsenal/control_a/data/data_verification_log.md",
            "arsenal/control_a/results/control_a_trades_A1-Hurst.csv",
            "arsenal/control_a/results/control_a_trades_A2-Hurst.csv"
        ],
        "notes": "A1-Hurst (verbatim MOP, 1-month holds) FAIL 5/9 NULL, §5.3 VOID — does not reproduce the premium under period-correct Hurst costs (−38.11%); its flat-0.05% sensitivity line PASSES 9/9 (+170.80%, t 6.71), so the monthly roll's cost is the mechanism. A2-Hurst (hold-until-flip) FAIL 8/9 NULL, §5.3 miscalibration-review row — only literal C10 fails (episode 0.3080); (b)/(c) pass against the block-shuffle anchor; licenses a ruler review of C10 (user's decision), not a re-score. Gross cap enforced in code for A (B stated it but did not enforce it; B realised 508.08% gross)."
    }
]""")

FINDINGS = json.loads(r"""[
    {
        "id": "F-01",
        "source": {
            "file": "arsenal/tailored/argus/argus_full.md",
            "section": "ARGUS decomposition (F-mistiming); also ARSENAL.md, Test #70 section"
        },
        "statement": "Kelly is systematically wrong-footed on F \u2014 it turns F on in the months F loses and off in the months F wins. Trailing-126d-mean sizing turns ON after F has done well and OFF after badly, and F's return mean-reverts at monthly scale, so the allocator structurally buys after strength and sells after weakness on a signal where that is backwards. The same failure will hit ANY mean-reverting sleeve sized off its own trailing performance.",
        "status": "standing",
        "tests": [
            "T070"
        ],
        "title": "Performance-based sizing mistimes mean-reverting sleeves"
    },
    {
        "id": "F-02",
        "source": {
            "file": "arsenal/tailored/argus/argus_full.md",
            "section": "V sleeve: the only taken trade 'was the ONLY one taken in A0, and it is a warm-up trade'; mechanism in arsenal/design/tailored_algo.md"
        },
        "statement": "V's Kelly fraction went to zero off a trailing-126d mean built from a single warm-up trade \u2014 the only V trade ever taken. Shrinkage (0.677) scales the estimate but adds no information. A per-sleeve history bar must scale with trade frequency: a monthly sleeve needs far longer than 126 days to estimate from.",
        "status": "standing",
        "tests": [
            "T070"
        ],
        "title": "A trailing-mean Kelly fraction estimated from too few trades is noise"
    },
    {
        "id": "F-03",
        "source": {
            "file": "ARSENAL.md",
            "section": "Test #87 section (C10 caveat); interpretation rule pre-committed in arsenal/design/positive_control.md \u00a75 (amended 2026-11-29: \u00a75.3 compound row, \u00a75.4 block-shuffle placebo)"
        },
        "statement": "A monthly-rebalanced, always-invested system with overlapping multi-month holds has its entire eventual P&L riding on positions open at the same time \u2014 by construction. Literal C10 (summing each open trade's full net P&L on the episode date) lands at 85-99% for this design class even when P&L is spread across months and quarters.",
        "status": "standing",
        "tests": [
            "T087",
            "T070"
        ],
        "title": "Episode share is structurally near-100% for always-invested multi-month-hold systems"
    },
    {
        "id": "F-04",
        "source": {
            "file": "ARSENAL.md",
            "section": "B hunt 12 (max-hold), B hunt 25 heading ('the cap costs return and barely dents concentration'), test #72 section"
        },
        "statement": "Concentration failure is structural to the selection. Neither a 20-day max-hold nor a 30% take-profit cap fixed it \u2014 the cap costs return and barely dents concentration \u2014 and removing the fear sleeve made top-5 concentration worse (73.94% vs 54.67%), because fear's many small trades were diluting the top-5 share. An exit rule cannot fix concentration that lives in selection.",
        "status": "standing",
        "tests": [
            "B-12",
            "B-23",
            "B-25"
        ],
        "title": "Concentration lives in selection, not holding period"
    },
    {
        "id": "F-05",
        "source": {
            "file": "ARSENAL.md",
            "section": "Ground-zero test 2 section ('lower-volatility way to go nowhere'); B hunt 5 section"
        },
        "statement": "Risk control alone is a lower-volatility way to go nowhere. The no-signal control (+4.69% pooled, 21t) and the defensive minimum-variance portfolio (Gate B 3/8, Sharpe 0.14) both confirm it: sizing, vol-targeting and drawdown rules shape risk, they do not manufacture return.",
        "status": "standing",
        "tests": [
            "GZ-02",
            "B-05"
        ],
        "title": "Risk control alone is not an edge"
    },
    {
        "id": "F-06",
        "source": {
            "file": "ARSENAL.md",
            "section": "Admitted weapons (withdrawals) + Round 14 section; critique assessment"
        },
        "statement": "This is the fifth lead killed the same way (HMM round 1\u21922, 4h mean reversion round 2\u21923, AMZN round 4\u21925, GBPUSD round 9\u219210, now NATGAS round 13\u219214). The 5-for-5 second-window 'sign flips' are better explained as small-sample noise than regime changes. A single-window admission is not paper-ready.",
        "status": "standing",
        "tests": [
            "R01-01",
            "R02-04",
            "R04-01",
            "R09-01",
            "R13-01",
            "R03-01",
            "R05-01",
            "R10-01",
            "R14-01"
        ],
        "title": "Second-window validation has killed all five single-window admissions"
    },
    {
        "id": "F-07",
        "source": {
            "file": "ARSENAL.md",
            "section": "Ground-zero test 4 v5 (test #71) section"
        },
        "statement": "Every tail-management variant makes pooled return worse: v2 +27.59% \u2192 v3 \u22123.90% \u2192 v4 \u221233.05% \u2192 v5 \u221232.96%. Hedging saved Mar-2020 but Apr-2020 flipped from v2's best trade to v5's worst; the loss cap traded one catastrophe for a steady bleed.",
        "status": "standing",
        "tests": [
            "GZ-04v2",
            "GZ-04v3",
            "GZ-04v4",
            "GZ-04v5"
        ],
        "title": "Tail-management variants make pooled return worse"
    },
    {
        "id": "F-08",
        "source": {
            "file": "ARSENAL.md",
            "section": "Test #87 section (carry leg); B hunt 27 (test #78) section"
        },
        "statement": "The premium exists, spot noise eats half of it, and the mean per-trade net cannot be separated from zero. At breadth the #78 finding reproduces: carry +$529.49, spot \u2212$264.51, net +$231.90 (87a).",
        "status": "standing",
        "tests": [
            "B-27",
            "T087"
        ],
        "title": "FX carry exists but spot noise eats it"
    },
    {
        "id": "F-09",
        "note": "Family membership follows the section's forward tests of buying after a fall (oversold bounce, loser reversal, deep-below-trend, oversold 4h); confirm the fourth member against the B hunt 17 section if it matters.",
        "source": {
            "file": "ARSENAL.md",
            "section": "B hunt 17 section"
        },
        "statement": "The round-12 qualifiers are now 0-for-3 and the 'price fell a lot' family is 0-for-4 as a tradeable portfolio on Framework B; all three qualifiers were falling-window artefacts of the same choppy May\u2013Aug 2024 window.",
        "status": "standing",
        "tests": [
            "B-02",
            "B-03",
            "B-16",
            "B-17"
        ],
        "title": "\"Price fell a lot\" family is 0-for-4 on Framework B"
    },
    {
        "id": "F-10",
        "source": {
            "file": "ARSENAL.md",
            "section": "Round 4 / Round 5 / B hunt 20 / Round 15 sections"
        },
        "statement": "Funding carry falsified as a working weapon, 0-for-3 structures: carry (threshold never fired at +50%; at +30% the collected funding barely covers one leg of costs), funding-flip forward test (a flip is a sign change of a tiny number \u2014 noise crossings), extreme fade (the crowd is usually right for another 24h).",
        "status": "standing",
        "tests": [
            "R04-02",
            "R05-02",
            "B-20",
            "R15-01"
        ],
        "title": "Funding carry is 0-for-3 structures"
    },
    {
        "id": "F-11",
        "source": {
            "file": "ARSENAL.md",
            "section": "Round 12 lesson"
        },
        "statement": "Selection, like universe size, holding period, direction, and signal family before it, is a framework choice that cannot create an edge where the underlying price moves carry none.",
        "status": "standing",
        "tests": [
            "R12-01"
        ],
        "title": "Selection cannot create an edge"
    },
    {
        "id": "F-12",
        "source": {
            "file": "ARSENAL.md",
            "section": "Positive Control — Variant B section (denominator note)"
        },
        "statement": "When pooled net is near zero, every ratio-based concentration measure explodes and becomes uninterpretable: Control B's pooled net was +$104, so its episode share read 2,397%, its largest month 2,076%, its largest asset class 1,121% — and the with/without window-end shares disagreed because the denominator changed (+$104 vs −$752), not the clustering. The ruler has no denominator guard; shares need one (e.g. against gross P&L or capital) before they can be read on a near-zero total.",
        "status": "standing",
        "tests": [
            "CTRL-B"
        ],
        "title": "Ratio-based concentration measures need a denominator guard"
    },
    {
        "id": "F-13",
        "source": {
            "file": "ARSENAL.md",
            "section": "Positive Control — Variant B section (window-end note)"
        },
        "statement": "When the edge is near zero, the pooled return's sign flips on the window-end convention: Control B is +1.04% with its 25 forced window-end closes (+$856.43) and −7.52% without them — check 1 passes only because of the final forced close. The window-end convention is a measurement choice with a verdict-sized effect on a flat strategy, and it must be reported both ways.",
        "status": "standing",
        "tests": [
            "CTRL-B"
        ],
        "title": "Window-end convention flips the sign of a near-zero pooled return"
    },
    {
        "id": "F-14",
        "source": {
            "file": "ARSENAL.md",
            "section": "Positive Control — Variant A section (cost note)"
        },
        "statement": "Cost basis is outcome-determinative for 1-month-hold constructions: Control A1 passes 9/9 at modern flat 0.05% costs (+170.80%, t 6.71) and fails 5/9 at period-correct Hurst costs (−38.11%, t −1.95). The mechanism is the monthly roll — 11,146 rolls at ~0.33% mean round-trip is about $13,416 of costs on $10k capital. A flat-cost pass on a 1985–2009 window is a counterfactual, not a verdict; the flat line is a cost diagnostic, and a 1-month-hold construction's verdict can be decided by the cost basis alone.",
        "status": "standing",
        "tests": [
            "CTRL-A"
        ],
        "title": "Cost basis decides 1-month-hold verdicts"
    },
    {
        "id": "F-15",
        "source": {
            "file": "ARSENAL.md",
            "section": "Positive Control — Variant A section (C10 note)"
        },
        "statement": "Literal C10 fires alone on the hold-until-flip archetype: Control A2 passes every gate check except literal C10 (episode 0.3080 on a single 44-trade cross-market episode, 2001-01-01) while its (b)/(c) shares sit below the block-shuffle anchor median — the archetype's own persistence produces more lumpiness than the real run — and the live SG Trend index is as lumpy or lumpier (month 0.1197, quarter 0.2741 vs A2's 0.1059/0.1291). A single-episode concentration check can fail a real, timed premium; that row licenses a ruler review of C10, not a re-score of any test. Caveat for the review: A2's largest asset-class share is Commodities 62.85% vs the 50% bar, so the P&L is commodity-carried even though all four classes are positive.",
        "status": "standing",
        "tests": [
            "CTRL-A"
        ],
        "title": "Literal C10 can fail a real timed premium alone"
    },
    {
        "id": "F-16",
        "source": {
            "file": "arsenal/design/ruler_c10_review.md",
            "section": "§2.3 The discriminator + §5 what-if"
        },
        "statement": "No threshold on literal C10 separates a real timed premium from genuine clustering: Control A2's episode share (0.3080) is LARGER than B-22's (0.2981), while B-22's month/quarter close shares (56.6%/68.3%) show real clustering and A2's (10.6%/12.9%) show spread closes — so any bar that passes A2 also passes B-22, and a bar raise would have flipped B-22 (whose only failing check was C10) to 9/9. The binding concentration check is therefore the month/quarter close shares (≤25%/≤40%, ex window-end forced closes) with the F-12 denominator guard and a marginal-exceedance adjudication (≤5pp over the bar within the guarded block-shuffle anchor does not fail); literal C10 stays a reported diagnostic only. Adopted 2026-11-29 (Ruler v2 revision, design/ruler_c10_review.md), future tests only — no past verdict changes, no re-scores; A2 still fails overall on the asset-class bar (62.85%), so the revision manufactures no pass.",
        "status": "standing",
        "tests": [
            "CTRL-A"
        ],
        "title": "Literal C10 cannot separate a real premium from real clustering"
    },
    {
        "id": "F-17",
        "source": {
            "file": "arsenal/test86/text_edge_86.md",
            "section": "placebo + stratified recognizability"
        },
        "statement": "First test to pass the gate 9/9 and be voided by its own placebo: the LLM leg's pooled OOS passes every binding check (+55.45%, t = 2.71) but the time-shuffle placebo banks +28.53% (51.5% of true, bar 50%) and reaches t >= 2.0 in 27.0% of permutations (bar 5%) — the shuffle keeps the long bias (82% of signals long) and real entry dates, so it earns market direction alone. The stratified recognizability check survives both cuts (primary remainder excess 33.73% vs full 26.92%; secondary 27.96%), proving the excess is not recall-driven, but the §6.3 void rule as written has no excess escape clause, so the verdict stands as VOID. Open design question, not decided: whether a surviving stratified excess should override a placebo void. The informational lens stays closed (0-for-4 structures); #86 is VOID — placebo, not a fifth structure fail and not a pass. The tell that the edge is market-direction carry, not filing sentiment: the identical rule loses -14.11% (t = -0.82) in the 2020–2022-04 initial-history window — it wins when the market rises, loses when it doesn't.",
        "status": "standing",
        "tests": [
            "T086"
        ],
        "title": "A 9/9 gate pass can still be voided by its own placebo"
    },
    {
        "id": "F-18",
        "source": {
            "file": "arsenal/factor_breadth/data_verification_log.md",
            "section": "entry-filter corrections"
        },
        "statement": "Yahoo closes are split-adjusted, so market cap computed as close x shares outstanding is wrong by the cumulative split factor \u2014 NVDA: 40x, a $10B company read as $262M. The entry filter must use the actual traded price (close x cumulative split factor from the splits file). Any test that filters or weights by market cap from Yahoo closes without this correction silently misclassifies every split name. Found and fixed pre-signal in #88.",
        "status": "standing",
        "tests": [
            "T088"
        ],
        "title": "Split-adjusted closes silently corrupt market-cap filters"
    },
    {
        "id": "F-19",
        "source": {
            "file": "arsenal/factor_breadth/data_verification_log.md",
            "section": "entry-filter corrections"
        },
        "statement": "SEC ticker files give the CURRENT CIK, not the CIK a name filed under in the test window: 39 names in #88 re-resolved to their 2010 CIK via EDGAR full-text search (e.g. Google 1288776 \u2192 Alphabet 1652044), with facts merged across both CIKs. Historical EDGAR work keyed by ticker-derived CIK silently attaches the wrong entity's facts (or none) for renamed, spun-off, or acquired names.",
        "status": "standing",
        "tests": [
            "T088"
        ],
        "title": "Ticker files give the current CIK, not the window CIK"
    },
    {
        "id": "F-20",
        "source": {
            "file": "arsenal/portfolio_test89/results/report.md",
            "section": "contributor bar §7"
        },
        "statement": "The contributor bar's first use draws a clean line: the vol sleeve IS a contributor (correlation to the book 0.9702; flipping its signs destroys the book's t \u2014 real 2.31 vs flipped p95 1.77, flipped median 0.07) while the trend sleeve is NOT (correlation 0.0607; real 2.31 vs flipped p95 2.60, median 2.28 \u2014 flipping trend trades barely moves the t). Removing the trend sleeve RAISES the book's t (2.31 \u2192 2.32). A contributor earns nothing on its own \u2014 portfolio-only deployment, never alone. First labelled CONTRIBUTOR in the arsenal: the #89 vol sleeve.",
        "status": "standing",
        "tests": [
            "T089"
        ],
        "title": "The contributor bar's first use: vol contributes, trend does not"
    },
    {
        "id": "F-21",
        "source": {
            "file": "arsenal/portfolio_test89/results/report.md",
            "section": "verdict + guardrail answer"
        },
        "statement": "The rescue hypothesis is ruled out in the strong form: the two best-verified premiums combined (MOP trend + defined-risk put-write, one $10k book, 2015\u20132024) still fail 6/8 on the same things that killed the legs alone \u2014 the 2022 drawdown (-30.30%) and 2022 concentration (month 35.49%, quarter 55.91%) survive pooling intact, and A2's construction has no edge in this window (trend sleeve +1.42%, t = 0.208, entire gain from window-end force-closes; ex-window-end it loses) \u2014 the MOP premium does not reproduce in a second fresh window after Control B. Any future portfolio on these two sleeves would be a vol-premium book with a trend passenger.",
        "status": "standing",
        "tests": [
            "T089"
        ],
        "title": "The portfolio did not rescue the legs; the trend premium did not reproduce"
    },
    {
        "id": "F-22",
        "source": {
            "file": "arsenal/rescoring/gz02/rescore_gz02.md",
            "section": "verdicts + reading"
        },
        "statement": "Gate R and Gate C are non-vacuous on first use: the no-signal control (GZ-02, n = 21) fails both \u2014 Gate R 5/10, Gate C 4/10, fragility F = 0 (all six variations fail). The control's passes are market-direction artefacts (pooled +4.69% is one bull fold minus two losing folds); the failures are structural (one 8-month episode is 145.48% of the pooled total; top-5 gross is 2.2x pooled gross; t = 0.77). The re-scoring queue is closed. Edge case worth knowing: the \u00a72.2 denominator guard does not bind on the pct-points reading (115.42 vs the 5-point floor) but in dollars the sum-of-fold-nets is $499.93 \u2014 $0.07 under the $500 floor.",
        "status": "standing",
        "tests": [
            "GZ-02"
        ],
        "title": "Gates R and C are non-vacuous: the no-signal control fails both"
    },
    {
        "id": "F-23",
        "source": {
            "file": "arsenal/pead_test90/results/report.md",
            "section": "verdict + interpretation"
        },
        "statement": "Second test voided by its own placebo after passing most of the gate (#86 was the first): PEAD scores 7/9 but the surprise-shuffle placebo banks +17.40% (61% of the true +28.50%) and reaches t >= 2.0 in 11.5% of permutations \u2014 both triggers fire. The mechanism is event-direction carry in price form: the traded earnings events drift up on average (mean +1.44% if long, -0.65% if short), so the long leg rides the event set's drift and the shuffle preserves it; the surprise ranking helps both legs only modestly (longs +1.74% vs +1.44% all-long). A redesign would have to separate ranking from drift (market-neutral construction or an unconfounded surprise measure) \u2014 a new pre-registration, not a re-run. Per \u00a77.5 a void is neither pass nor fail, so PEAD is NOT closed as a lens by this run.",
        "status": "standing",
        "tests": [
            "T090"
        ],
        "title": "A second void by placebo: PEAD's return is the event set's drift"
    },
    {
        "id": "F-24",
        "source": {
            "file": "arsenal/pead_test91/results/report.md",
            "section": "verdict + interpretation"
        },
        "statement": "PEAD closes as a lens: with the drift confound removed by cross-sectional demeaning, the surprise ranking carries no tradeable 20-day drift \u2014 t = 0.51, +8.90% pooled return that is one quarter's P&L (Q4 2021 is 106.52% of the pooled total), drawdown -21.40%, gate 5/9, fragility F = 0. The demeaning worked as a control (placebo median went from +17.40% in #90 to -1.85%; the pooled return fell from +28.50% to +8.90% as the drift came out), which makes the negative sharper: with the confound removed there is no edge left. The ranking separates the legs by only 0.61pp against a 1.30% mean drift.",
        "status": "standing",
        "tests": [
            "T091"
        ],
        "title": "PEAD closes: no edge left once the drift is removed"
    },
    {
        "id": "F-25",
        "source": {
            "file": "arsenal/pairs_test92/results/report.md",
            "section": "placebo + interpretation"
        },
        "statement": "Third placebo void (#86, #90) \u2014 and the sharpest: pairs at breadth loses -2.87% while the identical machinery on randomly paired names makes +0.66% (median) and on random entries +3.03% \u2014 in-sample cointegration selects pairs that mean-revert LESS out-of-sample than random pairs. The screen is anti-informative at this construction, not merely uninformative. 79% of trades exit on max-hold, the same exit signature as the single pairs. A void licenses no NULL, so pairs is NOT closed as a lens by this run; a redesign would have to change the screen (persistence, half-life filter), as a new pre-registration.",
        "status": "standing",
        "tests": [
            "T092"
        ],
        "title": "Third placebo void: the cointegration screen is anti-informative"
    },
    {
        "id": "F-26",
        "source": {
            "file": "arsenal/turn_of_month_test93/results/report.md",
            "section": "placebo + interpretation"
        },
        "statement": "Fourth placebo void (#86, #90, #92): turn-of-month passes all 8 binding checks (+102.00%, t = 2.43, blocks 9/9, concentration all pass) but the placebo voids it on V-3 \u2014 random 4-day holds clear t >= 2.0 in 13.0% of permutations (bar 5%) because SPY drifts up +1,245.63% over 31 years, so random long-only books have expected t ~= 1.5 on drift alone. The test cannot separate 'the turn of the month is special' from 'any 4 days in a rising market do well'. Even absent the void it would have been a fragile pass (F = 1; the 0.321% gross edge flips under 0.30% costs). Calendar is NOT closed; the open thread is a drift-neutral redesign (long TOM / short rest-of-month), not a re-run.",
        "status": "standing",
        "tests": [
            "T093"
        ],
        "title": "Fourth placebo void: calendar timing is market drift in costume"
    },
    {
        "id": "F-27",
        "source": {
            "file": "arsenal/vol_book_test94/results/report.md",
            "section": "interpretation"
        },
        "statement": "Test #94 died on its own risk system: a 'block ALL new entries until equity recovers to within -5% of peak' stand-down triggered 2016-01-08, the book's drawdown troughed at -14.37% on 2016-02-11, and with no new entries allowed and no open positions left, equity froze at -11.86% of peak and the recovery line could never be reached \u2014 639 cells skipped (576 OOS), 0 OOS trades, gate not computable. The first 10% drawdown is a lockout, not a pause. This is a design lesson, not a code bug: any stand-down that blocks all income needs a release valve (e.g. a time-based release) written into the pre-registration. The vol-premium guardrail is unanswered by this run.",
        "status": "standing",
        "tests": [
            "T094"
        ],
        "title": "A stand-down with no release valve is a lockout, not a pause"
    },
    {
        "id": "F-28",
        "source": {
            "file": "arsenal/vol_book_v2_test95/results/report.md",
            "section": "placebo + interpretation"
        },
        "statement": "Vol book v2 (#95) is the fifth test voided by its own placebo (#86, #90, #92, #93): the risk-system shuffle returns a median +28.45% (87.5% of the true +32.53%) and clears t >= 2.0 in 9.5% of permutations, and random skips reproduce the drawdown too (median placebo DD -35.40% vs real -37.12%). The stand-down/vol-targeting timing adds nothing over random skip/halve months \u2014 the return is premium-plus-calendar, not engineering. The release valve fixed #94's deadlock (7 episodes, 6 released via time) but not the book: absent the void the gate fails on the exact dimensions the book was engineered to fix (DD, concentration, t). A third attempt at this construction would need a different mechanism, not a different valve.",
        "status": "standing",
        "tests": [
            "T095"
        ],
        "title": "Fifth placebo void: the risk system's timing adds nothing"
    },
    {
        "id": "F-29",
        "source": {
            "file": "arsenal/turn_of_month_neutral_test96/results/report.md",
            "section": "interpretation"
        },
        "statement": "Drift-neutral turn-of-month (#96) closes calendar as a lens: with the drift removed by construction (long TOM + short rest-of-month at duration-matched notional), the timing edge is +0.148%/pair, t = 1.22, loses to random timing (seed-42 +71.17% vs real +55.73%), and carries a -19.82% drawdown \u2014 powered NULL 6/9. The placebo is clean (median -6.80%, t >= 2.0 in 1.0% of perms vs #93's 13.0%), so the NULL is licensed. #93's +102%/t=2.43 was market drift: the long leg alone reproduces #93's +$10,199.93; the short leg takes back $4,626.92 as the price of removing the drift. The drift-neutral version is the strongest form of the claim, and it fails powered.",
        "status": "standing",
        "tests": [
            "T096"
        ],
        "title": "Calendar closes: the TOM edge was market drift"
    },
    {
        "id": "F-30",
        "source": {
            "file": "arsenal/pairs_redesign_test97/results/report.md",
            "section": "interpretation"
        },
        "statement": "The pairs redesign (#97) closes pairs as a lens: the persistence + half-life screen \u2014 the redesign #92's report named \u2014 turns the return positive (+30.49% vs #92's -2.87%) but the edge is statistically indistinguishable from zero (t = 1.18, CI includes zero) and from a random pairing (A1 +31.07% vs real +30.49%), so the NULL (8/9, only t fails) is licensed. Persistence is the binding screen (2,304 agreement survivors -> 24 both-halves, 1.0%), while the half-life filter removes nothing (99.3% pass the 2\u201320-bar band; 0 of the 24 persistent pairs fail it) and max-hold exits stay at 79%, identical to #92 \u2014 the spread still rarely reverts to z = 0 inside 20 bars. The return rides on three pair-blocks (80% of pooled), two of them single-pair blocks with the full $10,000 on one pair: pair-level concentration created by the $10,000/N_formed sizing when the screen admits 1\u20132 pairs, invisible to trade-level HHI.",
        "status": "standing",
        "tests": [
            "T097"
        ],
        "title": "Pairs closes: the strongest screen still fails"
    },
    {
        "id": "F-31",
        "source": {
            "file": "arsenal/vol_book_v3_test98/results/report.md",
            "section": "interpretation"
        },
        "statement": "Iron condors (#98) close the vol-book track for the put-write family at this density: the two-sided expression loses -16.21%, t = -1.57, on 538 powered trades. The offset was real (put/call monthly corr -0.43; failure months shrank 56-59%) but the call leg alone is -28.69%, t = -3.89, significantly negative EV \u2014 short-call premium is overwhelmed by upward drift in a bull market. Combined with #94 (degenerate) and #95 (void), the book track closes for this family; the term-structure expression (short front / long back) remains the untested candidate since it does not short upside. The put leg alone at half size is +12.47% (t = 1.29), consistent with #84's put economics \u2014 nothing here impeaches the put premium, only its two-sided expression.",
        "status": "standing",
        "tests": [
            "T098"
        ],
        "title": "Vol book closes for the put-write family at this density"
    },
    {
        "id": "F-32",
        "source": {
            "file": "arsenal/term_structure_vol_test99/results/report.md",
            "section": "interpretation"
        },
        "statement": "Term-structure vol (#99) closes the vol thread: diagonal put calendars lose -0.20%, t = -0.06, on 352 powered trades. The term structure is flat at entry (slope -0.0012) \u2014 there is no front/back IV differential to harvest, and the back leg costs more than the front earns (avg back debit $371.97 vs avg front credit $231.82). The front leg alone is +19.04% (t = 2.67), consistent with #84's put premium; the back leg alone is -19.25% (t = -4.28). Combined with #94 (degenerate), #95 (void), and #98 (negative-EV call leg), the premium is real but unbankable in every expression tried. The placebo is genuine this time (back-tenor shuffle rebuilds legs from snapshots; median -2.71%, t >= 2.0 in 0.0% of perms) \u2014 the #98 vacuous-readout disclosure is fixed by construction, and the method is the template for any future pairing placebo.",
        "status": "standing",
        "tests": [
            "T099"
        ],
        "title": "Vol thread closes: the premium is real but unbankable"
    },
    {
        "id": "F-33",
        "source": {
            "file": "arsenal/index_reconstitution_test100/results/report.md",
            "section": "interpretation"
        },
        "statement": "Index reconstitution (#100) is the first gate pass in the arsenal not voided by its own placebo: +29.01%, t = 2.07, 366 trades, 9/9, placebo median +4.26% vs real +29.01% and t >= 2.0 in 4.5% of perms (bar 5%) \u2014 narrow, but all three void triggers false. It is FRAGILE (F = 1): 0.30% costs flip it to 8/9 (t = 1.42). The pass is carried by the short side (deletions +16.11%, t = 2.32) while long additions alone fail 7/9 (t = 1.06); it is back-loaded (B9 = 55.3% of pooled) and borrow was assumed, not verified. NOT admitted \u2014 it earns Protocol L second-window validation. The announcement\u2192effective drift is not fully priced in by the time a trader can act, and it is not just market drift \u2014 but only just, and only on the short side.",
        "status": "standing",
        "tests": [
            "T100"
        ],
        "title": "First pass not voided by placebo: index reconstitution, fragile"
    },
    {
        "id": "F-34",
        "source": {
            "file": "arsenal/index_reconstitution_test100/validation/results/validation_report.md",
            "section": "verdict"
        },
        "statement": "Protocol L validation of #100 withdraws the sixth single-window admission in arsenal history (F-06 now 0-for-6): the index-reconstitution pass fails on two independent grounds \u2014 a sign flip in W1 (2010\u20132015, -0.80%, mean gross -0.05%/trade vs pooled +0.84%) and placebo voids in all three sub-windows (W1 on all three triggers; W2 and W3 on V-3 at 6.5% vs the 5% bar). Pooled Gate C passes and the trio passes in 2 of 3 windows, and the reproduction is exact \u2014 the failure is the long horizon, not the bookkeeping. The back-loaded shape is confirmed: the edge, if it exists, lives in 2021\u20132026 and does not generalise across the window. Borrow check: only 15 of 104 short trades VERIFIED (14.4% by count, 1.05% by short-leg P&L) \u2014 historical borrowability is unverifiable from free sources, a standing constraint on any short-leg claim. The index-reconstitution drift lens (this construction) is closed.",
        "status": "standing",
        "tests": [
            "T100"
        ],
        "title": "Sixth admission withdrawn on validation: the edge lives only in 2021-2026"
    },
    {
        "id": "F-35",
        "source": {
            "file": "arsenal/news_gdelt_test101/results/report.md",
            "section": "verdict"
        },
        "statement": "News sentiment on GDELT (test #101) fails powered NULL, 2/9, t = -0.21, 496 OOS trades: aggregate news-flow tone (mean AvgTone, trailing-60 rank, 3-day hold, SPY) returns -0.83% with a clean placebo, licensing the NULL. The rank construction removed the long-bias channel that voided #86, and the OOS window spans four regimes \u2014 yet the pooled return is negative and the algo loses to seed-42 random direction. Per-ticker attribution from GKG organisation fields was shown not determinable pre-signal, so this is the market-level construction only. The informational lens now stands at 0-for-2 powered fails (#85 dictionary, #101 GDELT) with one void (#86 LLM) and no live leg left.",
        "status": "standing",
        "tests": [
            "T101"
        ],
        "title": "GDELT leg closes: aggregate news tone has no tradeable edge"
    },
    {
        "id": "F-36",
        "source": {
            "file": "arsenal/ml_fundamentals_test102/results/report.md",
            "section": "verdict"
        },
        "statement": "Supervised ML on fundamentals (test #102) fails powered NULL, 4/9, t = -0.01, 7,084 trades: the GBM ranker returns +2.93% with a clean placebo, licensing the NULL. Its random twin is nearly as good (seed-42 +1.70%, 5-seed median -15.79%), and the hand-built quality-only ROE sort on the same stack beats it decisively (+39.04%, t = 1.84, 6/9) \u2014 ML adds nothing over hand-built quality, and the nonlinear interactions the test was built to detect are not there at this power. The long leg ranks well (+273.93%, t 6.08) but the dollar-neutral short leg gives it all back. Complexity is not the missing ingredient on this evidence; the valuation family was never tested (shares cut under D-4).",
        "status": "standing",
        "tests": [
            "T102"
        ],
        "title": "ML on fundamentals closes: complexity is not the missing ingredient"
    },
    {
        "id": "F-37",
        "source": {
            "file": "arsenal/valuation_pershare_test104/results/report.md",
            "section": "verdict"
        },
        "statement": "Valuation via per-share features (test #104) fails powered NULL, 7/9, t = 0.21, 11,662 trades: the GBM ranker on earnings yield (TTM diluted EPS / price, no shares) returns +2.40% with a clean placebo, licensing the NULL. Its random twin is beaten outright by two of five seeds (+9.69%, +13.51%), and the hand-built earnings-yield sort on the same stack beats it decisively (+21.45%, t = 1.42, 7/9) \u2014 ML adds nothing over hand-built value, the second time in a row. The long leg ranks well (+225.39%, t 7.27) but the dollar-neutral short leg gives it all back (-79.07%). The per-share route solved the D-4 shares problem and still found no edge; the valuation family closes as run, and ML-on-fundamentals now stands 0-for-2 (#102, #104).",
        "status": "standing",
        "tests": [
            "T104"
        ],
        "title": "Valuation closes as run: ML adds nothing over hand-built value, second time"
    },
    {
        "id": "F-38",
        "source": {
            "file": "arsenal/chart_patterns_test106/results/report.md",
            "section": "verdict"
        },
        "statement": "Mechanical chart patterns (test #106) fail powered NULL, 4/9, t = -1.80, 1,988 trades: the pooled book loses -70.61% with a clean placebo (median -4.56%, t >= 2.0 in 0.0%), licensing the NULL. The short leg is the story (-134.04%, t = -4.76) \\u2014 shorting textbook reversal patterns into a 17-year bull market loses systematically \\u2014 while the long leg's return (+63.44%, t 2.34) is drift, not timing: random long holds earn +172.88%. No pattern hides inside: double bottom is the best at 7/9 (+56.74%, t 2.27) yet fails its own random twin (+90.25%) and its drawdown bar; inverse H&S 7/9 fails concentration (one month 84.6%); head & shoulders 2/9 and double top 3/9 (-125.98%, t -4.69). The chart-pattern lens closes as run \\u2014 the last untested technical-analysis family, tested at breadth with 1,988 powered trades. Technical analysis as a family is now fully closed (crossover/z-score families earlier, patterns now).",
        "status": "standing",
        "tests": [
            "T106"
        ],
        "title": "Chart patterns close: the last technical-analysis family fails"
    },
    {
        "id": "F-39",
        "source": {
            "file": "arsenal/buyback_actuals_test109/data_verification_log.md",
            "section": "verdict"
        },
        "statement": "XBRL flow tags carry quarterly, YTD, and cumulative contexts in the same filing, and the median tie-break borrowed from #102 blends them into values appearing in no filing (AON FY2025: $500M YTD + $250M quarterly in one filing, median $375M; AON retired-value 10-K: $1,000M flow + $26,200M cumulative since 2012, median $13,600M, ~13x the true flow). The sum check is vacuous under the median (an algebraic identity) and cannot catch this; the cross-context agreement check is the real validation and must lead any future XBRL-flow test. Test #109 blocked at Stage D under its pre-committed stopping point: cross-context agreement 89.95% (bar 100% modulo $1), failures structural (196 of 456 exceed 1% of the quarterly value, max $4.7B \\u2014 PYPL FY2017 differenced $300M vs quarterly $4,999M); 13.1% of winning groups have no in-year context (bar 10%). The buyback-actuals lens closes as constructed from free EDGAR XBRL. Open question, under audit: #102 and #104 used the same median tie-break for flow tags \\u2014 whether their panels carry the same context corruption is unanswered; no verdict is changed by this finding (both were NULLs, so the question is whether their NULLs are noisier than reported, not whether a pass is withdrawn). Audit resolved 2026-12-01 (research/xbrl_context_audit_102_104.md): the median tie-break never touched a flow, revenue, or EPS value \\u2014 it ran only inside build_resolved_shares, which was cut under D-4, so zero effect on either verdict (the shares census does show real blending, 77.5% of multi-value groups, but in a discarded series). First-in-file-order picks the YTD value 99.82\\u2013100% of the time per tag; flow/revenue agreement 98.18%/97.45% at a 1% tolerance, better than #109's 95.68%. One real defect: AMZN's 10-Qs carry OCF/net income under a TTM context, picked as YTD for every Q1\\u2013Q3 since 2021 (~70 name-months per tag, TTM OCF overstated ~17%) \\u2014 immaterial to both verdicts, but a latent defect in the shared extract_entries (it ignores start) that any future test reusing it inherits. Both NULLs stand as licensed; detectable edges move negligibly (~0.38% \\u2192 ~0.39%/trade, ~0.27% \\u2192 ~0.28%).",
        "status": "standing",
        "tests": [
            "T102",
            "T104"
        ],
        "title": "XBRL context corruption: the median tie-break blends contexts; the sum check is vacuous"
    },
    {
        "id": "F-40",
        "source": {
            "file": "arsenal/buyback_announcements_test108/results/report.md",
            "section": "verdict"
        },
        "statement": "Buyback announcements (test #108) are the sixth gate pass voided by its own placebo (#86, #90, #92, #93, #95, now #108) \\u2014 and the cleanest demonstration of the pattern yet: the signal clears all 8 binding checks (gate 8/9, +9.22%, t = 2.89, 367 trades, DD -3.24%, blocks 7/9), yet the placebo voids on all three triggers at once (median +9.39% exceeds the true return; t >= 2.0 in 76.5% of 200 perms). Neither timing nor selection carries an edge: random dates for the same names earn +8.74% median (A1), and random names on the same clustered dates earn +11.79% median \\u2014 more than the announcing names themselves. The +9.22% is market drift under clustered 20-day holds. Two design lessons: the \\u00a74 earnings exclusion was load-bearing (63.4% of classified NEW events sit in Item 2.02 filings \\u2014 without it this would have been a re-test of the closed PEAD lens wearing a buyback costume), and the S&P 500 universe, not the classifier, is the binding constraint on scale (11,839 NEW events collapse to 370 usable ones, mostly on CIK mapping). The classifier itself was fixed honestly in-round: round 1 blocked at 77.3% precision, the D-3 revision was recorded before any new-sample validation, and round 2 on a fresh sample passed at 83.3%/83.3%. The buyback-announcements lens closes as run; a future variant needs a different mechanism, not a different classifier threshold. Count update: 12 positive backtests have now fooled us (6 placebo voids + 6 validation withdrawals).",
        "status": "standing",
        "tests": [
            "T108"
        ],
        "title": "Sixth gate pass voided by its own placebo: buyback announcements are drift"
    },
    {
        "id": "F-41",
        "source": {
            "file": "arsenal/fed_liquidity_test111/results/report.md",
            "section": "verdict"
        },
        "statement": "Fed liquidity (test #111) fails as a timing signal because the mechanism is backwards in crises: net liquidity expands as the Fed's RESPONSE to stress (QE), so a rule that goes long when liquidity expands is long into falling markets \u2014 in 2008 it was long 32/53 weeks and lost -$4,306.78, and the -41.56% drawdown is the 2007\u20132008 crash ridden long. The 2022 mirror proves it the other way: QT made dNL negative, the strategy sat flat 28/52 weeks and made +$1,638.44 while SPY fell. The +169.17% (t = 2.64, gate 7/9, fails DD only) is mostly drift: the placebo voids on V-2 (random weekly timing banks 58.1% of the return) and V-3 (t >= 2.0 in 31.0% of 200 perms) \u2014 being long 54% of weeks in a 23-year bull market is most of the story, and the signal roughly doubles random without beating the placebo bar. Lesson: a timing rule keyed to a counter-cyclical policy variable inherits the cycle's direction; the variable's sign flips with the regime it is meant to predict. The Fed-liquidity lens closes as run (pioneer ideation entry 4, 0-for-1 powered NULL).",
        "status": "standing",
        "tests": [
            "T111"
        ],
        "title": "Fed liquidity is counter-cyclical: a timing rule keyed to it inherits the cycle's direction"
    },
    {
        "id": "F-42",
        "source": {
            "file": "arsenal/onchain_crypto_test110/results/report.md",
            "section": "verdict"
        },
        "statement": "Symmetric long/short on crypto is unbankable as constructed: a $1,000 crypto short can lose $5,851 in a month (short DOGE Jan 2021), and a dollar-neutral crypto book can lose multiples of its capital \u2014 test #110's book went to -$28,179.51 on $10k (pooled -381.80%, DD -370.89%). The failure is the short leg (-$75,711, -3.92%/trade vs longs +$37,532, +1.63%/trade): shorting crypto into 2015\u20132026 means shorting assets that 10\u2013100x in weeks. MVRV mean-reversion is significantly negative, not just null (leg B -349.67%, t -2.75): high MVRV marked the middle of parabolic runs, not the top. Activity momentum is flat (leg A -32.12%, t -0.24). Exchange flows are flat with the restatement caveat intact (leg C -13.72%, t -0.52; S1 NOT COMPUTABLE per the frozen fallback; S2 revised -18.26% vs as-published +4.54% on 18 trades). Lesson: in crypto the short leg does not just give back the long leg's gains, it bankrupts the book \u2014 any future crypto construction must cap short losses (defined-risk) or drop the short leg entirely. The long legs are positive but unclaimed (same-window, post-hoc, like #102/#104). The on-chain crypto lens closes as run.",
        "status": "standing",
        "tests": [
            "T110"
        ],
        "title": "Symmetric long/short crypto is unbankable: the short leg bankrupts the book"
    },
    {
        "id": "F-43",
        "source": {
            "file": "arsenal/github_dev_activity_test113/results/report.md",
            "section": "verdict"
        },
        "statement": "GitHub dev activity does not lead token returns: a monthly cross-sectional dev-activity growth ranker, long-only top decile, earns +162.04% (t 1.99) but random selection from the same universe earns +150.33% median \u2014 two random seeds beat the real book outright \u2014 and permuted scores clear t >= 2.0 in 43.5% of placebo perms (median +131.20%, 81% of real). The +162% is universe drift, not timing: the eligible universe itself rose 5.3x (EW buy-and-hold +531.91%) and 2021 carries 69% of the pooled total. The mechanism \u2014 builders build before price moves \u2014 does not survive contact with the data, or it is priced the moment it happens. What this does not say: dev activity carries no information in any construction \u2014 only that this monthly growth ranker has no edge over random selection at this power. The GitHub-dev-activity lens (pioneer entry 3) closes as run.",
        "status": "standing",
        "tests": [
            "T113"
        ],
        "title": "GitHub dev activity does not lead token returns: the ranking is indistinguishable from random names"
    },
    {
        "id": "F-44",
        "source": {
            "file": "arsenal/polymarket_odds_test115/results/report.md",
            "section": "verdict"
        },
        "statement": "Polymarket Fed odds do not lead Treasuries: daily changes in the next meeting's implied 25bp-cut probability earn -17.52% (t -1.25) timing TLT at a one-day horizon \u2014 worse than random timing (median -$1,127 vs real -$1,752). The odds repackage the same public macro data the bond market already prices, and the bond market is deeper and faster. The loss concentrates where the mapping breaks: October 2024 is 42% of it, when yields surged on post-election fiscal repricing \u2014 a driver cut odds cannot see. What this does not say: prediction-market odds carry no information in any construction \u2014 only that the daily change in the next meeting's cut probability does not time TLT at >= ~0.15%/trade. The Polymarket-odds lens (pioneer entry 2, Fed leg) closes as run.",
        "status": "standing",
        "tests": [
            "T115"
        ],
        "title": "Polymarket Fed odds do not lead Treasuries: the signal loses to random timing"
    },
    {
        "id": "F-45",
        "source": {
            "file": "arsenal/crowded_shorts_test112/results/report.md",
            "section": "verdict"
        },
        "statement": "Crowded shorts do not squeeze: a FINRA short-interest ranker (DTC top decile + >=5% SI decline -> long, 20-day hold) earns +70.07% (t 3.32) but random names on the same decline trigger earn +53\u201397% (A1 median +$6,121 vs real +$7,007), and permuted DTC rankings earn a median +66.29% with t >= 2.0 in 92.5% of placebo perms. The +70% is 20-day exposure to a rising large/mid-cap universe, not crowding \u2014 the book underperforms an equal-weight buy-and-hold of its own universe (+103.14%). The gate fails where it should: the -25.56% drawdown is March 2020, and the concentration diagnostics point at the same week. Daily short volume does not fall after the SI decline is published (57.85% vs 55.29% trailing), so the covering interpretation is not supported by flow either. What this does not say: it does not test the decline trigger alone (a separate future test; the trigger's return is already measured by A1), SI % of float (no free historical float), or a pre-2018 window (no free data). The crowded-shorts lens (pioneer entry 5) closes as run.",
        "status": "standing",
        "tests": [
            "T112"
        ],
        "title": "Crowded shorts do not squeeze: the return is the trigger, not the rank"
    },
    {
        "id": "F-46",
        "source": {
            "file": "arsenal/stablecoin_supply_test116/data_verification_log.md",
            "section": "verdict"
        },
        "statement": "Stablecoin supply growth cannot be tested at powered scale as a time-series timing signal: the top-quartile state persists in 15\u201354 episodes over 12 years (54 for the frozen combined trailing-252d-quartile shape, 1,245 long days), far below 150 effectively-independent trades. The daily-trade counting that powered #101/#111/#115 does not transfer \u2014 those signals refreshed daily (news tone, weekly liquidity changes, daily odds changes); this one does not. The 'effectively-independent' qualifier in the power gate is doing real work here \u2014 it is the difference between 1,245 counted days and 54 decisions. Alternatives do not rescue it: 1-day holds count one slow decision hundreds of times; long/short top+bottom quartile is 137 episodes, still under 150 and violates long-only; BTC+ETH adds zero episodes (same signal, same dates, cross-ticker episode rule). Any future supply test needs a faster-refreshing signal (a different hypothesis, designed from scratch with its own guardrail) or accepts INCONCLUSIVE scale. The idea itself is not refuted \u2014 it is untestable in this construction. The stablecoin-supply lens (pioneer entry 6) closes as blocked on power.",
        "status": "standing",
        "tests": [
            "T116"
        ],
        "title": "Stablecoin supply growth is untestable at powered scale: the signal persists in episodes, not trades"
    },
    {
        "id": "F-47",
        "source": {
            "file": "arsenal/insider_purchases_test105/results/report.md",
            "section": "verdict"
        },
        "statement": "Insider purchases do not time stocks: a Form 4 code-P rule (officers/directors only, 90-trading-day hold) earns +114.64% (t 3.62, 326 trades) but is beaten by its own random twin (A1 5-seed median +128.72%; 4 of 5 random-name seeds beat the real signal) and reproduced by its placebo (median +112.22%; t >= 2.0 in 95.0% of perms). Shuffled dates earn +125.60% \u2014 neither the insider's identity nor the timing matters. The +114.64% is market drift in a long-only 90-day-hold construction, not insider information; the equal-weight buy-and-hold of the same window earns +157.25%. The 10-concurrent cap is the binding constraint (3,898 cap-skips), so the test effectively samples ~10 positions at a time, earliest-filing first. The insider/Form 4 family closes as run \u2014 the first and only test of a new-data family, powered with 326 trades, voided by its own placebo.",
        "status": "standing",
        "tests": [
            "T105"
        ],
        "title": "Insider purchases do not time stocks: random names and shuffled dates earn more"

    }
]""")

PROJECT_DOCS = json.loads(r"""[
    {
        "id": "DOC-VISION",
        "notes": "Garrison umbrella; Arsenal is the finance division; Phase 1 ends at paper trading multiple algos; live not decided.",
        "open_questions": [
            {
                "q": "Endgame: a fund managing the family's money, or a business that trades for others too?",
                "status": "UNANSWERED"
            },
            {
                "q": "Per-algo vs portfolio: does 'whatever means profit' include algos that lose alone but win as a portfolio?",
                "status": "RESOLVED in the record 2026-11-29 (Moose's judgment call at the user's delegation: BOTH, with separation \u2014 standalone bar stays primary; a distinctly-labelled 'contributor' track for sleeves that pass a contribution bar only; contributor bar undrafted \u2014 no book exists yet). The doc text still lists it open; the record's resolution is what stands."
            },
            {
                "q": "Conductor: Moose live, or a standalone system?",
                "status": "ANSWERED 2026-11-29 \u2014 Moose live, for now and long-term scope; standalone conductor is Phase 10-ish."
            }
        ],
        "path": "projects/arsenal/VISION.md",
        "root": "projects/arsenal",
        "status": "current",
        "title": "Vision \u2014 Moose's interpretation"
    },
    {
        "id": "DOC-ROADMAP",
        "notes": "Still says 'Framework A, Round 4 \u2014 running' and 'Framework B, Round 2 \u2014 running'; round numbers stale; the Phase 0 correction (nothing in Phase 1 is concrete) is not reflected. Phase 1 endpoint: paper trading multiple algos. Phase 2: paper trading. Beyond Phase 2 not defined; live not decided.",
        "open_questions": [],
        "path": "projects/arsenal/ROADMAP.md",
        "root": "projects/arsenal",
        "status": "STALE",
        "title": "Roadmap \u2014 phases"
    },
    {
        "id": "DOC-README",
        "notes": "Hub home. The fork: reliable algos for consistency, frameworks as weapon categories, gate summary. Points to ../ai-trading/ for the earlier H1/H2 work.",
        "open_questions": [],
        "path": "projects/arsenal/README.md",
        "root": "projects/arsenal",
        "status": "current",
        "title": "Project hub README"
    },
    {
        "id": "DOC-ALPACA",
        "notes": "Mac MCP setup (paper keys, uv/uvx). Broker choice is OPEN and Alpaca is NOT required; Mac MCP connects Alpaca to a local Mac client, not to Moose. Setup completion never confirmed.",
        "open_questions": [
            "Phase 2 validation broker: Alpaca paper, IBKR paper, or another broker's paper account \u2014 open."
        ],
        "path": "projects/arsenal/ALPACA_MAC_SETUP.md",
        "root": "projects/arsenal",
        "status": "current",
        "title": "Alpaca Mac MCP setup guide"
    },
    {
        "id": "DOC-FOUNDATIONS",
        "notes": "Restart notes + verdict updates prepended through the latest rounds.",
        "open_questions": [],
        "path": "projects/ai-trading/FOUNDATIONS.md",
        "root": "projects/ai-trading",
        "status": "current",
        "title": "Foundations \u2014 restart from first principles"
    },
    {
        "id": "DOC-STRUCTURE",
        "notes": "Application deliberately PARKED by the user. Do not apply; do not merge or move folders. The index spans both roots instead of reorganising them.",
        "open_questions": [],
        "path": "projects/ai-trading/arsenal/STRUCTURE.md",
        "root": "projects/ai-trading",
        "status": "PARKED",
        "title": "Structure spec (Gate > Protocol > Algo tree)"
    },
    {
        "id": "DOC-POSCONTROL",
        "notes": "Trade-list replication of the MOP 12-month momentum rule, two variants, 1985-2009. Control A BLOCKED on data (no 1985-2009 futures panel fetchable). Control B (same rule, Yahoo front-month futures, 2010-2026) feasible, awaits user go-ahead. Amended 2026-11-29: \u00a75.3 compound-failure row, \u00a75.4 block-shuffle placebo, \u00a76.5 SG Trend Index diagnostic.",
        "open_questions": [
            "Control B go-ahead: open, with the user.",
            "Whether the C10/month/quarter bars apply the same way to always-invested multi-month-hold books: to decide before any control run."
        ],
        "path": "projects/ai-trading/arsenal/design/positive_control.md",
        "root": "projects/ai-trading",
        "status": "current",
        "title": "Positive-control design (MOP replication)"
    },
    {
        "id": "DOC-RUNDOWN",
        "notes": "General synopsis of the whole search. Test count stale (says 76).",
        "open_questions": [],
        "path": "projects/ai-trading/arsenal/rundown.md",
        "root": "projects/ai-trading",
        "status": "STALE COUNT",
        "title": "General rundown (what/how/why)"
    },
    {
        "id": "DOC-RUNDOWN7079",
        "notes": "Batch 70-79 status, per-test verdicts, four patterns, token/checkpoint position.",
        "open_questions": [],
        "path": "projects/ai-trading/arsenal/rundown_batch_70_79.md",
        "root": "projects/ai-trading",
        "status": "current",
        "title": "Batch 70-79 rundown"
    },
    {
        "id": "DOC-GROUNDZERO",
        "notes": "13-assumption audit + 5 proposals + results. Also the design doc for the ground-zero tests (GZ-01/02/03, B-26).",
        "open_questions": [],
        "path": "projects/ai-trading/arsenal/ground_zero.md",
        "root": "projects/ai-trading",
        "status": "current",
        "title": "Ground zero \u2014 audit + 5 proposals"
    }
]""")

NON_TESTS = [
    {
        "id": "NON-01",
        "title": "Options-data feasibility probe (ground-zero proposal 5, vol half)",
        "kind": "feasibility probe",
        "status": "DATA EXISTS",
        "verdict": "DATA EXISTS",
        "root": "projects/ai-trading",
        "paths": {
            "report_md": "arsenal/research/options_data_feasibility.md",
            "numbers_json": None,
            "script_py": None,
            "design_md": None,
        },
        "notes": ("Working source is a GitHub mirror of historical options chains "
                  "(SPY 2008-2025, QQQ 2011-2025, IWM 2008-2025). Cached under "
                  "arsenal/research/options_data/ (~1.3 GB). Not a test: no strategy ran."),
    },
    {
        "id": "NON-02",
        "title": "Break-even cost protocol (NATGAS mean reversion + AAPL gap fade)",
        "kind": "measurement only",
        "status": "MEASUREMENT ONLY",
        "verdict": "MEASUREMENT ONLY",
        "root": "projects/ai-trading",
        "paths": {
            "report_md": "arsenal/framework_w/breakeven_cost_w.md",
            "numbers_json": "arsenal/framework_w/breakeven_cost_w.json",
            "script_py": "arsenal/framework_w/breakeven_cost_w.py",
            "design_md": None,
        },
        "notes": "NATGAS break-even 1.752% (old) / 0.846% (W); AAPL gap fade 0.298% / 0.180%. Nothing re-admitted.",
    },
    {
        "id": "NON-03",
        "title": "Design package — new protocols, new gates, one tailored algo",
        "kind": "design only",
        "status": "DESIGN ONLY",
        "verdict": "DESIGN ONLY",
        "root": "projects/ai-trading",
        "paths": {
            "report_md": "arsenal/design/new_protocols_gates.md",
            "numbers_json": None,
            "script_py": None,
            "design_md": "arsenal/design/ruler_v2.md",
        },
        "notes": "Protocol R/L + Gate R/C design package and Ruler v2. No test ran under it as a standalone item.",
    },
    {
        "id": "NON-04",
        "title": "Ground-zero test 4 v1 — short 30-delta SPY strangle, first draft",
        "kind": "not run",
        "status": "NOT RUN",
        "verdict": "NOT RUN",
        "root": "projects/ai-trading",
        "paths": {
            "report_md": None,
            "numbers_json": "arsenal/volatility/short_strangle/short_strangle.json",
            "script_py": None,
            "design_md": None,
        },
        "notes": "Design self-contradictory; corrected pre-registration issued instead (v2 ran). No trading numbers exist.",
    },
]


# ---------------------------------------------------------------------------
# Number extractors: one per .json schema family. Each returns a dict with
# the standard numeric fields (null where the file does not carry them).
# ---------------------------------------------------------------------------
def _num(x):
    return x if isinstance(x, (int, float)) and x == x else None


def _first(d, keys):
    for k in keys:
        if isinstance(d, dict) and k in d and d[k] is not None:
            return d[k]
    return None


def _share_dict(v):
    """Episode/HHI fields are sometimes a number, sometimes a dict."""
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, dict):
        for k in ("share_pct", "max_episode_share_pct", "max_episode_share",
                "share", "hhi"):
            if k in v and isinstance(v[k], (int, float)):
                return v[k]
    return None


def extract_numbers(data, subkey=None):
    """Mechanical extraction from one test's numbers .json. Returns
    (numbers_dict, cells_list_or_None, variants_dict_or_None, notes_list)."""
    n = {
        "return_pct": None, "trades": None, "t_stat": None,
        "max_drawdown_pct": None, "sharpe": None, "avg_gross_pct": None,
        "avg_net_pct": None, "hhi": None, "episode_share_pct": None,
        "top5_share_pct": None, "gate_score": None, "win_rate_pct": None,
        "profit_factor": None,
    }
    cells = None
    variants = None
    notes = []
    if not isinstance(data, dict):
        return n, cells, variants, ["numbers json is not an object"]
    if subkey:
        inner = data.get(subkey)
        if isinstance(inner, dict):
            data = inner
            notes.append(f"numbers taken from nested key '{subkey}'")
        else:
            notes.append(f"subkey '{subkey}' not found in numbers json")

    # --- Framework B / ARGUS pooled schema ---
    pooled = data.get("pooled")
    if isinstance(pooled, dict) and "total_return_pct" in pooled:
        n["return_pct"] = _num(pooled.get("total_return_pct"))
        n["trades"] = _num(pooled.get("n_trades"))
        n["sharpe"] = _num(pooled.get("sharpe"))
        n["max_drawdown_pct"] = _num(pooled.get("max_drawdown_pct"))
        n["avg_gross_pct"] = _num(pooled.get("avg_trade_gross_pct"))
        n["top5_share_pct"] = _num(pooled.get("top5_share_of_gross_pct"))
        n["win_rate_pct"] = _num(pooled.get("win_rate_pct"))
        n["profit_factor"] = _num(pooled.get("profit_factor"))
        n["t_stat"] = _num(data.get("significance_t_stat"))
        he = data.get("hhi_episode")
        if isinstance(he, dict):
            n["hhi"] = _num(he.get("hhi"))
            n["episode_share_pct"] = _num(he.get("max_episode_share_pct"))
        gb = data.get("gate_b")
        if isinstance(gb, dict) and isinstance(gb.get("checks"), dict):
            passed = sum(1 for v in gb["checks"].values() if v is True)
            n["gate_score"] = f"{passed}/{len(gb['checks'])}"
        elif isinstance(data.get("gate_b_checks"), dict):
            # some B files store checks + score strings instead of gate_b
            binding = data.get("gate_b_binding_score") or ""
            m = re.match(r"(\d+/\d+)", str(binding))
            if m:
                n["gate_score"] = m.group(1)
            else:
                passed = sum(1 for v in data["gate_b_checks"].values()
                             if v is True)
                n["gate_score"] = f"{passed}/{len(data['gate_b_checks'])}"
            notes.append("gate score from gate_b_binding_score / gate_b_checks")
        gw = data.get("gate_w_primary")
        if isinstance(gw, dict) and isinstance(gw.get("checks"), list):
            binding = [c for c in gw["checks"] if not c.get("non_binding")]
            passed = sum(1 for c in binding if c.get("pass") is True)
            n["gate_score"] = f"{passed}/{len(binding)}"
        return n, cells, variants, notes

    # --- #85 text-edge pooled_oos schema ---
    po = data.get("pooled_oos")
    if isinstance(po, dict):
        n["return_pct"] = _num(po.get("total_return_pct"))
        n["trades"] = _num(po.get("trades"))
        n["t_stat"] = _num(po.get("t_stat_net"))
        n["max_drawdown_pct"] = _num(po.get("max_drawdown_pct"))
        n["sharpe"] = _num(po.get("sharpe_daily_equity"))
        n["avg_gross_pct"] = _num(po.get("avg_gross_pct"))
        n["avg_net_pct"] = _num(po.get("avg_net_pct"))
        n["hhi"] = _num(po.get("hhi"))
        n["episode_share_pct"] = _num(po.get("max_episode_share_pct"))
        n["top5_share_pct"] = _num(po.get("top5_pct_of_gross_profit"))
        n["win_rate_pct"] = _num(po.get("win_rate_pct"))
        n["profit_factor"] = _num(po.get("profit_factor"))
        g = data.get("gate_ruler_v2")
        if isinstance(g, dict):
            n["gate_score"] = (f"{g.get('n_binding_passed')}/"
                               f"{g.get('n_binding')}")
        return n, cells, variants, notes

    # --- #88 factor-breadth variants schema ---
    if isinstance(data.get("variants"), dict) and "F-a" in data["variants"]:
        variants = {}
        for key in ("F-a", "F-b"):
            v = data["variants"].get(key)
            if not isinstance(v, dict):
                continue
            checks = v.get("checks") or {}
            binding = {k: c for k, c in checks.items()
                       if "nonbinding" not in k}
            passed = sum(1 for c in binding.values() if c is True)
            variants[key] = {
                "return_pct": _num(v.get("total_return_pct")),
                "trades": _num(v.get("n_trades")),
                "t_stat": _num(v.get("t_stat_net")),
                "max_drawdown_pct": _num(v.get("max_dd_pct")),
                "hhi": _num(v.get("hhi")),
                "episode_share_pct": (
                    _num(v.get("episode_share")) * 100
                    if isinstance(v.get("episode_share"), (int, float))
                    else None),
                "avg_gross_pct": _num(v.get("avg_gross_pct_per_trade")),
                "avg_net_pct": _num(v.get("avg_net_pct_per_trade")),
                "gate_score": f"{passed}/{len(binding)}",
                "fragility_F": _num(v.get("fragility_F")),
            }
        # combined headline = F-a (equal-risk thirds, the primary variant)
        if "F-a" in variants:
            for k in ("return_pct", "trades", "t_stat", "max_drawdown_pct",
                      "hhi", "avg_gross_pct", "avg_net_pct"):
                n[k] = variants["F-a"][k]
            n["episode_share_pct"] = variants["F-a"]["episode_share_pct"]
            n["gate_score"] = variants["F-a"]["gate_score"]
        return n, cells, variants, notes

    # --- #89 portfolio combined-book schema ---
    if isinstance(data.get("combined_book"), dict):
        cb = data["combined_book"]
        if "total_return_pct" in cb:
            n["return_pct"] = _num(cb.get("total_return_pct"))
            n["trades"] = _num(cb.get("n_trades"))
            n["t_stat"] = _num(cb.get("t_stat_net"))
            n["max_drawdown_pct"] = _num(cb.get("max_dd_pct"))
            n["hhi"] = _num(cb.get("hhi"))
            ep = cb.get("episode_share_diagnostic")
            n["episode_share_pct"] = (
                _num(ep) * 100
                if isinstance(ep, (int, float)) else None)
            n["avg_net_pct"] = _num(cb.get("avg_net_pct_per_trade"))
            n["top5_share_pct"] = _num(cb.get("top5_share_diagnostic"))
            bs = cb.get("binding_score")
            if isinstance(bs, str) and re.match(r"\d+/\d+$", bs):
                n["gate_score"] = bs
            ps = data.get("per_sleeve_standalone")
            if isinstance(ps, dict):
                variants = {}
                for key in ("trend", "vol"):
                    v = ps.get(key)
                    if not isinstance(v, dict):
                        continue
                    epv = v.get("episode_share")
                    # source mixes units: trend is a percent, vol a fraction
                    variants[key] = {
                        "return_pct": _num(
                            v.get("return_pct_on_sleeve_capital")),
                        "trades": _num(v.get("n_trades")),
                        "t_stat": _num(v.get("t_stat")),
                        "max_drawdown_pct": _num(v.get("max_dd_pct")),
                        "hhi": _num(v.get("hhi")),
                        "episode_share_pct": (
                            _num(epv) * 100
                            if isinstance(epv, (int, float)) and epv <= 1
                            else _num(epv)),
                    }
                notes.append("per-sleeve episode_share mixes units in "
                             "source (trend %, vol fraction); normalised")
            return n, cells, variants, notes

    # --- #97 pairs-redesign schema (same engine lineage as #92, plus gate_tally) ---
    # Discriminator vs #92: #97's numbers.json carries "gate_tally" (the
    # stored tally, 8) and its gate_checks INCLUDE the benchmark_cash row;
    # #92's gate_checks have no benchmark row, so #92's branch adds +1
    # for return > 0 as the benchmark row. Applying the #92 branch to
    # #97 would double-count the benchmark (8 True rows + 1 = 9/9).
    # Two more #97 differences: episode_share IS adjudicable here
    # (denominator_adjudicable True, |pooled| $3,049 >= $500), so it is
    # copied (x100); and avg_net_pct_per_trade is stored as a FRACTION
    # (0.0032 = 0.32%) while avg_gross_pct_per_trade is in pct units
    # (0.3749) -- mixed units in the same file, so the net is x100.
    if (isinstance(data.get("gate_checks"), dict)
            and "total_return_pct" in data and "gate_tally" in data):
        n["return_pct"] = _num(data.get("total_return_pct"))
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_stat_net"))
        n["max_drawdown_pct"] = _num(data.get("max_dd_pct"))
        n["avg_gross_pct"] = _num(data.get("avg_gross_pct_per_trade"))
        an = data.get("avg_net_pct_per_trade")
        n["avg_net_pct"] = _num(an) * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        es = data.get("episode_share")
        n["episode_share_pct"] = (
            _num(es) * 100 if isinstance(es, (int, float)) else None)
        t5 = data.get("top5_gross_share")
        n["top5_share_pct"] = (
            _num(t5) * 100 if isinstance(t5, (int, float)) else None)
        # Gate tally, all-nine-rows convention: count True among the nine
        # ruler rows in gate_checks (benchmark_cash already a row here);
        # do NOT add +1 for return > 0. Cross-check vs stored gate_tally.
        gc = data["gate_checks"]
        rows = {k: v for k, v in gc.items() if k != "pass"}
        passed = sum(1 for v in rows.values() if v is True)
        stored = _num(data.get("gate_tally"))
        if stored is not None and int(stored) != passed:
            notes.append(f"gate_tally mismatch: stored {stored}, "
                         f"recomputed {passed}")
        n["gate_score"] = f"{passed}/9"
        notes.append("episode_share copied (denominator adjudicable); "
                     "avg_net x100 (fraction in source); gate 8/9 "
                     "recomputed from gate_checks incl. benchmark row")
        return n, cells, variants, notes

    # --- #92 pairs-at-breadth schema (gate_checks dict, total_return_pct) ---
    if isinstance(data.get("gate_checks"), dict) and "total_return_pct" in data:
        n["return_pct"] = _num(data.get("total_return_pct"))
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_stat_net"))
        # max_dd_pct already stored negative (unlike #90's positive storage)
        n["max_drawdown_pct"] = _num(data.get("max_dd_pct"))
        # avg_gross is in pct units; avg_net is stored as a FRACTION
        # (T092: -0.0004 = -0.04%; T097: 0.0032 = 0.32%) -- mixed units
        # in the same file. Corrected 2026-11-30 at the #97 landing:
        # this changes T092's extracted avg_net_pct -0.0004 -> -0.04.
        n["avg_gross_pct"] = _num(data.get("avg_gross_pct_per_trade"))
        an = data.get("avg_net_pct_per_trade")
        n["avg_net_pct"] = _num(an) * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        # episode_share NOT copied: denominator guard binds
        # (denominator_adjudicable False, |pooled| $287 < $500); the JSON's
        # 2.8876 is a denominator artifact, not a share.
        t5 = data.get("top5_gross_share")
        n["top5_share_pct"] = (
            _num(t5) * 100 if isinstance(t5, (int, float)) else None)
        # Gate tally, Ruler v2 convention (all nine rows; check 3 benchmark
        # vs cash 0% counts when it passes): binding passes from
        # gate_checks + 1 if the pooled return beats cash. Landing
        # correction: the report states 4/9, but that splits concentration
        # (check 7) into HHI + shares as two slots and counts the
        # denominator-guarded shares as a pass; per design 6.2 check 7 is
        # one check and is not read when the guard binds. Binding passes
        # are trade count + drawdown only; benchmark fails (-2.87% < 0%).
        # Score 2/9.
        gc = data["gate_checks"]
        binding = {k: v for k, v in gc.items() if k != "pass"}
        passed = sum(1 for v in binding.values() if v is True)
        if isinstance(n["return_pct"], (int, float)) and n["return_pct"] > 0:
            passed += 1
        n["gate_score"] = f"{passed}/9"
        notes.append("episode_share not copied (denominator guard binds); "
                     "gate recomputed 2/9 from gate_checks + benchmark "
                     "(report states 4/9)")
        return n, cells, variants, notes

    # --- #93 turn-of-month schema (pooled_return fraction, gate_checks dict) ---
    if "pooled_return" in data and isinstance(data.get("gate_checks"), dict):
        pr = _num(data.get("pooled_return"))
        n["return_pct"] = pr * 100 if isinstance(pr, (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_stat"))
        dd = _num(data.get("max_drawdown"))
        n["max_drawdown_pct"] = dd * 100 if isinstance(dd, (int, float)) else None
        n["sharpe"] = _num(data.get("sharpe"))
        mg = _num(data.get("mean_gross_pct"))
        n["avg_gross_pct"] = mg * 100 if isinstance(mg, (int, float)) else None
        mn = _num(data.get("mean_net_pct"))
        n["avg_net_pct"] = mn * 100 if isinstance(mn, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = data.get("episode_share")
        n["episode_share_pct"] = (
            _num(ep) * 100 if isinstance(ep, (int, float)) else None)
        t5 = data.get("top5_gross_share")
        n["top5_share_pct"] = (
            _num(t5) * 100 if isinstance(t5, (int, float)) else None)
        # Gate tally recomputed from gate_checks (all nine ruler rows;
        # benchmark key included): 8 True binding + benchmark False = 8/9.
        # Cross-checked against the stored gate_score string.
        gc = data["gate_checks"]
        passed = sum(1 for v in gc.values() if v is True)
        n["gate_score"] = f"{passed}/{len(gc)}"
        gs = data.get("gate_score")
        if isinstance(gs, str) and gs != n["gate_score"]:
            notes.append(f"stored gate_score {gs} disagrees with "
                         f"recomputed {n['gate_score']}")
        notes.append("returns/pcts stored as fractions; drawdown stored "
                     "negative; all normalised")
        return n, cells, variants, notes

    # --- #94 vol-book degenerate schema (nested, 0 OOS trades) ---
    # gate_ruler_v2 is a "NOT COMPUTABLE" string here (a list in #95),
    # which keeps this branch from matching #95's numbers.
    if ("n_oos_trades" in data and "live_series_return_pct" in data
            and isinstance(data.get("gate_ruler_v2"), str)):
        n["trades"] = _num(data.get("n_oos_trades"))
        # OOS return / t / gate are NOT computable (0 OOS trades). Do NOT
        # copy the live-series figures onto the OOS fields.
        n["return_pct"] = None
        n["t_stat"] = None
        # max_drawdown_pct is the LIVE-series DD, flagged here and in the row
        # notes; there is no OOS DD.
        n["max_drawdown_pct"] = _num(data.get("live_series_max_dd_pct"))
        n["gate_score"] = None
        notes.append("OOS degenerate: 0 OOS trades (stand-down deadlock); "
                     "return/t/gate not computable; max_drawdown_pct is the "
                     "live-series DD (-14.37%), not an OOS DD")
        return n, cells, variants, notes

    # --- #104 valuation-per-share schema (flat, gate dict, test == 104) ---
    # Keyed on test == 104 + gate dict with "1_return", which no other
    # numbers.json has. All per-trade pcts and shares are stored as
    # fractions; max_drawdown is stored negative. Gate score taken from
    # the stored gate_score (7/9, all nine rows; row 7 null). The
    # denominator guard binds (|pooled| $327.80 < $500), so the
    # concentration shares are denominator artifacts and are NOT
    # extracted (per the #99/#101 precedent).
    if data.get("test") == 104 and isinstance(data.get("gate"), dict) and "1_return" in data["gate"]:
        n["return_pct"] = _num(data.get("pooled_return")) * 100 if isinstance(data.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_per_trade_net"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown")) * 100 if isinstance(data.get("max_drawdown"), (int, float)) else None
        ag = _num(data.get("mean_gross_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        n["gate_score"] = data.get("gate_score")
        notes.append("flat valuation schema; fractions normalised to pct "
                     "units; episode share not extracted (denominator guard "
                     "binds); gate from stored gate_score (7/9)")
        return n, cells, variants, notes

    # --- #105 insider-purchases schema (flat, gate dict, test == 105) ---
    # Same flat schema as #104 (test == 105, gate dict with "1_return"
    # keys, gate_score "7/9", fractions, max_drawdown negative). The
    # denominator guard does NOT bind (|pooled| $11,464.28 > $500), so
    # the episode share (24.14%) is a genuine diagnostic and IS
    # extracted (unlike #104). Gate score taken from the stored
    # gate_score (7/9, all nine rows) and cross-checked against a
    # recompute from the gate dict.
    if data.get("test") == 105 and isinstance(data.get("gate"), dict) and "1_return" in data["gate"]:
        n["return_pct"] = _num(data.get("pooled_return")) * 100 if isinstance(data.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_per_trade_net"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown")) * 100 if isinstance(data.get("max_drawdown"), (int, float)) else None
        ag = _num(data.get("mean_gross_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = _num(data.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        g = data.get("gate")
        if isinstance(g, dict):
            passed = sum(1 for v in g.values() if v is True)
            if f"{passed}/9" != n["gate_score"]:
                notes.append(f"stored gate_score {n['gate_score']} disagrees "
                             f"with recomputed {passed}/9")
        notes.append("flat insider-purchases schema; fractions normalised to "
                     "pct units; episode share extracted (24.14%, guard does "
                     "not bind); gate from stored gate_score (7/9)")
        return n, cells, variants, notes

    # --- #106 chart-patterns schema (flat, gate dict, test == 106) ---
    # Keyed on test == 106 + gate dict with "c1_return_pos", which no
    # other numbers.json has. All per-trade pcts and shares are stored
    # as fractions; max_drawdown is stored negative. Gate score taken
    # from the stored gate_score (4/9, all nine rows; the ninth row is
    # month_breadth_ge_12, the engine's check-3 proxy). The denominator
    # guard does NOT bind (|pooled| $7,060.62 > $500), so the episode
    # share (18.92%) is a genuine diagnostic and IS extracted.
    if data.get("test") == 106 and isinstance(data.get("gate"), dict) and "c1_return_pos" in data["gate"]:
        n["return_pct"] = _num(data.get("pooled_return")) * 100 if isinstance(data.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_per_trade_net"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown")) * 100 if isinstance(data.get("max_drawdown"), (int, float)) else None
        ag = _num(data.get("mean_gross_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = _num(data.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        notes.append("flat chart-patterns schema; fractions normalised to "
                     "pct units; episode share extracted (18.92%, guard "
                     "does not bind); gate from stored gate_score (4/9)")
        return n, cells, variants, notes

    # --- #108 buyback-announcements schema (flat, gate dict, test == 108) ---
    # Keyed on test == 108 + phase1_counts, which no other numbers.json
    # has. Gate dict uses "1_return" keys like #104, but the phase1_counts
    # key disambiguates. All per-trade pcts and shares are stored as
    # fractions; max_drawdown is stored negative. Gate score taken from
    # the stored gate_score (8/9, all nine rows; only the non-binding
    # benchmark check fails). The denominator guard does NOT bind
    # (|pooled| $922.34 > $500), so the episode share (19.39%) is a
    # genuine diagnostic and IS extracted. Verdict is VOID on placebo
    # (all three triggers), not a pass.
    if data.get("test") == 108 and isinstance(data.get("phase1_counts"), dict):
        n["return_pct"] = _num(data.get("pooled_return")) * 100 if isinstance(data.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_per_trade_net"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown")) * 100 if isinstance(data.get("max_drawdown"), (int, float)) else None
        ag = _num(data.get("mean_gross_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = _num(data.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        notes.append("flat buyback-announcements schema; fractions "
                     "normalised to pct units; episode share extracted "
                     "(19.39%, guard does not bind); gate from stored "
                     "gate_score (8/9); verdict VOID on placebo")
        return n, cells, variants, notes

    # --- #111 Fed-liquidity schema (flat, gate dict, test == 111) ---
    # Keyed on test == 111 + gate dict, which no other numbers.json has.
    # Top-level keys are pooled_pct (fraction), n, t, dd (stored POSITIVE,
    # unlike #108's negative max_drawdown -- sign flipped here),
    # mean_gross_pct / mean_net_pct (fractions), concentration dict
    # (hhi, episode_share as fractions). Gate dict uses "1_return" keys
    # like #104/#108. Gate score is RECOMPUTED from the gate dict (7/9,
    # all nine rows); the stored gate_score string ("7/8 binding (+check3
    # fail non-binding)") counts binding passes only, per the nine-row
    # convention (cf. the T091 landing correction). The denominator guard
    # does NOT bind (|pooled| $16,916.68 > $500), so the episode share
    # (7.81%) is a genuine diagnostic and IS extracted. Placebo voids on
    # V-2/V-3 but there is no gate pass to void at 7/9 (the #106
    # precedent), so the verdict stays FAIL -- NULL.
    if data.get("test") == 111 and isinstance(data.get("gate"), dict):
        n["return_pct"] = _num(data.get("pooled_pct")) * 100 if isinstance(data.get("pooled_pct"), (int, float)) else None
        n["trades"] = _num(data.get("n"))
        n["t_stat"] = _num(data.get("t"))
        dd = _num(data.get("dd"))
        n["max_drawdown_pct"] = -dd * 100 if isinstance(dd, (int, float)) else None
        ag = _num(data.get("mean_gross_pct"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_pct"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        conc = data.get("concentration")
        if isinstance(conc, dict):
            n["hhi"] = _num(conc.get("hhi"))
            ep = _num(conc.get("episode_share"))
            n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        g = data.get("gate")
        passed = sum(1 for v in g.values() if v is True)
        n["gate_score"] = f"{passed}/9"
        gs = data.get("gate_score")
        if isinstance(gs, str) and gs != n["gate_score"]:
            notes.append(f"stored gate_score {gs} counts binding passes "
                         f"only; recomputed {n['gate_score']} per the "
                         f"nine-row convention")
        notes.append("flat Fed-liquidity schema; fractions normalised to "
                     "pct units; dd stored positive, sign flipped; episode "
                     "share extracted (7.81%, guard does not bind); gate "
                     "recomputed from gate dict (7/9); placebo voids V-2/V-3, "
                     "no pass to void")
        return n, cells, variants, notes

    # --- #110 on-chain-crypto schema (flat, gate dict, legs A/B/C) ---
    # Keyed on test == 110 + legs dict, which no other numbers.json has.
    # Top-level keys are pooled_return (fraction), n_trades,
    # t_per_trade_net, max_drawdown (stored NEGATIVE, like #108),
    # mean_gross_per_trade / mean_net_per_trade (fractions), hhi and
    # episode_share top-level (fractions). Gate dict uses "1_return" keys
    # like #104/#108/#111. Gate score is taken from the stored gate_score
    # (1/9, all nine rows) and cross-checked against a recompute from the
    # gate dict. The denominator guard does NOT bind (|pooled| $38,179.51
    # > $500), so the episode share (33.80%) is a genuine diagnostic and
    # IS extracted. Leg C is diagnostic-only and excluded from the pooled
    # book (A+B = pooled: 2,826 + 477 = 3,303 trades). Placebo is CLEAN
    # (median -415.59%, t >= 2.0 in 0.0%) -- the NULL is licensed.
    if data.get("test") == 110 and isinstance(data.get("legs"), dict):
        n["return_pct"] = _num(data.get("pooled_return")) * 100 if isinstance(data.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_per_trade_net"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown")) * 100 if isinstance(data.get("max_drawdown"), (int, float)) else None
        ag = _num(data.get("mean_gross_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = _num(data.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        g = data.get("gate")
        if isinstance(g, dict):
            passed = sum(1 for v in g.values() if v is True)
            if f"{passed}/9" != n["gate_score"]:
                notes.append(f"stored gate_score {n['gate_score']} disagrees "
                             f"with recomputed {passed}/9")
        notes.append("flat on-chain-crypto schema; fractions normalised to "
                     "pct units; episode share extracted (33.80%, guard "
                     "does not bind); gate from stored gate_score (1/9); "
                     "placebo clean, NULL licensed")
        return n, cells, variants, notes

    # --- #113 github-dev-activity schema (nested pooled dict, gate dict) ---
    # Keyed on test == 113 + pooled dict + a1.median5_pooled_pct, which no
    # other numbers.json has. The pooled dict carries values already in
    # percent units (return_pct, mean_net_pct, mean_gross_pct,
    # max_dd_pct, month_close_max_pct, quarter_close_max_pct,
    # episode_share_pct), unlike the fraction-stored #110 schema -- do NOT
    # multiply by 100. Gate dict uses "1_return" keys with per-test suffixes
    # ("4_avg_gross_gt_cost", "5_n_ge_30"); gate score is taken from the
    # stored gate_score (5/9, all nine rows) and cross-checked against a
    # recompute from the gate dict. The denominator guard does NOT bind
    # (|pooled| $16,204.34 > $500), so the episode share (37.39%) is a
    # genuine diagnostic and IS extracted. The placebo block carries
    # void=true (V-2/V-3 fired) but the verdict is FAIL NULL, not VOID:
    # at 5/9 there is no gate pass to void, per the #106/#111 precedent --
    # design section 6's "VOID if placebo voids, regardless of gate tally"
    # was overruled at landing; the placebo void is recorded in the
    # registry notes as the decisive evidence against the signal.
    if data.get("test") == 113 and isinstance(data.get("pooled"), dict) and isinstance(data.get("a1"), dict) and "median5_pooled_pct" in data["a1"]:
        p = data["pooled"]
        n["return_pct"] = _num(p.get("return_pct"))
        n["trades"] = _num(p.get("n_trades"))
        n["t_stat"] = _num(p.get("t"))
        n["max_drawdown_pct"] = _num(p.get("max_dd_pct"))
        n["avg_gross_pct"] = _num(p.get("mean_gross_pct"))
        n["avg_net_pct"] = _num(p.get("mean_net_pct"))
        n["hhi"] = _num(p.get("hhi"))
        ep = _num(p.get("episode_share_pct"))
        n["episode_share_pct"] = ep if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        g = data.get("gate")
        if isinstance(g, dict):
            passed = sum(1 for v in g.values() if v is True)
            if f"{passed}/9" != n["gate_score"]:
                notes.append(f"stored gate_score {n['gate_score']} disagrees "
                             f"with recomputed {passed}/9")
        notes.append("nested pooled-dict schema; values already in pct units; "
                     "episode share extracted (37.39%, guard does not bind); "
                     "gate from stored gate_score (5/9); placebo fired V-2/V-3, "
                     "verdict FAIL NULL per #106/#111 precedent (no pass to void)")
        return n, cells, variants, notes

    # --- #115 polymarket-odds schema (flat, concentration dict, block_sums_d) ---
    # Keyed on test == 115 + concentration dict + block_sums_d, which no
    # other numbers.json has. All rates are stored as FRACTIONS (pooled_pct,
    # mean_net_pct, mean_gross_pct, concentration shares) -- multiply by 100
    # to normalise to pct units, unlike #113's already-pct pooled dict.
    # The drawdown "dd" is stored as a POSITIVE fraction (a magnitude,
    # 0.2324), unlike #110's negative -- negate it. The gate dict uses
    # "1_return" keys; the stored gate_score is the string "1/8 binding
    # (+check3 pass non-binding)" -- binding passes only (check 5).
    # Per the nine-row convention (cf. the T091 landing correction and
    # the T111 branch), n["gate_score"] is RECOMPUTED from the gate dict
    # over all nine rows: checks 3 and 5 pass, so 2/9. Corrected in
    # generator v28 (Claude proof-check, 2026-12-02); the stored string
    # is left untouched in numbers.json. The denominator guard
    # does NOT bind (|pooled| $1,751.82 > $500), so the episode share
    # (20.44%) is a genuine diagnostic and IS extracted. HHI is on
    # gross-dollar winners per the engine (0.0133); the net-dollar-winner
    # variant is 0.0142 -- both pass the 0.08 bar, so the gate outcome is
    # unaffected. Placebo is CLEAN (median -$1,755.76, t >= 2.0 in 0.0%).
    if data.get("test") == 115 and isinstance(data.get("concentration"), dict) and isinstance(data.get("block_sums_d"), list):
        n["return_pct"] = _num(data.get("pooled_pct")) * 100 if isinstance(data.get("pooled_pct"), (int, float)) else None
        n["trades"] = _num(data.get("n"))
        n["t_stat"] = _num(data.get("t"))
        dd = _num(data.get("dd"))
        n["max_drawdown_pct"] = -dd * 100 if isinstance(dd, (int, float)) else None
        an = _num(data.get("mean_net_pct"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        ag = _num(data.get("mean_gross_pct"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        c = data["concentration"]
        n["hhi"] = _num(c.get("hhi"))
        ep = _num(c.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        g = data.get("gate")
        if isinstance(g, dict):
            passed = sum(1 for v in g.values() if v is True)
            n["gate_score"] = f"{passed}/9"
            stored = data.get("gate_score", "")
            if stored != n["gate_score"]:
                notes.append(f"stored gate_score {stored!r} counts binding "
                             f"passes only; recomputed {n['gate_score']} per "
                             f"the nine-row convention")
        notes.append("flat polymarket schema; fractions normalised to pct "
                     "units; dd stored as a positive magnitude, negated; "
                     "episode share extracted (20.44%, guard does not bind); "
                     "gate recomputed 2/9 from gate dict (stored 1/8 binding counts "
                     "binding passes only); "
                     "placebo clean, NULL licensed")
        return n, cells, variants, notes

    # --- #112 crowded-shorts schema (nested stats dict, top-level gate) ---
    # Keyed on test == 112 + stats dict + formations dict, which no other
    # numbers.json has. The stats dict carries values already in percent
    # units (pooled_ret_pct, mean_net_pct, avg_gross_pct,
    # max_dd_pct_peak, month_close_share_pct, quarter_close_share_pct,
    # episode_share_pct) -- do NOT multiply by 100, unlike #110/#115
    # fraction-stored schemas. Two drawdowns are stored: max_dd_pct_peak
    # (-25.56%, the BINDING one, peak-convention equity curve) and
    # max_dd_pct_book (-31.51%, book-based); the binding peak figure is
    # extracted. Gate score is taken from the stored gate_score (7/9, all
    # nine rows) and cross-checked against a recompute from the gate dict.
    # The denominator guard does NOT bind (|pooled| $7,006.81 > $500), so
    # the episode share (23.37%, trades open on one date per the ruler's
    # definition) is a genuine diagnostic and IS extracted. The placebo
    # block carries void=true (V-2/V-3 fired) but the verdict is FAIL NULL,
    # not VOID: design D-3, amended BEFORE any run, requires all 8 binding
    # checks to pass AND a placebo trigger for VOID; at 7/9 (DD fails)
    # there is no pass to void -- the #106/#111/#113 precedent, frozen into
    # this design rather than applied at landing.
    if data.get("test") == 112 and isinstance(data.get("stats"), dict) and isinstance(data.get("formations"), dict):
        s = data["stats"]
        n["return_pct"] = _num(s.get("pooled_ret_pct"))
        n["trades"] = _num(s.get("n"))
        n["t_stat"] = _num(s.get("t"))
        n["max_drawdown_pct"] = _num(s.get("max_dd_pct_peak"))
        n["avg_gross_pct"] = _num(s.get("avg_gross_pct"))
        n["avg_net_pct"] = _num(s.get("mean_net_pct"))
        n["hhi"] = _num(s.get("hhi"))
        ep = _num(s.get("episode_share_pct"))
        n["episode_share_pct"] = ep if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        g = data.get("gate")
        if isinstance(g, dict):
            passed = sum(1 for v in g.values() if v is True)
            if f"{passed}/9" != n["gate_score"]:
                notes.append(f"stored gate_score {n['gate_score']} disagrees "
                             f"with recomputed {passed}/9")
        notes.append("nested stats-dict schema; values already in pct units; "
                     "DD is the binding peak figure (-25.56%); episode share "
                     "extracted (23.37%, guard does not bind); gate from stored "
                     "gate_score (7/9); placebo fired V-2/V-3, verdict FAIL "
                     "NULL per design D-3 (no pass to void)")
        return n, cells, variants, notes

    # --- #102 ML-fundamentals schema (flat, gate dict, legs_a0, a1, a2) ---
    # Keyed on test == 102 + legs_a0, which no other numbers.json has.
    # All per-trade pcts and shares are stored as fractions; max_drawdown
    # is stored negative. Gate score taken from the stored gate_score
    # (4/9, all nine rows). Episode share is stored as a fraction (1.54)
    # and is a denominator artefact of the near-zero pooled total
    # (report: diagnostic only) — extracted verbatim, as with CTRL-B.
    if data.get("test") == 102 and isinstance(data.get("legs_a0"), dict):
        n["return_pct"] = _num(data.get("pooled_return")) * 100 if isinstance(data.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_per_trade_net"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown")) * 100 if isinstance(data.get("max_drawdown"), (int, float)) else None
        ag = _num(data.get("mean_gross_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = _num(data.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        n["gate_score"] = data.get("gate_score")
        notes.append("flat ML schema; fractions normalised to pct units; "
                     "episode share extracted verbatim (154.08%, denominator "
                     "artefact, diagnostic only); gate from stored "
                     "gate_score (4/9)")
        return n, cells, variants, notes

    # --- #101 GDELT-news schema (flat, checks dict c1..c9, tally_9row) ---
    # Keyed on tally_9row + checks.c1_return_pos, which no other
    # numbers.json has. All per-trade pcts are stored as fractions;
    # max_dd is stored POSITIVE (sign flipped here, per the #90 branch).
    # The denominator guard binds (|pooled| $83.25 < $500), so the
    # concentration shares are denominator artifacts and are NOT
    # extracted (W7 was judged on HHI alone, per the F-12 precedent).
    # Gate score taken from the stored tally_9row (2/9, all nine rows).
    if isinstance(data.get("tally_9row"), str) and isinstance(data.get("checks"), dict) and "c1_return_pos" in data["checks"]:
        n["return_pct"] = _num(data.get("pooled_ret")) * 100 if isinstance(data.get("pooled_ret"), (int, float)) else None
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t"))
        n["max_drawdown_pct"] = -_num(data.get("max_dd")) * 100 if isinstance(data.get("max_dd"), (int, float)) else None
        ag = _num(data.get("avg_gross_ret"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_ret"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        conc = data.get("concentration")
        if isinstance(conc, dict):
            n["hhi"] = _num(conc.get("hhi"))
        n["gate_score"] = data.get("tally_9row")
        notes.append("flat checks-dict schema; fractions normalised to pct "
                     "units; max_dd sign flipped (stored positive); episode "
                     "share not extracted (denominator guard binds); gate "
                     "from stored tally_9row (2/9)")
        return n, cells, variants, notes

    # --- #100 index-reconstitution schema (nested gate dict) ---
    # Keyed on counts.candidate_signals, which no other numbers.json has.
    # All per-trade pcts and shares are stored as fractions; max_dd is
    # stored negative. Tally note: the engine's 9 checks include
    # month_breadth_ge_12 in place of the benchmark row; benchmark vs cash
    # also passes (+29.01% vs 0%), so the all-nine-rows tally is 9/9
    # either way (engine score 9, n_binding 9, failing_checks empty).
    if isinstance(data.get("counts"), dict) and "candidate_signals" in data["counts"]:
        g = data["gate"]
        n["return_pct"] = _num(g.get("pooled_return")) * 100 if isinstance(g.get("pooled_return"), (int, float)) else None
        n["trades"] = _num(g.get("n"))
        n["t_stat"] = _num(g.get("t_stat"))
        n["max_drawdown_pct"] = _num(g.get("max_dd")) * 100 if isinstance(g.get("max_dd"), (int, float)) else None
        ag = _num(g.get("mean_gross_pct_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(g.get("mean_net_pct_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(g.get("hhi"))
        ep = _num(g.get("episode_share"))
        n["episode_share_pct"] = ep * 100 if isinstance(ep, (int, float)) else None
        n["gate_score"] = f"{_num(g.get('score'))}/{_num(g.get('n_binding'))}"
        notes.append("nested gate dict schema; fractions normalised to pct "
                     "units; gate 9/9 (engine score 9, n_binding 9)")
        return n, cells, variants, notes

    # --- #99 term-structure-vol schema (oos dict, gate_ruler_v2 list,
    # back-tenor shuffle) ---
    # Keyed on placebo_back_tenor_shuffle, which #95's and #98's numbers
    # lack, so this branch runs before the #95 branch below. Same field
    # units as #95 (return/DD/avg_net in pct units; episode share pct
    # units). Unlike #95/#98, the denominator guard binds here (|pooled|
    # $20.31 < $500), so the episode share is a denominator artifact and
    # is NOT extracted (W7 was judged on HHI alone, per the F-12 precedent).
    if isinstance(data.get("oos"), dict) and "placebo_back_tenor_shuffle" in data:
        oos = data["oos"]
        n["return_pct"] = _num(oos.get("return_pct"))
        n["trades"] = _num(oos.get("n"))
        n["t_stat"] = _num(oos.get("t_stat"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown_pct"))
        n["avg_net_pct"] = _num(oos.get("avg_net_pct"))
        n["hhi"] = _num(data.get("hhi_pooled"))
        if not data.get("denominator_guard_binds"):
            ep = data.get("episode_pooled")
            if isinstance(ep, dict):
                n["episode_share_pct"] = _num(ep.get("max_episode_share"))
        n["top5_share_pct"] = _num(data.get("top5_pct_of_net_diagnostic"))
        n["win_rate_pct"] = (
            _num(oos.get("win_rate")) * 100
            if isinstance(oos.get("win_rate"), (int, float)) else None)
        n["profit_factor"] = _num(oos.get("profit_factor"))
        gr = data["gate_ruler_v2"]
        passed = sum(1 for c in gr if isinstance(c, dict) and c.get("pass") is True)
        n["gate_score"] = f"{passed}/{len(gr)}"
        notes.append("oos dict schema; gate recomputed from gate_ruler_v2 "
                     "rows (5/9 all rows; 5/8 binding); episode share not "
                     "extracted (denominator guard binds)")
        return n, cells, variants, notes

    # --- #98 vol-book-v3 schema (oos dict, gate_ruler_v2 list, call-leg
    # pairing shuffle) ---
    # Keyed on placebo_call_leg_pairing_shuffle, which #95's numbers lack,
    # so this branch runs before the #95 branch below. Same field units as
    # #95 (return/DD/avg_net in pct units; episode share pct units).
    if isinstance(data.get("oos"), dict) and "placebo_call_leg_pairing_shuffle" in data:
        oos = data["oos"]
        n["return_pct"] = _num(oos.get("return_pct"))
        n["trades"] = _num(oos.get("n"))
        n["t_stat"] = _num(oos.get("t_stat"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown_pct"))
        n["avg_net_pct"] = _num(oos.get("avg_net_pct"))
        n["hhi"] = _num(data.get("hhi_pooled"))
        ep = data.get("episode_pooled")
        if isinstance(ep, dict):
            n["episode_share_pct"] = _num(ep.get("max_episode_share"))
        n["top5_share_pct"] = _num(data.get("top5_pct_of_net_diagnostic"))
        n["win_rate_pct"] = (
            _num(oos.get("win_rate")) * 100
            if isinstance(oos.get("win_rate"), (int, float)) else None)
        n["profit_factor"] = _num(oos.get("profit_factor"))
        gr = data["gate_ruler_v2"]
        passed = sum(1 for c in gr if isinstance(c, dict) and c.get("pass") is True)
        n["gate_score"] = f"{passed}/{len(gr)}"
        notes.append("oos dict schema; gate recomputed from gate_ruler_v2 "
                     "rows (2/9 all rows; 2/8 binding)")
        return n, cells, variants, notes

    # --- #95 vol-book-v2 schema (oos dict, gate_ruler_v2 list) ---
    if isinstance(data.get("oos"), dict) and isinstance(data.get("gate_ruler_v2"), list):
        oos = data["oos"]
        n["return_pct"] = _num(oos.get("return_pct"))
        n["trades"] = _num(oos.get("n"))
        n["t_stat"] = _num(oos.get("t_stat"))
        # max_drawdown_pct already stored negative, pct units
        n["max_drawdown_pct"] = _num(data.get("max_drawdown_pct"))
        # avg_net_pct is pct units (5.98 dollars on a $10k book = 0.0598%)
        n["avg_net_pct"] = _num(oos.get("avg_net_pct"))
        n["hhi"] = _num(data.get("hhi_pooled"))
        ep = data.get("episode_pooled")
        if isinstance(ep, dict):
            n["episode_share_pct"] = _num(ep.get("max_episode_share"))
        n["top5_share_pct"] = _num(data.get("top5_pct_of_net_diagnostic"))
        n["win_rate_pct"] = (
            _num(oos.get("win_rate")) * 100
            if isinstance(oos.get("win_rate"), (int, float)) else None)
        n["profit_factor"] = _num(oos.get("profit_factor"))
        # Gate tally, all-nine-rows convention (#86/#90/#91/#92/#93):
        # count passes across the nine gate_ruler_v2 rows, including the
        # non-binding benchmark check when it passes. 6/9 here (5/8 binding).
        gr = data["gate_ruler_v2"]
        passed = sum(1 for c in gr if isinstance(c, dict) and c.get("pass") is True)
        n["gate_score"] = f"{passed}/{len(gr)}"
        notes.append("oos dict schema; gate recomputed from gate_ruler_v2 "
                     "rows (6/9 all rows; 5/8 binding)")
        return n, cells, variants, notes

    # --- #90 PEAD flat schema (fractions for per-trade pcts and shares) ---
    if "pooled_return_pct" in data and "n_trades" in data:
        n["return_pct"] = _num(data.get("pooled_return_pct"))
        n["trades"] = _num(data.get("n_trades"))
        n["t_stat"] = _num(data.get("t_stat_net"))
        dd = _num(data.get("max_drawdown_pct"))
        n["max_drawdown_pct"] = -dd if isinstance(dd, (int, float)) else None
        n["sharpe"] = _num(data.get("sharpe_per_trade_diag"))
        ag = _num(data.get("mean_gross_pct_per_trade"))
        n["avg_gross_pct"] = ag * 100 if isinstance(ag, (int, float)) else None
        an = _num(data.get("mean_net_pct_per_trade"))
        n["avg_net_pct"] = an * 100 if isinstance(an, (int, float)) else None
        n["hhi"] = _num(data.get("hhi"))
        ep = data.get("episode_share_diag")
        n["episode_share_pct"] = (
            _num(ep) * 100 if isinstance(ep, (int, float)) else None)
        t5 = data.get("top5_gross_share_diag")
        n["top5_share_pct"] = (
            _num(t5) * 100 if isinstance(t5, (int, float)) else None)
        gs = data.get("gate_score")
        if isinstance(gs, str) and re.match(r"\d+/\d+$", gs):
            n["gate_score"] = gs
        notes.append("per-trade pcts and shares stored as fractions; "
                     "drawdown stored positive; all normalised")
        return n, cells, variants, notes

    # --- #87 variants schema ---
    if isinstance(data.get("variants"), dict):
        variants = {}
        for key in ("87a", "87b", "87c"):
            v = data["variants"].get(key)
            if not isinstance(v, dict):
                continue
            c = v.get("combined", {})
            variants[key] = {
                "risk_split": v.get("risk_split"),
                "return_pct": _num(c.get("total_return_pct")),
                "trades": _num(c.get("n_trades")),
                "t_stat": _num(c.get("t_stat_net")),
                "max_drawdown_pct": _num(c.get("max_dd_pct")),
                "hhi": _num(c.get("hhi")),
                "episode_share_pct": _num(c.get("episode_share")),
                "episode_share_pct_x100": (
                    _num(c.get("episode_share")) * 100
                    if isinstance(c.get("episode_share"), (int, float)) else None),
                "avg_gross_pct": _num(c.get("avg_gross_pct_per_trade")),
                "avg_net_pct": _num(c.get("avg_net_pct_per_trade")),
            }
        # combined headline = 87a (50/50 baseline); full per-variant table in variants
        if "87a" in variants:
            for k in ("return_pct", "trades", "t_stat", "max_drawdown_pct",
                      "hhi", "avg_gross_pct", "avg_net_pct"):
                n[k] = variants["87a"][k]
            n["episode_share_pct"] = variants["87a"]["episode_share_pct_x100"]
        return n, cells, variants, notes

    # --- GARCH filtered-pooled schema ---
    if isinstance(pooled, dict) and "filtered" in pooled:
        f = pooled["filtered"]
        poos = f.get("pooled_oos", {}) if isinstance(f, dict) else {}
        n["return_pct"] = _num(poos.get("total_return_pct"))
        n["trades"] = _num(poos.get("trades"))
        n["max_drawdown_pct"] = _num(poos.get("max_drawdown_pct"))
        n["avg_gross_pct"] = _num(poos.get("avg_trade_gross_pct"))
        n["win_rate_pct"] = _num(poos.get("win_rate"))
        n["profit_factor"] = _num(poos.get("profit_factor"))
        return n, cells, variants, notes

    # --- Strangle / put-write flat schema (oos dict + top-level fields) ---
    oos = data.get("oos")
    if isinstance(oos, dict) and "n" in oos:
        n["return_pct"] = _num(oos.get("return_pct"))
        n["trades"] = _num(oos.get("n"))
        n["t_stat"] = _num(oos.get("t_stat"))
        n["avg_net_pct"] = _num(oos.get("avg_net_pct"))
        n["win_rate_pct"] = _num(oos.get("win_rate"))
        n["profit_factor"] = _num(oos.get("profit_factor"))
        n["max_drawdown_pct"] = _num(data.get("max_drawdown_pct"))
        n["top5_share_pct"] = _num(data.get("top5_pct_of_net"))
        n["hhi"] = _share_dict(data.get("hhi_pooled"))
        n["episode_share_pct"] = _share_dict(data.get("episode_pooled"))
        n["t_stat"] = _num(data.get("significance_t_stat")) or n["t_stat"]
        gw = data.get("gate_w")
        if isinstance(gw, list):
            binding = [c for c in gw if isinstance(c, dict)
                       and not c.get("non_binding")]
            passed = sum(1 for c in binding if c.get("pass") is True)
            n["gate_score"] = f"{passed}/{len(binding)}"
        gr = data.get("gate_ruler_v2")
        if isinstance(gr, dict) and gr.get("n_binding_passed") is not None:
            n["gate_score"] = (f"{gr.get('n_binding_passed')}/"
                               f"{gr.get('n_binding')}")
        elif isinstance(gr, list):
            binding = [c for c in gr if isinstance(c, dict)
                       and not c.get("non_binding")]
            passed = sum(1 for c in binding if c.get("pass") is True)
            n["gate_score"] = f"{passed}/{len(binding)}"
        gbp = data.get("gate_binding_pass")
        if isinstance(gbp, str) and re.match(r"\d+/\d+$", gbp.strip()):
            n["gate_score"] = gbp.strip()
        return n, cells, variants, notes

    # --- Protocol 1 / Framework W cells schema ---
    cl = data.get("cells")
    _cells_recognisable = (
        isinstance(cl, dict)
        and any(isinstance(c, dict)
                and ("out_of_sample" in c or "blocks" in c or "segments" in c)
                for c in cl.values()))
    if isinstance(cl, dict) and (data.get("overall_verdict") is not None
                                 or _cells_recognisable):
        cells = []
        for name, c in cl.items():
            if not isinstance(c, dict):
                continue
            oos_c = c.get("out_of_sample") or {}
            # W-schema cells carry blocks instead of an OOS summary
            if not oos_c and isinstance(c.get("blocks"), list):
                bl = c["blocks"]
                oos_c = {
                    "trades": sum(b.get("trades", 0) for b in bl
                                  if isinstance(b, dict)),
                }
                notes.append(f"cell {name}: OOS trades summed over "
                             f"{len(bl)} walk-forward blocks (return not summed)")
            if oos_c:
                cells.append({
                    "cell": name,
                    "trades_oos": _num(oos_c.get("trades")),
                    "return_pct_oos": _num(oos_c.get("total_return_pct")),
                    "avg_gross_pct_oos": _num(oos_c.get("avg_trade_gross_pct")),
                    "max_drawdown_pct_oos": _num(oos_c.get("max_drawdown_pct")),
                })
        # funding-carry cells use segments instead of out_of_sample
        if not cells:
            for name, c in cl.items():
                if isinstance(c, dict) and isinstance(c.get("segments"), dict):
                    seg = (c["segments"].get("out_of_sample")
                       or c["segments"].get("oos") or {})
                    carry = seg.get("carry") or {}
                    cells.append({
                        "cell": name,
                        "trades_oos": _num(carry.get("trades")),
                        "return_pct_oos": None,
                        "avg_gross_pct_oos": None,
                        "max_drawdown_pct_oos": None,
                    })
            if cells:
                notes.append("funding-carry cells: trades from OOS segment carry; "
                             "no pooled return in file")
        n["t_stat"] = _num(data.get("significance_t_stat"))
        return n, cells, variants, notes

    # --- Fitted-pairs / blocked / discovery schemas ---
    if "overall" in data:
        notes.append(f"overall (file): {data.get('overall')}")
        return n, cells, variants, notes
    if data.get("status") in ("BLOCKED", "blocked") or "verdict" in data:
        notes.append(f"status (file): {data.get('status') or data.get('verdict')}")
        return n, cells, variants, notes
    if "formalised" in data:
        notes.append(f"formalised (file): {data.get('formalised')}; "
                     f"qualifiers: {data.get('qualifiers')}")
        return n, cells, variants, notes
    notes.append("no recognised numbers schema in this json; headline only")
    return n, cells, variants, notes


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------
def resolve(root, rel):
    """Resolve a path relative to a root ('projects/ai-trading' etc.) to an
    absolute path under ~/workspace/projects. Returns None for null rel."""
    if rel is None:
        return None
    return WS / root / rel


def find_trade_csvs(entry):
    """Mechanically list trade CSVs sitting next to the entry's report or
    numbers file. Only files that exist are listed."""
    found = []
    seen_dirs = set()
    for key in ("numbers_json", "report_md"):
        rel = entry["paths"].get(key)
        p = resolve(entry["root"], rel)
        if p is not None and p.parent not in seen_dirs:
            seen_dirs.add(p.parent)
            for csv in sorted(p.parent.glob("*.csv")):
                if re.search(r"(^|_)trades(_|\.)", csv.name):
                    found.append(str(csv.relative_to(WS / entry["root"])))
    # #87 keeps per-variant CSVs under results/
    return sorted(set(found))


def verify_arsenal_coverage(entries):
    """Cross-check entry coverage against ARSENAL.md headings. Returns
    (headings_without_entry, entries_without_heading)."""
    text = ARSENAL_MD.read_text()
    headings = []
    for m in re.finditer(r"^#{2,3}\s+(.+)$", text, re.M):
        headings.append(m.group(1).strip())
    problems_headings = []
    # B hunts / discovery rounds / W tests / GZ tests / numbered tests
    want = {}
    for h in headings:
        if h.startswith("Ground-zero test 4 —"):
            # umbrella heading of the v2 section; v2 is its own entry
            want["GZ-04v2"] = h
            continue
        m = re.match(r"B hunt (\d+)", h)
        if m:
            want[f"B-{int(m.group(1)):02d}"] = h
        m = re.match(r"B discovery round (\d+)", h)
        if m:
            want["B-DISC-08"] = h
        m = re.match(r"W test (\d+)", h)
        if m:
            want[f"W-{int(m.group(1)):02d}"] = h
        m = re.match(r"Ground-zero test 4 v(\d+)", h)
        if m:
            want[f"GZ-04v{m.group(1)}"] = h
        m = re.match(r"Ground-zero test (\d+) —", h)
        if m:
            want[f"GZ-{int(m.group(1)):02d}"] = h
        m = re.match(r"Test #(\d+)", h)
        if m:
            want[f"T{int(m.group(1)):03d}"] = h
        if h.startswith("Fitted models"):
            want["FITTED-PAIRS"] = h
    have = {e["id"] for e in entries}
    for eid, h in sorted(want.items()):
        if eid not in have:
            problems_headings.append((eid, h))
    entries_without = [e["id"] for e in entries
                       if e["id"] not in want and e["status"] == "completed"
                       and not e["id"].startswith(("R", "BASE"))]
    # fallback: an entry counts as headed if its title (minus parentheticals)
    # appears verbatim in ARSENAL.md — covers T074/T075, whose headings are
    # "### GARCH vol-regime filter ..." / "### Trailing-window OU ...".
    by_id = {e["id"]: e for e in entries}
    still = []
    for eid in entries_without:
        title = by_id[eid].get("title", "")
        title = re.sub(r"\(.*?\)", "", title).strip()[:45]
        if title and title in text:
            continue
        still.append(eid)
    return problems_headings, still


def build(check_only=False):
    report = {"broken_paths": [], "unparseable_json": [],
              "missing_numbers": [], "notes": []}
    tests = []
    for row in REGISTRY:
        entry = dict(row)
        entry["paths"] = dict(row["paths"])
        paths = entry["paths"]
        # resolve + verify every listed path
        for key, rel in list(paths.items()):
            if key == "extra_jsons":
                for r in rel:
                    p = resolve(entry["root"], r)
                    if not p.exists():
                        report["broken_paths"].append((entry["id"], key, r))
                continue
            if rel is None:
                continue
            p = resolve(entry["root"], rel)
            if not p.exists():
                report["broken_paths"].append((entry["id"], key, rel))
        # mechanical numbers extraction
        numbers = {k: None for k in (
            "return_pct", "trades", "t_stat", "max_drawdown_pct", "sharpe",
            "avg_gross_pct", "avg_net_pct", "hhi", "episode_share_pct",
            "top5_share_pct", "gate_score", "win_rate_pct", "profit_factor")}
        cells = None
        variants = None
        extraction_notes = []
        nj = paths.get("numbers_json")
        if nj is not None:
            p = resolve(entry["root"], nj)
            if p.exists():
                try:
                    data = json.loads(p.read_text())
                except Exception as exc:  # noqa: BLE001 - report, don't crash
                    report["unparseable_json"].append((entry["id"], nj, str(exc)))
                    data = None
                if data is not None:
                    numbers, cells, variants, extraction_notes = extract_numbers(
                        data, subkey=entry.get("numbers_json_subkey"))
            else:
                pass  # already reported in the paths loop above
        entry["numbers"] = numbers
        # Landing correction (2026-11-30, #92 landing): T091's numbers.json
        # gate_score "5/9" counts binding passes only, but the report table
        # and the #86/#90 convention count all nine ruler rows (check 3,
        # benchmark vs cash 0%, passes at +8.90%). 5 binding + 1 = 6/9.
        if entry["id"] == "T091":
            entry["numbers"]["gate_score"] = "6/9"
        entry["cells"] = cells
        entry["variants"] = variants
        entry["trades_csv"] = find_trade_csvs(entry)
        if extraction_notes:
            entry.setdefault("notes", "")
            entry["notes"] = (entry["notes"] + " | " + " ".join(extraction_notes)).strip(" |")
        # record null-field gaps
        nulls = [k for k, v in numbers.items() if v is None]
        _no_numbers_expected = any(
            note.startswith(("formalised", "status (file)", "overall (file)"))
            for note in extraction_notes)
        if (nj is not None and len(nulls) >= 10 and not cells and not variants
                and not _no_numbers_expected):
            report["missing_numbers"].append(
                (entry["id"], "numbers json carries almost no standard fields; "
                 "headline only", nulls))
        tests.append(entry)

    # project docs: verify paths exist
    docs = []
    for d in PROJECT_DOCS:
        dd = dict(d)
        p = WS / d["path"]
        dd["exists"] = p.exists()
        if not p.exists():
            report["broken_paths"].append(("project_docs", d["id"], d["path"]))
        docs.append(dd)

    # non-tests: verify paths exist
    non_tests = []
    for nt in NON_TESTS:
        item = dict(nt)
        item["paths"] = dict(nt["paths"])
        for key, rel in list(item["paths"].items()):
            if rel is None:
                continue
            p = resolve(item["root"], rel)
            if not p.exists():
                report["broken_paths"].append((item["id"], key, rel))
        non_tests.append(item)

    # ARSENAL.md coverage cross-check
    headings_missing, entries_unheaded = verify_arsenal_coverage(tests)
    report["arsenal_headings_without_entry"] = headings_missing
    report["entries_without_heading"] = entries_unheaded

    completed = sum(1 for t in tests if t["status"] == "completed")
    pinned = sum(1 for t in tests if t["status"] == "pinned")
    index = {
        "schema_version": 1,
        "generator": "build_tests_index.py",
        "generator_version": GENERATOR_VERSION,
        "source_of_truth_note": (
            "ARSENAL.md remains the narrative record. This file is the "
            "queryable one: same verdicts, same numbers, no relabelling. "
            "Regenerate with build_tests_index.py; never hand-edit."),
        "roots": {
            "tests": "projects/ai-trading",
            "hub": "projects/arsenal",
            "note": ("Two sibling roots, deliberately unmerged (STRUCTURE.md "
                     "reorganisation is parked). Tests live under "
                     "projects/ai-trading/ (arsenal/ subfolder, plus the "
                     "pre-Round-1 baselines in the ai-trading/ root). Hub docs "
                     "live under projects/arsenal/."),
        },
        "counts": {
            "tests_total": len(tests),
            "tests_completed": completed,
            "tests_pinned": pinned,
            "tests_admitted": 0,
            "findings": len(FINDINGS),
            "project_docs": len(docs),
            "non_test_items": len(non_tests),
        },
        "count_reconciliation": (
            "116 completed test units + 2 controls (CTRL-A, CTRL-B) + 0 pinned = 118 entries. The brief "
            "asserted 87 completed; the difference is +5, all explained by "
            "counting granularity, not missing tests: (a) the pre-Round-1 "
            "framework baselines are 6 distinct rules here (H1/H2 momentum, "
            "H1/H2 mean reversion, timing, regime-switching) where the old "
            "dashboard Test Log counted H1 and H2 as 2 units (+4); (b) 'B "
            "discovery round 8' is a distinct discovery unit with its own "
            "source files (discovery_round8), not the same as B hunt 8 "
            "(discovery_round5) (+1). The brief's own arithmetic (69 + 10 + "
            "4 + 3) is 86, not 87. Pre-batch units here: 74 (35 round weapons "
            "+ 6 baselines + 22 B hunts + 1 B discovery round 8 + 3 W tests + "
            "6 ground-zero + 1 fitted pairs). Batch 70-79: 10. #80-83: 4. "
            "#84, #85, #86, #87, #88, #89, #90, #91, #92, #93, #94, #95, #96, #97, #98, #99, #100, #101, #102, #104, #105, #106, #108, #110, #111, #112, #113, #115: 28. Total 74 + 10 + 4 + 28 = 116 test units; + 2 controls = 118 entries. Numbering gaps are documented, not missing tests: T107 is in flight (no row yet); T109 and T116 were blocked pre-run and have findings (F-39, F-46) but no rows, per the no-run-no-row convention; T114 was declined before dispatch (no limited test on the 478-day COIN-M window \u2014 see the Bybit probe), so it has neither a row nor a finding."),
        "tests": tests,
        "project_docs": docs,
        "non_tests": non_tests,
        "findings_file": "findings.json",
    }
    findings_doc = {
        "schema_version": 1,
        "generator": "build_tests_index.py",
        "note": ("Standing findings, tracked separately from tests and linked "
                 "both ways: each finding names the tests that established or "
                 "reinforced it, and each test row can be filtered by the "
                 "findings it supports. Seeded ONLY from statements explicitly "
                 "in ARSENAL.md or a design doc; candidates that could not be "
                 "verified to that standard are listed under "
                 "candidates_not_seeded, not asserted here."),
        "findings": FINDINGS,
        "candidates_not_seeded": [
            {
                "candidate": ("91 of 126 relabelled verdict entries are "
                              "INCONCLUSIVE — three-quarters of the verdict "
                              "history was 'not enough data to tell', not 'no edge'."),
                "why_not_seeded": ("The counts (25 NULL / 91 INCONCLUSIVE / "
                                   "10 mixed / 126 total) are recorded in "
                                   "MEMORY.md, not stated in ARSENAL.md or a "
                                   "design doc; ARSENAL.md's cutover note states "
                                   "the rule, not the counts."),
            },
            {
                "candidate": ("The variance risk premium is visible in the "
                              "random baseline (5-seed median +16.46%) but the "
                              "30-delta strangle rule does not capture it reliably."),
                "why_not_seeded": ("The numbers are in the v2 json "
                                   "(random_5seed_median_oos_pct 16.46, strategy "
                                   "+27.59% failing on drawdown/concentration), "
                                   "but the lesson as worded was not located "
                                   "verbatim in ARSENAL.md or a design doc."),
            },
            {
                "candidate": ("Concentration is a momentum-selection problem, "
                              "not a universe-size problem (B11)."),
                "why_not_seeded": ("The B11-specific phrasing was not located "
                                   "verbatim; the seeded finding F-04 covers the "
                                   "verified part (concentration is structural "
                                   "to selection)."),
            },
            {
                "candidate": ("Every rearrangement that 'helped' only cut "
                              "trades against a ~0% gross edge."),
                "why_not_seeded": ("Stated in FOUNDATIONS.md / the session "
                                   "record, not in ARSENAL.md or a design doc."),
            },
            {
                "candidate": ("'Trend at breadth is closed' should be held "
                              "PROVISIONAL pending the episode-archetype "
                              "question (whether the C10/month/quarter bars "
                              "apply the same way to always-invested "
                              "multi-month-hold books)."),
                "why_not_seeded": ("A reviewer's judgment (Claude's #87 "
                                   "review, relayed 2026-11-29), not a finding "
                                   "from the test record itself. The "
                                   "positive_control.md amendments it prompted "
                                   "(§5.3 compound row, §5.4 block-shuffle "
                                   "placebo, §6.5 SG Trend Index diagnostic) "
                                   "are recorded in that doc's §9 log."),
            },
        ],
    }

    if not check_only:
        OUT_INDEX.write_text(json.dumps(index, indent=2, sort_keys=False) + "\n")
        OUT_FINDINGS.write_text(json.dumps(findings_doc, indent=2, sort_keys=False) + "\n")

    # ---- verification report ----
    print(f"tests: {len(tests)} total ({completed} completed, {pinned} pinned)")
    print(f"findings: {len(FINDINGS)} seeded")
    print(f"project_docs: {len(docs)}")
    print(f"broken paths: {len(report['broken_paths'])}")
    for b in report["broken_paths"]:
        print(f"  BROKEN: {b[0]} {b[1]} {b[2]}")
    print(f"unparseable json: {len(report['unparseable_json'])}")
    for u in report["unparseable_json"]:
        print(f"  UNPARSEABLE: {u[0]} {u[1]} {u[2]}")
    print(f"arsenal headings without an entry: {len(headings_missing)}")
    for h in headings_missing:
        print(f"  HEADING: {h[0]} :: {h[1]}")
    print(f"entries without a heading (rounds/baselines use section "
          f"headings, not per-test headings): {len(entries_unheaded)}")
    for e in entries_unheaded:
        print(f"  UNHEADED: {e}")
    print(f"headline-only entries (numbers json carries almost no standard "
          f"fields): {len(report['missing_numbers'])}")
    for m in report["missing_numbers"]:
        print(f"  HEADLINE-ONLY: {m[0]} — {m[1]}")
    if not check_only:
        print(f"wrote {OUT_INDEX}")
        print(f"wrote {OUT_FINDINGS}")
    return 0 if not report["broken_paths"] and not report["unparseable_json"] else 1


if __name__ == "__main__":
    sys.exit(build(check_only="--check" in sys.argv))
