"""Independent recheck of r19-distress-oscore (drawn with seed 20261115).
No imports from lib.py or edgar_common.py: fresh EDGAR parse from raw
companyfacts + submissions, fresh O-score, fresh execution engine, fresh
Sharpe/split/bear/cum/maxdd math. Compares every number against
results_distress_oscore.json.
"""
import json, os, re, glob, math
import pandas as pd, numpy as np

os.chdir("_work/2026-11-15-daily-digging")
MAIN = json.load(open("results_distress_oscore.json"))

# ---------- prices ----------
panel = pd.read_pickle("panel_close.pkl")
spy = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
# align panel to the SPY trading-day calendar (as edgar_common does):
# the raw pickle carries weekend rows (BTC-USD 24/7); pct_change's default
# pad would otherwise fabricate 0.0 weekend returns. Truncate to 2026-11-12
# like edgar_common (the raw SPY csv runs one day further, 2026-11-13).
spy = spy.loc[:"2026-11-12"]
panel = panel.reindex(spy.index)
tdays = panel.index
dret = panel.pct_change()
cons = pd.read_csv("sp500_constituents.csv")
norm = lambda s: str(s).replace(".", "-").replace("/", "-").upper()
sector = {norm(r.Symbol): r["GICS Sector"] for _, r in cons.iterrows()}

# ---------- EDGAR parse (independent re-implementation) ----------
ARE = re.compile(r"^CY(\d{4})$")
QRE = re.compile(r"^CY(\d{4})Q([1-4])(I?)$")

def avail_map(cik):
    out = {}
    for path in [f"edgar_subs/CIK{cik}.json"] + sorted(glob.glob(f"edgar_subs/CIK{cik}-submissions-*.json")):
        if not os.path.exists(path):
            continue
        d = json.load(open(path))
        rec = d.get("filings", {}).get("recent", {})
        for form, fd, rd in zip(rec.get("form", []), rec.get("filingDate", []), rec.get("reportDate", [])):
            if form in ("10-Q", "10-K", "10-Q/A", "10-K/A") and rd:
                k = (form if form in ("10-Q", "10-K") else form[:4], rd)
                if k not in out or fd < out[k]:
                    out[k] = fd
    return out

def avail_date(av, end, days=60):
    for f in ("10-Q", "10-K"):
        if (f, end) in av:
            return av[(f, end)]
    try:
        return (pd.Timestamp(end) + pd.Timedelta(days=days)).strftime("%Y-%m-%d")
    except Exception:
        return None

def flow_series(units, av):
    out = {}
    for _, arr in units.items():
        for e in arr:
            if e.get("form") != "10-K" or not e.get("frame"):
                continue
            m = ARE.match(e["frame"])
            if not m:
                continue
            y = int(m.group(1))
            if y not in out:
                out[y] = (float(e["val"]), avail_date(av, e.get("end", ""), 60), e.get("end", ""))
    return out

def instant_series(units, av):
    # r19 FIX (same as parse_edgar_r19.py): per year take the entry with the
    # LATEST end date (fiscal year-end balance), not the first 'I' entry --
    # the first can be a Q1/Q2/Q3 balance, which also poisons the filed date
    # with a 10-Q date (lookahead).
    out = {}
    for _, arr in units.items():
        for e in arr:
            if e.get("form") != "10-K" or not e.get("frame"):
                continue
            m = QRE.match(e["frame"])
            if not m or not m.group(3):
                continue
            y = int(m.group(1))
            end = e.get("end", "")
            if y not in out or end > out[y][2]:
                out[y] = (float(e["val"]), avail_date(av, end, 60), end)
    return out

TAGS = {
    "assets": (["Assets"], instant_series),
    "equity": (["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"], instant_series),
    "ca": (["AssetsCurrent"], instant_series),
    "cl": (["LiabilitiesCurrent"], instant_series),
    "ni": (["NetIncomeLoss"], flow_series),
    "cfo": (["NetCashProvidedByUsedInOperatingActivities",
             "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
             "NetCashProvidedByOperatingActivities",
             "NetCashProvidedByOperatingActivitiesContinuingOperations"], flow_series),
}

