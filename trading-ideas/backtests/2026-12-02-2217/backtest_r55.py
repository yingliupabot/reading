"""2026-12-02 补跑轮：r55 Polymarket 不确定性条件下的 FOMC 会前漂移（探索性，规则见 PRE_REGISTER.md）。
用法：python backtest_r55.py DATA -> results_r55-*.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

traj = pd.read_parquet(os.path.join(D, "pmfed", "data", "processed", "polymarket_trajectories.parquet"))
dec = pd.read_csv(os.path.join(D, "pmfed", "data", "processed", "fomc_decisions.csv"), parse_dates=["decision_date"])
spy_close = lib.load_daily("SPY").loc["2005-06-01":"2026-11-30"]
dates = spy_close.index
spy = spy_close.pct_change()

rows = []
for dd in dec.decision_date:
    i = dates.searchsorted(dd)
    assert dates[i] == dd, dd
    prev = dates[i - 1]
    cut = pd.Timestamp(prev.date()).tz_localize("America/New_York") + pd.Timedelta(hours=16)
    t = traj[(traj.decision_date == dd) & (traj.ts <= cut.tz_convert("UTC"))]
    last = t.sort_values("ts").groupby("outcome_label").price.last().clip(0, 1)
    U = 1 - float(last.max())
    rows.append({"decision_date": str(dd.date()), "entry_close": str(prev.date()), "fav": last.idxmax(), "fav_p": round(float(last.max()), 4),
                 "U": round(U, 4), "spy_ret_bp": round(float(spy.iloc[i] * 1e4), 1), "i": int(i)})
ev = pd.DataFrame(rows)
print(ev.drop(columns="i").to_string())

START, END = "2024-09-03", "2026-06-30"   # 首次会议前两周 -> 末次会议后两周
idx = spy.loc[START:END].index
for k, sel in [("r55-polymarket-uncertain-fomc-drift", ev[ev.U >= 0.10]), ("r55-control-all-fomc-drift", ev)]:
    w = pd.Series(0.0, index=dates)
    for i in sel.i: w.iloc[i] = 1.0          # 持有决议日当天的收益（前一交易日收盘买入）
    turn = (w.diff().abs()).fillna(0)        # 进场日 t 计 1 次、离场日 t+1 计 1 次
    gross = w * spy; r = (gross - COST * turn).loc[idx]
    legs = len(sel)
    sample = f"{idx[0]:%Y-%m}->{idx[-1]:%Y-%m}"
    rep = lib.report(k, r, r, 252, spy_close.loc["2006-01-03":END], spy.loc[idx], legs, sample)
    f_ = rep["full"]
    cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
           "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
           "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
           "trades": legs}
    extra = {"events": sel.drop(columns="i").to_dict("records"), "mean_event_bp": round(float(sel.spy_ret_bp.mean()), 1),
             "hit_rate": round(float((sel.spy_ret_bp > 0).mean()), 3),
             "mean_spy_daily_bp_window": round(float(spy.loc[idx].mean() * 1e4), 1),
             "screen_dates": [str(idx[0].date()), str(idx[int(len(idx) * 0.8) - 1].date())],
             "holdout_dates": [str(idx[int(len(idx) * 0.8)].date()), str(idx[-1].date())]}
    json.dump({"catalog_result": cat, "report": rep, "extra": extra, "meta": {"exploratory": True, "window": [START, END]}},
              open(os.path.join(HERE, f"results_{k}.json"), "w"), ensure_ascii=False, indent=1)
    print(k, json.dumps(cat, ensure_ascii=False))
    print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear")}))
    print("   ", {x: extra[x] for x in ("mean_event_bp", "hit_rate", "mean_spy_daily_bp_window")})
