#!/usr/bin/env python3
"""QV panel rebuild — TTM diluted EPS, earnings yield and ROE inputs for the
premium-harvesting portfolio's QV legs (design/premium_harvesting_portfolio_design.md
§2 Legs 1-2, §12 item 4).

DATA PREP ONLY. No signal, no backtest, no verdict, no grade, no finding, no
index row is computed or changed here. The panel is a data artifact for the
future portfolio test; the A2 reproduction in reproduce_a2_legs.py is a
verification check against already-published numbers, not a new test.

THE FIX (F-39, research/xbrl_context_audit_102_104.md §4):
  The shared first-in-file-order extractor (`extract_entries`, used by
  #102 step4c and #104 build_eps_panel) ignores the XBRL `start` field, so
  for Amazon — whose 10-Qs carry OCF and net income under BOTH a
  trailing-twelve-month context and a YTD context — it picks the TTM value
  for every Q1-Q3 since 2021 (e.g. 2026 Q1 OCF picked $148.5B vs true YTD
  $26.0B; panel TTM OCF overstated 17% at May 2026). This rebuild uses the
  D-109-2 context rule instead (design/buyback_actuals_test109_preregistration.md,
  frozen 2026-12-01; implemented in buyback_actuals_test109/scripts/
  build_repurchase_panel.py — the extractor below is copied from there,
  attributed, with one adaptation: the availability rule is the same
  earliest-filed duplicate rule):
    - Per (fy, fp) group, FY start = max start among the Q1 winner group's
      entries, else day after the previous fiscal year's 10-K end; if the Q1
      max start is earlier than that fallback it is a cumulative-only Q1 and
      the fallback wins.
    - Select the entry with the earliest start >= FY start (in-year contexts
      only; start < FY start = cumulative balance, ignored). Earliest in-year
      start == FY start -> YTD value (differenced per the running-sum rule);
      later -> standalone quarterly value (used as-is). No in-year context ->
      fact missing for that period. Median allowed ONLY within one shared start.
    - Winner filing per (fy, fp): latest filed, tie latest end.
    - Availability: earliest filed date among filings carrying the winning value.
  Flow series use the sequential running-sum differencing (YTD: standalone =
  YTD - running sum of earlier standalones in the fiscal year, blocked by a
  gap; quarterly: standalone as-is, adds to the running sum).

WHAT IS NOT CHANGED (frozen constructions, verbatim from #102/#104):
  - Month-ends (202, Jan 2010-Oct 2026, last SPY trading day of month),
    15-month staleness rule, availability = filed date + 1 trading day.
  - TTM = sum of 4 consecutive standalone quarters; availability = max
    availability of the 4 quarters.
  - Stock tags (Assets, StockholdersEquity): point-in-time latest-filed
    extraction (old extract_entries) — D-109-2 does not touch stocks, and
    #109 took Assets from the v3 panel for the same reason. The audit found
    stock-tag conflicts negligible (0.05% of groups).
  - Revenue: priority merge across REV_PRIORITY (same order as #102 D-2),
    each tag ctx-extracted (same as #109).
  - Universe: universe_monthly_v4.csv is REUSED, not rebuilt. Prices:
    #102 on-disk Yahoo closes are REUSED, not re-fetched (window ends
    Oct 2026, already on disk).
  - NO shares tag is read anywhere (D-4 ban). No DPS tag.

Outputs (qv_panel/data/):
  - panel_qv.parquet — per (ticker, month_end): TTM EPS diluted/basic (+ naive
    TTM for the PIT-leakage check, as in #104), TTM NI / OCF / GP / R&D /
    Revenue, Assets, StockholdersEquity, each with _avail and _end.
  - panel_qv_build.json — diagnostics (files read, tag coverage, sum checks,
    stale cells, ctx census, AMZN spot values).
  - qv_per_period.pkl — per ticker, per tag, the (fy, fp) -> (val, filed, end,
    ctx) series, for verification (AMZN spot check, filing joins).
"""
import bisect
import json
import pickle
import time
from collections import Counter, defaultdict
from datetime import date as _date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ARSENAL = Path("/home/hatch/workspace/projects/ai-trading/arsenal")
T102 = ARSENAL / "ml_fundamentals_test102"
BASE = ARSENAL / "qv_panel"
DATA = T102 / "data"
EDGAR = DATA / "edgar"
OUT = BASE / "data"
OUT.mkdir(parents=True, exist_ok=True)

