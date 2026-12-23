"""2026-12-23（claude，0445 PT）第五批：r882 Correlation Neglect 市场择时（Guo & Wachter 2026）纯择时版；
r882b 满仓 SPY 上叠加。规则见 PRE_REGISTER_batch5.md。用法：python3 backtest_batch5.py r882 r882b"""
import sys
import numpy as np, pandas as pd
import lib, run_common as rc
import etf_engine as ee

NAMES = {"r882": "r882-spy-correlation-neglect-timing", "r882b": "r882b-spy-correlation-neglect-overlay"}
NEWSY, REP = {1, 4, 7, 10}, {2, 5, 8, 11}


def weights(C):
    idx = C.index
    spy = C["SPY"].pct_change(fill_method=None)
    rf, _ = lib.rf_daily_series(idx)
    mk = ((1 + spy.fillna(0)).groupby(idx.to_period("M")).prod() - 1) - ((1 + rf).groupby(idx.to_period("M")).prod() - 1)
    mk = mk.loc["1995-02":]
    per = list(mk.index)
    z = pd.Series(0.0, index=mk.index)
    for i, p in enumerate(per):
        if i == 0:
            continue
        m_prev = mk.iloc[:i].mean()
        if p.month in NEWSY or p.month in REP:
            j = i - 1
            while per[j].month not in NEWSY | REP:
                j -= 1
            dev = mk.iloc[j] - m_prev
            z.iloc[i] = dev if p.month in REP else -dev
    u = z * mk  # z 已是 t−1 末可知的预测量，对应 t 月收益
    k = pd.Series(np.nan, index=mk.index)
    for i in range(len(per)):
        past = u.iloc[1:i]
        if len(past) >= 24 and past.std() > 0:
            k.iloc[i] = 0.05 / (past.std() * np.sqrt(12))
    return z, k, mk


def run(VAR, C):
    idx = C.index
    spy = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    rf, _ = lib.rf_daily_series(idx)
    z, k, mk = weights(C)
    raw = (k * z).fillna(0.0)
    if VAR == "r882":
        w = raw.clip(-3, 3)
        desc = "newsy 月反转、repetitive 月延续：上一个 newsy/repetitive 月 SPY 超额收益对扩展均值的偏离（newsy 目标月取负），按历史波动缩放到 5%，SPY 仓位截断 ±3，第三个月空仓，月调"
    else:
        w = (1 + raw).clip(0, 2)
        desc = "满仓 SPY 上叠加 Correlation Neglect 择时：仓位 clip(1 + 缩放预测量, 0, 2)，第三个月 100% SPY，月调"
    wd = pd.Series(w.reindex(idx.to_period("M")).values, index=idx).fillna(1.0 if VAR == "r882b" else 0.0)
    gross = wd * spy + (1 - wd) * rf
    short_on = (-wd).clip(lower=0)
    wm = w.loc["2006-11":]
    dw = wm.diff().abs().fillna(abs(wm.iloc[0]))
    turn = pd.Series(0.0, index=idx)
    me = idx[np.asarray(lib.month_end_mask(idx))]
    for p, v in dw.items():
        prev_me = me[me.to_period("M") == (p - 1)]
        if len(prev_me):
            turn.loc[prev_me[-1]] += v
    n_change = int((dw.loc["2006-12":"2026-11"] > 1e-9).sum())
    P = {"gross": gross, "turn": turn, "short_on": short_on, "entries": n_change, "sizes": [1] * len(wm)}
    win = w.loc["2006-12":"2026-11"]
    extra = {"exposure_stats": {"mean": float(win.mean()), "min": float(win.min()), "max": float(win.max()),
                                "share_nonzero_signal": float((z.loc["2006-12":"2026-11"] != 0).mean()),
                                "months_changed": n_change}}
    print("exposure:", extra)
    return rc.finish(C, P, NAMES[VAR], VAR, True, desc, extra=extra)


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C = ee.load(["SPY"], start="1995-01-01")
    for v in (sys.argv[1:] or ["r882"]):
        rc.summary(v, run(v, C))
