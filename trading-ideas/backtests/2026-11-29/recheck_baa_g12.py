"""Independent recheck of r20-baa-g12 (2026-11-16 round) — stdlib only.
Reproduces backtest_baa_g12.py + lib.py from PRE_REGISTER.md §3j, using the
SAME daily CSVs in ../2026-11-16-daily-digging/, but written from scratch:
no pandas, no import of lib.py or the original backtest.
Compares every number in results_baa_g12.json (screen/holdout/bear/full,
legs, n_native, defensive_months).
"""
import csv, json, math, os
from datetime import date

D16 = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-16-daily-digging")
D29 = os.path.expanduser("~/workspace/goals/idea-catalog/hidden_files/2026-11-29-daily-digging")

CANARY = ['SPY', 'VWO', 'VEA', 'BND']
OFF = ['SPY', 'QQQ', 'IWM', 'VGK', 'EWJ', 'VWO', 'VNQ', 'DBC', 'GLD', 'TLT', 'HYG', 'LQD']
DEF = ['TIP', 'DBC', 'TLT', 'HYG', 'LQD', 'IEF', 'BND']
ALL = list(dict.fromkeys(CANARY + OFF + DEF + ['BIL']))

def load(t):
    px = {}
    with open(os.path.join(D16, f"{t}_daily.csv")) as f:
        for row in csv.DictReader(f):
            y, m, d = map(int, row["Date"].split("-"))
            px[date(y, m, d)] = float(row["Adj Close"])
    return px

px = {t: load(t) for t in ALL}
cal = sorted(px['SPY'])  # SPY trading calendar

# daily returns: close[d]/close[prev trading day]-1
dret = {}
for t in ALL:
    ds = sorted(px[t])
    r = {}
    for i in range(1, len(ds)):
        r[ds[i]] = px[t][ds[i]] / px[t][ds[i-1]] - 1.0
    dret[t] = r

# month-end closes: last trading day per (y,m); monthly returns on them
def month_ends(series):
    me = {}
    for d in sorted(series):
        me[(d.year, d.month)] = series[d]  # last one wins
    return me

me = {t: month_ends(px[t]) for t in ALL}
mkeys = sorted(me['SPY'])  # (y,m) tuples, all tickers share months from 2007-08
mkeys_t = {t: sorted(me[t]) for t in ALL}
mret = {}
for t in ALL:
    r = {}
    ks = mkeys_t[t]
    for i in range(1, len(ks)):
        r[ks[i]] = me[t][ks[i]] / me[t][ks[i-1]] - 1.0
    mret[t] = r

def cum_ret(t, mend, n):
    ks = mkeys_t[t]
    idx = ks.index(mend)
    w = [mret[t][ks[j]] for j in range(idx - n + 1, idx + 1)]
    if len(w) < n:
        return None
    p = 1.0
    for x in w:
        p *= (1 + x)
    return p - 1.0

def score13612(t, mend):
    rs = [cum_ret(t, mend, k) for k in (1, 3, 6, 12)]
    if any(v is None for v in rs):
        return None
    r1, r3, r6, r12 = rs
    return 12*r1 + 4*r3 + 2*r6 + 1*r12

def avg13(t, mend):
    ks = mkeys_t[t]
    idx = ks.index(mend)
    w = [me[t][ks[j]] for j in range(idx - 12, idx + 1)]
    if len(w) < 13:
        return None
    return sum(w) / 13.0

# decisions: month-ends 2008-08 .. 2026-09
decisions = [k for k in mkeys if (2008, 8) <= k <= (2026, 9)]
holdings = []
for (y, m) in decisions:
    mend = (y, m)
    can = {t: score13612(t, mend) for t in CANARY}
    assert all(v is not None for v in can.values()), (mend, can)
    defensive = any(v <= 0 for v in can.values())
    if not defensive:
        rank = {}
        for t in OFF:
            a = avg13(t, mend)
            assert a is not None
            rank[t] = me[t][mend] / a
        top6 = sorted(OFF, key=lambda t: -rank[t])[:6]
        w = {t: 1.0/6 for t in top6}
    else:
        r12 = {t: cum_ret(t, mend, 12) for t in DEF}
        assert all(v is not None for v in r12.values())
        top3 = sorted(DEF, key=lambda t: -r12[t])[:3]
        w = {}
        for t in top3:
            a = avg13(t, mend)
            if me[t][mend] <= a:
                w['BIL'] = w.get('BIL', 0) + 1.0/3
            else:
                w[t] = w.get(t, 0) + 1.0/3
    # exec day: first SPY trading day >= 1st of next month
    ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
    nxt1 = date(ny, nm, 1)
    exec_day = next(d for d in cal if d >= nxt1)
    holdings.append((exec_day, w, defensive))

first_nov = next(d for d in cal if d >= date(2026, 11, 1))
strat_daily = {}
legs = 0
prev_w = {}
cost_day = {}
for i, (exec_day, w, defensive) in enumerate(holdings):
    for k in set(prev_w) | set(w):
        if abs(prev_w.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turnover = sum(abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) for k in set(prev_w) | set(w))
    cost_day[exec_day] = turnover * 0.0005
    nxt_exec = holdings[i+1][0] if i + 1 < len(holdings) else first_nov
    for d in cal:
        if exec_day < d <= nxt_exec:
            s = 0.0
            ok = True
            for t, wt in w.items():
                if d not in dret[t]:
                    ok = False
                    break
                s += wt * dret[t][d]
            if ok:
                strat_daily[d] = s
    prev_w = w
