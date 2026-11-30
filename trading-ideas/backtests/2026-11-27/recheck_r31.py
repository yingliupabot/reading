#!/usr/bin/env python3
"""Independent recheck of r31 (E2 Kalshi Fed-path regime), 2026-11-27 round.

Fresh stdlib-only script (json/math/statistics/datetime). Does NOT import
backtest_e2_e2b.py. Recomputes from:
  - ../2026-11-26-daily-digging/e2_legs.json  (processed Kalshi leg prices)
  - ../2026-11-26-daily-digging/spy_5y.json / tlt_5y.json (Yahoo chart JSON)
and compares every number against
  - ../2026-11-26-daily-digging/results_e2.json

Spec: ../2026-11-26-daily-digging/PRE_REGISTER.md (E2 section).
Price-at-decision convention tested here: last leg price with key date <= D.
"""
import json
import math
import statistics
from datetime import date, datetime, timedelta

BASE = "_work/2026-11-26-daily-digging"
OUT = "_work/2026-11-27-daily-digging"

# --- suffix -> bp weight, from PRE_REGISTER (own mapping, not the file's) ---
W = {"C26": -50, "C24": -50, "C>25": -50, "C25": -25,
     "H0": 0, "H25": 25, "H26": 50, "H>25": 50}

legs = json.load(open(f"{BASE}/e2_legs.json"))
meetings = legs["meetings"]          # meeting -> {close, legs{suffix: ticker}, source}
legmap = legs["legs"]                # ticker -> {meeting, suffix, weight, prices{date: p}}

# cross-check: file's own weight field vs my mapping
w_mismatch = []
for tk, lg in legmap.items():
    if lg["weight"] != W[lg["suffix"]]:
        w_mismatch.append((tk, lg["suffix"], lg["weight"], W[lg["suffix"]]))

# --- Yahoo adj closes ---
def load_prices(path):
    res = json.load(open(path))["chart"]["result"][0]
    ts = res["timestamp"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    out = {}
    for t, p in zip(ts, adj):
        d = datetime.utcfromtimestamp(t).date()
        out[d] = p
    return out

spy = load_prices(f"{BASE}/spy_5y.json")
tlt = load_prices(f"{BASE}/tlt_5y.json")

def daily_rets(px):
    ds = sorted(px)
    return {ds[i]: px[ds[i]] / px[ds[i - 1]] - 1 for i in range(1, len(ds))}

r_spy = daily_rets(spy)
r_tlt = daily_rets(tlt)
# wdays: closes inside the window (returns exist for every wday, incl. the
# first, because daily_rets is built on the FULL series back to 2021-11-26)
days = sorted(set(r_spy) & set(r_tlt))
days = [d for d in days if date(2023, 5, 1) <= d <= date(2026, 11, 25)]
assert len(days) == 898, f"closes in window: {len(days)} (expect 898)"

# --- month-end decision dates: last trading day of each month May 2023..Oct 2026 ---
dec_dates = []
cur = (2023, 5)
while cur <= (2026, 10):
    y, m = cur
    mdays = [d for d in days if d.year == y and d.month == m]
    dec_dates.append(mdays[-1])
    cur = (y + 1, 1) if m == 12 else (y, m + 1)
assert len(dec_dates) == 42, f"decisions: {len(dec_dates)}"

def price_at(ticker, D):
    """Last leg price with key date <= D; None if no price yet."""
    pr = legmap[ticker]["prices"]
    keys = [k for k in pr if k <= D.isoformat()]
    if not keys:
        return None
    return pr[max(keys)]

def compute_E(D):
    """Nearest upcoming meeting = smallest meeting close strictly after D."""
    upcoming = [(m["close"], name) for name, m in meetings.items()
                if date.fromisoformat(m["close"]) > D]
    upcoming.sort()
    close_s, name = upcoming[0]
    m = meetings[name]
    tot, wsum = 0.0, 0.0
    for suffix, ticker in m["legs"].items():
        p = price_at(ticker, D)
        if p is None:
            p = 0.0
        w = W[suffix]
        tot += w * p
        wsum += p
    return (wsum and tot / wsum or 0.0), name

# --- recompute all 42 E values + meetings ---
E_list = []
for D in dec_dates:
    e, name = compute_E(D)
    E_list.append((D, e, name))

results = json.load(open(f"{BASE}/results_e2.json"))
orig_dec = results["main_pm12.5"]["decisions"]
e_mismatch = []
for (D, e, name), od in zip(E_list, orig_dec):
    if D.isoformat() != od[0] or name != od[2] or abs(e - od[1]) > 1e-9:
        e_mismatch.append((D.isoformat(), e, name, od))

# --- strategy simulation (own code, same spec as PRE_REGISTER) ---
def simulate(lo, hi, tlt_w):
    """lo/hi thresholds in bp; tlt_w = TLT weight when signal fires."""
    # targets per decision date
    targets = {}
    cur = "SPY"
    switches = 0
    for idx, D in enumerate(dec_dates):
        e = E_list[idx][1]
        tgt = "TLT" if e >= hi else ("SPY" if e <= lo else cur)
        targets[D] = tgt
        if tgt != cur:
            switches += 1
        cur = tgt
    # position + switch days over wdays
    pos_for = {}
    switch_days = set()
    cur = "SPY"
    prev = "SPY"
    di = 0
    for d in days:
        while di < len(dec_dates) and dec_dates[di] < d:
            cur = targets[dec_dates[di]]
            di += 1
        pos_for[d] = cur
        if cur != prev:
            switch_days.add(d)
        prev = cur
    strat_rets, spy_rets, tlt_rets = [], [], []
    for d in days:
        w = tlt_w if pos_for[d] == "TLT" else 0.0
        r = (1 - w) * r_spy[d] + w * r_tlt[d]
        if d in switch_days:
            r -= 0.0005
        strat_rets.append(r)
        spy_rets.append(r_spy[d])
        tlt_rets.append(r_tlt[d])
    tlt_days = sum(1 for d in days if pos_for[d] == "TLT")
    return strat_rets, spy_rets, tlt_rets, tlt_days, switches, days

def sharpe_daily(rets):
    return statistics.mean(rets) / statistics.stdev(rets) * math.sqrt(252)

def equity(rets):
    eq = [1.0]
    for r in rets:
        eq.append(eq[-1] * (1 + r))
    return eq

def sharpe_monthly(rets, rdates):
    # month-end equity vs prior month-end; base 1.0 before window start
    eq = equity(rets)
    months = sorted({(d.year, d.month) for d in rdates})
    vals = []
    for (y, m) in months:
        mdays = [i for i, d in enumerate(rdates) if d.year == y and d.month == m]
        vals.append(eq[mdays[-1] + 1])
    mrets = [vals[0] - 1.0]
    for i in range(1, len(vals)):
        mrets.append(vals[i] / vals[i - 1] - 1)
    return statistics.mean(mrets) / statistics.stdev(mrets) * math.sqrt(12), len(mrets)

def maxdd(rets):
    eq = equity(rets)
    peak, worst = eq[0], 0.0
    for v in eq:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1.0)
    return worst

