"""2026-12-06 claude：按新门（max(0.6, 同期 SPY Sharpe + 0.2)）重算 3 条 10-31 之前测过、
catalog 里没有筛选段/留出段数字、且全窗口 Sharpe 粗看可能够得着新门的旧条目。
窗口按现行规则：日频 2006-01→数据末（2026-12-03），月频 15–20 年；前 80% 筛选段 + 后 20% 留出段
（按观测数切，同 lib.split80）；熊市段 = SPY 自 2006 起前高回撤 ≥20% 的日子；成本单边 5bps（按换手名义）。
lib.py 照抄 2026-12-05-0450/lib.py（report() 里写死 +0.5），本脚本按 +0.2 重算门，不改 lib。
- sweep-rsi2-connors：规则同 catalog notes（RSI(2)<10 且收盘>SMA(200) 入场、收盘>SMA(5) 出场，信号日收盘执行、次日生效）。RSI 用 Wilder 平滑。
- sweep-vixfix：原 sweep 代码不在仓库，按 CM_Williams_Vix_Fix 默认参数重建（pd=22、bbl=20、mult=2.0、lb=50、ph=0.85），
  信号日收盘买入、持有 10 个交易日（catalog notes 写的自设出场），持有期内再触发则顺延。属重建，不是原脚本。
- r2-credit-etf-momentum：每月末取 LQD/HYG/IEF 过去 6 个月总收益最高者、下月持有；最高者 6 个月收益<0 则持 IEF。
数据：Johnbrick123/sp500-data prices.parquet（复权价 adj_close，VixFix 用原始 high/low/close 算比值）。
用法：python3 rescreen_pre1031.py DATA_DIR
"""
import sys, os, json
import numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else "_work/data"
os.environ["DATA"] = D
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

HERE = os.path.dirname(os.path.abspath(__file__))
p = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "high", "low", "close", "adj_close"])
p = p[p.ticker.isin(["SPY", "LQD", "HYG", "IEF"])]
def wide(col): return p.pivot(index="date", columns="ticker", values=col).sort_index()
ADJ, HI, LO, CL = wide("adj_close"), wide("high"), wide("low"), wide("close")
START, END = "2006-01-03", "2026-12-03"
spy_close = ADJ["SPY"].loc[START:END].dropna()
spy_ret = spy_close.pct_change().dropna()

def gate02(out):
    for seg in ("screen", "holdout"):
        out[seg]["gate_old_plus05"] = out[seg]["gate"]
        out[seg]["gate"] = max(0.6, (out[seg]["spy_sharpe"] or 0) + 0.2)
        out[seg]["pass"] = out[seg]["strat_sharpe"] is not None and out[seg]["strat_sharpe"] >= out[seg]["gate"]
    out["compliant"] = bool(out["screen"]["pass"] and out["holdout"]["pass"] and out["bear"]["pass"] and not out["blocked"])
    return out

def run_daily_weight(name, w_signal, asset_ret):
    """w_signal: 0/1 position decided at close t (Series on trading days). Earns asset_ret on t+1. Cost 5bps * |Δw|."""
    w = w_signal.shift(1).fillna(0.0)
    r = (w * asset_ret - lib.COST * w.diff().abs().fillna(w.abs())).loc[spy_ret.index[0]:]
    legs = int((w.diff().abs() > 0).sum())
    out = lib.report(name, r, r, 252, spy_close, spy_ret.loc[r.index], legs, f"{r.index[0].date()}->{r.index[-1].date()}")
    out["time_in_market"] = float((w.loc[r.index] > 0).mean())
    return gate02(out)

def rsi_wilder(c, n=2):
    d = c.diff(); up = d.clip(lower=0); dn = (-d).clip(lower=0)
    au = up.ewm(alpha=1 / n, adjust=False).mean(); ad = dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + au / ad)

