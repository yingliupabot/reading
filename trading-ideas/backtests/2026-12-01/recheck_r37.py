"""独立复核 r37：不用 backtest_r37.py 的向量化路径，改用逐日显式循环重算。

- 逐日：spread 与 20 日均线用滑动窗口手算；信号在收盘后产生、次日持仓；
  持仓 0/1，切换日扣 5bps；逐日累积收益。
- 对照 results_r37.json 全部报告字段；另算无成本版 Sharpe/累计作诊断（判断死因是信号还是成本）。
"""
import json
import numpy as np
import pandas as pd

pcr = pd.read_csv("pcr_stitched_2006_2026.csv", parse_dates=["date"])
spy = pd.read_csv("SPY_daily.csv", parse_dates=["date"])
pcr = pcr.sort_values("date").reset_index(drop=True)
spy = spy.sort_values("date").reset_index(drop=True)
px = spy.set_index("date")["adj_close"]
w = px.loc["2006-11-01":"2026-11-30"]
dates = list(w.index)
spr = pcr.set_index("date").loc[dates, "INDEX"] - pcr.set_index("date").loc[dates, "EQUITY"]
spr = spr.values
rets = w.pct_change().values  # rets[i] = day i return vs i-1; rets[0]=NaN

pos = np.zeros(len(dates))
entries = 0
prev = 0.0
for i in range(1, len(dates)):
    # 信号用截至 i-1 日的 20 日均线（含 i-1 日）；i-1 < 19 时无信号 -> 现金
    if i - 1 >= 19:
        ma = spr[i - 20:i].mean()
        s = 1.0 if (spr[i - 1] - ma) > 1e-9 else 0.0  # 1e-9 以下视为相等 -> 现金（见 backtest_r37.py 注释）
    else:
        s = 0.0
    if s == 1.0 and prev == 0.0:
        entries += 1
    pos[i] = s
    prev = s

strat = np.zeros(len(dates))
strat_nc = np.zeros(len(dates))
prev = 0.0
for i in range(1, len(dates)):
    r = rets[i]
    c = 0.0005 * abs(pos[i] - prev)
    strat[i] = pos[i] * r - c
    strat_nc[i] = pos[i] * r
    prev = pos[i]
s = pd.Series(strat[1:], index=dates[1:])
s_nc = pd.Series(strat_nc[1:], index=dates[1:])
b = pd.Series(rets[1:], index=dates[1:])

def sharpe(x):
    x = pd.Series(x).dropna()
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))

def cumret(x):
    return float((1 + pd.Series(x).dropna()).prod() - 1)

def maxdd(x):
    eq = (1 + pd.Series(x).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())

n = len(s)
k = int(n * 0.8)
dd = px.loc["2006-01-03":] / px.loc["2006-01-03":].cummax() - 1
bear_idx = s.index.intersection(dd[dd <= -0.20].index)
mine = {
    "legs": entries,
    "n": n,
    "screen_strat": sharpe(s.iloc[:k]), "screen_spy": sharpe(b.iloc[:k]),
    "screen_gate": max(0.6, sharpe(b.iloc[:k]) + 0.5),
    "holdout_strat": sharpe(s.iloc[k:]), "holdout_spy": sharpe(b.iloc[k:]),
    "holdout_gate": max(0.6, sharpe(b.iloc[k:]) + 0.5),
    "bear_n": int(len(bear_idx)),
    "bear_strat": sharpe(s.loc[bear_idx]), "bear_spy": sharpe(b.loc[bear_idx]),
    "full_strat": sharpe(s), "full_spy": sharpe(b),
    "strat_cum": cumret(s), "spy_cum": cumret(b),
    "strat_maxdd": maxdd(s), "spy_maxdd": maxdd(b),
    "invested_pct": round(float(pos[1:].mean() * 100), 1),
    "switches": int(np.abs(np.diff(pos)).sum()),
    "no_cost_sharpe": sharpe(s_nc), "no_cost_cum": cumret(s_nc),
}
ref = json.load(open("results_r37.json"))
rr, ee = ref["report"], ref["extra"]
theirs = {
    "legs": rr["legs"], "n": rr["n_native"],
    "screen_strat": rr["screen"]["strat_sharpe"], "screen_spy": rr["screen"]["spy_sharpe"],
    "screen_gate": rr["screen"]["gate"],
    "holdout_strat": rr["holdout"]["strat_sharpe"], "holdout_spy": rr["holdout"]["spy_sharpe"],
    "holdout_gate": rr["holdout"]["gate"],
    "bear_n": rr["bear"]["n_days"],
    "bear_strat": rr["bear"]["strat_sharpe"], "bear_spy": rr["bear"]["spy_sharpe"],
    "full_strat": rr["full"]["strat_sharpe"], "full_spy": rr["full"]["spy_sharpe"],
    "strat_cum": rr["full"]["strat_cum"], "spy_cum": rr["full"]["spy_cum"],
    "strat_maxdd": rr["full"]["strat_maxdd"], "spy_maxdd": rr["full"]["spy_maxdd"],
    "invested_pct": ee["invested_days_pct"], "switches": ee["switches"],
}
ok = 0
for key in theirs:
    m, t = mine[key], theirs[key]
    good = abs(m - t) <= 1e-9 if isinstance(m, float) else (m == t)
    ok += good
    print(f"  [{'OK ' if good else 'DIFF'}] {key}: mine={m} theirs={t}")
print(f"==> {ok}/{len(theirs)} match")
print(f"diagnostic no-cost: Sharpe {mine['no_cost_sharpe']:.4f} cum {mine['no_cost_cum']*100:+.2f}% "
      f"(vs with-cost Sharpe {mine['full_strat']:.4f} cum {mine['strat_cum']*100:+.2f}%)")
json.dump({"recheck": mine, "matches": f"{ok}/{len(theirs)}"},
          open("recheck_r37.json", "w"), indent=1, default=str)
