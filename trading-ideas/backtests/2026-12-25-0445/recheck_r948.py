"""独立复核 r948（顺带 r944、r945）：不引用 futures_lib.py、lib.py、gate.py。逐合约从原始 csv 重算。"""
import csv, json, os, datetime as dt
import numpy as np, pandas as pd, statsmodels.api as sm
D = os.environ.get("PST", "_work/pysystemtrade") + "/data/futures/"; W = os.environ["WORK"]
cfg = {r["Instrument"]: r for r in csv.DictReader(open(D + "csvconfig/instrumentconfig.csv"))}
slip = {r["Instrument"]: float(r["SpreadCost"]) for r in csv.DictReader(open(D + "csvconfig/spreadcosts.csv"))}
off = {r["Instrument"]: int(r["CarryOffset"]) for r in csv.DictReader(open(D + "csvconfig/rollconfig.csv"))}
big = dict(CORN_mini="CORN", WHEAT_mini="WHEAT", SOYBEAN_mini="SOYBEAN", CRUDE_W_micro="CRUDE_W", GAS_US_mini="GAS_US")
ALL = "CORN_mini WHEAT_mini SOYBEAN_mini SOYMEAL SOYOIL OATIES RICE COTTON2 SUGAR11 COFFEE COCOA OJ LIVECOW LEANHOG FEEDCOW GOLD SILVER COPPER PLAT PALLAD CRUDE_W_micro HEATOIL GASOILINE GAS_US_mini".split()
BP = [n for n in ALL if n not in ("PLAT", "PALLAD", "GAS_US_mini")]
px = pd.read_parquet(W + "/data/sp/prices.parquet", columns=["date", "ticker", "adj_close"]); px = px[px.ticker.isin(["SPY", "QQQ"])].pivot(index="date", columns="ticker", values="adj_close")
days = px.SPY.dropna().loc["2004-06-01":"2024-03-28"].index; N = len(days); dl = [d.date() for d in days]


def series(path, cols):
    """每个 SPY 交易日当时最新的值（按日历日取最后一条非空）。"""
    last = {c: {} for c in cols}
    for r in csv.DictReader(open(path)):
        k = dt.date.fromisoformat((r.get("DATETIME") or r.get("Unnamed: 0"))[:10])
        if k.year < 2003: continue
        for c in cols:
            if r[c] not in ("", None): last[c][k] = float(r[c])
    out = {}
    for c in cols:
        ks = sorted(last[c]); j = -1; v = np.full(N, np.nan)
        for i, d in enumerate(dl):
            while j + 1 < len(ks) and ks[j + 1] <= d: j += 1
            if j >= 0 and (d - ks[j]).days <= 25: v[i] = last[c][ks[j]]
        out[c] = v
    return out


ret, sig_b, sig_s, fee, rolls = {}, {}, {}, {}, {}
for n in ALL:
    m = series(D + f"multiple_prices_csv/{n}.csv", ["PRICE", "CARRY", "PRICE_CONTRACT", "CARRY_CONTRACT"])
    hdr = open(D + f"adjusted_prices_csv/{n}.csv").readline().strip().split(",")[1]; a = series(D + f"adjusted_prices_csv/{n}.csv", [hdr])[hdr]
    P, C, kp, kc = m["PRICE"], m["CARRY"], m["PRICE_CONTRACT"], m["CARRY_CONTRACT"]
    r, c = np.full(N, np.nan), np.full(N, np.nan)
    for i in range(1, N):
        r[i] = (a[i] - a[i - 1]) / P[i - 1]
        base = C[i - 1] if kc[i] == kc[i - 1] else (P[i - 1] if kc[i] == kp[i - 1] else np.nan)
        den = C[i - 1] if kc[i] == kc[i - 1] else P[i - 1]
        c[i] = (C[i] - base) / den
    near, far = (c, r) if off[n] < 0 else (r, c); ok = np.isfinite(near) & np.isfinite(far)
    b, s = np.full(N, np.nan), np.full(N, np.nan)
    for i in range(251, N):
        o = ok[i - 251:i + 1]
        if o.sum() >= 100: b[i] = np.prod(1 + near[i - 251:i + 1][o]) - np.prod(1 + far[i - 251:i + 1][o])
        z = np.log1p(r[i - 251:i + 1]); z = z[np.isfinite(z)]
        if len(z) >= 200:
            u = z - z.mean(); k = len(z); s[i] = (k * (k - 1)) ** .5 / (k - 2) * (u ** 3).mean() / (u ** 2).mean() ** 1.5
    f = big.get(n, n); ret[n], sig_b[n], sig_s[n] = r, b, s
    fee[n] = (slip[f] + float(cfg[f]["PerBlock"]) / float(cfg[f]["Pointsize"])) / P * 1e4 + float(cfg[f]["Percentage"]) * 100
    rolls[n] = np.r_[False, (kp[1:] != kp[:-1]) & np.isfinite(kp[:-1])]
