"""2026-12-04：r63 S&P 500 收益季节性多空（Heston & Sadka 2008）；--salvage 跑 r63b 五分位版。规则见 PRE_REGISTER.md。
用法：python3 backtest_r63.py DATA [--salvage]
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, common
from lib import COST

SALV = "--salvage" in sys.argv
K = "r63b-sp500-return-seasonality-quintile" if SALV else "r63-sp500-return-seasonality"
Q = 0.2 if SALV else 0.1
START_M, END_M = "2006-01", "2026-11"

p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
p = p[p.date >= "1984-12-01"]
px = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
print("member tickers with prices:", mem.ticker.isin(px.columns).mean())

me = px.groupby(px.index.to_period("M")).tail(1)          # 月末最后一个交易日价格（含 NaN）
me_dates = me.index
mret = me.pct_change(fill_method=None)
mret.index = me_dates.to_period("M")
# 季节性信号：持有月 m 的信号 = 过去 1..20 年同月收益均值（至少 5 个）
sig = {}
for k in range(1, 21):
    sig[k] = mret.shift(12 * k)
stack = np.stack([sig[k].values for k in range(1, 21)])
cnt = np.sum(~np.isnan(stack), axis=0)
with np.errstate(invalid="ignore"):
    avg = np.nanmean(stack, axis=0)
avg[cnt < 5] = np.nan
S = pd.DataFrame(avg, index=mret.index, columns=mret.columns)

daily = px.pct_change(fill_method=None)
months = pd.period_range(START_M, END_M, freq="M")
spy_px = px["SPY"].dropna()
rows = []; daily_r = []; legs = 0
prev_wL = pd.Series(dtype=float); prev_wS = pd.Series(dtype=float)
for m in months:
    form_date = me_dates[me_dates.to_period("M") == (m - 1)][0]
    members = mem[(mem.start <= form_date) & (mem.end > form_date)].ticker
    members = [t for t in members if t in px.columns and not np.isnan(px.at[form_date, t])]
    s = S.loc[m, members].dropna()
    n = int(len(s) * Q)
    if n < 5:
        raise SystemExit(f"too few names {m}")
    s = s.sort_values()
    L = list(s.index[-n:]); Sh = list(s.index[:n])
    days = daily.index[(daily.index.to_period("M") == m)]
    def leg(names):
        g = (1 + daily.loc[days, names].fillna(0.0)).cumprod()
        v = g.mean(axis=1)
        r = v.pct_change(); r.iloc[0] = v.iloc[0] - 1
        endw = g.iloc[-1] / g.iloc[-1].sum()
        return r, endw
    rL, endL = leg(L); rS, endS = leg(Sh)
    wL = pd.Series(1.0 / n, index=L); wS = pd.Series(1.0 / n, index=Sh)
    tL = wL.sub(prev_wL, fill_value=0).abs().sum(); tS = wS.sub(prev_wS, fill_value=0).abs().sum()
    legs += len(set(L) - set(prev_wL.index)) + len(set(Sh) - set(prev_wS.index))
    rd = rL - rS
    rd.iloc[0] -= COST * (tL + tS)
    daily_r.append(rd)
    rows.append({"m": str(m), "n": n, "gross": float((1 + rL).prod() - (1 + rS).prod()), "turn": float(tL + tS)})
    prev_wL, prev_wS = endL, endS
r = pd.concat(daily_r)
mr = lib.monthly_returns(r)
spy = spy_px.pct_change()
spy_d = spy.loc[r.index]
spy_m = lib.monthly_returns(spy_d)
spy_close = spy_px.loc[r.index[0] - pd.Timedelta(days=40):r.index[-1]].loc["2006-01-03":]
sample = f"{months[0]}->{months[-1]}"
rep = lib.report(K, r, mr, 12, spy_close, spy_m, legs, sample)
common.non_bear(rep, r, spy, spy_close)
g = pd.DataFrame(rows)
gm = pd.Series(g.gross.values)
rep["diag"] = {"gross_month_mean": float(gm.mean()), "gross_sharpe_m": lib.sharpe(gm, 12),
               "gross_screen_sharpe_m": lib.sharpe(gm.iloc[:int(len(gm) * .8)], 12),
               "avg_turn": float(g.turn.mean()), "avg_n_per_leg": float(g.n.mean())}
rep["catalog"] = common.catalog_fields(rep, legs)
common.write(HERE, K, rep)
print(rep["diag"]); print(rep["catalog"])
