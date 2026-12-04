"""2026-12-01 第二轮：r59 Kalshi 利率路径重定价择时 TLT（探索性；由 2026-12-01-1245/backtest_r48.py 复制，只改资产、窗口、固定用 gapfix 公式、加 TLT 对照）。规则见 PRE_REGISTER.md。
门、80/20、熊市段、成本用本目录 lib.py 的 report()（样本远低于 10 年下限，结果只作探索性记录）。
用法：bash download_data.sh DATA && python backtest_r48.py DATA  -> results_r48-kalshi-fedpath-repricing-spy.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

LAG2 = "--lag2" in sys.argv   # 跑后诊断（不作过关依据）：信号再晚一天用，检查 Kalshi 日收盘晚于美股收盘造成的时间重叠
K = "r59-kalshi-fedpath-repricing-tlt" + ("_lag2" if LAG2 else "")
END = "2026-12-02"
LAG = 5

f = pd.read_csv(os.path.join(D, "fcela", "data", "predmarkets", "fed_funds.csv"), parse_dates=["date"])
f["T"] = f.strike.astype(str).str.rstrip("%").astype(float)
print("fed_funds rows", len(f), "first", f.date.min().date(), "last", f.date.max().date(), "events", f.event.nunique())

GAPFIX = True   # r59 预注册：直接用按实际档距积分的公式

def implied(g):
    g = g.sort_values("T")
    p = np.minimum.accumulate(g.value.clip(0, 1).values)      # P(>T) 随档位单调不增
    if not GAPFIX:   # 预注册公式：假设档位连续、档距 25bp
        return g["T"].iloc[0] - 0.25 + 0.25 * p.sum()
    # 跑后发现：阶梯常有缺档（如 27OCT 只挂 0.25–1.25% 和 4.00–4.75%），预注册公式会低估。
    # 修正版按实际档距积分（生存函数分段常数）：E = T_0 + sum_k p_k*(T_{k+1}-T_k)，最后一档按 25bp。
    # 档位连续时与预注册公式只差常数 0.25%，不影响 5 日变化。
    T = g["T"].values
    gaps = np.append(np.diff(T), 0.25)
    return T[0] + (p * gaps).sum()

E = f.groupby(["date", "event"]).apply(implied, include_groups=False).unstack("event").sort_index()   # 日期 x 会议，单位 %

panel = lib.load_panel()
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()
spy = panel["SPY"].pct_change(fill_method=None)
td = spy.loc[E.index[0]:END].index
Et = E.reindex(E.index.union(td)).ffill().reindex(td)     # 每个交易日取最近一个不晚于当天的 Kalshi 值
# 合约到期后 ffill 会延续旧值：只保留当天真有报价（或此前 3 个自然日内有报价）的格子
qd = pd.DataFrame({c: E.index.to_series().where(E[c].notna()) for c in E.columns})
last_seen = qd.reindex(E.index.union(td)).ffill().reindex(td)
fresh = last_seen.apply(lambda c: (td.to_series() - c).dt.days <= 3)
Et = Et.where(fresh)
dE = (Et - Et.shift(LAG)) * 100        # bp；两端都有值的会议才算
Rt = dE.mean(axis=1, skipna=True)
nev = dE.notna().sum(1)
Rt[nev == 0] = np.nan
first = Rt.first_valid_index()
ix = spy.loc[first:END].index[1:]
tlt = panel["TLT"].pct_change(fill_method=None)
hold = (Rt < 0).astype(float).where(Rt.notna(), 0.0)
w = hold.shift(2 if LAG2 else 1).reindex(ix).fillna(0.0)
turn = w.diff().abs(); turn.iloc[0] = w.iloc[0]
gross = w * tlt.loc[ix]
r = gross - COST * turn
entries = int((w.diff() > 0).sum() + (w.iloc[0] > 0))
sample = f"{ix[0]:%Y-%m}->{ix[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[ix], entries, sample)
f_ = rep["full"]
cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
       "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
       "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
       "trades": entries}
extra = {"exploratory": True, "n_days": len(ix), "invested_days_pct": round(float(w.mean() * 100), 1),
         "switches": int((w.diff().abs() > 0).sum()), "events_per_day_median": float(nev.loc[ix].median()),
         "gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross, 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross), 4),
         "tlt_bh_sharpe": lib.fmt(lib.sharpe(tlt.loc[ix], 252)), "tlt_bh_cum": lib.fmt(lib.cumret(tlt.loc[ix]), 4),
         "tlt_bp_per_day_when_in": lib.fmt(tlt.loc[ix][w > 0].mean() * 1e4, 2), "tlt_bp_per_day_when_out": lib.fmt(tlt.loc[ix][w == 0].mean() * 1e4, 2),
         "Rt_bp_mean": lib.fmt(Rt.loc[ix].mean()), "Rt_bp_std": lib.fmt(Rt.loc[ix].std()),
         "screen_dates": [str(ix[0].date()), str(ix[int(len(ix) * 0.8) - 1].date())],
         "holdout_dates": [str(ix[int(len(ix) * 0.8)].date()), str(ix[-1].date())]}
out = {"catalog_result": cat, "report": rep, "extra": extra,
       "meta": {"kalshi_first": str(E.index[0].date()), "kalshi_last": str(E.index[-1].date()), "lag": LAG, "window": [str(ix[0].date()), END]}}
json.dump(out, open(os.path.join(HERE, f"results_{K}.json"), "w"), ensure_ascii=False, indent=1)
print(K, json.dumps(cat, ensure_ascii=False))
print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear")}))
print("   ", json.dumps(extra, ensure_ascii=False))
print(E.iloc[[0, len(E) // 2, -1]].round(3).to_string())