cik_map = json.load(open("edgar_cik_map.json"))
ANN = {}
for t in sorted(panel.columns):
    cik = cik_map.get(t)
    if not cik:
        continue
    p = f"edgar_facts/CIK{cik}.json"
    if not os.path.exists(p):
        continue
    g = json.load(open(p)).get("facts", {}).get("us-gaap", {})
    av = avail_map(cik)
    ser = {}
    for col, (tags, fn) in TAGS.items():
        got = {}
        for tag in tags:
            if tag not in g:
                continue
            s = fn(g[tag].get("units", {}), av)
            if len(s) >= 8:
                got = s
                break
        ser[col] = got
    years = sorted(set().union(*[set(s) for s in ser.values()])) if any(ser.values()) else []
    years = [y for y in years if y in ser["assets"]]
    if len(years) < 8:
        continue
    df = pd.DataFrame(index=pd.Index(years, name="fyear"))
    for col, s in ser.items():
        df[col] = [s[y][0] if y in s else np.nan for y in years]
    filed = []
    for y in years:
        avs = [s[y][1] for s in ser.values() if y in s and s[y][1]]
        filed.append(min(avs) if avs else None)
    df["filed"] = filed
    ANN[t] = df
print("tickers parsed:", len(ANN))

def latest_fy(t, rdate):
    df = ANN.get(t)
    if df is None:
        return None
    filed = pd.to_datetime(df["filed"], errors="coerce")
    ok = df.index[filed < pd.Timestamp(rdate)]
    return int(ok.max()) if len(ok) else None

def june_last_td(y):
    m = tdays[(tdays.year == y) & (tdays.month == 6)]
    return m[-1]

def oscore(df, fy):
    if fy not in df.index or (fy - 1) not in df.index:
        return None
    ta, eq, ca, cl = df.at[fy, "assets"], df.at[fy, "equity"], df.at[fy, "ca"], df.at[fy, "cl"]
    ni, ni1, cfo = df.at[fy, "ni"], df.at[fy - 1, "ni"], df.at[fy, "cfo"]
    if any(pd.isna(x) for x in [ta, eq, ca, cl, ni, ni1, cfo]):
        return None
    if ta <= 0 or ca <= 0:
        return None
    tl = ta - eq
    if tl <= 0:
        return None
    wc = ca - cl
    intwo = 1.0 if (ni < 0 and ni1 < 0) else 0.0
    oeneg = 1.0 if tl > ta else 0.0
    den = abs(ni) + abs(ni1)
    if den == 0:
        return None
    chin = (ni - ni1) / den
    return (-1.32 - 0.407 * math.log(ta) + 6.03 * (tl / ta) - 1.43 * (wc / ta)
            + 0.0757 * (cl / ca) - 2.37 * (ni / ta) - 1.83 * (cfo / tl)
            + 0.285 * intwo - 1.72 * oeneg - 0.521 * chin)

def next_td(d):
    i = tdays.searchsorted(d, side="right")
    return tdays[min(i, len(tdays) - 1)]

holdings = []
for y in range(2010, 2027):
    R = june_last_td(y)
    rows = []
    for t, df in ANN.items():
        if sector.get(norm(t)) == "Financials":
            continue
        fy = latest_fy(t, R)
        if fy is None:
            continue
        o = oscore(df, fy)
        if o is None:
            continue
        rows.append((t, o))
    if len(rows) < 100:
        continue
    d = pd.DataFrame(rows, columns=["t", "o"]).set_index("t")
    longs = sorted(d[d["o"] <= d["o"].quantile(0.1)].index)
    shorts = sorted(d[d["o"] >= d["o"].quantile(0.9)].index)
    holdings.append((R, longs, shorts))
print("cohorts:", len(holdings))

