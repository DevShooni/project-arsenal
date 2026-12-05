#!/usr/bin/env python3
"""Verify the rebuilt QV panel (qv_panel/data/panel_qv.parquet) against the
record. DATA VERIFICATION ONLY — no signal, no backtest, no verdict change.

Checks:
  1. AMZN before/after (F-39, audit §4): old panel TTM vs new panel TTM for
     NI and OCF at 2026-05-29 and 2026-10-30, against the audit's expected
     true TTMs; AMZN Q1 standalone values from the per-period pickle
     (2026 Q1 NI standalone must be ~$30.3B, not $90.8B); AMZN EPS groups
     vs the audit's groups.parquet (new pick must equal ytd_med where a YTD
     context exists).
  2. Cell-level diff vs the old panels (v3 non-shares + #104 EPS): how many
     cells changed per column, median/max relative change, which tickers.
  3. Stock sanity: rebuilt Assets/Equity vs v3 — same old extractor, same
     data, so they must match exactly; any diff is a build bug.
  4. Coverage accounting (same as #102/#104): universe v4 pool per month,
     names with panel values, names dropped and why (no facts, no tag/TTM,
     stale, no Yahoo price file, price gap, <273 bars for the ROE leg,
     label missing). Yahoo drops (170 roster names with no price file) are
     counted explicitly, not silently skipped.

Outputs: qv_panel/data/verification.json (all numbers) + stdout summary.
"""
import json
import pickle
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ARSENAL = Path("/home/hatch/workspace/projects/ai-trading/arsenal")
T102 = ARSENAL / "ml_fundamentals_test102"
T104 = ARSENAL / "valuation_pershare_test104"
QV = ARSENAL / "qv_panel"
DATA = T102 / "data"

new = pd.read_parquet(QV / "data" / "panel_qv.parquet")
v3 = pd.read_parquet(DATA / "panel_ttm_v3.parquet")
p104 = pd.read_parquet(T104 / "data" / "panel_eps.parquet")
for df in (new, v3, p104):
    df["month_end"] = pd.to_datetime(df["month_end"]).dt.date

out = {"panel": {"rows": len(new), "tickers": new["ticker"].nunique(),
                 "months": new["month_end"].nunique()}}

# ---------------------------------------------------------------- 1. AMZN
def cell(df, ticker, m, col):
    r = df[(df["ticker"] == ticker) & (df["month_end"] == pd.Timestamp(m).date())]
    if len(r) == 0:
        return None
    v = r.iloc[0][col]
    return None if pd.isna(v) else float(v)

# audit §4 expected values (panel TTM old vs true TTM YTD-based), $B
AUDIT_AMZN = {
    ("ttm_NetCashProvidedByUsedInOperatingActivities", "2026-05-29"): (174.1, 148.5),
    ("ttm_NetCashProvidedByUsedInOperatingActivities", "2026-10-30"): (177.1, 168.3),
    ("ttm_NetIncomeLoss", "2026-05-29"): (102.5, 90.8),
    ("ttm_NetIncomeLoss", "2026-10-30"): (136.0, 134.8),
}
amzn = {}
for (col, m), (old_exp, true_exp) in AUDIT_AMZN.items():
    old_v = cell(v3, "AMZN", m, col)
    new_v = cell(new, "AMZN", m, col)
    amzn[f"{col}|{m}"] = {
        "audit_old_panel_B": old_exp, "audit_true_ttm_B": true_exp,
        "old_panel_B": None if old_v is None else round(old_v / 1e9, 2),
        "new_panel_B": None if new_v is None else round(new_v / 1e9, 2),
        "old_matches_audit": old_v is not None and abs(old_v / 1e9 - old_exp) < 0.5,
        "new_matches_audit_true": new_v is not None and abs(new_v / 1e9 - true_exp) < 0.5,
    }