for d, c in cost_day.items():
    if d in strat_daily:
        strat_daily[d] -= c

def monthly_comp(daily):
    out = {}
    for d in sorted(daily):
        k = (d.year, d.month)
        out[k] = out.get(k, 1.0) * (1 + daily[d])
    return {k: v - 1.0 for k, v in out.items()}

strat_m = monthly_comp(strat_daily)
spy_d = {d: dret['SPY'][d] for d in strat_daily if d in dret['SPY']}
spy_m = monthly_comp(spy_d)
common = sorted(set(strat_m) & set(spy_m))
common = [k for k in common if k <= (2026, 10)]
strat_m = {k: strat_m[k] for k in common}
spy_m = {k: spy_m[k] for k in common}

def sharpe(vals, freq):
    n = len(vals)
    if n < 2:
        return None
    mu = sum(vals) / n
    var = sum((x - mu) ** 2 for x in vals) / (n - 1)
    sd = math.sqrt(var)
    if sd == 0:
        return None
    return mu / sd * math.sqrt(freq)

def cumret(vals):
    p = 1.0
    for x in vals:
        p *= (1 + x)
    return p - 1.0

def maxdd(vals):
    # lib.py semantics: eq = cumprod(1+r) starting AFTER the first return;
    # the running peak starts at eq[0], NOT at a pre-series base of 1.0.
    eq = 1.0
    peak = None
    mdd = 0.0
    for x in vals:
        eq *= (1 + x)
        peak = eq if peak is None else max(peak, eq)
        mdd = min(mdd, eq / peak - 1.0)
    return mdd

n = len(common)
k = int(n * 0.8)
s_vals = [strat_m[c] for c in common]
b_vals = [spy_m[c] for c in common]
s_scr, s_hold = s_vals[:k], s_vals[k:]
b_scr, b_hold = b_vals[:k], b_vals[k:]

# bear segment: SPY drawdown <= -20% from running peak (full SPY close series)
spy_px = px['SPY']
peak = -1.0
bear_days = set()
for d in cal:
    peak = max(peak, spy_px[d])
    if spy_px[d] / peak - 1.0 <= -0.20:
        bear_days.add(d)
idx = [d for d in sorted(strat_daily) if d in bear_days]
s_bear = [strat_daily[d] for d in idx]
b_bear = [dret['SPY'][d] for d in idx]

out = {
    "id": "r20-baa-g12",
    "window": "2008-09->2026-10",
    "legs": legs,
    "n_native": n,
    "screen": {"n": len(s_scr), "strat_sharpe": sharpe(s_scr, 12), "spy_sharpe": sharpe(b_scr, 12)},
    "holdout": {"n": len(s_hold), "strat_sharpe": sharpe(s_hold, 12), "spy_sharpe": sharpe(b_hold, 12)},
    "bear": {"n_days": len(s_bear), "strat_sharpe": sharpe(s_bear, 252), "spy_sharpe": sharpe(b_bear, 252)},
    "full": {"strat_sharpe": sharpe(s_vals, 12), "spy_sharpe": sharpe(b_vals, 12),
             "strat_cum": cumret(s_vals), "spy_cum": cumret(b_vals),
             "strat_maxdd": maxdd(s_vals), "spy_maxdd": maxdd(b_vals)},
    "defensive_months": sum(1 for _, _, df in holdings if df),
}
out["screen"]["gate"] = max(0.6, out["screen"]["spy_sharpe"] + 0.5)
out["holdout"]["gate"] = max(0.6, out["holdout"]["spy_sharpe"] + 0.5)
out["screen"]["pass"] = out["screen"]["strat_sharpe"] >= out["screen"]["gate"]
out["holdout"]["pass"] = out["holdout"]["strat_sharpe"] >= out["holdout"]["gate"]
out["bear"]["pass"] = out["bear"]["strat_sharpe"] >= out["bear"]["spy_sharpe"]
out["compliant"] = bool(out["screen"]["pass"] and out["holdout"]["pass"] and out["bear"]["pass"] and legs >= 100)
out["blocked"] = bool(legs < 100)

orig = json.load(open(os.path.join(D16, "results_baa_g12.json")))

def cmp(path, a, b, tol=1e-9):
    if isinstance(a, bool) or isinstance(b, bool):
        ok = (a == b)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        ok = abs(a - b) <= tol * max(1.0, abs(b))
    else:
        ok = (a == b)
    print(f"{'OK ' if ok else 'FAIL'} {path}: recheck={a!r} orig={b!r}")
    return ok

checks = []
def walk(o, r, p=""):
    for key in o:
        if key in ("id", "window"):
            checks.append(cmp(p + key, r.get(key), o[key]))
        elif isinstance(o[key], dict):
            walk(o[key], r.get(key, {}), p + key + ".")
        else:
            checks.append(cmp(p + key, r.get(key), o[key]))

walk(orig, out)
print(f"\n{sum(checks)}/{len(checks)} checks match")
print("holdings:", len(holdings), "| legs:", legs, "| defensive months:", out["defensive_months"])
print("strat daily:", len(strat_daily), min(strat_daily), "->", max(strat_daily))
print("months:", n, common[0], "->", common[-1])
json.dump(out, open(os.path.join(D29, "recheck_baa_g12.json"), "w"), indent=2)