def cum(rets):
    return equity(rets)[-1] - 1.0

variants = {
    "main_pm12.5": (-12.5, 12.5, 1.0),
    "sens_0bp": (0.0, 0.0, 1.0),
    "sens_pm25": (-25.0, 25.0, 1.0),
    "variant_50pct_tlt": (-12.5, 12.5, 0.5),
}

report = {"weight_mismatches": w_mismatch,
          "n_closes": len(days),
          "n_decisions": len(dec_dates),
          "E_mismatches": e_mismatch,
          "variants": {}}
all_ok = (not w_mismatch) and (not e_mismatch)

for name, (lo, hi, tw) in variants.items():
    sr, spr, tr, tlt_days, sw, rdates = simulate(lo, hi, tw)
    got = {
        "strat_sharpe_daily": sharpe_daily(sr),
        "spy_sharpe_daily": sharpe_daily(spr),
        "tlt_sharpe_daily": sharpe_daily(tr),
        "strat_sharpe_monthly": sharpe_monthly(sr, rdates)[0],
        "spy_sharpe_monthly": sharpe_monthly(spr, rdates)[0],
        "strat_cum": cum(sr),
        "spy_cum": cum(spr),
        "tlt_cum": cum(tr),
        "strat_maxdd": maxdd(sr),
        "spy_maxdd": maxdd(spr),
        "n_days": len(sr),
        "months_in_TLT_trading_days": tlt_days,
        "switches": sw,
    }
    orig = results[name]
    cmp = {}
    for k, v in got.items():
        if k not in orig:
            cmp[k] = {"mine": v, "orig": None, "diff": None, "ok": None}
            continue
        o = orig[k]
        diff = abs(v - o)
        ok = diff < 1e-9
        cmp[k] = {"mine": v, "orig": o, "diff": diff, "ok": ok}
        all_ok = all_ok and ok
    report["variants"][name] = cmp

report["ALL_MATCH"] = all_ok
json.dump(report, open(f"{OUT}/recheck_r31.json", "w"), indent=1, default=str)

print("weight mismatches:", w_mismatch)
print("E mismatches (42):", len(e_mismatch))
for m in e_mismatch[:5]:
    print("  ", m)
print("n_closes:", len(days), "n_decisions:", len(dec_dates))
for name, cmp in report["variants"].items():
    bad = [k for k, v in cmp.items() if v["ok"] is False]
    print(f"{name}: {'ALL OK' if not bad else 'MISMATCH: ' + str(bad)}")
    for k, v in cmp.items():
        if v["ok"] is False:
            print(f"   {k}: mine={v['mine']!r} orig={v['orig']!r} diff={v['diff']!r}")
print("ALL_MATCH:", all_ok)
