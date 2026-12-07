"""Independent recheck of r89 (fresh implementation: manual EWMA loops, no pandas
ewm/rolling; same spec as PRE_REGISTER_r89.md). Compares headline stats."""
import json
import math

import pandas as pd

COINS = ["BTC", "ETH", "XRP", "BCH", "LTC", "ADA", "XLM", "NEO", "EOS", "XMR"]
p = pd.read_csv("panel_keel.csv", index_col=0, parse_dates=True)
w = p.loc["2018-01-01":"2026-11-30"].dropna().copy()
n = len(w)

def ewma(vals, span):
    a = 2.0 / (span + 1.0)
    out = [float("nan")] * n
    e = vals[0]
    for i, v in enumerate(vals):
        e = a * v + (1 - a) * e if i > 0 else v
        out[i] = e
    return out

def std(vals):
    m = sum(vals) / len(vals)
    return math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))

fc = []
for c in COINS:
    cl = [float(x) for x in w[c]]
    f16 = ewma(cl, 16)
    f64 = ewma(cl, 64)
    dcl = [0.0] + [cl[i] - cl[i - 1] for i in range(1, n)]
    trend = [float("nan")] * n
    for i in range(35, n):
        s = std(dcl[i - 35:i + 1])
        trend[i] = (f16[i] - f64[i]) / s if s > 0 else float("nan")
    raw = [float("nan")] * n
    for i in range(16, n):
        if not math.isnan(trend[i]) and not math.isnan(trend[i - 16]):
            raw[i] = trend[i] - trend[i - 16]
    f = [float("nan")] * n
    for i in range(n):
        hist = [x for x in raw[max(0, i - 89):i + 1] if not math.isnan(x)]
        if hist and not math.isnan(raw[i]):
            sc = sum(abs(x) for x in hist) / len(hist)
            v = raw[i] / sc * 10.0 if sc > 0 else 0.0
            f[i] = max(-20.0, min(20.0, v))
    fc.append(f)

rets = {}
for c in COINS:
    cl = [float(x) for x in w[c]]
    rets[c] = [0.0] + [cl[i] / cl[i - 1] - 1.0 for i in range(1, n)]

vol = {}
for c in COINS:
    r = rets[c]
    vol[c] = [float("nan")] * n
    for i in range(35, n):
        vol[c][i] = std(r[i - 35:i + 1])

W = [[0.0] * len(COINS) for _ in range(n)]
daily_target = 0.25 / math.sqrt(365.0)
for d in range(251, n):
    wth = [0.0] * len(COINS)
    for j, c in enumerate(COINS):
        f = fc[j][d - 2]
        s = vol[c][d - 2]
        if not math.isnan(f) and not math.isnan(s) and s > 0:
            wth[j] = (f / 10.0) * (daily_target / s)
    lev = sum(abs(x) for x in wth)
    if lev > 2.0:
        wth = [x * (2.0 / lev) for x in wth]
    W[d] = wth

net = []
for d in range(n):
    g = sum(W[d][j] * rets[COINS[j]][d] for j in range(len(COINS)))
    cst = 0.0005 * (sum(abs(W[d][j] - W[d - 1][j]) for j in range(len(COINS))) if d > 0 else 0.0)
    net.append(g - cst)

def sharpe(rs, annual):
    m = sum(rs) / len(rs)
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / len(rs))
    return m / sd * math.sqrt(annual)

def cum(rs):
    v = 1.0
    for x in rs:
        v *= 1 + x
    return v - 1

def maxdd(rs):
    eq, peak, mdd = 1.0, 1.0, 0.0
    for x in rs:
        eq *= 1 + x
        peak = max(peak, eq)
        mdd = min(mdd, eq / peak - 1)
    return mdd

idx = list(range(251, n))
split = w.index.get_loc(pd.Timestamp("2025-04-08"))
scr = [d for d in idx if d <= split]
hol = [d for d in idx if d > split]
res = {
    "screen_sharpe": sharpe([net[d] for d in scr], 365),
    "holdout_sharpe": sharpe([net[d] for d in hol], 365),
    "full_sharpe": sharpe([net[d] for d in idx], 365),
    "full_cum": cum([net[d] for d in idx]),
    "max_dd": maxdd([net[d] for d in idx]),
    "legs": sum(1 for d in idx for j in range(len(COINS)) if abs(W[d][j] - W[d - 1][j]) > 1e-12),
}
print(json.dumps(res, indent=2))
main = json.load(open("results_r89.json"))
checks = {
    "screen_sharpe": (res["screen_sharpe"], main["screen"]["sharpe"]),
    "holdout_sharpe": (res["holdout_sharpe"], main["holdout"]["sharpe"]),
    "full_sharpe": (res["full_sharpe"], main["full"]["sharpe"]),
    "full_cum": (res["full_cum"], main["full"]["cum"]),
    "max_dd": (res["max_dd"], main["max_dd"]),
    "legs": (res["legs"], main["legs"]),
}
ok = True
for k, (a, b) in checks.items():
    match = abs(a - b) < 1e-9 if isinstance(a, float) else a == b
    ok = ok and match
    print(f"{k}: recheck={a} main={b} {'MATCH' if match else 'MISMATCH'}")
print("RECHECK", "PASS" if ok else "FAIL")
with open("recheck_r89.json", "w") as f:
    json.dump(res, f, indent=2)