FLOW_TAGS = ["NetIncomeLoss", "NetCashProvidedByUsedInOperatingActivities",
             "GrossProfit", "ResearchAndDevelopmentExpense"]
EPS_TAGS = ["EarningsPerShareDiluted", "EarningsPerShareBasic"]
REV_PRIORITY = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax",
                "RealEstateRevenueNet", "OperatingLeasesIncomeStatementLeaseRevenue",
                "InterestIncome"]
STOCK_TAGS = ["Assets", "StockholdersEquity"]
FP_IDX = {"Q1": 0, "Q2": 1, "Q3": 2, "FY": 3}
EPS_UNIT = "USD/shares"

t0 = time.time()
def log(*a):
    print(f"[{time.time()-t0:8.1f}s] ", *a, flush=True)

spy = pd.read_csv(DATA / "prices" / "SPY.csv", parse_dates=["Date"])
tdays_list = sorted(spy["Date"].dt.date)
spy_dates = pd.to_datetime(spy["Date"])
month_ends = sorted(spy_dates.groupby(spy_dates.dt.to_period("M")).max().dt.date.tolist())
month_ends = [d for d in month_ends
              if pd.Timestamp("2010-01-01").date() <= d <= pd.Timestamp("2026-10-31").date()]
assert len(month_ends) == 202, len(month_ends)
m_idx = np.array(month_ends, dtype="datetime64[D]")
cutoff_idx = np.array([(pd.Timestamp(d) - pd.DateOffset(months=15)).date()
                       for d in month_ends], dtype="datetime64[D]")
log(f"month-ends {len(month_ends)} {month_ends[0]}..{month_ends[-1]}")


def _parse_date(s):
    try:
        return _date.fromisoformat(s[:10])
    except (ValueError, TypeError, AttributeError):
        return pd.to_datetime(s).date()


def avail_of(filed_date):
    i = bisect.bisect_right(tdays_list, filed_date)
    return tdays_list[min(i, len(tdays_list) - 1)]


