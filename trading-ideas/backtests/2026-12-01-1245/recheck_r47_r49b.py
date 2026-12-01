"""独立复核 r47 与 r49b：不 import 本目录的 backtest_*.py，也不用 lib.report()；
持仓用逐笔"持有区间"列表 + 逐日循环构造（与主脚本的矩阵计数实现不同），门和分段手写。
用法：python recheck_r47_r49b.py DATA -> recheck_r47_r49b.json（逐项与 results_*.json 对比）
"""
import json, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
import numpy as np, pandas as pd

px = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
px = px[px.date >= "2005-06-01"].pivot(index="date", columns="ticker", values="adj_close").sort_index()
END = "2026-11-25"
spyc = px["SPY"].loc["2006-01-03":END].dropna()
peak = spyc.cummax(); bear_days = set(spyc.index[(spyc / peak - 1) <= -0.20])

def sh(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return float(x.mean() / x.std(ddof=1) * math.sqrt(252)) if len(x) > 1 and x.std(ddof=1) > 0 else None

def gates(r, spy):
    n = len(r); k = int(n * 0.8)
    out = {}
    for nm, a, b in [("screen", 0, k), ("holdout", k, n)]:
        s, m = sh(r.values[a:b]), sh(spy.values[a:b])
        out[nm] = {"strat": s, "spy": m, "gate": max(0.6, m + 0.5)}
    bi = [i for i, d in enumerate(r.index) if d in bear_days]
    out["bear"] = {"n": len(bi), "strat": sh(r.values[bi]), "spy": sh(spy.values[bi])}
    out["full"] = {"strat": sh(r.values), "cum": float(np.prod(1 + r.values) - 1)}
    return out

def load(f):
    d = pd.read_csv(os.path.join(D, "cta", "data", f), low_memory=False)
    d = d[d.transaction_type.isin(["P", "S"]) & d.ticker.notna() & (d.option.astype(str) != "True")]
    d = d[d.asset_type.isna() | d.asset_type.isin(["ST", "CS"])].copy()
    d["fd"] = pd.to_datetime(d.filing_date, errors="coerce"); d["td"] = pd.to_datetime(d.transaction_date, errors="coerce")
    d["lag"] = (d.fd - d.td).dt.days
    return d
ev = pd.concat([load("house_ptr_transactions.csv"), load("senate_ptr_transactions.csv")], ignore_index=True)

res = {}
# ---------- r47：重写为逐日循环 ----------
dates = px.loc["2014-06-01":END].index
st = ev[(ev.lag >= 0) & (ev.lag <= 365) & (ev.fd >= "2015-01-02")]
pos = dates.searchsorted(st.fd.values, side="left")
nb = np.zeros(len(dates)); ns = np.zeros(len(dates))
for p, t in zip(pos, st.transaction_type.values):
    if p < len(dates):
        (nb if t == "P" else ns)[p] += 1
i0 = dates.searchsorted(pd.Timestamp("2015-01-02"))
nbr = np.full(len(dates), np.nan)
for t in range(len(dates)):
    a = t - 63
    if a >= i0:                       # 用 [t-63, t-1] 的申报
        B, S = nb[a:t].sum(), ns[a:t].sum()
        nbr[t] = (B - S) / (B + S)
med = np.full(len(dates), np.nan)
for t in range(len(dates)):
    w = nbr[t - 251:t + 1] if t >= 251 else []
    if len(w) == 252 and not np.isnan(w).any():
        med[t] = np.median(w)
first = next(t for t in range(len(dates)) if not np.isnan(nbr[t]) and not np.isnan(med[t]))
spyr = px["SPY"].loc[dates].pct_change().values
rows = []; prev = 0.0; entries = 0
for t in range(first + 1, len(dates)):
    w = 1.0 if nbr[t - 1] > med[t - 1] else 0.0
    cost = 0.0005 * abs(w - prev)
    if w > prev: entries += 1
    rows.append((dates[t], w * spyr[t] - cost, spyr[t])); prev = w
r = pd.Series([x[1] for x in rows], index=[x[0] for x in rows]); s = pd.Series([x[2] for x in rows], index=r.index)
res["r47-congress-aggregate-netbuy-timing"] = {"entries": entries, **gates(r, s), "first": str(dates[first].date())}

# ---------- r49b：持有区间列表 + 逐日循环 ----------
late = ev[(ev.lag > 45) & (ev.lag <= 365) & (ev.transaction_type == "S")]
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
mem["base"] = mem.ticker.str.replace(r"-\d{6}$", "", regex=True)
ren = dict(pd.read_csv(os.path.join(D, "sp", "renames.csv"))[["old", "new"]].values)
memd = {}
for b, lab, s0, e0 in mem[["base", "ticker", "start", "end"]].values:
    memd.setdefault(b, []).append((lab, s0, e0))
def lab(t, d):
    t = str(t).strip().upper().replace(".", "-").replace("/", "-")
    for c in (t, ren.get(t)):
        for L, s0, e0 in memd.get(c, []):
            if s0 <= d < e0 and L in px.columns:
                return L
    return None
pos = dates.searchsorted(late.fd.values, side="right")
spans = set()
for p, tk in zip(pos, late.ticker.values):
    if p >= len(dates): continue
    e = dates[p]
    if e < pd.Timestamp("2015-01-02") - pd.Timedelta(days=40) or e > pd.Timestamp(END): continue
    L = lab(tk, e)
    if L: spans.add((L, p))
R = px.loc[dates].pct_change(fill_method=None)
hold = {}
for L, p in spans:
    for t in range(p + 1, min(p + 22, len(dates))):
        hold.setdefault(t, set()).add(L)
idx_i = [t for t in range(len(dates)) if dates[t] >= pd.Timestamp("2015-01-02")]
prevw = {}; out = []
for t in range(1, len(dates)):
    names = hold.get(t, set())
    w = {n: 1.0 / len(names) for n in names} if names else {}
    g = sum(wt * (0.0 if pd.isna(R.iat[t, R.columns.get_loc(n)]) else R.iat[t, R.columns.get_loc(n)]) for n, wt in w.items())
    turn = sum(abs(w.get(n, 0) - prevw.get(n, 0)) for n in set(w) | set(prevw))
    out.append((dates[t], g - 0.0005 * turn)); prevw = w
r = pd.Series(dict(out)).loc["2015-01-02":END]
s = R["SPY"].loc[r.index]
res["r49b-congress-late-sells-long"] = {"entries": len(spans), **gates(r, s)}

# ---------- 对比 ----------
cmp = {}; ok = 0; tot = 0
for k, v in res.items():
    m = json.load(open(os.path.join(HERE, f"results_{k}.json")))["report"]
    pairs = [("screen_strat", v["screen"]["strat"], m["screen"]["strat_sharpe"]), ("screen_gate", v["screen"]["gate"], m["screen"]["gate"]),
             ("holdout_strat", v["holdout"]["strat"], m["holdout"]["strat_sharpe"]), ("holdout_gate", v["holdout"]["gate"], m["holdout"]["gate"]),
             ("bear_n", v["bear"]["n"], m["bear"]["n_days"]), ("bear_strat", v["bear"]["strat"], m["bear"]["strat_sharpe"]),
             ("bear_spy", v["bear"]["spy"], m["bear"]["spy_sharpe"]), ("full_strat", v["full"]["strat"], m["full"]["strat_sharpe"]),
             ("full_cum", v["full"]["cum"], m["full"]["strat_cum"]), ("trades", v["entries"], m["legs"])]
    cmp[k] = {}
    for nm, a, b in pairs:
        good = abs(a - b) <= 1e-6 * max(1, abs(b)); ok += good; tot += 1
        cmp[k][nm] = {"recheck": a, "main": b, "match": bool(good)}
cmp["summary"] = f"{ok}/{tot}"
json.dump(cmp, open(os.path.join(HERE, "recheck_r47_r49b.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(cmp, ensure_ascii=False, indent=1))
