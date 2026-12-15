"""r3-fallen-angels 旧门 win 复核（PRE_REGISTER_r3-fallen-angels.md）。
规则：首日收盘买入 ANGL 并持有。判定用日收益、80/20；交易数=1<100 → 按规矩 blocked，
全套门数字作为「若豁免交易数下限」的参考（exploratory）。月收益 70/30 版只作敏感性。"""
import json
import numpy as np, pandas as pd
from lib_recheck import *
END = "2026-11-30"

def main():
    px = load_px()[["ANGL", "HYG", "SPY"]]
    first = px["ANGL"].dropna().index[0]
    p = px.loc[first:END].dropna()
    r = p.pct_change().dropna()
    idx = r.index; n = len(r); split = int(n * 0.8)
    print("first close", first.date(), "n", n, "split", split, idx[split].date())
    by_cost = {}
    for b in (5, 10, 20):
        s = r["ANGL"].values.copy(); s[0] -= b / 1e4; by_cost[b] = s
    spy = r["SPY"].values
    rf, filled, src = rf_daily_series(idx)
    fac, _ = ff_daily([d.date() for d in idx])
    spy_full = load_px()["SPY"].dropna()
    bear = bear_mask(spy_full, idx)
    yrs = n / 252
    meta = {"id": "r3-fallen-angels", "rule": "buy-and-hold ANGL from first close", "first_close": str(first.date()),
            "trades": 1, "verdict_by_rule": "blocked (trades=1 < 100)",
            "note": "tier below = reference only, as if the min-trades rule were waived (exploratory)",
            "data": "Yahoo Adj Close via yfinance 2026-12-14"}
    out = run_gate(by_cost, spy, rf, [d.date() for d in idx], 252, split, bear, fac, filled, src,
                   1.0 / yrs, 1, meta, "results_r3-fallen-angels.json")
    hyg = r["HYG"].values
    extra = {"hyg": {"cum": float(np.prod(1 + hyg) - 1), "sharpe": float(gate.sharpe(hyg, 252)), "maxdd": float(gate.max_drawdown(hyg))}}
    # 月收益敏感性
    pm = p.resample("M").last(); pm.index = pm.index.to_period("M")
    rm = pm.pct_change().dropna(); rm = rm[rm.index <= pd.Period("2026-11", "M")]
    ends = [m.end_time.date() for m in rm.index]
    facm, fm = ff_monthly(ends)
    sm = rm["ANGL"].values.copy()
    om = gate.evaluate(sm, rm["SPY"].values, facm["RF"], int(len(sm) * 0.7), periods_per_year=12, n_eff=N_EFF, sensitivity=False)
    extra["monthly_70_30"] = {"n": len(sm), "tier": om["tier"], "t_gate": om["full"]["t_gate"], "t_ols": om["full"]["t_ols"], "t_nw": om["full"]["t_nw"],
                              "alpha_annual": om["full"]["alpha_annual"], "beta": om["full"]["beta"],
                              "holdout_t": om["holdout"]["t_gate"], "holdout_alpha_annual": om["holdout"]["alpha_annual"]}
    # 对 HYG 的 alpha（旧口径基准，仅报告）
    oh = gate.evaluate(by_cost[5], hyg, rf, split, periods_per_year=252, n_eff=N_EFF, sensitivity=False)
    extra["vs_hyg_daily"] = {"t_gate": oh["full"]["t_gate"], "alpha_annual": oh["full"]["alpha_annual"], "beta": oh["full"]["beta"],
                             "holdout_t": oh["holdout"]["t_gate"], "holdout_alpha_annual": oh["holdout"]["alpha_annual"]}
    json.dump(extra, open("results_r3-fallen-angels_sensitivity.json", "w"), indent=1, ensure_ascii=False); print(extra)
    pd.DataFrame({"angl_5bps": by_cost[5], "spy": spy, "hyg": hyg, "rf": rf, "spy_bear_segment": bear}, index=idx).to_csv("_work/series_fa.csv")

if __name__ == "__main__":
    main()
