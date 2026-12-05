"""2026-12-05（claude 第二轮）：r80 偏度离散度择时 SPY（Babiak, Baruník & Kurka 2026，日度代理）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r80.py DATA [--paperbounds]   （--paperbounds = 预先定死的 r80b 抢救：仓位 [-0.5, 1.5]，借款按 SHY 计成本）
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

PB = "--paperbounds" in sys.argv
K = "r80b-skew-dispersion-timing-paperbounds" if PB else "r80-skew-dispersion-timing"
LO, HI = (-0.5, 1.5) if PB else (0.0, 1.0)
START_M, END_M = "2006-12", "2026-11"

p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
p = p[p.date >= "1989-10-01"]
px = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
ret = px.pct_change(fill_method=None)
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))

me_dates = px.groupby(px.index.to_period("M")).tail(1).index
SD = {}
for d in me_dates:
    if d < pd.Timestamp("1990-01-01"):
        continue
    i = px.index.get_loc(d)
    win = ret.iloc[i - 20:i + 1]
    members = [t for t in mem[(mem.start <= d) & (mem.end > d)].ticker if t in win.columns]
    w = win[members]
    w = w.loc[:, w.notna().sum() >= 20]
    sk = w.skew()
    SD[d.to_period("M")] = float(sk.quantile(0.75) - sk.quantile(0.25))
SD = pd.Series(SD)
spy = px["SPY"].dropna(); spy_r = spy.pct_change()
spy_m = spy.groupby(spy.index.to_period("M")).last().pct_change()
shy_r = px["SHY"].pct_change()

months = pd.period_range(START_M, END_M, freq="M")
w_prev = 0.0; legs = 0; daily = []; mr = []; wts = {}; slopes = []
for m in months:
    f = m - 1                                    # 用 m−1 月末的信息决定 m 月仓位
    X = SD.loc[:f - 1]; Y = pd.Series(spy_m.reindex(X.index + 1).values, index=X.index)   # (SD_k, 收益_{k+1})，k+1 ≤ f
    ok = Y.notna() & X.notna()
    b, a = np.polyfit(X[ok].values, Y[ok].values, 1)
    mu = a + b * SD.loc[f]
    fd = me_dates[me_dates.to_period("M") == f][0]
    var = float(spy_r.loc[:fd].iloc[-21:].var() * 21)
    w = float(np.clip(mu / (3 * var), LO, HI))
    days = spy_r.index[spy_r.index.to_period("M") == m]
    dr = w * spy_r.loc[days]
    if PB and w > 1:
        dr = dr - (w - 1) * shy_r.loc[days].fillna(0.0)
    dw = abs(w - w_prev)
    if dw > 1e-3:
        legs += 1
    dr = dr.copy(); dr.iloc[0] -= COST * dw
    daily.append(dr); mr.append(float((1 + dr).prod() - 1)); wts[str(m)] = w; slopes.append(b)
    w_prev = w
r_d = pd.concat(daily); r_m = pd.Series(mr, index=months)
spy_close = spy.loc[r_d.index[0]:r_d.index[-1]]
rep = lib.report(K, r_d, r_m, 12, spy_close, spy_m.loc[months], legs, f"{months[0]}->{months[-1]}")
common.non_bear(rep, r_d, spy_r, spy_close)
W = pd.Series(wts)
rep["diag"] = {"avg_w": float(W.mean()), "share_w_zero": float((W <= 1e-6).mean()), "share_w_full": float((W >= HI - 1e-6).mean()),
               "slope_first": float(slopes[0]), "slope_last": float(slopes[-1]), "share_neg_slope": float(np.mean(np.array(slopes) < 0)),
               "corr_SD_next_ret_1990_2006": float(pd.concat([SD.loc[:"2006-10"].reset_index(drop=True),
                                                            spy_m.reindex(SD.loc[:"2006-10"].index + 1).reset_index(drop=True)], axis=1).corr().iloc[0, 1]),
               "corr_SD_next_ret_window": float(pd.concat([SD.loc["2006-11":"2026-10"].reset_index(drop=True),
                                                           spy_m.reindex(SD.loc["2006-11":"2026-10"].index + 1).reset_index(drop=True)], axis=1).corr().iloc[0, 1])}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
