#!/usr/bin/env python3
"""Independent recheck of r29 E1 (Polymarket recession regime), 2026-11-26 round.
Fresh stdlib-only implementation (json/math/statistics/datetime). No pandas,
no shared lib import. Spec: 2026-11-25 PRE_REGISTER.md.
Compares against results_e1_polymarket.json; prints per-number diffs."""
import json, math, statistics
from datetime import datetime, timezone, date, timedelta

BASE = "_work/2026-11-25-daily-digging"
ROUND = "_work/2026-11-26-daily-digging"

def load_yahoo(path):
    raw = json.load(open(path))
    res = raw["chart"]["result"][0]
    ts = res["timestamp"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    out = {}
    for t, p in zip(ts, adj):
        if p is None:
            continue
        d = datetime.fromtimestamp(t, tz=timezone.utc).date()  # 9:30 ET = 14:30 UTC, same date
        out[d] = p
    return out

spy = load_yahoo(f"{BASE}/spy_2025.json")
tlt = load_yahoo(f"{BASE}/tlt_2025.json")
hist = json.load(open(f"{BASE}/probe/hist_rec25_yes.json"))["history"]
hist = sorted(hist, key=lambda x: x["t"])

# data identity
spy_days = sorted(spy)
tlt_days = sorted(tlt)
print("SPY rows:", len(spy), spy_days[0], "->", spy_days[-1])
print("TLT rows:", len(tlt), tlt_days[0], "->", tlt_days[-1])
print("hist points:", len(hist), datetime.fromtimestamp(hist[0]["t"], tz=timezone.utc),
      "->", datetime.fromtimestamp(hist[-1]["t"], tz=timezone.utc))

# daily returns from FULL series, then window-slice (per PRE_REGISTER)
def daily_rets(px):
    days = sorted(px)
    return {days[i]: px[days[i]] / px[days[i - 1]] - 1 for i in range(1, len(days))}

r_spy = daily_rets(spy)
r_tlt = daily_rets(tlt)
start, end = date(2025, 1, 2), date(2025, 12, 31)
wdays = [d for d in sorted(r_spy) if start <= d <= end]
assert len(wdays) == 250, len(wdays)
assert all(d in r_tlt for d in wdays)

def p_daily(d):
    # last point with t <= d 23:59:59 UTC
    cutoff = datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=timezone.utc).timestamp()
    p = None
    for pt in hist:
        if pt["t"] <= cutoff:
            p = pt["p"]
        else:
            break
    return p

# decision dates: last trading day of each month Jan..Nov 2025
decisions = []
for m in range(1, 12):
    mdays = [d for d in wdays if d.month == m]
    decisions.append(mdays[-1])
assert len(decisions) == 11

def sharpe(rets, ann):
    m = statistics.mean(rets)
    s = statistics.stdev(rets)  # ddof=1
    return m / s * math.sqrt(ann)

def maxdd(equity):
    peak = equity[0]
    worst = 0.0
    for v in equity:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return worst

