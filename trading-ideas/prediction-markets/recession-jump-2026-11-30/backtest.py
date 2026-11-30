"""r42 / r43 预测市场衰退概率跳升（探索性）。用法：python backtest.py DATA  (DATA 下需 sp/prices.parquet 与 pmk/recession.csv)"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "congress", "disclosure-copy-2026-11-30"))
import numpy as np, pandas as pd
from common import clean, report, COST

D = sys.argv[1] if len(sys.argv) > 1 else "data"
p = pd.read_parquet(f"{D}/sp/prices.parquet", columns=["date", "ticker", "adj_close"])
spy_px = p[p.ticker == "SPY"].set_index("date").adj_close.sort_index()
spy = spy_px.pct_change()
rc = pd.read_csv(f"{D}/pmk/recession.csv", parse_dates=["date"])
rc = rc.pivot_table(index="date", columns="event", values="value", aggfunc="last")
start = rc.index.min()
idx = spy.loc[start:"2026-11-25"].index
rc = rc.reindex(idx).ffill()
cur = np.where(idx <= pd.Timestamp("2026-08-31"), "KXRECSSNBER-26", "KXRECSSNBER-27")
prob = pd.Series([rc.loc[d, c] if c in rc.columns else np.nan for d, c in zip(idx, cur)], index=idx)
same = pd.Series(cur, index=idx)
d5 = prob - prob.shift(5)
d5[same != same.shift(5)] = np.nan          # 换合约的 5 天内不算
sig = (d5 >= 0.05)
# 信号日 t 收盘后可知 -> t+1 收盘进场 -> 从 t+2 起计收益，持有 21 天
on = pd.Series(0.0, index=idx); starts = 0; prev_on = False
sig_i = np.where(sig.values)[0]
for i in sig_i:
    on.iloc[i + 2:i + 2 + 21] = 1.0
on_b = on > 0
episodes = int((on_b & ~on_b.shift(1, fill_value=False)).sum())
res = {}
for k, pos in [("r42-prediction-recession-jump-derisk", 1 - on), ("r43-prediction-recession-jump-buydip", on)]:
    turn = pos.diff().abs().fillna(pos.iloc[0])
    r = pos * spy.loc[idx].fillna(0) - COST * turn
    out, seg = report(r, spy, idx, episodes)
    seg["signal_days"] = int(sig.sum()); seg["invested_days_pct"] = round(float((pos > 0).mean() * 100), 1)
    res[k] = {"result": out, "segments": seg}
    print(k, json.dumps(out, ensure_ascii=False), json.dumps(seg, ensure_ascii=False))
json.dump(clean({"meta": {"data_start": str(start.date()), "jump_dates": [str(d.date()) for d in idx[sig_i]]}, "results": res}),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json"), "w"), ensure_ascii=False, indent=1)
