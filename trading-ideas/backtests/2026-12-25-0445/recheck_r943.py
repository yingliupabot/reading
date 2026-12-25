"""独立复核 r943 / r942：不引用 lib.py、backtest_batch1.py、gate.py，从原始文件重算。回归用 statsmodels。"""
import json, os
import numpy as np, pandas as pd, statsmodels.api as sm
W = os.environ["WORK"]
p = pd.read_parquet(W + "/data/sp/prices.parquet"); p = p[p.ticker.isin(["SPY", "QQQ", "TLT", "IEF"])].set_index(["ticker", "date"]).sort_index()
days = p.loc["SPY"].loc["2005-12-01":"2026-12-23"].index
# 国库券：Ken French 到 2021-11-30，之后 DTB3/252
k = pd.read_csv(W + "/rf/ff_daily.csv", skiprows=4, header=None, dtype=str); k = k[k[0].str.strip().str.fullmatch(r"\d{8}", na=False)]
kf = pd.Series(k[4].astype(float).values / 100, pd.to_datetime(k[0].str.strip())).loc[:"2021-11-30"]
d = pd.read_csv(W + "/rf/DTB3.csv"); d = pd.Series(pd.to_numeric(d.iloc[:, 1], errors="coerce").values / 25200, pd.to_datetime(d.iloc[:, 0])).dropna().loc["2021-12-01":]
rf = pd.concat([kf, d]).reindex(days).ffill().values
bench = {t: p.loc[t].adj_close.reindex(days).pct_change().fillna(0).values for t in ("QQQ", "SPY")}
out = {}
for t in ("TLT", "IEF"):
    x = p.loc[t].reindex(days); ac = x.adj_close; ao = x.open * x.adj_close / x.close
    med = x.close.loc["2006":].median(); half = max(0.01, med * 2e-4) / 2
    c = ((0.005 + half + 0.000003 + 0.0000975) / med) + 0.103e-4
    late, early = rf.copy(), rf.copy()                       # 收盘进出；开盘进出（早半天）
    for _, g in pd.Series(range(len(days)), days).groupby([days.year, days.month]):
        n = g.values
        if days[n[0]].strftime("%Y-%m") in ("2005-12", "2026-12") or len(n) < 5: continue
        e, L = n[-4], n[-1]                                   # 倒数第 4 天、最后一天
        for j in n[-3:]:
            late[j] = ac.iloc[j] / ac.iloc[j - 1] - 1
        late[e] -= c; late[L] -= c
        early[e] = ac.iloc[e] / ao.iloc[e] - 1 - c            # 倒数第 4 天开盘买，当天不拿利息
        for j in n[-3:-1]:
            early[j] = ac.iloc[j] / ac.iloc[j - 1] - 1
        early[L] = ao.iloc[L] / ac.iloc[L - 1] - 1 - c + rf[L]   # 最后一天开盘卖，当天余钱计息
    own = ac.pct_change().fillna(0).values; first = np.searchsorted(days, pd.Timestamp("2006-01-26"))
    res = {}
    for lab, s in (("close_fill", late), ("open_fill", early)):
        for seg, i0, names in (("full", first, ("QQQ", "SPY", "own")), ("post", np.searchsorted(days, pd.Timestamp("2019-09-01")), ("QQQ", "SPY"))):
            for b in names:
                bb = own if b == "own" else bench[b]; Y, X = (s - rf)[i0:], sm.add_constant((bb - rf)[i0:]); T = len(Y)
                m = sm.OLS(Y, X).fit(); h = sm.OLS(Y, X).fit(cov_type="HAC", cov_kwds={"maxlags": int(4 * (T / 100) ** (2 / 9)), "use_correction": False})
                res[f"{lab}|{seg}|{b}"] = round(float(min(m.tvalues[0], h.tvalues[0])), 3)
    full = min(v for kk, v in res.items() if "|full|" in kk); post = min(v for kk, v in res.items() if "|post|" in kk)
    out[t] = {"t": full, "post_t": post, "cost_bps": round(c * 1e4, 3), "detail": res}
    j = json.load(open([f for f in os.listdir(".") if f.startswith("results_") and t.lower() + "-last3" in f][0]))["tier"]
    out[t].update(orig_t=j["t"], orig_post_t=j["post_t"], orig_cost=j["cost_bps"]); print(t, out[t])
json.dump(out, open("recheck_r943.json", "w"), indent=1)
