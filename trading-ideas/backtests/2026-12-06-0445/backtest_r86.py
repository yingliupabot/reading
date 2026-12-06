"""2026-12-06-0445 claude：r86 S&P 500 个股 RSI(2) 回撤买入（KruegerAlgorithms TradingView 脚本的组合版）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r86.py DATA [--spyfill]   （--spyfill = 预注册的唯一抢救 r86b）
"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST
import monthly_ls as M

FILL = "--spyfill" in sys.argv
K = "r86b-sp500-stock-rsi2-dip-spyfill" if FILL else "r86-sp500-stock-rsi2-dip"
START, END = "2006-12-04", "2026-12-03"
SLOTS, FRAC, MAXH = 10, 0.10, 20
P, inmem = M.load(D, "2005-06-01", cols=("open", "high", "low", "close", "adj_close"))
C, A = P["close"], P["adj_close"]
fac = A / C
O, H, Lo = P["open"] * fac, P["high"] * fac, P["low"] * fac
d = A.diff()
up, dn = d.clip(lower=0), (-d).clip(lower=0)
au = up.ewm(alpha=0.5, adjust=False, min_periods=2).mean()
ad = dn.ewm(alpha=0.5, adjust=False, min_periods=2).mean()
rsi = 100 - 100 / (1 + au / ad.replace(0, np.nan))
rsi = rsi.where(~((ad == 0) & (au > 0)), 100.0)
sma200 = A.rolling(200, min_periods=200).mean()
sma5 = A.rolling(5, min_periods=5).mean()
pc = A.shift(1)
tr = pd.concat([H - Lo, (H - pc).abs(), (Lo - pc).abs()]).groupby(level=0).max()
tr = tr.reindex(A.index)
atr = tr.rolling(10, min_periods=10).mean()
sig = inmem & (C >= 5) & (rsi < 10) & (A > sma200) & atr.notna()

idx = A.index
td = idx[(idx >= START) & (idx <= END)]
cols = list(A.columns); cj = {c: j for j, c in enumerate(cols)}
Av, Ov, Lv, S5, RS, SG, AT = (x.values for x in (A, O, Lo, sma5, rsi, sig, atr))
spy = A["SPY"].pct_change().values
i0 = idx.get_loc(td[0]); i1 = idx.get_loc(td[-1])
cash = 1.0; pos = {}  # j -> [value, held_closes, stop]
eq_prev = 1.0; rets = []; expo = []; trades = 0; stops = 0
for i in range(i0, i1 + 1):
    stopped = set()
    # SPY 填充：上一日收盘后的空余现金比例持 SPY
    if FILL and eq_prev > 0:
        cash *= (1 + spy[i])
    for j in list(pos):
        v, h, stp = pos[j]
        px, prev = Av[i, j], Av[i - 1, j]
        if np.isnan(px) or np.isnan(prev):          # 数据中断：按最后收盘出场
            cash += v * (1 - COST); del pos[j]; continue
        lo, op = Lv[i, j], Ov[i, j]
        if not np.isnan(lo) and lo <= stp:
            fillp = min(op, stp) if not np.isnan(op) else stp
            cash += v * fillp / prev * (1 - COST); del pos[j]; stopped.add(j); stops += 1; continue
        v *= px / prev; h += 1
        if (not np.isnan(S5[i, j]) and px > S5[i, j]) or h >= MAXH:
            cash += v * (1 - COST); del pos[j]; continue
        pos[j] = [v, h, stp]
    eq = cash + sum(p[0] for p in pos.values())
    free = SLOTS - len(pos)
    if free > 0:
        cand = [j for j in np.where(SG[i])[0] if j not in pos and j not in stopped]
        cand.sort(key=lambda j: (RS[i, j], cols[j]))
        for j in cand[:free]:
            amt = min(FRAC * eq, cash / (1 + COST))
            if amt <= 1e-9:
                break
            cash -= amt * (1 + COST)
            pos[j] = [amt, 0, Av[i, j] - 3 * AT[i, j]]; trades += 1
    if FILL:
        pass  # 空余现金次日起按 SPY 计（上面已处理）；SPY 买卖成本见下
    eq = cash + sum(p[0] for p in pos.values())
    rets.append(eq / eq_prev - 1); expo.append(1 - cash / eq if eq > 0 else 0)
    eq_prev = eq
r = pd.Series(rets, index=idx[i0:i1 + 1])
if FILL:
    # SPY 填充部分的换手成本：空余比例变化 × 5bps（近似，扣在当日）
    idle = 1 - pd.Series(expo, index=r.index)
    r = r - idle.diff().abs().fillna(idle.iloc[0]) * COST
spy_px = A["SPY"].dropna(); spy_close = spy_px.loc[START:END]; spy_d = spy_px.pct_change()
sample = f"{r.index[0]:%Y-%m}->{r.index[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy_d.loc[r.index], trades, sample)
nb = r.index.difference(lib.bear_mask(spy_close)[lambda s: s].index)
rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy_d.reindex(nb), 252)}
ex = pd.Series(expo, index=r.index)
rep["diag"] = {"avg_exposure": float(ex.mean()), "exposure_screen": float(lib.split80(ex)[0].mean()), "exposure_holdout": float(lib.split80(ex)[1].mean()),
               "stops": stops, "ann_return": float(r.mean() * 252), "ann_vol": float(r.std() * np.sqrt(252)),
               "corr_with_spy": float(np.corrcoef(r, spy_d.loc[r.index])[0, 1])}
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
