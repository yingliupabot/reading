#!/usr/bin/env python3
"""Independent recheck of the r23 new-window exploratory backtest.

Fresh stdlib-only script (does NOT import backtest_r23_newwindow.py).
Recomputes from pcr_2019_2026.csv + spy_2019.json with a different
implementation (explicit holding-interval merging; monthly returns by
compounding daily returns within each calendar month) and compares every
number against results_r23_newwindow.json.
Spec: PRE_REGISTER_r23_newwindow.md.
"""
import csv
import json
import math
import statistics
from datetime import date, datetime, timedelta, timezone

ROUND = "_work/2026-11-27-daily-digging"

pcr = {}
with open(f"{ROUND}/pcr_2019_2026.csv") as f:
    for r in csv.DictReader(f):
        if r["ok"] == "1":
            pcr[r["date"]] = (float(r["TOTAL"]) if r["TOTAL"] else None,
                              float(r["EQUITY"]) if r["EQUITY"] else None)

raw = json.load(open(f"{ROUND}/spy_2019.json"))["chart"]["result"][0]
closes = {}
for t, p in zip(raw["timestamp"], raw["indicators"]["adjclose"][0]["adjclose"]):
    if p is None:
        continue
    closes[datetime.fromtimestamp(t, tz=timezone.utc).date()] = p
days = sorted(d for d in closes
              if date(2019, 10, 7) <= d <= date(2026, 11, 25))
pos_of = {d: i for i, d in enumerate(days)}
rets = [None] * len(days)
prev_close = closes[max(d for d in closes if d < days[0])]
for i, d in enumerate(days):
    rets[i] = closes[d] / prev_close - 1
    prev_close = closes[d]

def merge(intervals):
    """Merge [start, end] inclusive index intervals; return merged list."""
    if not intervals:
        return []
    iv = sorted(intervals)
    out = [list(iv[0])]
    for s, e in iv[1:]:
        if s <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out

def run(series_col, hold_td=None, hold_cal=None):
    col = 0 if series_col == "TOTAL" else 1
    events = [d for d in days
              if d.isoformat() in pcr and pcr[d.isoformat()][col] is not None
              and pcr[d.isoformat()][col] > 1.0]
    intervals = []
    for e in events:
        entry = pos_of[e] + 1
        if entry >= len(days):
            continue
        if hold_td is not None:
            intervals.append((entry + 1, min(entry + hold_td, len(days) - 1)))
        else:
            end = days[entry] + timedelta(days=hold_cal)
            j = entry + 1
            while j < len(days) and days[j] <= end:
                j += 1
            intervals.append((entry + 1, j - 1))
    merged = merge(intervals)
    invested = set()
    for s, e in merged:
        invested.update(range(s, e + 1))
    strat = []
    for i in range(len(days)):
        r = rets[i] if i in invested else 0.0
        if i in invested and (i - 1) not in invested:
            r -= 0.0005  # first day of a new holding window
        strat.append(r)
    return {
        "events": len(events),
        "windows": len(merged),
        "pct_invested": len(invested) / len(days),
        "strat_sharpe_daily": shp(strat, 252),
        "spy_sharpe_daily": shp(rets, 252),
        "strat_sharpe_monthly": shp(mret(strat), 12),
        "spy_sharpe_monthly": shp(mret(rets), 12),
        "strat_cum": cum(strat),
        "spy_cum": cum(rets),
        "strat_maxdd": mdd(strat),
        "spy_maxdd": mdd(rets),
        "n_days": len(days),
    }

def shp(rs, ann):
    return statistics.mean(rs) / statistics.stdev(rs) * math.sqrt(ann)

def cum(rs):
    e = 1.0
    for r in rs:
        e *= 1 + r
    return e - 1

def mdd(rs):
    e = pk = 1.0
    w = 0.0
    for r in rs:
        e *= 1 + r
        pk = max(pk, e)
        w = min(w, e / pk - 1)
    return w

def mret(rs):
    # compound daily returns within each calendar month
    out, cur, eq = [], None, 1.0
    for r, d in zip(rs, days):
        k = (d.year, d.month)
        if cur is None:
            cur = k
        if k != cur:
            out.append(eq - 1.0)
            cur, eq = k, 1.0
        eq *= 1 + r
    out.append(eq - 1.0)
    return out

def bear(strat):
    peak = None
    idxs = []
    for i, d in enumerate(days):
        peak = closes[d] if peak is None else max(peak, closes[d])
        if closes[d] / peak - 1 <= -0.20:
            idxs.append(i)
    if len(idxs) < 2:
        return {"bear_days": len(idxs), "strat_sharpe": None, "spy_sharpe": None}
    return {"bear_days": len(idxs),
            "strat_sharpe": shp([strat[i] for i in idxs], 252),
            "spy_sharpe": shp([rets[i] for i in idxs], 252)}

orig = json.load(open(f"{ROUND}/results_r23_newwindow.json"))
mine = {
    "main_total_30td": run("TOTAL", hold_td=30),
    "sensA_equity_30td": run("EQUITY", hold_td=30),
    "sensB_total_30cal": run("TOTAL", hold_cal=30),
}
# bear split needs the strategy series; recompute it per variant
def strat_series(series_col, hold_td=None, hold_cal=None):
    col = 0 if series_col == "TOTAL" else 1
    events = [d for d in days
              if d.isoformat() in pcr and pcr[d.isoformat()][col] is not None
              and pcr[d.isoformat()][col] > 1.0]
    intervals = []
    for e in events:
        entry = pos_of[e] + 1
        if entry >= len(days):
            continue
        if hold_td is not None:
            intervals.append((entry + 1, min(entry + hold_td, len(days) - 1)))
        else:
            end = days[entry] + timedelta(days=hold_cal)
            j = entry + 1
            while j < len(days) and days[j] <= end:
                j += 1
            intervals.append((entry + 1, j - 1))
    invested = set()
    for s, e in merge(intervals):
        invested.update(range(s, e + 1))
    out = []
    for i in range(len(days)):
        r = rets[i] if i in invested else 0.0
        if i in invested and (i - 1) not in invested:
            r -= 0.0005
        out.append(r)
    return out

bear_mine = {
    "main_total_30td": bear(strat_series("TOTAL", hold_td=30)),
    "sensA_equity_30td": bear(strat_series("EQUITY", hold_td=30)),
    "sensB_total_30cal": bear(strat_series("TOTAL", hold_cal=30)),
}
all_ok = True
for name, m in mine.items():
    o = orig[name]
    bad = []
    for k, v in m.items():
        ov = o.get(k)
        if ov is None or abs(v - ov) > 1e-9:
            bad.append((k, v, ov))
            all_ok = False
    print(f"{name}: {'ALL OK' if not bad else 'MISMATCH ' + str(bad)}")
for name, b in bear_mine.items():
    o = orig[name]["bear"]
    bad = []
    for k, v in b.items():
        ov = o.get(k)
        if (v is None) != (ov is None) or (v is not None and abs(v - ov) > 1e-9):
            bad.append((k, v, ov))
            all_ok = False
    print(f"{name} bear: {'ALL OK' if not bad else 'MISMATCH ' + str(bad)}")
print("missing_pcr_days orig:", orig["missing_pcr_days"],
      "| mine:", sum(1 for d in days if d.isoformat() not in pcr))
print("n_days orig:", orig["n_trading_days"], "| mine:", len(days))
print("ALL_MATCH:", all_ok)
json.dump({"mine": mine, "all_ok": all_ok},
          open(f"{ROUND}/recheck_r23_newwindow.json", "w"), indent=1)
