"""2026-12-17（claude，0445 PT）第三批：r642 行业相对广度轮动（phuazz Strategy A）+ r642b 月度版；r643 协偏度（Harvey & Siddique 2000）+ r643b 只做多。
规则见 PRE_REGISTER_batch3.md。用法：python3 backtest_batch3.py r642 r642b r643 r643b"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr, etf_engine as E

NAMES = {"r642": "r642-sector-relative-breadth-rotation", "r642b": "r642b-sector-relative-breadth-rotation-monthly",
         "r643": "r643-sp500-coskewness", "r643b": "r643b-sp500-coskewness-long"}
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


def sector_map(C, mem):
    """每月末：成分股 → 相关性最高的行业 ETF（个股−SPY 对 ETF−SPY，过去 252 日）。"""
    R = C.pct_change(fill_method=None)
    X = R.sub(R["SPY"], axis=0)
    me_pos = np.where(np.asarray(lib.month_end_mask(C.index)))[0]
    maps = {}
    for d in me_pos:
        if C.index[d] < pd.Timestamp("2006-06-01") or d < 260:
            continue
        names = xe.members_at(mem, C.index[d], C.columns)
        names = [t for t in names if t not in SECT]
        S = X.iloc[d - 251:d + 1][SECT].values
        A = X.iloc[d - 251:d + 1][names].values
        ok = np.isfinite(A).sum(0) >= 200
        A = A[:, ok]; nm = np.array(names)[ok]
        Am = np.where(np.isfinite(A), A, np.nan)
        Am = Am - np.nanmean(Am, 0); Am = np.nan_to_num(Am)
        Sm = S - S.mean(0)
        cor = (Am.T @ Sm) / (np.sqrt((Am ** 2).sum(0))[:, None] * np.sqrt((Sm ** 2).sum(0))[None, :])
        maps[d] = pd.Series(np.array(SECT)[cor.argmax(1)], index=nm)
    return maps, me_pos


def run_breadth(VAR, C, mem):
    maps, me_pos = sector_map(C, mem)
    ma200 = C.rolling(200, min_periods=200).mean()
    above = (C > ma200).astype(float).where(ma200.notna())
    idx = C.index
    if VAR == "r642":
        sig_pos = np.where(np.asarray(lib.week_end_mask(idx)))[0]
    else:
        sig_pos = me_pos
    sig_pos = sig_pos[(idx[sig_pos] >= pd.Timestamp("2006-11-01")) & (idx[sig_pos] < pd.Timestamp(E.END))]
    mkeys = np.array(sorted(maps))
    T = pd.DataFrame(np.nan, index=idx, columns=SECT)
    picks = {}
    for d in sig_pos:
        mk = mkeys[mkeys <= d][-1]
        mp = maps[mk]
        a = above.iloc[d][mp.index]
        br = a.astype(float).groupby(mp.values).mean().reindex(SECT)
        rel = br - br.mean()
        top = rel.sort_values(ascending=False).iloc[:4]
        top = top[top > 0]
        w = pd.Series(0.0, index=SECT)
        if len(top):
            w[top.index] = top / top.sum()
        T.iloc[d + 1] = w.values         # 下一交易日收盘成交
        picks[str(idx[d].date())] = {k: round(float(v), 3) for k, v in w[w > 0].items()}
    rf_d, _ = lib.rf_daily_series(idx)
    P = E.simulate(T, C[SECT + ["SPY"]][SECT], rf_d, long_short=False)
    desc = ("周五收盘算 9 只 SPDR 行业的成分股站上 200 日均线比例，相对广度前 4 且高于平均的按相对广度加权，次日收盘成交"
            if VAR == "r642" else "同 r642 但月末算、下月首日收盘成交")
    last = {k: picks[k] for k in list(picks)[-3:]}
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    desc + "；成分股按 252 日超额收益相关性推断归属（数据无成分表）",
                    extra={"last_picks": last}, freq="D" if VAR == "r642" else "M")


def run_coskew(VAR, C, mem, reb, name_override=None, var=None, note=""):
    idx = C.index
    me_pos = np.where(np.asarray(lib.month_end_mask(idx)))[0]
    jmap = {p: j for j, p in enumerate(me_pos)}
    rf_d, _ = lib.rf_daily_series(idx)
    rf_m = (1 + rf_d).groupby(idx.to_period("M")).prod().values - 1
    Pm = C.values[me_pos]
    Rm = Pm[1:] / Pm[:-1] - 1                 # 第 j 行 = 第 j+1 个月末的月收益
    spy_col = list(C.columns).index("SPY")
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    per = idx[me_pos].to_period("M")
    rfm = pd.Series(rf_m, index=idx.to_period("M").unique()).reindex(per).values

    def pick(d):
        j = jmap.get(d)
        if j is None:
            return None, None
        if j < 61:
            return None, None
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        Y = Rm[j - 60:j][:, ci] - rfm[j - 59:j + 1][:, None]
        x = Rm[j - 60:j, spy_col] - rfm[j - 59:j + 1]
        ok = np.isfinite(Y).sum(0) >= 54
        Y = Y[:, ok]; nm = cols[ci][ok]
        X = np.column_stack([np.ones(60), x, (x - x.mean()) ** 2])
        cs = []
        for k in range(Y.shape[1]):
            m = np.isfinite(Y[:, k])
            b = np.linalg.lstsq(X[m], Y[m, k], rcond=None)[0]
            cs.append(b[2])
        s = pd.Series(cs, index=nm).sort_values()
        n = max(1, int(len(s) / 5))
        return list(s.index[:n]), list(s.index[-n:])

    lo = VAR == "r643b"
    P = xe.run_portfolio(C, reb, pick, long_only=lo)
    return cr.finish(C, P, name_override or NAMES[VAR], var or VAR, lo,
                     "过去 60 个月月超额收益对 SPY 超额及其离均值平方回归，平方项系数最低 1/5 %s" %
                     ("等权做多（满仓）" if lo else "多、最高 1/5 空，等权") + note)


if __name__ == "__main__":
    C, mem = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    for v in (sys.argv[1:] or ["r642"]):
        o = run_breadth(v, C, mem) if v.startswith("r642") else run_coskew(v, C, mem, reb)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"])
