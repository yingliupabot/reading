"""2026-12-03 补跑轮：r61 个股 call 成交量异常放大离场 SPY（LLPP 2007 的大盘翻译）。规则见 PRE_REGISTER.md。
由 backtest_r58.py 复制，只改信号。
用法：bash download_data.sh DATA && python3 backtest_r61.py DATA [--weekly]  -> results_<id>.json
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D
sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
from lib import COST

WEEKLY = "--weekly" in sys.argv
K = "r61b-equity-call-volume-surge-exit-weekly" if WEEKLY else "r61-equity-call-volume-surge-exit"
END = "2019-10-04"

# --- 数据：CBOE equitypc.csv 两份 GitHub 副本，逐日核对 ---
a = pd.read_csv(os.path.join(D, "pcr", "equitypc_a.csv"), skiprows=2, skipinitialspace=True)
a.columns = [c.strip() for c in a.columns]
a["date"] = pd.to_datetime(a["DATE"], format="mixed"); a = a.set_index("date")["P/C Ratio"].astype(float)
b = pd.read_csv(os.path.join(D, "pcr", "equitypc_b.csv"), parse_dates=["date"]).set_index("date")["value"].astype(float)
common = a.index.intersection(b.index)
chk = {"a_rows": len(a), "b_rows": len(b), "common": len(common),
       "max_abs_diff": float((a.loc[common] - b.loc[common]).abs().max()),
       "a_first": str(a.index[0].date()), "a_last": str(a.index[-1].date())}
print("PCR check", chk)
a2 = pd.read_csv(os.path.join(D, "pcr", "equitypc_a.csv"), skiprows=2, skipinitialspace=True)
a2.columns = [c.strip() for c in a2.columns]
a2["date"] = pd.to_datetime(a2["DATE"], format="mixed")
calls = a2.set_index("date")["CALL"].astype(float).sort_index()
lc = np.log(calls.rolling(20).mean())
z = (lc - lc.rolling(252).mean()) / lc.rolling(252).std(ddof=1)

panel = lib.load_panel()
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()
spy = panel["SPY"].pct_change(fill_method=None)
td = spy.loc[z.first_valid_index():END].index
zt = z.reindex(td)             # PCR 交易日与 SPY 交易日对齐（缺的日子不填）
missing = int(zt.isna().sum())
sig = (zt <= 1).astype(float).where(zt.notna())   # z>1 投机过热 -> 现金
if WEEKLY:   # 每周最后一个交易日的信号决定下一周仓位
    wk = td.to_series().dt.to_period("W-FRI")
    last = td.to_series().groupby(wk).transform("max") == td.to_series()
    sig = sig.where(last).ffill()
else:
    sig = sig.ffill()          # 缺 PCR 的日子沿用前一天仓位
ix = td[1:]
w = sig.shift(1).reindex(ix).fillna(0.0)
turn = w.diff().abs(); turn.iloc[0] = w.iloc[0]
gross = w * spy.loc[ix]
r = gross - COST * turn
entries = int((w.diff() > 0).sum() + (w.iloc[0] > 0))
sample = f"{ix[0]:%Y-%m}->{ix[-1]:%Y-%m}"
rep = lib.report(K, r, r, 252, spy_close, spy.loc[ix], entries, sample)
bm = lib.bear_mask(spy_close); nb = ix.difference(bm[bm].index)
rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy.loc[nb], 252)}
gs, gh = lib.split80(gross)
f_ = rep["full"]
cat = {"sample": sample, "sharpe": lib.fmt(f_["strat_sharpe"]), "baseline_sharpe": lib.fmt(f_["spy_sharpe"]),
       "strategy": f"{f_['strat_cum']*100:+.2f}%", "baseline": f"{f_['spy_cum']*100:+.2f}%",
       "excess_pp": round((f_["strat_cum"] - f_["spy_cum"]) * 100, 2), "max_dd": f"{f_['strat_maxdd']*100:.2f}%",
       "trades": entries}
on, off = spy.loc[ix][w > 0], spy.loc[ix][w == 0]
extra = {"n_days": len(ix), "pcr_days_missing_in_window": missing, "invested_days_pct": round(float(w.mean() * 100), 1),
         "switches": int((w.diff().abs() > 0).sum()),
         "gross_no_cost_sharpe": lib.fmt(lib.sharpe(gross, 252)), "gross_no_cost_cum": lib.fmt(lib.cumret(gross), 4),
         "gross_no_cost_screen_sharpe": lib.fmt(lib.sharpe(gs, 252)), "gross_no_cost_holdout_sharpe": lib.fmt(lib.sharpe(gh, 252)),
         "spy_bp_per_day_when_in": lib.fmt(on.mean() * 1e4, 2), "spy_bp_per_day_when_out": lib.fmt(off.mean() * 1e4, 2),
         "spy_sharpe_when_in": lib.fmt(lib.sharpe(on, 252)), "spy_sharpe_when_out": lib.fmt(lib.sharpe(off, 252)),
         "screen_dates": [str(ix[0].date()), str(ix[int(len(ix) * 0.8) - 1].date())],
         "holdout_dates": [str(ix[int(len(ix) * 0.8)].date()), str(ix[-1].date())]}
out = {"catalog_result": cat, "report": rep, "extra": extra, "meta": {"pcr_check": chk, "window": [str(ix[0].date()), END]}}
json.dump(out, open(os.path.join(HERE, f"results_{K}.json"), "w"), ensure_ascii=False, indent=1)
print(K, json.dumps(cat, ensure_ascii=False))
print("   ", json.dumps({x: rep[x] for x in ("screen", "holdout", "bear", "non_bear")}))
print("   ", json.dumps(extra, ensure_ascii=False))