# ---------- engine (independent) ----------
strat = pd.Series(index=tdays, dtype=float)
costs, legs, prev = {}, 0, {}
execs = [(next_td(r), l, s) for r, l, s in holdings]
for i, (ex, longs, shorts) in enumerate(execs):
    w = {}
    for t in longs:
        w[t] = 0.5 / len(longs)
    for t in shorts:
        w[t] = -0.5 / len(shorts)
    for k in set(prev) | set(w):
        if abs(prev.get(k, 0.0)) < 1e-12 and abs(w.get(k, 0.0)) > 1e-12:
            legs += 1
    turn = sum(abs(w.get(k, 0.0) - prev.get(k, 0.0)) for k in set(prev) | set(w))
    costs[ex] = turn * 0.0005
    nxt = execs[i + 1][0] if i + 1 < len(execs) else next_td(pd.Timestamp("2026-11-30"))
    days = tdays[(tdays > ex) & (tdays <= nxt)]
    if len(days) == 0:
        prev = w
        continue
    lr = dret.loc[days, longs].mean(axis=1, skipna=True)
    sr = dret.loc[days, shorts].mean(axis=1, skipna=True)
    strat.loc[days] = (lr - sr) / 2
    prev = w
strat = strat.dropna()
for d, c in costs.items():
    if d in strat.index:
        strat.loc[d] -= c

# ---------- metrics (independent) ----------
def shp(r, freq):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * math.sqrt(freq))

def cum(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)

def mdd(r):
    eq = (1 + pd.Series(r).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())

def monthly(r):
    return (1 + pd.Series(r).dropna()).resample("M").prod() - 1

sm = monthly(strat)
spy_ret = spy.pct_change()
spy_m = monthly(spy_ret.reindex(strat.index).dropna())
common = sm.index.intersection(spy_m.index)
sm, spy_m = sm.loc[common], spy_m.loc[common]
n = len(sm)
k = int(n * 0.8)
scr_s, hol_s = sm.iloc[:k], sm.iloc[k:]
scr_b, hol_b = spy_m.iloc[:k], spy_m.iloc[k:]
px = spy.sort_index()
dd = px / px.cummax() - 1
bm = dd <= -0.20
idx = strat.index.intersection(bm[bm].index)
sb, bb = strat.loc[idx], spy.pct_change().loc[idx]

mine = {
    "legs": legs,
    "screen_strat": shp(scr_s, 12), "screen_spy": shp(scr_b, 12),
    "screen_gate": max(0.6, (shp(scr_b, 12) or 0) + 0.5),
    "holdout_strat": shp(hol_s, 12), "holdout_spy": shp(hol_b, 12),
    "holdout_gate": max(0.6, (shp(hol_b, 12) or 0) + 0.5),
    "bear_strat": shp(sb, 252), "bear_spy": shp(bb, 252),
    "bear_n": len(sb),
    "full_strat": shp(sm, 12), "full_spy": shp(spy_m, 12),
    "strat_cum": cum(sm), "spy_cum": cum(spy_m),
    "strat_maxdd": mdd(sm), "spy_maxdd": mdd(spy_m),
}
ref = {
    "legs": MAIN["legs"],
    "screen_strat": MAIN["screen"]["strat_sharpe"], "screen_spy": MAIN["screen"]["spy_sharpe"],
    "screen_gate": MAIN["screen"]["gate"],
    "holdout_strat": MAIN["holdout"]["strat_sharpe"], "holdout_spy": MAIN["holdout"]["spy_sharpe"],
    "holdout_gate": MAIN["holdout"]["gate"],
    "bear_strat": MAIN["bear"]["strat_sharpe"], "bear_spy": MAIN["bear"]["spy_sharpe"],
    "bear_n": MAIN["bear"]["n_days"],
    "full_strat": MAIN["full"]["strat_sharpe"], "full_spy": MAIN["full"]["spy_sharpe"],
    "strat_cum": MAIN["full"]["strat_cum"], "spy_cum": MAIN["full"]["spy_cum"],
    "strat_maxdd": MAIN["full"]["strat_maxdd"], "spy_maxdd": MAIN["full"]["spy_maxdd"],
}
bad = 0
for key in ref:
    a, b = mine[key], ref[key]
    ok = (a == b) if isinstance(a, int) else (a is not None and b is not None and abs(a - b) < 0.0005)
    if not ok:
        bad += 1
    print(f"{key:15s} mine={a}  main={b}  {'OK' if ok else 'MISMATCH'}")
print(f"\n{len(ref) - bad}/{len(ref)} items match (tolerance 5e-4; legs exact)")
json.dump({"mine": mine, "ref": ref, "match": len(ref) - bad, "total": len(ref)},
          open("recheck_oscore.json", "w"), indent=2)
