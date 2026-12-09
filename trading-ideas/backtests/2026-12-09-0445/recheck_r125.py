"""r125/r125b 独立复核：另写一遍逐月循环生成收益（不用 backtest_r125 的 build_weights），
用 statsmodels OLS + HAC（Bartlett, maxlags=floor(4(T/100)^(2/9))）重算全窗口与留出段 alpha t，不 import gate.py。"""
import sys, math, os
import numpy as np, pandas as pd, statsmodels.api as sm
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.join(HERE, "_work")
p = pd.read_parquet(os.path.join(W, "data/sp/prices.parquet"), columns=["date", "ticker", "adj_close"])
p = p[p.ticker.isin(["SPY", "TLT"]) & (p.date >= "2005-06-01") & (p.date <= "2026-12-08")]
c = p.pivot(index="date", columns="ticker", values="adj_close").dropna().sort_index()
r = c.pct_change().fillna(0.0)
rf = pd.read_csv(os.path.join(W, "rf_daily_hybrid.csv"), skiprows=2, header=None, names=["d", "a", "b", "c", "rf"])
rf = pd.Series(rf.rf.values / 100, index=pd.to_datetime(rf.d.astype(str))).reindex(c.index).ffill()
months = c.groupby(c.index.to_period("M")).apply(lambda x: list(x.index))
pos = {d: i for i, d in enumerate(c.index)}
for var, sleeves in [("r125", (1, 2, 3)), ("r125b", (1, 2))]:
    w = np.zeros((len(c), 2))  # 列：SPY, TLT；第 i 行 = 第 i 天收盘后持有
    ml = list(months)
    for k in range(1, len(ml)):
        days = ml[k]; D = pos[days[-1]]; first = pos[days[0]]; E = D - 5
        if E <= first: continue
        e = min(first + 14, E)
        sl = c.SPY.iloc[e] / c.SPY.iloc[first - 1] > c.TLT.iloc[e] / c.TLT.iloc[first - 1]
        for i in range(E, D):
            w[i, 1] += 0.2
            if 2 in sleeves and not sl: w[i, 0] += 0.2
        if 3 in sleeves and sl and D + 5 < len(c):
            for i in range(D, D + 5): w[i, 1] -= 0.2
    held = np.vstack([np.zeros((1, 2)), w[:-1]])
    to = np.abs(np.diff(np.vstack([np.zeros((1, 2)), w]), axis=0)).sum(1)
    rfl = rf.shift(1).fillna(0).values
    longs = np.clip(held, 0, None).sum(1); shorts = -np.clip(held, None, 0).sum(1)
    port = (held * r[["SPY", "TLT"]].values).sum(1) + (1 - longs) * rfl - 0.0005 * to - shorts * 0.005 / 252
    s = pd.Series(port, index=c.index).loc["2006-12-01":"2026-12-08"]
    b = r.SPY.loc[s.index]; f = rf.loc[s.index]  # 当日 RF（与 gate.rf_for_periods 同口径：区间内日度复利）
    y, x = s - f, b - f
    n = len(y); sp = int(0.8 * n)
    for lab, sl_ in [("full", slice(0, n)), ("holdout", slice(sp, n))]:
        yy, xx = y.iloc[sl_].values, sm.add_constant(x.iloc[sl_].values)
        L = int(math.floor(4 * (len(yy) / 100) ** (2 / 9)))
        o = sm.OLS(yy, xx).fit(); h = sm.OLS(yy, xx).fit(cov_type="HAC", cov_kwds={"maxlags": L})
        print(var, lab, "alpha %.3f%%/yr t_ols %.2f t_nw %.2f t_gate %.2f sharpe(rf=0) %.2f" % (
            o.params[0] * 252 * 100, o.tvalues[0], h.tvalues[0], min(o.tvalues[0], h.tvalues[0]),
            s.iloc[sl_].mean() / s.iloc[sl_].std() * math.sqrt(252)))
