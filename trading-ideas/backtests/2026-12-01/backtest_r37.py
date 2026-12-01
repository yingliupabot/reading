"""r37-index-equity-pcr-spread-timing — 完整回测（按 PRE_REGISTER_r37.md）。

规则：spread = INDEX PCR - EQUITY PCR；spread_t > 其 20 日均线 -> 下一交易日持有 SPY，
否则现金（收益 0）。成本单边 5bps。窗口 2006-11-01 -> 2026-11-30。
数据：pcr_stitched_2006_2026.csv（CBOE CDN + ?dt= 拼接，5,050 天，零缺失）、
SPY_daily.csv（Yahoo 复权收盘，2006-01-03 -> 2026-11-30）。
口径：Sharpe rf=0、日收益 x sqrt(252)；80/20 分段按交易日数；熊市段 = SPY 收盘低于
前高 -20% 的交易日（前高从 2006-01-03 起算），熊市段 Sharpe 按日收益 x sqrt(252)。
"""
import json
import numpy as np
import pandas as pd

COST = 0.0005

# ---------- lib functions (same formulas as 2026-11-23/lib.py) ----------
def sharpe(r, freq=252):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))

def cumret(r):
    return float((1 + pd.Series(r).dropna()).prod() - 1)

def maxdd(r):
    eq = (1 + pd.Series(r).dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min())

def split80(s):
    s = pd.Series(s).dropna()
    k = int(len(s) * 0.8)
    return s.iloc[:k], s.iloc[k:]

def bear_mask(spy_close):
    px = pd.Series(spy_close).sort_index()
    dd = px / px.cummax() - 1
    return dd <= -0.20

# ---------- data ----------
pcr = pd.read_csv("pcr_stitched_2006_2026.csv", parse_dates=["date"])
spy = pd.read_csv("SPY_daily.csv", parse_dates=["date"])
pcr = pcr.sort_values("date").reset_index(drop=True)
spy = spy.sort_values("date").reset_index(drop=True)
assert (pcr.date.values == spy[spy.date >= "2006-11-01"].date.values).all(), "PCR/SPY dates misaligned in window"
print("PCR rows:", len(pcr), pcr.date.min().date(), pcr.date.max().date())
print("SPY rows:", len(spy), spy.date.min().date(), spy.date.max().date())

w = spy[(spy.date >= "2006-11-01") & (spy.date <= "2026-11-30")].copy()
w = w.set_index("date")
spy_ret = w["adj_close"].pct_change().dropna()  # first return day 2006-11-02
print("window return days:", len(spy_ret), spy_ret.index[0].date(), spy_ret.index[-1].date())

p = pcr.set_index("date")["spread"] if "spread" in pcr.columns else None
if p is None:
    p = pcr.set_index("date").INDEX - pcr.set_index("date").EQUITY
p = p.loc[w.index]  # same 5,050 trading days, verified identical
ma20 = p.rolling(20).mean()
sig = ((p - ma20) > 1e-9)  # 严格大于；1e-9 以下视为相等（PCR 只给 2 位小数，浮点求和噪声约 1e-16
# 会在 spread 恰等于均值那天翻转比较——2020-11-03 与 2023-02-02 两日 spread 与 20 日均线
# 在十进制下精确相等，pandas rolling 与 numpy 求和顺序不同曾导致两实现差 2 天）
pos = sig.shift(1).fillna(False).astype(float)  # signal at close t -> position on day t+1
pos = pos.reindex(spy_ret.index, fill_value=0.0)
assert pos.index.equals(spy_ret.index)

turn = pos.diff().abs().fillna(pos.iloc[0]).values  # first day: from 0
strat = pos.values * spy_ret.values - COST * turn
strat = pd.Series(strat, index=spy_ret.index)
spy_r = spy_ret

# ---------- report ----------
s_scr, s_hold = split80(strat)
b_scr, b_hold = split80(spy_r)
bm = bear_mask(spy.set_index("date")["adj_close"].loc["2006-01-03":])
idx_b = strat.index.intersection(bm[bm].index)
s_bear, b_bear = strat.loc[idx_b], spy_r.loc[idx_b]
nb = strat.index.difference(idx_b)

rep = {
    "id": "r37-index-equity-pcr-spread-timing",
    "window": "2006-11->2026-11",
    "legs": int(((pos.diff() > 0)).sum()),
    "n_native": int(len(strat)),
    "screen": {"n": len(s_scr), "strat_sharpe": sharpe(s_scr), "spy_sharpe": sharpe(b_scr)},
    "holdout": {"n": len(s_hold), "strat_sharpe": sharpe(s_hold), "spy_sharpe": sharpe(b_hold)},
    "bear": {"n_days": int(len(s_bear)), "strat_sharpe": sharpe(s_bear), "spy_sharpe": sharpe(b_bear)},
    "full": {"strat_sharpe": sharpe(strat), "spy_sharpe": sharpe(spy_r),
             "strat_cum": cumret(strat), "spy_cum": cumret(spy_r),
             "strat_maxdd": maxdd(strat), "spy_maxdd": maxdd(spy_r)},
    "non_bear": {"n_days": int(len(nb)), "strat_sharpe": sharpe(strat.loc[nb]),
                 "spy_sharpe": sharpe(spy_r.loc[nb])},
}
rep["screen"]["gate"] = max(0.6, rep["screen"]["spy_sharpe"] + 0.5)
rep["holdout"]["gate"] = max(0.6, rep["holdout"]["spy_sharpe"] + 0.5)
rep["screen"]["pass"] = rep["screen"]["strat_sharpe"] >= rep["screen"]["gate"]
rep["holdout"]["pass"] = rep["holdout"]["strat_sharpe"] >= rep["holdout"]["gate"]
rep["bear"]["pass"] = rep["bear"]["strat_sharpe"] >= rep["bear"]["spy_sharpe"]
rep["compliant"] = bool(rep["screen"]["pass"] and rep["holdout"]["pass"]
                        and rep["bear"]["pass"] and rep["legs"] >= 100)
rep["blocked"] = bool(rep["legs"] < 100)

extra = {
    "invested_days_pct": round(float(pos.mean() * 100), 1),
    "switches": int((pos.diff().abs() > 0).sum()),
    "screen_dates": [str(s_scr.index[0].date()), str(s_scr.index[-1].date())],
    "holdout_dates": [str(s_hold.index[0].date()), str(s_hold.index[-1].date())],
    "spread_mean": round(float(p.mean()), 4),
    "spread_sd": round(float(p.std(ddof=1)), 4),
}
f = rep["full"]
cat = {"sample": rep["window"], "sharpe": round(f["strat_sharpe"], 3),
       "baseline_sharpe": round(f["spy_sharpe"], 3),
       "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
       "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2),
       "max_dd": f"{f['strat_maxdd']*100:.2f}%", "trades": rep["legs"]}
out = {"catalog_result": cat, "report": rep, "extra": extra,
       "meta": {"H": "signal next-day", "window": ["2006-11-01", "2026-11-30"],
                "pcr_days": int(len(pcr)), "rule": "spread > MA20 -> long SPY next day, else cash"}}
json.dump(out, open("results_r37.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