def _median(vals):
    v = sorted(vals)
    n = len(v)
    return v[n // 2] if n % 2 == 1 else (v[n // 2 - 1] + v[n // 2]) / 2.0


# --- D-109-2 context extractor (copied from #109 build_repurchase_panel.py) ---
def extract_tag_ctx(gaap, tag, unit_key="USD"):
    """D-109-2 context selection for one tag in one facts file.

    Returns (series, detail, stats):
      series: (fy, fp) -> (val, favail_filed, end, wfiled, ctx, fy_start)
      detail: (fy, fp) -> dict with fy_start, contexts, selected_start,
              selected_val, ctx, winner_filed, winner_end.
    """
    stats = Counter()
    groups = defaultdict(list)
    units = gaap.get(tag, {}).get("units", {})
    for unit, entries in units.items():
        if unit != unit_key:
            continue
        for e in entries:
            if e.get("form") not in ("10-K", "10-Q"):
                continue
            if "filed" not in e or "end" not in e or "val" not in e:
                continue
            fy, fp = e.get("fy"), e.get("fp")
            if fy is None or fp is None or fp not in FP_IDX:
                continue
            if "start" not in e or e.get("start") is None:
                stats["entries_no_start_skipped"] += 1
                continue
            try:
                v = float(e["val"])
            except (TypeError, ValueError):
                continue
            if not np.isfinite(v):
                continue
            filed = _parse_date(e["filed"])
            end = _parse_date(e["end"])
            start = _parse_date(e["start"])
            groups[(int(fy), str(fp), e.get("accn") or e.get("filed"), end)].append(
                (start, v, filed))
    by_key = defaultdict(list)
    for (fy, fp, _accn, end), ents in groups.items():
        gfiled = max(f for _, _, f in ents)
        by_key[(fy, fp)].append((gfiled, end, ents))
    winners = {}
    for key, glist in by_key.items():
        wfiled, wend, wents = max(glist, key=lambda g: (g[0], g[1]))
        winners[key] = (wfiled, wend, wents)
    fy_start = {}
    fy_start_disagree = 0
    for fy in sorted({fy for fy, _ in winners}):
        c1 = c2 = None
        if (fy, "Q1") in winners:
            c1 = max(s for s, _, _ in winners[(fy, "Q1")][2])
        if (fy - 1, "FY") in winners:
            c2 = winners[(fy - 1, "FY")][1] + timedelta(days=1)
        if c1 is not None and c2 is not None:
            if c1 != c2:
                fy_start_disagree += 1
            fy_start[fy] = c1 if c1 >= c2 else c2
        elif c1 is not None:
            fy_start[fy] = c1
        elif c2 is not None:
            fy_start[fy] = c2
        else:
            fy_start[fy] = None
    stats["fy_start_disagree_c1_ne_c2"] += fy_start_disagree

    def select_group(ents, fs):
        contexts = defaultdict(list)
        for s, v, _ in ents:
            contexts[s].append(v)
        if fs is None:
            return None, "missing_no_fystart", None, contexts
        inyr = [s for s in contexts if s >= fs]
        if not inyr:
            return None, "missing_no_inyear", None, contexts
        sel = min(inyr)
        med = _median(contexts[sel])
        ctx = "YTD" if sel == fs else "quarterly"
        return med, ctx, sel, contexts

    group_sel = {}
    for key, glist in by_key.items():
        fy = key[0]
        fs = fy_start[fy]
        for (gfiled, gend, ents) in glist:
            val, ctx, sel, contexts = select_group(ents, fs)
            group_sel[(key, gfiled, gend)] = (val, ctx, sel, contexts)
    series, detail = {}, {}
    for key, glist in by_key.items():
        fy = key[0]
        fs = fy_start[fy]
        wfiled, wend, wents = winners[key]
        wval, wctx, wsel, wcontexts = group_sel[(key, wfiled, wend)]
        if wval is not None:
            same = [gfiled2 for (k2, gfiled2, _gend2), (v2, _c2, _s2, _x2)
                    in group_sel.items() if k2 == key and v2 == wval]
            favail = min(same) if same else wfiled
            series[key] = (wval, favail, wend, wfiled, wctx, fs)
        stats[f"groups_{wctx}"] += 1
        if wsel is not None and wsel == wend:
            stats["groups_selected_start_eq_end"] += 1
        detail[key] = {"fy_start": str(fs) if fs else None,
                       "contexts": {str(s): sorted(v) for s, v in wcontexts.items()},
                       "selected_start": str(wsel) if wsel else None,
                       "selected_val": wval, "ctx": wctx,
                       "winner_filed": str(wfiled), "winner_end": str(wend)}
    stats["groups_total"] += len(by_key)
    return series, detail, stats


def build_flow_series_ctx(per_period):
    """Sequential running-sum differencing (D-109-2 §4.2 step 3).
    per_period: (fy, fp) -> (val, filed_avail, end, ctx).
    Returns q: qidx -> (standalone, avail_date, end)."""
    q = {}
    fys = sorted({fy for fy, _ in per_period})
    for fy in fys:
        running = 0.0
        gap = False
        run_filed_max = None
        for fp in ("Q1", "Q2", "Q3", "FY"):
            if (fy, fp) not in per_period:
                gap = True
                continue
            tup = per_period[(fy, fp)]
            val, filed, end = tup[0], tup[1], tup[2]
            ctx = tup[3]
            if ctx == "YTD":
                if gap:
                    continue
                standalone = val - running
                run_filed_max = filed if run_filed_max is None else max(run_filed_max, filed)
                avail = avail_of(run_filed_max)
            else:
                standalone = val
                run_filed_max = filed if run_filed_max is None else max(run_filed_max, filed)
                avail = avail_of(filed)
            running += standalone
            q[fy * 4 + FP_IDX[fp]] = (standalone, avail, end)
    return q


def ttm_from_quarters(q):
    ttm_val, ttm_av, ttm_end = {}, {}, {}
    for qq in sorted(q):
        if all(qq - k in q for k in range(4)):
            ttm_val[qq] = sum(q[qq - k][0] for k in range(4))
            ttm_av[qq] = max(q[qq - k][1] for k in range(4))
            ttm_end[qq] = q[qq][2]
    if not ttm_val:
        return None
    qs = np.array(sorted(ttm_val), dtype=np.int64)
    avs = np.array([ttm_av[int(x)] for x in qs], dtype="datetime64[D]")
    order = np.argsort(avs, kind="stable")
    return (avs[order], np.maximum.accumulate(qs[order]),
            {int(x): float(ttm_val[int(x)]) for x in qs},
            {int(x): ttm_end[int(x)] for x in qs})


def naive_ttm_series(q):
    vals, ends = {}, {}
    for qq in sorted(q):
        if all(qq - k in q for k in range(4)):
            vals[qq] = sum(q[qq - k][0] for k in range(4))
            ends[qq] = q[qq][2]
    if not vals:
        return None
    qs = sorted(vals)
    return (np.array([ends[x] for x in qs], dtype="datetime64[D]"),
            np.array([vals[x] for x in qs], dtype=float))


# --- OLD stock extractor (verbatim from #102 step4c / #104 build_eps_panel) ---
# D-109-2 does not touch stocks. First-in-file-order, latest filed wins,
# tie latest end. Used ONLY for Assets and StockholdersEquity.
def extract_entries(gaap, tag, unit_key):
    out = {}
    units = gaap.get(tag, {}).get("units", {})
    for unit, entries in units.items():
        if unit != unit_key:
            continue
        for e in entries:
            if e.get("form") not in ("10-K", "10-Q"):
                continue
            if "filed" not in e or "end" not in e or "val" not in e:
                continue
            fy, fp = e.get("fy"), e.get("fp")
            if fy is None or fp is None:
                continue
            try:
                v = float(e["val"])
            except (TypeError, ValueError):
                continue
            if not np.isfinite(v):
                continue
            key = (int(fy), str(fp))
            filed = _parse_date(e["filed"])
            end = _parse_date(e["end"])
            if key not in out or (filed, end) > (out[key][1], out[key][2]):
                out[key] = (v, filed, end)
    return out


cmap = pd.read_csv(DATA / "ticker_cik_map_final.csv")
ticker_ciks = defaultdict(list)
for _, r in cmap.iterrows():
    ticker_ciks[r["ticker"]].append(int(r["cik"]))
log(f"tickers with CIKs: {len(ticker_ciks)}")

diag = Counter()
sum_ok = Counter()
sum_fail = Counter()
ctx_census = Counter()
tag_names = {t: set() for t in FLOW_TAGS + EPS_TAGS + REV_PRIORITY}
tag_names_usable = {t: set() for t in FLOW_TAGS + EPS_TAGS + REV_PRIORITY}
per_ticker_store = {}
rows = []

ALL_FLOW = FLOW_TAGS + EPS_TAGS  # unit differs per tag, handled at call site

for ti, (ticker, ciks) in enumerate(sorted(ticker_ciks.items())):
    gaap_all = []
    for cik in ciks:
        p = EDGAR / f"facts_CIK{str(cik).zfill(10)}.json"
        if not p.exists():
            diag["facts_file_missing"] += 1
            continue
        try:
            d = json.load(open(p))
        except Exception:
            diag["facts_file_unparseable"] += 1
            continue
        diag["facts_files_read"] += 1
        gaap_all.append(d.get("facts", {}).get("us-gaap", {}))
    if not gaap_all:
        diag["ticker_no_facts"] += 1
        continue

    def merge_ctx(tag, unit_key):
        """Per-tag D-109-2 merge across the ticker's CIK facts files."""
        merged = {}
        merged_detail = {}
        for gaap in gaap_all:
            ser, det, st = extract_tag_ctx(gaap, tag, unit_key)
            for k, v in st.items():
                diag[f"ctx_{tag}_{k}"] += v
            for key, val in ser.items():
                if key not in merged:
                    merged[key] = val
                    merged_detail[key] = det[key]
                else:
                    cur = merged[key]
                    if (val[3], val[2]) > (cur[3], cur[2]):
                        merged[key] = val
                        merged_detail[key] = det[key]
                    elif val[0] == cur[0]:
                        merged[key] = (cur[0], min(cur[1], val[1]), cur[2], cur[3], cur[4], cur[5])
            for key, d in det.items():
                if key not in merged and key not in merged_detail:
                    merged_detail[key] = d
        return merged, merged_detail

    def merge_old(tag, unit_key):
        merged = {}
        for gaap in gaap_all:
            for key, (v, f, e) in extract_entries(gaap, tag, unit_key).items():
                if key not in merged or (f, e) > (merged[key][1], merged[key][2]):
                    merged[key] = (v, f, e)
        return merged

    # ---- flow tags under D-109-2 ----
    flow_per = {}      # tag -> {(fy,fp): (val, favail, end, wfiled, ctx, fy_start)}
    flow_detail = {}
    for tag in FLOW_TAGS:
        per, det = merge_ctx(tag, "USD")
        flow_per[tag] = per
        flow_detail[tag] = det
        for key, d in det.items():
            ctx_census[(tag, d["ctx"])] += 1
            tag_names[tag].add(ticker)
            if d["ctx"] in ("YTD", "quarterly"):
                tag_names_usable[tag].add(ticker)
    for tag in EPS_TAGS:
        per, det = merge_ctx(tag, EPS_UNIT)
        flow_per[tag] = per
        flow_detail[tag] = det
        for key, d in det.items():
            ctx_census[(tag, d["ctx"])] += 1
            tag_names[tag].add(ticker)
            if d["ctx"] in ("YTD", "quarterly"):
                tag_names_usable[tag].add(ticker)
    # revenue: priority merge across REV_PRIORITY, each tag ctx-extracted
    rev_per = {}
    rev_detail = {}
    for tag in REV_PRIORITY:
        per, det = merge_ctx(tag, "USD")
        for key, val in per.items():
            if key not in rev_per:
                rev_per[key] = val
                rev_detail[key] = det[key]
        for key, d in det.items():
            ctx_census[(tag, d["ctx"])] += 1
            tag_names[tag].add(ticker)
            if d["ctx"] in ("YTD", "quarterly"):
                tag_names_usable[tag].add(ticker)

    # ---- stock tags under the OLD extractor (point-in-time) ----
    stock_per = {}
    for tag in STOCK_TAGS:
        stock_per[tag] = merge_old(tag, "USD")

    # ---- flow series + TTMs ----
    ttm_series = {}
    naive_series = {}
    for tag in FLOW_TAGS + EPS_TAGS:
        per = flow_per[tag]
        q = build_flow_series_ctx({k: (v[0], v[1], v[2], v[4]) for k, v in per.items()})
        for fy in sorted({fy for fy, _ in per}):
            if all(fy * 4 + qq in q for qq in range(4)):
                sum_ok[tag] += 1
            else:
                sum_fail[tag] += 1
        s = ttm_from_quarters(q)
        if s:
            ttm_series[tag] = s
        if tag in EPS_TAGS:
            n = naive_ttm_series(q)
            if n is not None:
                naive_series[tag] = n
    q_rev = build_flow_series_ctx({k: (v[0], v[1], v[2], v[4]) for k, v in rev_per.items()})
    for fy in sorted({fy for fy, _ in rev_per}):
        if all(fy * 4 + qq in q_rev for qq in range(4)):
            sum_ok["Revenue"] += 1
        else:
            sum_fail["Revenue"] += 1
    s_rev = ttm_from_quarters(q_rev)
    if s_rev:
        ttm_series["Revenue"] = s_rev

    stock_series = {}
    for tag in STOCK_TAGS:
        per = stock_per[tag]
        if not per:
            continue
        ents = sorted(((avail_of(f), e, v) for (_, _), (v, f, e) in per.items()),
                      key=lambda x: (x[0], x[1]))
        stock_series[tag] = (np.array([x[0] for x in ents], dtype="datetime64[D]"),
                             np.array([x[2] for x in ents], dtype=float),
                             np.array([x[1] for x in ents], dtype="datetime64[D]"))

    per_ticker_store[ticker] = {"flow_per": flow_per, "flow_detail": flow_detail,
                                "rev_per": rev_per, "stock_per": stock_per}

    for mi, m in enumerate(month_ends):
        m_np = m_idx[mi]
        row = {"ticker": ticker, "month_end": m}
        for tag in FLOW_TAGS + EPS_TAGS + ["Revenue"]:
            short = {"EarningsPerShareDiluted": "EPSDiluted",
                     "EarningsPerShareBasic": "EPSBasic"}.get(tag, tag)
            s = ttm_series.get(tag)
            if s is None:
                row[f"ttm_{short}"] = np.nan
                row[f"ttm_{short}_avail"] = None
                row[f"ttm_{short}_end"] = None
            else:
                avs_s, prefix_q, val_by_q, end_by_q = s
                j = np.searchsorted(avs_s, m_np, side="right") - 1
                if j >= 0 and avs_s[j] < cutoff_idx[mi]:
                    diag["stale_ttm_cells"] += 1
                if j < 0 or avs_s[j] < cutoff_idx[mi]:
                    row[f"ttm_{short}"] = np.nan
                    row[f"ttm_{short}_avail"] = None
                    row[f"ttm_{short}_end"] = None
                else:
                    qq = int(prefix_q[j])
                    row[f"ttm_{short}"] = val_by_q[qq]
                    row[f"ttm_{short}_avail"] = str(np.datetime_as_string(avs_s[j], unit="D"))
                    row[f"ttm_{short}_end"] = str(end_by_q[qq])
            if tag in EPS_TAGS:
                n = naive_series.get(tag)
                if n is None:
                    row[f"naive_ttm_{short}"] = np.nan
                    row[f"naive_ttm_{short}_end"] = None
                else:
                    ends_n, vals_n = n
                    jn = np.searchsorted(ends_n, m_np, side="right") - 1
                    if jn < 0:
                        row[f"naive_ttm_{short}"] = np.nan
                        row[f"naive_ttm_{short}_end"] = None
                    else:
                        row[f"naive_ttm_{short}"] = float(vals_n[jn])
                        row[f"naive_ttm_{short}_end"] = str(np.datetime_as_string(ends_n[jn], unit="D"))
        for tag in STOCK_TAGS:
            s = stock_series.get(tag)
            if s is None:
                row[tag] = np.nan
                row[f"{tag}_avail"] = None
                row[f"{tag}_end"] = None
                continue
            avs, vals, ends = s
            j = np.searchsorted(avs, m_np, side="right") - 1
            if j >= 0 and avs[j] < cutoff_idx[mi]:
                diag["stale_stock_cells"] += 1
            if j < 0 or avs[j] < cutoff_idx[mi]:
                row[tag] = np.nan
                row[f"{tag}_avail"] = None
                row[f"{tag}_end"] = None
            else:
                row[tag] = vals[j]
                row[f"{tag}_avail"] = str(np.datetime_as_string(avs[j], unit="D"))
                row[f"{tag}_end"] = str(np.datetime_as_string(ends[j], unit="D"))
        rows.append(row)
    if (ti + 1) % 100 == 0:
        log(f"  ... {ti+1}/{len(ticker_ciks)} tickers, rows {len(rows)}")

panel = pd.DataFrame(rows)
panel.to_parquet(OUT / "panel_qv.parquet", index=False)
log(f"panel written {panel.shape}")

diag_out = {
    "rows": len(panel),
    "tickers": panel["ticker"].nunique(),
    "months": 202,
    "facts_files_read": int(diag["facts_files_read"]),
    "facts_file_missing": int(diag["facts_file_missing"]),
    "facts_file_unparseable": int(diag["facts_file_unparseable"]),
    "ticker_no_facts": int(diag["ticker_no_facts"]),
    "stale_ttm_cells": int(diag["stale_ttm_cells"]),
    "stale_stock_cells": int(diag.get("stale_stock_cells", 0)),
    "sum_check": {"complete_fy": {t: int(sum_ok[t]) for t in sorted(sum_ok)},
                  "incomplete_fy": {t: int(sum_fail[t]) for t in sorted(sum_fail)}},
    "tag_coverage_names": {t: len(tag_names[t]) for t in sorted(tag_names)},
    "tag_coverage_names_usable": {t: len(tag_names_usable[t]) for t in sorted(tag_names_usable)},
    "ctx_census": {f"{t}|{c}": int(v) for (t, c), v in sorted(ctx_census.items())},
    "ctx_stats_totals": {k: int(v) for k, v in sorted(diag.items()) if k.startswith("ctx_") and ("groups_total" in k or "no_start" in k or "disagree" in k)},
    "pit_cells": {c: int(panel[c].notna().sum()) for c in panel.columns if c.startswith("ttm_") or c in ("Assets", "StockholdersEquity")},
    "seconds": round(time.time() - t0, 1),
}
json.dump(diag_out, open(OUT / "panel_qv_build.json", "w"), indent=2, default=str)
log(json.dumps(diag_out, indent=1, default=str))
with open(OUT / "qv_per_period.pkl", "wb") as f:
    pickle.dump(per_ticker_store, f)
log(f"per-period pickle written; total {time.time()-t0:.0f}s")
