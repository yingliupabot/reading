"""2026-12-02 补跑轮：r54 月度期权到期后一周离场 SPY（规则见 PRE_REGISTER.md）。
用法：python backtest_r54.py DATA [--quarterly] -> results_<id>.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

QUARTERLY = "--quarterly" in sys.argv
K = "r54b-post-quarterly-opex-week-out" if QUARTERLY else "r54-post-opex-week-out"
START, END = "2006-01-03", "2026-11-30"
spy_close = lib.load_daily("SPY").loc["2005-06-01":END]
dates = spy_close.index
spy = spy_close.pct_change()

# 月度到期日：第三个星期五，休市取之前最近交易日
opex = []
for m in pd.date_range("2005-06-01", END, freq="MS"):
    fr = pd.date_range(m, m + pd.offsets.MonthEnd(0), freq="W-FRI")[2]
    i = dates.searchsorted(fr, side="right") - 1
    if i >= 0 and (not QUARTERLY or m.month in (3, 6, 9, 12)):
        opex.append(i)
out_day = np.zeros(len(dates), bool)  # True = 当天收益不持有（现金）
for i in opex:
    out_day[i + 1:i + 6] = True  # 到期日之后 5 个交易日的收益
w = pd.Series(np.where(out_day, 0.0, 1.0), index=dates)  # w_t = 第 t 天收益的仓位
turn = w.diff().abs().fillna(0)  # 仓位在 t-1 收盘调整
gross = w * spy
r = gross - COST * turn
idx = spy.loc[START:END].index
rr = r.loc[idx]
legs = int(((w.diff() > 0) & w.index.isin(idx)).sum())
sample = f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}"
rep = lib.report(K, rr, rr, 252, spy_close.loc[START:END], spy.loc[idx], legs, sample)
bm = lib.bear_mask(spy_close.loc[START:END]); nb = idx.difference(bm[bm].index)
rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(rr.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
f_ = rep["full"]
cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
       "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
       "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
       "trades": legs}
o = pd.Series(out_day, index=dates).loc[idx]
extra = {"gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross.loc[idx], 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross.loc[idx]), 4),
         "invested_days_pct": round(float((~o).mean() * 100), 1),
         "post_opex_days": int(o.sum()),
         "spy_mean_daily_bp_post_opex": round(float(spy.loc[idx][o].mean() * 1e4), 2),
         "spy_mean_daily_bp_other": round(float(spy.loc[idx][~o].mean() * 1e4), 2),
         "spy_sharpe_post_opex_days": lib.fmt(lib.sharpe(spy.loc[idx][o], 252)),
         "screen_dates": [str(idx[0].date()), str(idx[int(len(idx) * 0.8) - 1].date())],
         "holdout_dates": [str(idx[int(len(idx) * 0.8)].date()), str(idx[-1].date())]}
json.dump({"catalog_result": cat, "report": rep, "extra": extra, "meta": {"window": [START, END], "quarterly_only": QUARTERLY}},
          open(os.path.join(HERE, f"results_{K}.json"), "w"), ensure_ascii=False, indent=1)
print(K, json.dumps(cat, ensure_ascii=False))
print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
print("   ", json.dumps(extra, ensure_ascii=False))
