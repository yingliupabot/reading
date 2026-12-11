"""2026-12-11 第二轮（claude）r223–r234 及各自救援 b 版。规则见同目录 PRE_REGISTER_r2xx.md。
用法：python3 backtest_etf.py r223 [r223b ...]；不带参数跑全部。"""
import sys
import numpy as np, pandas as pd
import lib, etf_engine as E

CTRY = ["SPY", "EWA", "EWC", "EWG", "EWH", "EWJ", "EWS", "EWU", "EWY", "EWT", "EWZ"]
CTRY10 = CTRY[1:]
SPDR = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
IND = SPDR + ["IYZ", "IYR", "IYT", "IBB", "SOXX", "IGV", "ITB", "ITA", "IAI", "IAK", "IAT", "IHF", "IEO", "IEZ", "IHI", "IHE"]
XA = ["SPY", "QQQ", "IWM", "MDY", "EFA", "EEM", "EWJ", "EWU", "EWG", "EWC", "EWA", "EWH", "EWS", "EWY", "EWT", "EWZ",
      "TLT", "IEF", "SHY", "LQD", "AGG", "TIP", "GLD", "SLV", "VNQ", "HYG"] + SPDR
STYLE = ["IWB", "IWM", "IWD", "IWF", "IWN", "IWO", "IJH", "IJR", "IJS", "IJT", "IJJ", "IJK", "IVE", "IVW"]
TP6 = ["SPY", "EFA", "EEM", "TLT", "GLD", "VNQ"]

NAMES = {
 "r223": "r223-country-52wh-momentum", "r223b": "r223b-country-52wh-momentum-long",
 "r224": "r224-industry-etf-52wh", "r224b": "r224b-industry-etf-52wh-long",
 "r225": "r225-country-long-term-reversal", "r225b": "r225b-country-long-term-reversal-60m",
 "r226": "r226-cross-asset-etf-skewness", "r226b": "r226b-cross-asset-etf-skewness-long",
 "r227": "r227-country-sector-seasonality", "r227b": "r227b-country-sector-seasonality-long",
 "r228": "r228-sector-dispersion-timing", "r228b": "r228b-sector-dispersion-timing-3m",
 "r229": "r229-monetary-sector-rotation", "r229b": "r229b-monetary-sector-rotation-ls",
 "r230": "r230-country-turn-of-month", "r230b": "r230b-country-turn-of-month-wide",
 "r231": "r231-style-etf-momentum", "r231b": "r231b-style-etf-momentum-12m-long",
 "r232": "r232-us-lead-international", "r232b": "r232b-us-lead-international-3m",
 "r233": "r233-country-dividend-carry", "r233b": "r233b-country-dividend-carry-long",
 "r234": "r234-momentum-turning-points-spy", "r234b": "r234b-momentum-turning-points-6asset",
}


def pick(score, k_long, k_short):
    s = score.dropna().sort_values(kind="mergesort")
    return list(s.index[-k_long:]) if k_long else [], list(s.index[:k_short]) if k_short else []


def xs_target(C, rdates, scorefn, k, long_short, high_long=True, frac=None):
    T = pd.DataFrame(np.nan, index=rdates, columns=C.columns)
    sizes = []
    for d in rdates:
        sc = scorefn(d)
        sc = sc.dropna()
        kk = k if frac is None else max(3, int(frac * len(sc)))
        if not high_long:
            sc = -sc
        L, S = pick(sc, kk, kk if long_short else 0)
        row = pd.Series(0.0, index=C.columns)
        row[L] = 1.0 / len(L)
        if long_short:
            row[S] = -1.0 / len(S)
        T.loc[d] = row
        sizes.append(len(L))
    return T, float(np.mean(sizes))


