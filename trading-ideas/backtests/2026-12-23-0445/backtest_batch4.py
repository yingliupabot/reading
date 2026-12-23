"""2026-12-23（claude，0445 PT）第四批：r881 平均相关择时 SPY（Pollet & Wilson 2010）连续仓位；
r881b 相关减方差；r881c 二元。规则见 PRE_REGISTER_batch4.md。用法：python3 backtest_batch4.py r881 r881b r881c"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, run_common as rc

NAMES = {"r881": "r881-spy-average-correlation-timing", "r881b": "r881b-spy-correlation-minus-variance-timing",
         "r881c": "r881c-spy-average-correlation-binary"}


def ac_av(C, mem, pos):
    idx = C.index; R = C.pct_change(fill_method=None).values
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    out = {}
    for d in pos:
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        r = R[d - 62:d + 1][:, ci]
        r = r[:, np.isfinite(r).all(0)]
        cm = np.corrcoef(r, rowvar=False)
        n = cm.shape[0]
        out[idx[d]] = ((cm.sum() - n) / (n * (n - 1)), float(np.var(r, axis=0, ddof=1).mean()), n)
    return pd.DataFrame(out, index=["AC", "AV", "N"]).T


def roll_z(x, n=120, minp=60):
    m = x.shift(1).rolling(n, min_periods=minp).mean(); s = x.shift(1).rolling(n, min_periods=minp).std()
    return ((x - m) / s).fillna(0.0)


def run(VAR, C, mem, S):
    idx = C.index
    spy = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    rf, _ = lib.rf_daily_series(idx)
    if VAR == "r881":
        w = (1 + 0.5 * roll_z(S.AC)).clip(0.5, 1.5)
        desc = "过去 63 日 S&P 500 成分平均两两相关的 120 月 z 值，SPY 仓位 clip(1+0.5z, 0.5, 1.5)，余下现金/借 RF，月调"
    elif VAR == "r881b":
        w = (1 + 0.25 * (roll_z(S.AC) - roll_z(S.AV))).clip(0.5, 1.5)
        desc = "平均相关 z − 平均方差 z，SPY 仓位 clip(1+0.25(zAC−zAV), 0.5, 1.5)，月调"
    else:
        med = S.AC.shift(1).rolling(120, min_periods=60).median()
        w = pd.Series(np.where(S.AC >= med, 1.0, 0.5), index=S.index)
        w[med.isna()] = 1.0
        desc = "平均相关不低于过去 120 个月中位数 → 100% SPY，否则 50% SPY + 50% 现金，月调"
    # 月末信号 → 下一交易日起生效
    wd = w.reindex(idx).shift(1).ffill()
    wd = wd.fillna(1.0)
    gross = wd * spy + (1 - wd) * rf
    dw = w.diff().abs().fillna(1.0)
    turn = pd.Series(0.0, index=idx); turn.loc[w.index] = dw.values
    n_change = int((dw.loc[rc.START:rc.END] > 1e-9).sum())
    P = {"gross": gross, "turn": turn, "short_on": pd.Series(0.0, index=idx), "entries": n_change,
         "sizes": [1] * len(w)}
    win = w.loc[rc.START:rc.END]
    extra = {"exposure_stats": {"mean": float(win.mean()), "min": float(win.min()), "max": float(win.max()),
                                "months_changed": n_change},
             "exploratory": n_change < 100}
    print("exposure:", extra)
    return rc.finish(C, P, NAMES[VAR], VAR, True, desc, extra=extra)


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C, mem = xe.load_panel()
    pos = rc.rebalance_positions(C.index, "M")
    allme = xe.period_end_positions(C.index, "M")
    allme = allme[allme >= 63]
    S = ac_av(C, mem, allme)
    print(S.loc["2006":].describe())
    for v in (sys.argv[1:] or ["r881"]):
        rc.summary(v, run(v, C, mem, S))