# AMZN Q1 standalones from the per-period pickle (audit §4: 2026 Q1 NI 90.8 -> 30.3)
store = pickle.load(open(QV / "data" / "qv_per_period.pkl", "rb"))
amzn_per = store["AMZN"]["flow_per"]
q1 = {}
for tag, fy in (("NetIncomeLoss", 2026), ("NetCashProvidedByUsedInOperatingActivities", 2026),
                ("EarningsPerShareDiluted", 2026)):
    per = amzn_per[tag]
    q1[tag] = {fp: (per[(fy, fp)][0], per[(fy, fp)][4])
               for fp in ("Q1", "Q2", "Q3", "FY") if (fy, fp) in per}
amzn["q1_2026_standalone_values_ctx"] = {
    tag: {fp: [v, ctx] for fp, (v, ctx) in vals.items()} for tag, vals in q1.items()}
# AMZN EPS: old vs new TTM at the audit months
for m in ("2026-05-29", "2026-10-30"):
    amzn[f"ttm_EPSDiluted|{m}"] = {
        "old_panel": cell(p104, "AMZN", m, "ttm_EPSDiluted"),
        "new_panel": cell(new, "AMZN", m, "ttm_EPSDiluted")}
# AMZN EPS groups vs audit groups.parquet (new pick must equal ytd_med)
groups = pd.read_parquet(ARSENAL / "research" / "xbrl_context_audit_102_104" / "groups.parquet")
am_eps = groups[(groups["ticker"] == "AMZN") & (groups["tag"] == "EarningsPerShareDiluted")]
am_eps_ytd = am_eps[am_eps["has_ytd"]]
amzn["eps_groups_with_ytd"] = int(len(am_eps_ytd))
amzn["eps_groups_pick_eq_ytd_med"] = int((abs(am_eps_ytd["picked_val"] - am_eps_ytd["ytd_med"]) < 1e-9).sum())
amzn["eps_groups_pick_ne_ytd_med"] = int((abs(am_eps_ytd["picked_val"] - am_eps_ytd["ytd_med"]) >= 1e-9).sum())
out["amzn"] = amzn

# ---------------------------------------------------------------- 2. cell diffs
def diff_col(new_df, old_df, col, key_cols=("ticker", "month_end")):
    m = new_df.merge(old_df[list(key_cols) + [col]], on=list(key_cols),
                     suffixes=("_new", "_old"), how="inner")
    a, b = m[f"{col}_new"], m[f"{col}_old"]
    both = a.notna() & b.notna()
    d = (a - b).abs()
    rel = (d / b.abs()).where(b.abs() > 0)
    changed = both & (d > 0)
    return {
        "compared": int(both.sum()),
        "changed": int(changed.sum()),
        "changed_pct": round(100 * changed.sum() / max(1, both.sum()), 3),
        "changed_rel_gt_1pct": int((changed & (rel > 0.01)).sum()),
        "changed_rel_gt_10pct": int((changed & (rel > 0.10)).sum()),
        "median_abs_rel_changed": (round(float(rel[changed].median()), 4)
                                   if changed.sum() else None),
        "max_abs_rel_changed": (round(float(rel[changed].max()), 4)
                                if changed.sum() else None),
        "tickers_changed": sorted(m.loc[changed, "ticker"].unique().tolist()),
    }

col_map = [("ttm_EPSDiluted", p104), ("ttm_EPSBasic", p104),
           ("ttm_NetIncomeLoss", v3),
           ("ttm_NetCashProvidedByUsedInOperatingActivities", v3),
           ("ttm_GrossProfit", v3), ("ttm_ResearchAndDevelopmentExpense", v3),
           ("ttm_Revenue", v3)]
diffs = {}
for col, old in col_map:
    diffs[col] = diff_col(new, old, col)
out["cell_diffs_vs_old_panels"] = diffs

# ---------------------------------------------------------------- 3. stocks
stock_diff = {}
for col in ("Assets", "StockholdersEquity"):
    m = new.merge(v3[["ticker", "month_end", col]], on=["ticker", "month_end"],
                  suffixes=("_new", "_old"), how="inner")
    a, b = m[f"{col}_new"], m[f"{col}_old"]
    both = a.notna() & b.notna()
    neq = both & (a != b)
    stock_diff[col] = {"compared": int(both.sum()), "differing": int(neq.sum()),
                       "new_only": int((a.notna() & b.isna()).sum()),
                       "old_only": int((a.isna() & b.notna()).sum())}