def run(thr):
    # position per trading day; initial SPY; switch cost 5bps on first day of new position
    pos = "SPY"
    target_by_day = {}
    switches = 0
    decs = []
    cur = "SPY"
    for d in decisions:
        p = p_daily(d)
        tgt = "TLT" if p >= thr else "SPY"
        decs.append([d.isoformat(), p, tgt])
        if tgt != cur:
            switches += 1
        cur = tgt
    # position for each window day: latest decision strictly before that day
    # (decision at month-end close; new position earns from next trading day)
    pos_for = {}
    cur = "SPY"
    di = 0
    for d in wdays:
        while di < len(decisions) and decisions[di] < d:
            # decision day has passed; position becomes that decision's target
            p = p_daily(decisions[di])
            cur = "TLT" if p >= thr else "SPY"
            di += 1
        pos_for[d] = cur
    # strategy returns with switch cost on first day of a new position
    strat_rets = []
    prev_pos = "SPY"
    tlt_days_count = 0
    for d in wdays:
        p = pos_for[d]
        if p == "TLT":
            tlt_days_count += 1
        r = r_tlt[d] if p == "TLT" else r_spy[d]
        if p != prev_pos:
            r -= 0.0005  # 5bps on first trading day of new position
        prev_pos = p
        strat_rets.append(r)
    spy_rets = [r_spy[d] for d in wdays]
    tlt_rets = [r_tlt[d] for d in wdays]

    def equity(rets):
        eq = [1.0]
        for r in rets:
            eq.append(eq[-1] * (1 + r))
        return eq
    eq_s, eq_spy, eq_tlt = equity(strat_rets), equity(spy_rets), equity(tlt_rets)

    # monthly returns: month-end equity vs prior month-end (Dec 2024 base = 1.0)
    def monthly_rets(eq):
        vals = []
        for m in range(1, 13):
            mdays = [i for i, d in enumerate(wdays) if d.month == m]
            vals.append(eq[mdays[-1] + 1])
        rets = [vals[0] / 1.0 - 1]
        for i in range(1, 12):
            rets.append(vals[i] / vals[i - 1] - 1)
        return rets
    mr_s = monthly_rets(eq_s)
    mr_spy = monthly_rets(eq_spy)

    # April maxDD: within April 2025, running peak starts at Mar-31 equity
    def april_maxdd(eq):
        idx = [i for i, d in enumerate(wdays) if d.month == 4]
        base = eq[idx[0]]  # equity at Mar-31 close (index = position before first April day)
        peak = base
        worst = 0.0
        for i in idx:
            v = eq[i + 1]
            peak = max(peak, v)
            worst = min(worst, v / peak - 1)
        return worst

    return {
        "threshold": thr,
        "decisions": decs,
        "switches": switches,
        "months_in_TLT_trading_days": tlt_days_count,
        "strat_sharpe_daily": sharpe(strat_rets, 252),
        "spy_sharpe_daily": sharpe(spy_rets, 252),
        "tlt_sharpe_daily": sharpe(tlt_rets, 252),
        "strat_sharpe_monthly": sharpe(mr_s, 12),
        "spy_sharpe_monthly": sharpe(mr_spy, 12),
        "strat_cum": eq_s[-1] - 1,
        "spy_cum": eq_spy[-1] - 1,
        "tlt_cum": eq_tlt[-1] - 1,
        "strat_maxdd": maxdd(eq_s),
        "spy_maxdd": maxdd(eq_spy),
        "april_maxdd_strat": april_maxdd(eq_s),
        "april_maxdd_spy": april_maxdd(eq_spy),
        "n_days": len(wdays),
    }

orig = json.load(open(f"{BASE}/results_e1_polymarket.json"))
out = {}
n_match = 0
n_total = 0
for thr_key in ["0.3", "0.25", "0.5"]:
    thr = float(thr_key)
    got = run(thr)
    want = orig[thr_key]
    out[thr_key] = got
    print(f"\n=== threshold {thr_key} ===")
    for k in ["decisions", "switches", "months_in_TLT_trading_days",
              "strat_sharpe_daily", "spy_sharpe_daily", "tlt_sharpe_daily",
              "strat_sharpe_monthly", "spy_sharpe_monthly",
              "strat_cum", "spy_cum", "tlt_cum",
              "strat_maxdd", "spy_maxdd",
              "april_maxdd_strat", "april_maxdd_spy", "n_days"]:
        n_total += 1
        g, w = got[k], want[k]
        if k == "decisions":
            ok = all(g[i][0] == w[i][0] and abs(g[i][1] - w[i][1]) < 1e-12 and g[i][2] == w[i][2]
                     for i in range(len(w))) and len(g) == len(w)
            print(f"  {k}: {'MATCH' if ok else 'MISMATCH'}")
            if not ok:
                print("   got :", g)
                print("   want:", w)
        else:
            diff = abs(g - w) if isinstance(g, (int, float)) else (g != w)
            ok = diff < 1e-9 if isinstance(diff, float) else not diff
            print(f"  {k}: got {g!r} want {w!r} diff {diff if isinstance(diff, float) else diff} {'MATCH' if ok else 'MISMATCH'}")
        n_match += 1 if ok else 0

print(f"\nTOTAL: {n_match}/{n_total} match")
json.dump(out, open(f"{ROUND}/recheck_e1.json", "w"), indent=1)
