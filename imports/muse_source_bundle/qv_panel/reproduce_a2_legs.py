#!/usr/bin/env python3
"""Reproduce the #104 and #102 hand-built A2 long legs from the REBUILT QV
panel (qv_panel/data/panel_qv.parquet). VERIFICATION ONLY — this recomputes
already-published A2 numbers from a rebuilt data input; it is not a new test,
no new signal is computed, and no verdict, grade, finding, or index row is
touched.

Method: Phase 1 feature construction and Phase 3 build_trades are copied
VERBATIM from valuation_pershare_test104/scripts/run_test104.py and
ml_fundamentals_test102/scripts/run_test102.py (same pool, same filters, same
price anchors, same decile rule, same costs), with ONLY the panel source
changed (old panels -> rebuilt panel_qv.parquet). Only the A2 hand-built
sorts are reproduced (raw V1 earnings yield for #104; raw ROE = TTM NI /
Equity for #102). The A0 GBM legs are NOT reproduced — refitting the model
would be re-running the tests.

Self-test first: the per-trade t-stat and compounded pooled return are
recomputed from the ORIGINAL trades_a2.csv files and must match the
published numbers.json A2 values before the comparison is trusted.

Outputs: qv_panel/data/a2_reproduction.json + stdout summary.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata  # noqa: F401  (kept: same imports as the run scripts)

ARSENAL = Path("/home/hatch/workspace/projects/ai-trading/arsenal")
T102 = ARSENAL / "ml_fundamentals_test102"
T104 = ARSENAL / "valuation_pershare_test104"
QV = ARSENAL / "qv_panel"
DATA = T102 / "data"

COST = 0.0005
BOOK = 10000.0
SIDE_BOOK = 5000.0
GAP_MAX_TD = 5

# ---------------------------------------------------------------- self-test
def per_trade_t(net_ret):
    m = np.asarray(net_ret, dtype=float)
    return float(m.mean() / (m.std(ddof=1) / math.sqrt(len(m)))) if len(m) > 1 else float("nan")

def compounded_pooled(tr):
    monthly = tr.groupby("mi")["net_d"].sum().sort_index()
    return float(np.prod(1.0 + monthly.values / BOOK) - 1.0)

selftest = {}
for t, d in ((102, T102), (104, T104)):
    n = json.load(open(d / "results" / "numbers.json"))
    tr = pd.read_csv(d / "results" / "trades_a2.csv")
    selftest[t] = {
        "orig_per_trade_t": round(per_trade_t(tr["net_ret"]), 4),
        "published_a2_t": round(n["a2"]["t"], 4),
        "t_matches": abs(per_trade_t(tr["net_ret"]) - n["a2"]["t"]) < 0.005,
        "orig_compounded_pooled_ret": round(compounded_pooled(tr), 4),
        "published_a2_pooled_ret": round(n["a2"]["pooled_ret"], 4),
        "pooled_matches": abs(compounded_pooled(tr) - n["a2"]["pooled_ret"]) < 0.002,
        "orig_pooled_dollars": round(float(tr["net_d"].sum()), 2),
        "published_a2_dollars": round(n["a2"]["pooled_dollars"], 2),
    }
print("SELF-TEST (original trades_a2.csv vs published numbers.json):")
print(json.dumps(selftest, indent=1))
assert all(v["t_matches"] and v["pooled_matches"] for v in selftest.values()), \
    "self-test failed: t-stat / pooled-return accounting does not match the published run"

# reference long legs from the original trades_a2.csv
ref_long = {}
for t, d in ((102, T102), (104, T104)):
    tr = pd.read_csv(d / "results" / "trades_a2.csv")
    g = tr[tr["side"] == "long"]
    ref_long[t] = {"n": int(len(g)), "net_d": round(float(g["net_d"].sum()), 2),
                   "mean_net_pct": round(float(g["net_ret"].mean()) * 100, 4),
                   "t": round(per_trade_t(g["net_ret"]), 2)}

# ---------------------------------------------------------------- shared data
spy = pd.read_csv(DATA / "prices" / "SPY.csv", parse_dates=["Date"])
spy_dates = np.array(sorted(spy["Date"].dt.date), dtype="datetime64[D]")
spy_close = dict(zip(spy["Date"].dt.date, spy["Close"]))
spy_idx = {d: i for i, d in enumerate(sorted(spy["Date"].dt.date))}
month_ends = sorted(spy.groupby(spy["Date"].dt.to_period("M"))["Date"].max().dt.date.tolist())
month_ends = [d for d in month_ends if d <= pd.Timestamp("2026-10-31").date()]
assert len(month_ends) == 202, len(month_ends)
mi_of = {d: i for i, d in enumerate(month_ends)}
oos_mis = [mi for mi, T in enumerate(month_ends)
           if pd.Timestamp("2014-12-01").date() <= T <= pd.Timestamp("2026-09-30").date()]
assert len(oos_mis) == 142, len(oos_mis)

def load_prices():
    out = {}
    for p in sorted((DATA / "prices").glob("*.csv")):
        t = p.stem
        d = pd.read_csv(p, usecols=["Date", "Close", "Volume"])
        d["Date"] = pd.to_datetime(d["Date"]).dt.date
        d = d.sort_values("Date")
        out[t] = (np.array(d["Date"], dtype="datetime64[D]"),
                  d["Close"].to_numpy(dtype=float),
                  d["Volume"].to_numpy(dtype=float))
    return out

prices = load_prices()
panel = pd.read_parquet(QV / "data" / "panel_qv.parquet")
panel["month_end"] = pd.to_datetime(panel["month_end"]).dt.date
panel_d = {}
for r in panel.itertuples(index=False):
    panel_d[(r.ticker, r.month_end)] = r

uni = pd.read_csv(DATA / "universe_monthly_v4.csv")
uni["month_end"] = pd.to_datetime(uni["month_end"]).dt.date

def price_anchor(ticker):
    return prices.get(ticker.replace(".", "-"))

def asof(bar_dates, closes, target, spy_idx):
    i = int(np.searchsorted(bar_dates, np.datetime64(target), side="right")) - 1
    if i < 0:
        return -1, 999
    bd = bar_dates[i].astype(object)
    ti = spy_idx.get(pd.Timestamp(target).date())
    bi = spy_idx.get(pd.Timestamp(bd).date())
    if ti is None or bi is None:
        return i, 999
    return i, ti - bi

def decile_masks(scores, tickers):
    n = len(tickers)
    d = max(10, n // 10)
    order = sorted(range(n), key=lambda j: (-scores[j], tickers[j]))
    lm = np.zeros(n, dtype=bool)
    sm = np.zeros(n, dtype=bool)
    for j in order[:d]:
        lm[j] = True
    for j in order[-d:]:
        sm[j] = True
    return lm, sm, d

def build_trades(preds, score_col, px):
    """Verbatim from run_test104.py / run_test102.py Phase 3 (identical code)."""
    dec = {}
    for fmi, g in preds.groupby("mi"):
        tickers = g["ticker"].tolist()
        sc = g[score_col].to_numpy(dtype=float)
        lm, sm, d = decile_masks(sc, tickers)
        dec[fmi] = (tickers, lm, sm, d)
    trades = []
    monthly_net = np.zeros(len(oos_mis))
    for k, fmi in enumerate(oos_mis):
        tickers, lm, sm, d = dec[fmi]
        nxt = dec.get(oos_mis[k + 1]) if k + 1 < len(oos_mis) else None
        nxt_long = set()
        nxt_short = set()
        if nxt is not None:
            nt, nlm, nsm, _ = nxt
            nxt_long = {nt[j] for j in np.where(nlm)[0]}
            nxt_short = {nt[j] for j in np.where(nsm)[0]}
        last = (k == len(oos_mis) - 1)
        for j, t in enumerate(tickers):
            if not (lm[j] or sm[j]):
                continue
            side = "long" if lm[j] else "short"
            e, x = px[(fmi, t)]["entry_px"], px[(fmi, t)]["exit_px"]
            notion = SIDE_BOOK / d
            if side == "long":
                gross_ret = x / e - 1.0
                continues = (not last) and (t in nxt_long)
            else:
                gross_ret = 1.0 - x / e
                continues = (not last) and (t in nxt_short)
            gross_d = notion * gross_ret
            closing = not continues
            cost_d = COST * notion * (x / e) if closing else 0.0
            net_d = gross_d - cost_d
            trades.append(dict(mi=fmi, entry_date=month_ends[fmi],
                               exit_date=month_ends[fmi + 1], ticker=t, side=side,
                               entry_px=e, exit_px=x, notional=notion,
                               gross_ret=gross_ret, gross_d=gross_d, cost_d=cost_d,
                               net_d=net_d, net_ret=net_d / notion, closing=closing))
            monthly_net[k] += net_d
    tr = pd.DataFrame(trades)
    monthly_ret = monthly_net / BOOK
    return tr, monthly_ret

def leg_summary(tr):
    g = tr[tr["side"] == "long"]
    return {"n": int(len(g)), "net_d": round(float(g["net_d"].sum()), 2),
            "mean_net_pct": round(float(g["net_ret"].mean()) * 100, 4),
            "t": round(per_trade_t(g["net_ret"]), 2)}

def pooled_summary(tr, monthly_ret):
    return {"n": int(len(tr)),
            "pooled_dollars": round(float(tr["net_d"].sum()), 2),
            "pooled_ret_compounded": round(float(np.prod(1.0 + monthly_ret) - 1.0), 4),
            "t": round(per_trade_t(tr["net_ret"]), 2)}

# ---------------------------------------------------------------- #104 EY leg
included104 = {}
for m, g in uni[uni["status"].isin(["included", "excluded_missing_core"])].groupby("month_end"):
    included104[mi_of[m]] = sorted(g["ticker"])

feat_rows = []
counts104 = {"included_rows": 0, "core_missing": 0, "price_gap": 0, "label_missing": 0}
for mi, T in enumerate(month_ends):
    Tnext = month_ends[mi + 1] if mi + 1 < len(month_ends) else None
    t_idx = spy_idx[T]
    Tminus1 = spy_dates[t_idx - 1].astype(object)
    for t in included104.get(mi, []):
        counts104["included_rows"] += 1
        pv = panel_d.get((t, T))
        if pv is None or pd.isna(pv.ttm_EPSDiluted) or pd.isna(pv.ttm_EPSBasic):
            counts104["core_missing"] += 1
            continue
        pa = price_anchor(t)
        if pa is None:
            counts104["price_gap"] += 1
            continue
        bd, bc, bv = pa
        ai, gap = asof(bd, bc, Tminus1, spy_idx)
        if ai < 0 or gap > GAP_MAX_TD:
            counts104["price_gap"] += 1
            continue
        V1 = float(pv.ttm_EPSDiluted) / float(bc[ai])
        ei, egap = asof(bd, bc, T, spy_idx)
        if ei < 0 or egap > GAP_MAX_TD:
            counts104["label_missing"] += 1
            continue
        entry_px = float(bc[ei])
        if Tnext is None:
            exit_px = np.nan
        else:
            xi, xgap = asof(bd, bc, Tnext, spy_idx)
            if xi <= ei or xgap > GAP_MAX_TD:
                counts104["label_missing"] += 1
                continue
            exit_px = float(bc[xi])
        feat_rows.append(dict(mi=mi, month_end=T, ticker=t, v1_raw=V1,
                              entry_px=entry_px, exit_px=exit_px))
feats104 = pd.DataFrame(feat_rows)
preds104 = feats104[feats104["mi"].isin(oos_mis)][["mi", "ticker", "v1_raw"]].copy()
preds104["score_a2"] = preds104["v1_raw"]
px104 = feats104.set_index(["mi", "ticker"])[["entry_px", "exit_px"]].to_dict("index")
tr104, mret104 = build_trades(preds104, "score_a2", px104)

# ---------------------------------------------------------------- #102 ROE leg
included102 = {}
for m, g in uni[uni["status"] == "included"].groupby("month_end"):
    included102[mi_of[m]] = sorted(g["ticker"])

feat_rows = []
counts102 = {"included_rows": 0, "core_missing": 0, "price_gap": 0, "label_missing": 0,
             "rev_nonpos": 0, "assets_nonpos": 0}
for mi, T in enumerate(month_ends):
    Tnext = month_ends[mi + 1] if mi + 1 < len(month_ends) else None
    t_idx = spy_idx[T]
    Tminus1 = spy_dates[t_idx - 1].astype(object)
    m12 = mi - 12
    T12 = month_ends[m12] if m12 >= 0 else None
    for t in included102.get(mi, []):
        counts102["included_rows"] += 1
        pv = panel_d.get((t, T))
        pv12 = panel_d.get((t, T12)) if T12 is not None else None
        if pv is None or pv12 is None:
            counts102["core_missing"] += 1
            continue
        NI, OCF, Rev, Assets, Eq = (pv.ttm_NetIncomeLoss,
                                     pv.ttm_NetCashProvidedByUsedInOperatingActivities,
                                     pv.ttm_Revenue, pv.Assets, pv.StockholdersEquity)
        NI12, Rev12 = pv12.ttm_NetIncomeLoss, pv12.ttm_Revenue
        if any(pd.isna(x) for x in (NI, OCF, Rev, Assets, Eq, NI12, Rev12)):
            counts102["core_missing"] += 1
            continue
        if not (Eq > 0):
            counts102["core_missing"] += 1
            continue
        if not (Assets > 0):
            counts102["assets_nonpos"] += 1
            counts102["core_missing"] += 1
            continue
        if not (Rev > 0) or not (Rev12 > 0):
            counts102["rev_nonpos"] += 1
            counts102["core_missing"] += 1
            continue
        if not (NI12 > 0):
            counts102["core_missing"] += 1
            continue
        F1 = NI / Eq
        pa = price_anchor(t)
        if pa is None:
            counts102["price_gap"] += 1
            continue
        bd, bc, bv = pa
        ai, gap = asof(bd, bc, Tminus1, spy_idx)
        if ai < 273 or gap > GAP_MAX_TD:
            counts102["price_gap"] += 1
            continue
        ei, egap = asof(bd, bc, T, spy_idx)
        if ei < 0 or egap > GAP_MAX_TD:
            counts102["label_missing"] += 1
            continue
        entry_px = float(bc[ei])
        if Tnext is None:
            exit_px = np.nan
        else:
            xi, xgap = asof(bd, bc, Tnext, spy_idx)
            if xi <= ei or xgap > GAP_MAX_TD:
                counts102["label_missing"] += 1
                continue
            exit_px = float(bc[xi])
        feat_rows.append(dict(mi=mi, month_end=T, ticker=t, roe=F1,
                              entry_px=entry_px, exit_px=exit_px))
feats102 = pd.DataFrame(feat_rows)
preds102 = feats102[feats102["mi"].isin(oos_mis)][["mi", "ticker", "roe"]].copy()
preds102["score_a2"] = preds102["roe"]
px102 = feats102.set_index(["mi", "ticker"])[["entry_px", "exit_px"]].to_dict("index")
tr102, mret102 = build_trades(preds102, "score_a2", px102)

out = {
    "selftest": selftest,
    "reference_long_legs_original_panel": ref_long,
    "counts104": counts104,
    "counts102": counts102,
    "feat_rows_104": len(feats104),
    "feat_rows_102": len(feats102),
    "ey_long_leg_rebuilt": leg_summary(tr104),
    "roe_long_leg_rebuilt": leg_summary(tr102),
    "ey_pooled_a2_rebuilt": pooled_summary(tr104, mret104),
    "roe_pooled_a2_rebuilt": pooled_summary(tr102, mret102),
    "ey_long_leg_diff_vs_reference": {
        "net_d_diff": round(leg_summary(tr104)["net_d"] - ref_long[104]["net_d"], 2),
        "n_diff": leg_summary(tr104)["n"] - ref_long[104]["n"],
        "t_diff": round(leg_summary(tr104)["t"] - ref_long[104]["t"], 2),
    },
    "roe_long_leg_diff_vs_reference": {
        "net_d_diff": round(leg_summary(tr102)["net_d"] - ref_long[102]["net_d"], 2),
        "n_diff": leg_summary(tr102)["n"] - ref_long[102]["n"],
        "t_diff": round(leg_summary(tr102)["t"] - ref_long[102]["t"], 2),
    },
}
tr104.to_csv(QV / "data" / "trades_a2_ey_rebuilt.csv", index=False)
tr102.to_csv(QV / "data" / "trades_a2_roe_rebuilt.csv", index=False)
json.dump(out, open(QV / "data" / "a2_reproduction.json", "w"), indent=2, default=str)
print(json.dumps(out, indent=1, default=str))