wB, wS = np.zeros((N, len(ALL))), np.zeros((N, len(ALL))); cb = cs = np.zeros(len(ALL))
for i in range(N):
    if i + 1 < N and days[i].month != days[i + 1].month:
        live = lambda n: np.isfinite(ret[n][max(0, i - 19):i + 1]).sum() >= 15
        x = sorted((sig_b[n][i], n) for n in BP if np.isfinite(sig_b[n][i]) and live(n)); y = sorted((sig_s[n][i], n) for n in ALL if np.isfinite(sig_s[n][i]) and live(n))
        cb, cs = np.zeros(len(ALL)), np.zeros(len(ALL))
        if len(x) >= 8:
            for v, n in x[-4:]: cb[ALL.index(n)] = .25
            for v, n in x[:4]: cb[ALL.index(n)] = -.25
        q = int(round(len(y) / 5))
        if q:
            for v, n in y[:q]: cs[ALL.index(n)] = 1 / q
            for v, n in y[-q:]: cs[ALL.index(n)] = -1 / q
    wB[i], wS[i] = cb, cs
k = pd.read_csv(W + "/rf/ff_daily.csv", skiprows=4, header=None, dtype=str); k = k[k[0].str.strip().str.fullmatch(r"\d{8}", na=False)]
kf = pd.Series(k[4].astype(float).values / 100, pd.to_datetime(k[0].str.strip())).loc[:"2021-11-30"]
d = pd.read_csv(W + "/rf/DTB3.csv"); d = pd.Series(pd.to_numeric(d.iloc[:, 1], errors="coerce").values / 25200, pd.to_datetime(d.iloc[:, 0])).dropna().loc["2021-12-01":]
rf = pd.concat([kf, d]).reindex(days).ffill().values
Rm = np.nan_to_num(np.column_stack([ret[n] for n in ALL])); Fm = np.column_stack([pd.Series(fee[n]).ffill().bfill() for n in ALL]); Ro = np.column_stack([rolls[n] for n in ALL])
i0 = int(np.searchsorted(days, pd.Timestamp("2006-01-01"))); bm = {t: px[t].reindex(days).pct_change().fillna(0).values for t in ("QQQ", "SPY")}; out = {}
for name, w, J in (("r944", wB, [ALL.index(n) for n in BP]), ("r945", wS, list(range(len(ALL)))), ("r948", .5 * wB + .5 * wS, list(range(len(ALL))))):
    w = w.copy(); w[:i0] = 0; x = np.full(N, 0.0)
    for i in range(i0, N):
        held, tgt = (w[i - 2] if i >= 2 else w[0] * 0), w[i - 1]
        x[i] = rf[i] + held @ Rm[i] - np.abs(tgt - held) @ np.maximum(Fm[i], 5) / 1e4 - (np.abs(held) * Ro[i] * 2) @ Fm[i] / 1e4
    B = dict(bm); B["own"] = rf + Rm[:, J].mean(1); tp = int(np.abs(w[i0:]).mean(0).argmax()); B["top"] = rf + Rm[:, tp]; s0 = i0 + 2; res = {}
    for b, v in B.items():
        Y, X = (x - rf)[s0:], sm.add_constant((v - rf)[s0:]); L = int(4 * (len(Y) / 100) ** (2 / 9))
        res[b] = round(float(min(sm.OLS(Y, X).fit().tvalues[0], sm.OLS(Y, X).fit(cov_type="HAC", cov_kwds={"maxlags": L, "use_correction": False}).tvalues[0])), 3)
    f = [z for z in os.listdir(".") if z.startswith("results_" + name)][0]; o = json.load(open(f))["tier"]
    out[name] = {"t": min(res.values()), "t_by": res, "top": ALL[tp], "orig_t": o["t"], "orig_t_by": o["t_by"]}; print(name, out[name])
json.dump(out, open("recheck_r948.json", "w"), indent=1)