res = {}
# --- RSI-2 (warm-up from 2005-06 so SMA200 is ready by 2006-01)
c = ADJ["SPY"].loc[:END].dropna()
rsi, sma200, sma5 = rsi_wilder(c, 2), c.rolling(200).mean(), c.rolling(5).mean()
pos, held = [], 0
for t in c.index:
    if held == 0 and rsi[t] < 10 and c[t] > sma200[t]:
        held = 1
    elif held == 1 and c[t] > sma5[t]:
        held = 0
    pos.append(held)
pos = pd.Series(pos, index=c.index, dtype=float)
res["sweep-rsi2-connors"] = run_daily_weight("sweep-rsi2-connors", pos, c.pct_change())

# --- VixFix
cl, lo = CL["SPY"].loc[:END].dropna(), LO["SPY"].loc[:END].dropna()
hc = cl.rolling(22).max()
wvf = (hc - lo) / hc * 100
upper = wvf.rolling(20).mean() + 2.0 * wvf.rolling(20).std(ddof=0)
rangehigh = wvf.rolling(50).max() * 0.85
sig = ((wvf >= upper) | (wvf >= rangehigh)).fillna(False)
pos, left = [], 0
for t in sig.index:
    if sig[t]:
        left = 10
    pos.append(1.0 if left > 0 else 0.0)
    left = max(0, left - 1)
pos = pd.Series(pos, index=sig.index)
res["sweep-vixfix"] = run_daily_weight("sweep-vixfix", pos, ADJ["SPY"].loc[:END].pct_change())

# --- credit ETF momentum (monthly)
px = ADJ[["LQD", "HYG", "IEF"]].loc[:END].dropna()
me = px.groupby(px.index.to_period("M")).tail(1)
mom6 = me / me.shift(6) - 1
hold = {}
for d, row in mom6.dropna().iterrows():
    top = row.idxmax()
    hold[d] = "IEF" if row[top] < 0 else top
hold = pd.Series(hold)
dret = px.pct_change()
days = dret.index[dret.index > hold.index[0]]
cur = hold.reindex(days, method="ffill").shift(1).dropna()   # month-end decision -> held from next trading day
r = pd.Series([dret.at[d, cur[d]] for d in cur.index], index=cur.index)
sw = (cur != cur.shift(1)) & cur.shift(1).notna()
r = r - 2 * lib.COST * sw.astype(float)       # switch = sell one + buy one
r.iloc[0] -= lib.COST
r = r.loc["2007-11-01":END]
rm = lib.monthly_returns(r)
spy_m = lib.monthly_returns(spy_ret.loc[r.index[0]:r.index[-1]])
out = lib.report("r2-credit-etf-momentum", r, rm, 12, spy_close, spy_m, int(sw.loc[r.index].sum()) * 2 + 1,
                 f"{r.index[0].date()}->{r.index[-1].date()}")
res["r2-credit-etf-momentum"] = gate02(out)

for k, o in res.items():
    s, h, b, f = o["screen"], o["holdout"], o["bear"], o["full"]
    print(f"{k:24s} legs {o['legs']:4d} | screen {s['strat_sharpe']:.3f} vs gate {s['gate']:.3f} (SPY {s['spy_sharpe']:.3f}) {s['pass']} | "
          f"hold {h['strat_sharpe']:.3f} vs {h['gate']:.3f} (SPY {h['spy_sharpe']:.3f}) {h['pass']} | bear {b['strat_sharpe']:.3f} vs {b['spy_sharpe']:.3f} {b['pass']} | "
          f"full {f['strat_sharpe']:.3f} vs {f['spy_sharpe']:.3f} cum {f['strat_cum']*100:+.1f}% vs {f['spy_cum']*100:+.1f}% dd {f['strat_maxdd']*100:.1f}% | compliant {o['compliant']}")
json.dump(res, open(os.path.join(HERE, "results_rescreen_pre1031.json"), "w"), indent=1, ensure_ascii=False, default=float)
