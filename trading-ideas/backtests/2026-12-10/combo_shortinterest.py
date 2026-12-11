"""r129 ShortInterest: how it combines with SPY, and how fragile each mix is to
a higher short-borrow fee. EXPLORATORY, post-hoc: weights were NOT pre-registered,
nothing here is a gate result.

Input: the published monthly series (trading-ideas/factors/shortinterest/equity_monthly.csv):
  strategy_net = OSAP ShortInterest long-short monthly return after 10bp/month cost
                 and 0.5%/yr borrow floor (the note page's 5bps tier)
  spy_ret      = SPY buy-and-hold monthly total return
Mixes (rebalanced monthly to fixed weights):
  overlay w : 100% SPY + w x long-short. The long-short leg is treated as
              self-financing: no margin interest charged, no cash yield earned.
  half/half : 50% SPY + 50% long-short.
Extra borrow: x per year deducted from the long-short return (x/12 per month),
on top of the 0.5%/yr already in strategy_net.
Sharpe is rf=0, annualised with sqrt(12). Annual = compound annual return.
Usage: python combo_shortinterest.py [path/to/equity_monthly.csv]
"""
import csv, json, math, statistics as st, sys

path = sys.argv[1] if len(sys.argv) > 1 else "_work/equity_monthly_shortinterest.csv"
rows = list(csv.DictReader(open(path)))
s = [float(r["strategy_net"]) for r in rows]
m = [float(r["spy_ret"]) for r in rows]
assert len(rows) == 240 and rows[0]["date"] == "2006-01-31" and rows[-1]["date"] == "2025-12-31"
SPLIT = 168  # same 70/30 split as the gate run


def sharpe(x): return st.mean(x) / st.stdev(x) * math.sqrt(12)
def ann(x): return math.prod(1 + r for r in x) ** (12 / len(x)) - 1
def cum(x): return math.prod(1 + r for r in x) - 1
def vol(x): return st.stdev(x) * math.sqrt(12)
def maxdd(x):
    e = p = 1.0; w = 0.0
    for r in x:
        e *= 1 + r; p = max(p, e); w = min(w, e / p - 1)
    return w
def worst12(x): return min(math.prod(1 + r for r in x[i:i + 12]) - 1 for i in range(len(x) - 11))
def corr(a, b):
    ma, mb = st.mean(a), st.mean(b)
    return sum((i - ma) * (j - mb) for i, j in zip(a, b)) / ((len(a) - 1) * st.stdev(a) * st.stdev(b))
def stats(x):
    return {"sharpe": round(sharpe(x), 3), "ann": round(ann(x), 4), "cum": round(cum(x), 4),
            "vol": round(vol(x), 4), "max_dd": round(maxdd(x), 4),
            "worst_month": round(min(x), 4), "worst_12m": round(worst12(x), 4)}


def mixes(ls, spy):
    out = {"spy_only": spy, "ls_only": ls}
    for w in (0.25, 0.5, 1.0):
        out[f"overlay_{w}"] = [a + w * b for a, b in zip(spy, ls)]
    out["half_half"] = [0.5 * a + 0.5 * b for a, b in zip(spy, ls)]
    return out


res = {"input": path, "n_months": len(rows), "split_index": SPLIT,
       "corr_ls_spy": round(corr(s, m), 3),
       "note": "exploratory, post-hoc weights, not a gate result", "segments": {}, "extra_borrow": {}}
for name, sl in (("full", slice(0, 240)), ("screen", slice(0, SPLIT)), ("holdout", slice(SPLIT, 240))):
    res["segments"][name] = {k: stats(v) for k, v in mixes(s[sl], m[sl]).items()}
for x in (0.0, 0.02, 0.05, 0.08, 0.10):
    s2 = [r - x / 12 for r in s]
    res["extra_borrow"][f"{x:.2f}"] = {
        name: {k: {"sharpe": round(sharpe(v), 3), "ann": round(ann(v), 4)}
               for k, v in mixes(s2[sl], m[sl]).items() if k != "spy_only"}
        for name, sl in (("full", slice(0, 240)), ("holdout", slice(SPLIT, 240)))}
# break-even extra borrow where each mix's full-window Sharpe falls to SPY's
spy_sh = sharpe(m)
be = {}
for k in ("overlay_0.25", "overlay_0.5", "overlay_1.0", "half_half"):
    lo, hi = 0.0, 0.60
    for _ in range(60):
        mid = (lo + hi) / 2
        v = mixes([r - mid / 12 for r in s], m)[k]
        lo, hi = (mid, hi) if sharpe(v) > spy_sh else (lo, mid)
    be[k] = round(lo, 4)
res["breakeven_extra_borrow_sharpe_eq_spy"] = be
lo, hi = 0.0, 0.60
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if ann([r - mid / 12 for r in s]) > 0 else (lo, mid)
res["breakeven_extra_borrow_ls_ann_zero"] = round(lo, 4)
worst = sorted(range(240), key=lambda i: s[i])[:6]
res["ls_worst_months"] = [{"date": rows[i]["date"], "ls": round(s[i], 4), "spy": round(m[i], 4)} for i in worst]
json.dump(res, open("combo_shortinterest.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
