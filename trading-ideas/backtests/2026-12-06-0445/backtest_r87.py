"""2026-12-06-0445 claude：r87 S&P 500 隔夜跳空的日内反转（Branch & Ma 2012）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r87.py DATA [--longonly]   （--longonly = 预注册的唯一抢救 r87b）
"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST
import monthly_ls as M

LO = "--longonly" in sys.argv
K = "r87b-sp500-gap-down-intraday-long" if LO else "r87-sp500-gap-intraday-reversal"
START, END = "2006-12-04", "2026-12-03"
N, TH, MINN = 10, 0.01, 3
P, inmem = M.load(D, "2006-06-01", cols=("open", "close", "adj_close"))
O, C, A = P["open"], P["close"], P["adj_close"]
gap = O * (A / C) / A.shift(1) - 1
intra = C / O - 1
ok = inmem & (C.shift(1) >= 5) & gap.notna() & intra.notna() & (O > 0) & (gap.abs() <= 0.5)
idx = A.index; td = idx[(idx >= START) & (idx <= END)]
G, I, OK = gap.loc[td].values, intra.loc[td].values, ok.loc[td].values
rl, rs, rn, nl, ns = [], [], [], [], []
trades = 0
for k in range(len(td)):
    g = np.where(OK[k], G[k], np.nan)
    order = np.argsort(np.where(np.isnan(g), np.inf, g))
    lo = [j for j in order[:N] if g[j] <= -TH]
    order2 = np.argsort(np.where(np.isnan(g), -np.inf, g))[::-1]
    hi = [j for j in order2[:N] if g[j] >= TH]
    L = I[k, lo].mean() - 2 * COST if len(lo) >= MINN else 0.0
    S = I[k, hi].mean() + 2 * COST if len(hi) >= MINN else 0.0   # 空头腿收益 = −S
    nl.append(len(lo) if len(lo) >= MINN else 0); ns.append(len(hi) if len(hi) >= MINN else 0)
    rl.append(L); rs.append(S)
    trades += nl[-1] + (0 if LO else ns[-1])
rl = pd.Series(rl, index=td); rs = pd.Series(rs, index=td)
if "--dump" in sys.argv: pd.DataFrame({"rl": rl, "rs": rs}).to_csv("/tmp/r87_legs.csv")
r = rl if LO else rl - rs
spy_px = A["SPY"].dropna(); spy_close = spy_px.loc[START:END]; spy_d = spy_px.pct_change()
sample = f"{td[0]:%Y-%m}->{td[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy_d.loc[td], trades, sample)
nb = r.index.difference(lib.bear_mask(spy_close)[lambda s: s].index)
rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy_d.reindex(nb), 252)}
gross_ls = (rl + 2 * COST * (pd.Series(nl, index=td) > 0)) - (rs - 2 * COST * (pd.Series(ns, index=td) > 0))
rep["diag"] = {"long_leg_net_sharpe": lib.sharpe(rl, 252), "short_leg_net_sharpe": lib.sharpe(-rs, 252),
               "ls_gross_sharpe": lib.sharpe(gross_ls, 252), "ls_gross_screen": lib.sharpe(lib.split80(gross_ls)[0], 252),
               "ls_gross_holdout": lib.sharpe(lib.split80(gross_ls)[1], 252),
               "long_leg_gross_mean_bp": float((rl[np.array(nl) > 0] + 2 * COST).mean() * 1e4),
               "short_leg_gross_mean_bp": float(-(rs[np.array(ns) > 0] - 2 * COST).mean() * 1e4),
               "days_long_active": int((np.array(nl) > 0).sum()), "days_short_active": int((np.array(ns) > 0).sum()),
               "ann_return": float(r.mean() * 252), "ann_vol": float(r.std() * np.sqrt(252)),
               "corr_with_spy": float(np.corrcoef(r, spy_d.loc[td])[0, 1])}
f = rep["full"]
rep["catalog"] = {"sample": sample, "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
                  "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
                  "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%", "trades": int(trades)}
with open(os.path.join(HERE, f"results_{K}.json"), "w") as fh:
    json.dump(rep, fh, ensure_ascii=False, indent=1, default=float)
s, h, b = rep["screen"], rep["holdout"], rep["bear"]
print(K, "trades", trades, "| screen", lib.fmt(s["strat_sharpe"]), "gate", lib.fmt(s["gate"]), s["pass"],
      "| hold", lib.fmt(h["strat_sharpe"]), "gate", lib.fmt(h["gate"]), h["pass"],
      "| bear", lib.fmt(b["strat_sharpe"]), "vs", lib.fmt(b["spy_sharpe"]), b["pass"],
      "| full", lib.fmt(f["strat_sharpe"]), "vs", lib.fmt(f["spy_sharpe"]), "| compliant", rep["compliant"])
print(json.dumps(rep["diag"])); print(rep["catalog"]); print(rep["non_bear"])