def main(VAR):
    NAME = NAMES[VAR]
    base = VAR.rstrip("b"); resc = VAR.endswith("b")
    extra = {}
    if base in ("r223", "r225", "r233"):
        tick = CTRY
    elif base == "r224":
        tick = IND
    elif base == "r226":
        tick = XA
    elif base == "r227":
        tick = CTRY + SPDR
    elif base == "r228":
        tick = ["SPY"] + SPDR
    elif base == "r229":
        tick = ["SPY"] + SPDR
    elif base in ("r230", "r232"):
        tick = ["SPY"] + CTRY10
    elif base == "r231":
        tick = ["SPY"] + STYLE
    elif base == "r234":
        tick = TP6
    CA = E.load(tick)
    Csp = CA[["SPY"]]
    C = CA[[t for t in tick if t in CA.columns]]
    idx = C.index
    rf_d, _ = lib.rf_daily_series(idx)
    rd = E.rebalance_dates(idx)
    pos = {d: i for i, d in enumerate(idx)}
    ls = False; note = ""

    if base == "r223" or base == "r224":
        hi = C.rolling(252, min_periods=252).max()
        prox = C / hi
        ls = not resc
        if base == "r223":
            T, sz = xs_target(C, rd, lambda d: prox.loc[d], 3, ls)
            note = "邻近度 = 收盘/过去 252 日最高收盘；%s" % ("多 3 空 3" if ls else "只做多前 3")
        else:
            T, sz = xs_target(C, rd, lambda d: prox.loc[d], None, ls, frac=0.2)
            note = "动态池，满 252 日进池；按 1/5 分组（至少 3 只）"
        extra["avg_leg_size"] = sz
    elif base == "r225":
        L = 60 if resc else 36
        me = E.month_ends(idx)
        Cm = C.loc[me]
        r = Cm / Cm.shift(L) - 1
        ls = True
        T, sz = xs_target(C, rd, lambda d: r.loc[d], 3, True, high_long=False)
        note = "过去 %d 个月收益，多最低 3 空最高 3" % L
    elif base == "r226":
        dr = C.pct_change(fill_method=None)
        cnt = dr.rolling(252, min_periods=252).count()
        sk = dr.rolling(252, min_periods=252).skew()
        sk[cnt < 252] = np.nan
        ls = not resc
        T, sz = xs_target(C, rd, lambda d: sk.loc[d], None, ls, high_long=False, frac=0.2)
        note = "过去 252 日日收益偏度，多低偏度 1/5%s" % ("、空高偏度 1/5" if ls else "")
        extra["avg_leg_size"] = sz
    elif base == "r227":
        me = E.month_ends(idx)
        Cm = C.loc[me]
        mr = Cm.pct_change()
        mr.index = mr.index.to_period("M")
        ls = not resc

        def sc(d):
            nxt = (pd.Period(d, "M") + 1)
            hist = mr[(mr.index.month == nxt.month) & (mr.index < pd.Period(d, "M"))].tail(20)
            n = hist.notna().sum()
            m = hist.mean()
            m[n < 5] = np.nan
            return m
        T, sz = xs_target(C, rd, sc, 4, ls)
        note = "过去最多 20 年同日历月平均月收益，至少 5 个样本；%s" % ("多 4 空 4" if ls else "只做多前 4")
    elif base == "r228":
        me = E.month_ends(idx)
        Cm = C.loc[me, SPDR]
        mr = Cm.pct_change()
        D = mr.std(axis=1, ddof=1)
        D = D[D.index >= pd.Timestamp("1999-01-01")]
        if resc:
            D = D.rolling(3).mean()
        T = pd.DataFrame(np.nan, index=rd, columns=C.columns)
        states = []
        for d in rd:
            hist = D.loc[:d].dropna()
            thr = hist.quantile(0.8)
            w = 0.0 if hist.iloc[-1] > thr else 1.0
            row = pd.Series(0.0, index=C.columns); row["SPY"] = w
            T.loc[d] = row; states.append(w)
        extra["months_cash"] = int(sum(1 for s in states if s == 0))
        note = "9 只行业月收益横截面标准差%s，高于扩张窗口 80 分位持现金" % ("（3 个月均值）" if resc else "")
    elif base == "r229":
        rate = rf_d * 252 * 100
        me = E.month_ends(idx)
        st = None; states = {}
        CYC = ["XLY", "XLK", "XLI", "XLB", "XLF"]; DEF = ["XLP", "XLU", "XLV", "XLE"]
        for d in me[me >= pd.Timestamp("1999-06-30")]:
            win = rate.loc[d - pd.DateOffset(months=6):d]
            cur = rate.loc[d]
            if cur <= win.max() - 0.25:
                st = "easy"
            elif cur >= win.min() + 0.25:
                st = "tight"
            states[d] = st
        T = pd.DataFrame(np.nan, index=rd, columns=C.columns)
        for d in rd:
            s = states[d]
            row = pd.Series(0.0, index=C.columns)
            A, B = (CYC, DEF) if s == "easy" else (DEF, CYC)
            row[A] = 1.0 / len(A)
            if resc:
                row[B] = -1.0 / len(B)
            T.loc[d] = row
        ls = resc
        sv = [states[d] for d in rd]
        extra["months_easy"] = sum(1 for s in sv if s == "easy")
        extra["state_switches"] = int(sum(1 for a, b in zip(sv[:-1], sv[1:]) if a != b))
        note = "短端利率（本库 RF×252）相对 6 个月高/低点 ±0.25pp 判放松/紧缩，否则沿用；周期组 XLY/XLK/XLI/XLB/XLF，防御组 XLP/XLU/XLV/XLE"
    elif base == "r230":
        buy_off, sell_n = (3, 4) if resc else (2, 3)   # 倒数第 buy_off 个交易日收盘买，下月第 sell_n 个交易日收盘卖
        per = idx.to_period("M")
        s = pd.Series(np.arange(len(idx)), index=idx)
        T = pd.DataFrame(np.nan, index=idx, columns=C.columns)
        g = s.groupby(per)
        firsts = g.first(); lasts = g.last()
        for p in firsts.index:
            fi, la = firsts[p], lasts[p]
            b = la - (buy_off - 1)
            se = la + sell_n
            if se >= len(idx) or b < 0:
                continue
            row = pd.Series(0.0, index=C.columns); row[CTRY10] = 0.1
            T.iloc[b] = row
            T.iloc[se] = pd.Series(0.0, index=C.columns)
        T = T.loc[pd.Timestamp("2006-11-01"):pd.Timestamp(E.END)]
        note = "倒数第 %d 个交易日收盘买入 10 国等权篮子，下月第 %d 个交易日收盘卖出，其余持 RF" % (buy_off, sell_n)
    elif base == "r231":
        me = E.month_ends(idx)
        Cm = C.loc[me, STYLE]
        L = 12 if resc else 6
        r = Cm / Cm.shift(L) - 1
        ls = not resc
        T, sz = xs_target(C[STYLE], rd, lambda d: r.loc[d], 3, ls)
        T = T.reindex(columns=C.columns).fillna(0.0)
        note = "过去 %d 个月收益，%s" % (L, "多前 3 空后 3" if ls else "只做多前 3")
    elif base == "r232":
        me = E.month_ends(idx)
        spy = C["SPY"]
        L = 3 if resc else 1
        T = pd.DataFrame(np.nan, index=rd, columns=C.columns)
        on = 0
        for d in rd:
            i = list(me).index(d)
            d0 = me[i - L]
            ex = spy.loc[d] / spy.loc[d0] - 1 - ((1 + rf_d.loc[d0:d].iloc[1:]).prod() - 1)
            row = pd.Series(0.0, index=C.columns)
            if ex > 0:
                row[CTRY10] = 0.1; on += 1
            T.loc[d] = row
        extra["months_invested"] = on
        note = "SPY 过去 %d 个月超额收益 >0 时下月持 10 国等权篮子，否则持 RF" % L
    elif base == "r233":
        dv = E.load(CTRY, col="dividends")[CTRY].fillna(0.0)
        px = E.load(CTRY, col="close")[CTRY]
        dsum = dv.rolling(252, min_periods=200).sum()
        dy = dsum / px
        ls = not resc
        T, sz = xs_target(C, rd, lambda d: dy.loc[d].where(dsum.loc[d] > 0), 3, ls)
        note = "过去 252 个交易日现金分红合计 / 未复权收盘；%s" % ("多前 3 空后 3" if ls else "只做多前 3")
        extra["dy_last"] = {k: round(float(v), 4) for k, v in dy.iloc[-1].items()}
    elif base == "r234":
        assets = TP6 if resc else ["SPY"]
        me = E.month_ends(idx)
        T = pd.DataFrame(np.nan, index=rd, columns=C.columns)
        rfc = (1 + rf_d).cumprod()
        lst = list(me)
        for d in rd:
            i = lst.index(d)
            row = pd.Series(0.0, index=C.columns)
            for a in assets:
                def ex(L):
                    d0 = lst[i - L]
                    return C[a].loc[d] / C[a].loc[d0] - rfc.loc[d] / rfc.loc[d0]
                s1, s12 = np.sign(ex(1)), np.sign(ex(12))
                w = 1.0 if (s1 > 0 and s12 > 0) else (0.0 if (s1 <= 0 and s12 <= 0) else 0.5)
                row[a] = w / len(assets)
            T.loc[d] = row
        note = "快慢动量（1/12 个月超额收益符号）都正 1、分歧 0.5、都负 0；%s" % ("6 资产各 1/6" if resc else "只用 SPY")
    P = E.simulate(T, C, rf_d, ls)
    out = E.finish(P, Csp, NAME, VAR, ls, note, extra)
    print("entries", P["entries"], "rebalances", P["rebalances"])
    return out


if __name__ == "__main__":
    vs = sys.argv[1:] or list(NAMES)
    for v in vs:
        main(v)
