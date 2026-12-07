"""2026-12-07-0445 claude：r99 S&P 500 成分股 200 日广度区间择时 SPY（Breadth Alpha 简化自拟版）。规则见 PRE_REGISTER.md 追加段。
用法：python3 backtest_r99.py DATA [--tlt]   （--tlt = 预注册抢救 r99b：空仓区间持 TLT）
"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, monthly_ls as M

TLT = "--tlt" in sys.argv
K = "r99b-spy-breadth-200d-regime-tlt" if TLT else "r99-spy-breadth-200d-regime"
START, END = "2006-12-04", "2026-12-03"
P, inmem = M.load(D, "2005-01-01")
A = P["adj_close"]
ma = A.rolling(200, min_periods=200).mean()
valid = inmem & ma.notna() & A.notna()
B = ((A > ma) & valid).sum(axis=1) / valid.sum(axis=1)
inn = (B >= 0.5) | (B < 0.3)
spy, tlt = A["SPY"], A["TLT"]
sr, tr = spy.pct_change(), tlt.pct_change()
days = A.loc[START:END].index
pos = inn.shift(1).loc[days].astype(float)   # t 日收盘定仓，t+1 承担
r = pos * sr.loc[days] + ((1 - pos) * tr.loc[days] if TLT else 0.0)
turn = pos.diff().abs().fillna(pos.iloc[0]) * (2 if TLT else 1)
r = (r - turn * lib.COST).fillna(0.0)
trades = int(((pos.diff() > 0)).sum() + (pos.iloc[0] > 0))
spy_close = spy.loc[START:END]; spy_d = sr.loc[days]
rep = lib.report(K, r, r, 252, spy_close, spy_d, trades, f"{START}->{END}")
nb = days.difference(lib.bear_mask(spy_close)[lambda s: s].index)
rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy_d.loc[nb], 252)}
scr, _ = lib.split80(pd.Series(1, index=days)); si = scr.index
rep["diag"] = {"frac_days_in": float(pos.mean()), "frac_days_oversold": float((B.shift(1).loc[days] < 0.3).mean()),
               "screen_spy_mean_in_bp": float(spy_d.loc[si][pos.loc[si] == 1].mean() * 1e4),
               "screen_spy_mean_out_bp": float(spy_d.loc[si][pos.loc[si] == 0].mean() * 1e4),
               "breadth_first_last": [float(B.loc[days[0]]), float(B.loc[days[-1]])]}
f = rep["full"]
rep["catalog"] = {"sample": f"{START}->{END}", "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
                  "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
                  "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%", "trades": trades}
json.dump(rep, open(os.path.join(HERE, f"results_{K}.json"), "w"), ensure_ascii=False, indent=1, default=float)
s, h, b = rep["screen"], rep["holdout"], rep["bear"]
print(K, "trades", trades, "| screen", lib.fmt(s["strat_sharpe"]), "gate", lib.fmt(s["gate"]), s["pass"],
      "| hold", lib.fmt(h["strat_sharpe"]), "gate", lib.fmt(h["gate"]), h["pass"],
      "| bear", lib.fmt(b["strat_sharpe"]), "vs", lib.fmt(b["spy_sharpe"]), b["pass"],
      "| full", lib.fmt(f["strat_sharpe"]), "vs", lib.fmt(f["spy_sharpe"]), "| compliant", rep["compliant"])
print(json.dumps(rep["diag"])); print(rep["catalog"])
