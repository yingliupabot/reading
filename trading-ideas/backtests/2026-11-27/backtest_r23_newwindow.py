#!/usr/bin/env python3
"""r23 new-window exploratory backtest (2019-10-07 -> 2026-11-25).

Spec: PRE_REGISTER_r23_newwindow.md (frozen before fetching).
Rule: CBOE Total PCR > 1.0 event -> buy SPY at next trading day's close,
hold 30 trading days (union of windows); cash otherwise; 5bps per new
holding-window start. Sensitivities: (A) Equity PCR > 1.0; (B) 30 calendar
days (Total). Stdlib only.
"""
import csv
import json
import math
import statistics
from datetime import date, datetime, timedelta, timezone

ROUND = "_work/2026-11-27-daily-digging"

# --- load PCR ---
pcr = {}
with open(f"{ROUND}/pcr_2019_2026.csv") as f:
    for r in csv.DictReader(f):
        if r["ok"] == "1":
            pcr[r["date"]] = {
                "TOTAL": float(r["TOTAL"]) if r["TOTAL"] else None,
                "EQUITY": float(r["EQUITY"]) if r["EQUITY"] else None,
            }
missing = 0

# --- load SPY adj closes ---
raw = json.load(open(f"{ROUND}/spy_2019.json"))
res = raw["chart"]["result"][0]
closes = {}
for t, p in zip(res["timestamp"], res["indicators"]["adjclose"][0]["adjclose"]):
    if p is None:
        continue
    d = datetime.fromtimestamp(t, tz=timezone.utc).date()
    closes[d] = p
days = sorted(d for d in closes
              if date(2019, 10, 7) <= d <= date(2026, 11, 25))
idx = {d: i for i, d in enumerate(days)}
rets = {days[i]: closes[days[i]] / closes[days[i - 1]] - 1
        for i in range(1, len(days))}
# first window day's return vs 2019-10-04 close (full series)
prev = max(d for d in closes if d < days[0])
rets[days[0]] = closes[days[0]] / closes[prev] - 1

for d in days:
    if d.isoformat() not in pcr:
        missing += 1

def run(series, hold_trading_days=None, hold_calendar_days=None):
    """series: 'TOTAL' or 'EQUITY'. Returns dict of metrics."""
    events = [d for d in days
              if d.isoformat() in pcr and pcr[d.isoformat()][series] is not None
              and pcr[d.isoformat()][series] > 1.0]
    # invested return-day indices (union of windows).
    # Entry at the close of day entry=ei+1; returns accrue from the FOLLOWING
    # trading day, so the 30 trading days held are indices entry+1 .. entry+30.
    invested = set()
    for e in events:
        ei = idx[e]
        entry = ei + 1  # next trading day close (buy)
        if entry >= len(days):
            continue
        if hold_trading_days is not None:
            for j in range(entry + 1,
                           min(entry + 1 + hold_trading_days, len(days))):
                invested.add(j)
        else:
            end_date = days[entry] + timedelta(days=hold_calendar_days)
            for j in range(entry + 1, len(days)):
                if days[j] > end_date:
                    break
                invested.add(j)
    # strategy daily returns + costs on 0->1 transitions
    strat, spy_r = [], []
    switches = 0
    prev_pos = 0
    for j, d in enumerate(days):
        pos = 1 if j in invested else 0
        r = pos * rets[d]
        if pos == 1 and prev_pos == 0:
            r -= 0.0005
            switches += 1
        strat.append(r)
        spy_r.append(rets[d])
        prev_pos = pos
    return {
        "events": len(events),
        "windows": switches,
        "pct_invested": len(invested) / len(days),
        "strat_sharpe_daily": sharpe(strat, 252),
        "spy_sharpe_daily": sharpe(spy_r, 252),
        "strat_sharpe_monthly": sharpe(monthly(strat, days), 12),
        "spy_sharpe_monthly": sharpe(monthly(spy_r, days), 12),
        "strat_cum": cum(strat),
        "spy_cum": cum(spy_r),
        "strat_maxdd": maxdd(strat),
        "spy_maxdd": maxdd(spy_r),
        "n_days": len(days),
        "bear": bear_split(strat, spy_r, days, closes),
    }

def sharpe(rs, ann):
    return statistics.mean(rs) / statistics.stdev(rs) * math.sqrt(ann)

def cum(rs):
    eq = 1.0
    for r in rs:
        eq *= (1 + r)
    return eq - 1.0

def maxdd(rs):
    eq, peak, worst = 1.0, 1.0, 0.0
    for r in rs:
        eq *= (1 + r)
        peak = max(peak, eq)
        worst = min(worst, eq / peak - 1.0)
    return worst

def monthly(rs, ds):
    eq = [1.0]
    for r in rs:
        eq.append(eq[-1] * (1 + r))
    months = sorted({(d.year, d.month) for d in ds})
    vals = []
    for (y, m) in months:
        md = [i for i, d in enumerate(ds) if d.year == y and d.month == m]
        vals.append(eq[md[-1] + 1])
    out = [vals[0] - 1.0]
    for i in range(1, len(vals)):
        out.append(vals[i] / vals[i - 1] - 1)
    return out

def bear_split(strat, spy_r, ds, closes):
    # bear day: SPY close drawdown from running peak (in-window) <= -20%
    peak = None
    bear_idx = []
    for j, d in enumerate(ds):
        peak = closes[d] if peak is None else max(peak, closes[d])
        if closes[d] / peak - 1 <= -0.20:
            bear_idx.append(j)
    if len(bear_idx) < 2:
        return {"bear_days": len(bear_idx), "strat_sharpe": None,
                "spy_sharpe": None}
    s_b = [strat[j] for j in bear_idx]
    p_b = [spy_r[j] for j in bear_idx]
    return {"bear_days": len(bear_idx),
            "strat_sharpe": sharpe(s_b, 252),
            "spy_sharpe": sharpe(p_b, 252)}

out = {
    "window": ["2019-10-07", "2026-11-25"],
    "n_trading_days": len(days),
    "missing_pcr_days": missing,
    "main_total_30td": run("TOTAL", hold_trading_days=30),
    "sensA_equity_30td": run("EQUITY", hold_trading_days=30),
    "sensB_total_30cal": run("TOTAL", hold_calendar_days=30),
}
json.dump(out, open(f"{ROUND}/results_r23_newwindow.json", "w"), indent=1)
for k, v in out.items():
    if isinstance(v, dict):
        print(f"== {k}")
        for kk, vv in v.items():
            print(f"   {kk}: {vv}")
    else:
        print(f"{k}: {v}")
