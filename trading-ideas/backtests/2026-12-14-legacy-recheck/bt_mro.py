"""momentum-regime-overlay 旧门 win 复核（PRE_REGISTER_momentum-regime-overlay.md）。
规则照原 overlay.py 的 w_variant：月末 6 个月动量，有效行业里 ≥6 个为负 → 下月等权持有动量 top3，否则 100% SPY。
窗口 2006-01→2026-11，月收益，70/30（split=175）。"""
import sys, json
import numpy as np, pandas as pd
from lib_recheck import *
TICKERS = ["XLC","XLY","XLP","XLE","XLF","XLV","XLI","XLB","XLRE","XLK","XLU"]
START, END = pd.Period("2006-01", "M"), pd.Period("2026-11", "M")

def decisions(me, threshold_fn):
    """me: 月末复权价（PeriodIndex）。返回 DataFrame 决策月 → 下月权重。"""
    rows = {}
    for i in range(6, len(me)):
        d = me.index[i]
        mom = (me.iloc[i][TICKERS] / me.iloc[i - 6][TICKERS] - 1).dropna()
        n_neg = int((mom < 0).sum())
        bear = n_neg >= threshold_fn(len(mom))
        w = {t: 0.0 for t in TICKERS + ["SPY"]}
        if bear:
            for t in mom.sort_values(ascending=False).head(3).index: w[t] = 1 / 3
        else:
            w["SPY"] = 1.0
        w["_bear"] = bear; w["_n_valid"] = len(mom); w["_n_neg"] = n_neg
        rows[d] = w
    return pd.DataFrame(rows).T

def build(px, threshold_fn, bear_weights=None):
    me = px.resample("M").last(); me.index = me.index.to_period("M")
    mret = me.pct_change()
    dec = decisions(me, threshold_fn)
    months = pd.period_range(START, END, freq="M")
    cols = TICKERS + ["SPY"]
    W = dec.loc[[m - 1 for m in months], cols].astype(float); W.index = months
    flag = dec.loc[[m - 1 for m in months], "_bear"].astype(bool).values
    if bear_weights is not None:   # 敏感性：熊市时 40% SPY + 60% 现金
        W = pd.DataFrame(0.0, index=months, columns=cols + ["CASH"])
        W.loc[~flag, "SPY"] = 1.0; W.loc[flag, "SPY"] = bear_weights; W.loc[flag, "CASH"] = 1 - bear_weights
    prev = dec.loc[months[0] - 2, cols].astype(float) if (months[0] - 2) in dec.index else None
    trade_cols = cols
    dW = W[trade_cols].diff().abs()
    dW.iloc[0] = (W[trade_cols].iloc[0] - (prev if prev is not None else 0)).abs()
    # 首月：按从空仓建仓计（保守），与原 validation.py 首月计建仓成本一致
    dW.iloc[0] = W[trade_cols].iloc[0].abs()
    R = mret.reindex(months)
    return months, W, dW, R, flag, dec

def main():
    px = load_px()
    months, W, dW, R, flag, dec = build(px, lambda n: 6)
    cols = TICKERS + ["SPY"]
    gross = (W[cols] * R[cols].fillna(0)).sum(axis=1).values
    unit = dW.sum(axis=1).values
    by_cost = {b: gross - unit * b / 1e4 for b in (5, 10, 20)}
    spy = R["SPY"].values
    ends = [m.end_time.date() for m in months]
    fac, filled = ff_monthly(ends)
    spy_me = px["SPY"].resample("M").last(); spy_me.index = spy_me.index.to_period("M")
    bear = bear_mask(spy_me, months)
    legs = int((dW > 0.01).sum().sum()); turn = float(unit.sum() / (len(months) / 12))
    switches = int(np.abs(np.diff(flag.astype(int))).sum())
    meta = {"id": "momentum-regime-overlay", "rule": ">=6 negative among valid sectors -> top3 equal weight next month; else SPY",
            "n_months": len(months), "bear_regime_months": int(flag.sum()), "regime_switches": switches,
            "n_valid_sectors_min": int(dec["_n_valid"].min()), "data": "Yahoo Adj Close via yfinance 2026-12-14",
            "legs_convention": "weight change >1pp per leg per month; first month counted as build from cash"}
    out = run_gate(by_cost, spy, fac["RF"], ends, 12, 175, bear, fac, filled, "dartmouth-monthly", turn, legs, meta,
                   "results_momentum-regime-overlay.json")
    pd.DataFrame({"strat_5bps": by_cost[5], "strat_gross": gross, "spy": spy, "rf": fac["RF"], "bear_regime": flag,
                  "spy_bear_segment": bear}, index=months.astype(str)).to_csv("_work/series_mro.csv")
    # ---- 敏感性（只报告，不进判定）----
    sens = {}
    m2, W2, dW2, R2, flag2, _ = build(px, lambda n: 6 if n >= 11 else (5 if n <= 9 else 6))
    g2 = (W2[cols] * R2[cols].fillna(0)).sum(axis=1).values - dW2.sum(axis=1).values * 5e-4
    o2 = gate.evaluate(g2, spy, fac["RF"], 175, periods_per_year=12, n_eff=N_EFF, sensitivity=False)
    sens["threshold_5_when_9_sectors"] = {"tier": o2["tier"], "t_gate": o2["full"]["t_gate"], "alpha_annual": o2["full"]["alpha_annual"],
                                          "holdout_t": o2["holdout"]["t_gate"], "sharpe": float(gate.sharpe(g2, 12)), "bear_months": int(flag2.sum())}
    m3, W3, dW3, R3, flag3, _ = build(px, lambda n: 6, bear_weights=0.4)
    g3 = (W3["SPY"] * R3["SPY"]).values + W3["CASH"].values * fac["RF"] - dW3.sum(axis=1).values * 5e-4
    o3 = gate.evaluate(g3, spy, fac["RF"], 175, periods_per_year=12, n_eff=N_EFF, sensitivity=False)
    sens["main_spec_40spy_60cash"] = {"tier": o3["tier"], "t_gate": o3["full"]["t_gate"], "alpha_annual": o3["full"]["alpha_annual"],
                                      "holdout_t": o3["holdout"]["t_gate"], "sharpe": float(gate.sharpe(g3, 12))}
    json.dump(sens, open("results_momentum-regime-overlay_sensitivity.json", "w"), indent=1, ensure_ascii=False); print("sens", sens)

if __name__ == "__main__":
    main()
