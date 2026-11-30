"""r42 / r43 预测市场衰退概率跳升（探索性）。规则见 PRE_REGISTER_recession_jump.md。
门、80/20、熊市段、成本用本目录 lib.py 的 report()。
用法：python backtest_recession_jump.py DATA  (DATA 下需 sp/prices.parquet 与 pmk/recession.csv；后者见 download_data.sh)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

END = "2026-11-25"
spy_close = lib.load_daily("SPY").loc["2006-01-03":END]
spy = spy_close.pct_change()
rc = pd.read_csv(os.path.join(D, "pmk", "recession.csv"), parse_dates=["date"])
rc = rc.pivot_table(index="date", columns="event", values="value", aggfunc="last")
start = rc.index.min()
idx = spy.loc[start:END].index
rc = rc.reindex(idx).ffill()
cur = np.where(idx <= pd.Timestamp("2026-08-31"), "KXRECSSNBER-26", "KXRECSSNBER-27")
prob = pd.Series([rc.loc[d, c] if c in rc.columns else np.nan for d, c in zip(idx, cur)], index=idx)
same = pd.Series(cur, index=idx)
d5 = prob - prob.shift(5)
d5[same != same.shift(5)] = np.nan          # 换合约的 5 天内不算
sig = (d5 >= 0.05)
# 信号日 t 收盘后可知 -> t+1 收盘进场 -> 从 t+2 起计收益，持有 21 天
on = pd.Series(0.0, index=idx)
sig_i = np.where(sig.values)[0]
for i in sig_i:
    on.iloc[i + 2:i + 2 + 21] = 1.0
on_b = on > 0
episodes = int((on_b & ~on_b.shift(1, fill_value=False)).sum())
sample = f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}"
for k, pos in [("r42-prediction-recession-jump-derisk", 1 - on), ("r43-prediction-recession-jump-buydip", on)]:
    turn = pos.diff().abs().fillna(pos.iloc[0])
    r = pos * spy.loc[idx].fillna(0) - COST * turn
    rep = lib.report(k, r, r, 252, spy_close, spy.loc[idx], episodes, sample)
    f = rep["full"]
    cat = {"sample": sample, "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
           "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
           "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%",
           "trades": episodes}
    bm = lib.bear_mask(spy_close); nb = idx.difference(bm[bm].index)   # 非熊市段（RULES 要求并列）
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
    out = {"catalog_result": cat, "report": rep,
           "extra": {"signal_days": int(sig.sum()), "invested_days_pct": round(float((pos > 0).mean() * 100), 1),
                     "jump_dates": [str(d.date()) for d in idx[sig_i]], "data_start": str(start.date())}}
    json.dump(out, open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(cat, ensure_ascii=False), json.dumps({x: rep[x] for x in ("screen", "holdout", "bear")}))
