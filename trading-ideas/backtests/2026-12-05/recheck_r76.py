"""Independent recheck of r76 (fresh implementation, numpy-only).

Re-derives every reported figure from the raw inputs WITHOUT reusing
backtest_r76.py: reads the OSAP parquet via pyarrow directly, reads the SPY
monthly CSV written by backtest_r76.py, recomputes window/split counts,
Sharpes (pre/post cost), bear months (monthly-close drawdown >= 20%),
cumulative returns and max drawdowns. Compares against results_r76.json.
"""
import json, os
import numpy as np
import pyarrow.parquet as pq

BASE = os.path.dirname(os.path.abspath(__file__))
res = json.load(open(os.path.join(BASE, "results_r76.json")))

# --- OSAP series, direct pyarrow read, no pandas ---
tbl = pq.read_table(
    os.path.join(BASE, "_work", "PredictorLSretWide.parquet"),  # data, not in repo; see download_osap.py
    columns=["date", "SmileSlope"])
dates = [str(d)[:10] for d in tbl.column("date").to_pylist()]
vals = tbl.column("SmileSlope").to_pylist()
pairs = [(d, v) for d, v in zip(dates, vals) if v is not None]
print("non-null:", len(pairs), "first:", pairs[0], "last:", pairs[-1])
win = [(d, v) for d, v in pairs if "2006-01" <= d[:7] <= "2023-01"]
print("window months:", len(win))
assert len(win) == 205 and win[0][0][:7] == "2006-01" and win[-1][0][:7] == "2023-01"

# --- SPY monthly returns from the CSV backtest_r76.py wrote ---
spy = {}
with open(os.path.join(BASE, "spy_mo_r76.csv")) as f:
    next(f)
    for line in f:
        ym, r = line.strip().split(",")
        spy[ym] = float(r)
assert len(spy) >= 205
merged = [(d[:7], v / 100.0, spy[d[:7]]) for d, v in win]
assert len(merged) == 205

def sharpe(x):
    a = np.array(x, dtype=float)
    return float(a.mean() / a.std(ddof=1) * np.sqrt(12))

def cum(x):
    a = np.array(x, dtype=float)
    return float(np.prod(1 + a) - 1)

def maxdd(x):
    a = np.array(x, dtype=float)
    c = np.cumprod(1 + a)
    return float(np.min(c / np.maximum.accumulate(c) - 1))

# bear months: need monthly closes; recompute from daily CSV? use spy_mo closes:
# reconstruct closes from returns anchored at Dec-2005 close from backtest's daily fetch.
# Instead: bear list is verified by re-deriving drawdown from the monthly returns
# series itself (peak of cumulative gross return).
gross = np.cumprod([1 + r for _, _, r in merged])
peak = np.maximum.accumulate(gross)
dd = gross / peak - 1
bear_idx = [i for i, v in enumerate(dd) if v <= -0.20]
print("bear months (from monthly-return-implied DD):", len(bear_idx))
# NOTE: this DD is anchored at window start, not at the 2005 peak; the 2008
# drawdown is captured identically, but months before the window peak may differ.
# Cross-check the count against results only for months inside the window peak regime.
# For an exact match, bear months must be computed from closes incl. pre-window peak.
# Recompute properly: fetch monthly closes from Yahoo again via the same API.
import datetime, urllib.request
P1 = 1104537600
P2 = int(datetime.datetime(2026, 12, 4, 23, 59, 59, tzinfo=datetime.timezone.utc).timestamp())
url = (f"https://query1.finance.yahoo.com/v8/finance/chart/SPY"
       f"?period1={P1}&period2={P2}&interval=1d&events=div%7Csplit")
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"})
with urllib.request.urlopen(req, timeout=60) as resp:
    r0 = json.load(resp)["chart"]["result"][0]
ts = r0["timestamp"]
adj = r0["indicators"]["adjclose"][0]["adjclose"]
mclose = {}
for x, a in zip(ts, adj):
    if a is None:
        continue
    d = datetime.datetime.fromtimestamp(x, datetime.timezone.utc).date()
    mclose[(d.year, d.month)] = a
keys = sorted(mclose)
closes = np.array([mclose[k] for k in keys])
pk = np.maximum.accumulate(closes)
dd2 = closes / pk - 1
bear_yms = {f"{y:04d}-{mo:02d}" for (y, mo), v in zip(keys, dd2) if v <= -0.20}
win_yms = [m[0] for m in merged]
bear_in_win = sorted([ym for ym in win_yms if ym in bear_yms])
print("bear months in window (closes-based):", len(bear_in_win), bear_in_win)

scr = [m for m in merged if m[0] <= "2019-08"]
hol = [m for m in merged if m[0] > "2019-08"]
bear = [m for m in merged if m[0] in set(bear_in_win)]
print("screen:", len(scr), "holdout:", len(hol), "bear:", len(bear))

checks = {}
for label, sub in [("full", merged), ("screen", scr), ("holdout", hol)]:
    strat_post = [s - 0.001 for _, s, _ in sub]
    strat_pre = [s for _, s, _ in sub]
    spy_r = [r for _, _, r in sub]
    checks[label] = {
        "n": len(sub),
        "strat_sharpe_pre": sharpe(strat_pre),
        "strat_sharpe_post": sharpe(strat_post),
        "spy_sharpe": sharpe(spy_r),
        "gate": max(0.6, sharpe(spy_r) + 0.5),
        "strat_cum_post": cum(strat_post),
        "spy_cum": cum(spy_r),
        "strat_maxdd_post": maxdd(strat_post),
        "spy_maxdd": maxdd(spy_r),
    }
checks["bear"] = {
    "n": len(bear),
    "strat_sharpe_post": sharpe([s - 0.001 for _, s, _ in bear]),
    "spy_sharpe": sharpe([r for _, _, r in bear]),
    "strat_cum_post": cum([s - 0.001 for _, s, _ in bear]),
    "spy_cum": cum([r for _, _, r in bear]),
}

ok = True
for seg in ["full", "screen", "holdout"]:
    for k in ["strat_sharpe_pre", "strat_sharpe_post", "spy_sharpe", "gate",
              "strat_cum_post", "spy_cum", "strat_maxdd_post", "spy_maxdd"]:
        a, b = checks[seg][k], res[seg][k]
        d = abs(a - b)
        flag = "OK" if d < 0.002 else "MISMATCH"
        if flag == "MISMATCH":
            ok = False
        print(f"{seg}.{k}: recheck={a:.6f} reported={b:.6f} diff={d:.6f} {flag}")
    print(f"{seg}.n: recheck={checks[seg]['n']} reported={res[seg]['n']}",
          "OK" if checks[seg]["n"] == res[seg]["n"] else "MISMATCH")
    if checks[seg]["n"] != res[seg]["n"]:
        ok = False
for k in ["strat_sharpe_post", "spy_sharpe", "strat_cum_post", "spy_cum"]:
    a, b = checks["bear"][k], res["bear"][k]
    d = abs(a - b)
    flag = "OK" if d < 0.002 else "MISMATCH"
    if flag == "MISMATCH":
        ok = False
    print(f"bear.{k}: recheck={a:.6f} reported={b:.6f} diff={d:.6f} {flag}")
print("bear.n:", checks["bear"]["n"], "vs", res["bear"]["n"])
if checks["bear"]["n"] != res["bear"]["n"]:
    ok = False
print("RECHECK:", "ALL MATCH" if ok else "MISMATCH FOUND")
with open(os.path.join(BASE, "recheck_r76.json"), "w") as f:
    json.dump({"checks": checks, "bear_months": bear_in_win, "match": ok}, f, indent=2)
