"""2026-12-04 共用：节假日日历、结果写出。规则见 PRE_REGISTER.md。"""
import json, os
import numpy as np, pandas as pd
import lib

UNSCHEDULED = pd.to_datetime(["2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09"])

def holiday_closures(td):
    """td: SPY 交易日 DatetimeIndex。返回 {D-1 交易日: 休市日} —— D-1 与下个交易日之间有工作日休市（剔除临时休市）。"""
    out = {}
    for a, b in zip(td[:-1], td[1:]):
        gap = pd.bdate_range(a + pd.Timedelta(days=1), b - pd.Timedelta(days=1))
        gap = gap.difference(UNSCHEDULED)
        if len(gap):
            out[a] = gap[0]
    return out

def catalog_fields(rep, legs):
    f = rep["full"]
    return {"sample": rep["window"], "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
            "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
            "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%",
            "trades": int(legs)}

def non_bear(rep, r, spy_ret, spy_close):
    bm = lib.bear_mask(spy_close); nb = r.index.difference(bm[bm].index)
    rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252),
                       "spy_sharpe": lib.sharpe(spy_ret.reindex(nb), 252)}

def write(here, key, rep, extra=None):
    if extra: rep.update(extra)
    with open(os.path.join(here, f"results_{key}.json"), "w") as fh:
        json.dump(rep, fh, ensure_ascii=False, indent=1, default=float)
    s, h, b = rep["screen"], rep["holdout"], rep["bear"]
    print(key, "legs", rep["legs"], "| screen", lib.fmt(s["strat_sharpe"]), "gate", lib.fmt(s["gate"]), s["pass"],
          "| hold", lib.fmt(h["strat_sharpe"]), "gate", lib.fmt(h["gate"]), h["pass"],
          "| bear", lib.fmt(b["strat_sharpe"]), "vs", lib.fmt(b["spy_sharpe"]), b["pass"],
          "| full", lib.fmt(rep["full"]["strat_sharpe"]), "vs", lib.fmt(rep["full"]["spy_sharpe"]),
          "| compliant", rep["compliant"])