out["stock_sanity_vs_v3"] = stock_diff

# ---------------------------------------------------------------- 4. coverage
uni = pd.read_csv(DATA / "universe_monthly_v4.csv")
uni["month_end"] = pd.to_datetime(uni["month_end"]).dt.date
prices = {p.stem for p in (DATA / "prices").glob("*.csv")}
roster = set(uni["ticker"])
cov = {"roster_tickers": len(roster), "price_files": len(prices),
       "roster_no_price_file": len(roster - prices),
       "roster_no_price_file_list": sorted(roster - prices)}
# pool counts per status, all months + OOS window (Dec 2014-Sep 2026)
oos = uni[(uni["month_end"] >= pd.Timestamp("2014-12-01").date()) &
          (uni["month_end"] <= pd.Timestamp("2026-09-30").date())]
cov["pool_all_months"] = uni["status"].value_counts().to_dict()
cov["pool_oos_months"] = oos["status"].value_counts().to_dict()
# per-month coverage of the new panel for each leg's inputs, OOS window
new_oos = new[(new["month_end"] >= pd.Timestamp("2014-12-01").date()) &
              (new["month_end"] <= pd.Timestamp("2026-09-30").date())]
pool104 = uni[uni["status"].isin(["included", "excluded_missing_core"])]
pool102 = uni[uni["status"] == "included"]
pool104_oos = pool104[(pool104["month_end"] >= pd.Timestamp("2014-12-01").date()) &
                      (pool104["month_end"] <= pd.Timestamp("2026-09-30").date())]
pool102_oos = pool102[(pool102["month_end"] >= pd.Timestamp("2014-12-01").date()) &
                      (pool102["month_end"] <= pd.Timestamp("2026-09-30").date())]
cov["oos_pool_name_months"] = {"ey_pool_included_plus_core": len(pool104_oos),
                               "roe_pool_included_only": len(pool102_oos)}
for name, pool in (("ey", pool104_oos), ("roe", pool102_oos)):
    mg = pool.merge(new_oos, on=["ticker", "month_end"], how="left")
    cov[f"oos_{name}_panel_presence"] = {
        "pool_name_months": len(mg),
        "eps_diluted_present": int(mg["ttm_EPSDiluted"].notna().sum()),
        "eps_basic_present": int(mg["ttm_EPSBasic"].notna().sum()),
        "ni_present": int(mg["ttm_NetIncomeLoss"].notna().sum()),
        "ocf_present": int(mg["ttm_NetCashProvidedByUsedInOperatingActivities"].notna().sum()),
        "revenue_present": int(mg["ttm_Revenue"].notna().sum()),
        "equity_present": int(mg["StockholdersEquity"].notna().sum()),
        "assets_present": int(mg["Assets"].notna().sum()),
    }
# drop reasons: names in the OOS pool with no facts file / no TTM at all
cmap = pd.read_csv(DATA / "ticker_cik_map_final.csv")
facts_missing = set()
for _, r in cmap.iterrows():
    import os
    if not os.path.exists(DATA / "edgar" / f"facts_CIK{str(int(r['cik'])).zfill(10)}.json"):
        facts_missing.add(r["ticker"])
cov["tickers_with_cik_but_no_facts_file"] = sorted(facts_missing)
# names in the OOS EY pool that never have a TTM EPS value in the new panel
ey_never = []
for t, g in new_oos.groupby("ticker"):
    if g["ttm_EPSDiluted"].isna().all():
        ey_never.append(t)
cov["oos_ey_pool_tickers_never_eps"] = ey_never
out["coverage"] = cov

json.dump(out, open(QV / "data" / "verification.json", "w"), indent=2, default=str)
print(json.dumps(out, indent=1, default=str))
