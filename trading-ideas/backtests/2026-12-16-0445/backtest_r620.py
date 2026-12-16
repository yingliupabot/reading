"""2026-12-16（claude，0445 PT）第二批：r620 锚定择时（Li & Yu 2012：X52 正、Xmax 负的扩展窗口预测回归）及预注册救援 r620b（二元仓位）。
规则见 PRE_REGISTER_r620.md。用法：python3 backtest_r620.py r620 [r620b]"""
import sys
import numpy as np, pandas as pd
import lib, etf_engine as E

NAMES = {"r620": "r620-spy-anchor-52wh-allhigh-timing", "r620b": "r620b-spy-anchor-timing-binary"}


def run(VAR):
    binary = VAR == "r620b"
    C = E.load(["SPY"], start="1995-01-01")
    px = E.load(["SPY"], start="1995-01-01", col="close")["SPY"].reindex(C.index)
    rf_d, _ = lib.rf_daily_series(C.index)
    me = E.month_ends(C.index)
    hi52 = px.rolling(252, min_periods=252).max()
    himax = px.cummax()
    X52 = (px / hi52).reindex(me); Xmax = (px / himax).reindex(me)
    # 每月（以月末日期为键）下月超额收益
    r = C["SPY"].pct_change(fill_method=None).fillna(0.0)
    mon = r.index.to_period("M")
    m_ret = (1 + r).groupby(mon).prod() - 1
    m_rf = (1 + rf_d.shift(1).fillna(0.0)).groupby(mon).prod() - 1
    m_ex = (m_ret - m_rf)
    per = me.to_period("M")
    ex_next = pd.Series(m_ex.reindex(per + 1).values, index=me)
    ex_this = pd.Series(m_ex.reindex(per).values, index=me)
    df = pd.DataFrame({"X52": X52.values, "Xmax": Xmax.values, "y": ex_next.values, "ex": ex_this.values}, index=me)
    T = pd.DataFrame(np.nan, index=C.index, columns=["SPY"])
    rec = {}
    for i, d in enumerate(me):
        if d < pd.Timestamp("2006-10-01") or d >= pd.Timestamp(E.END):
            continue
        tr = df.iloc[:i].dropna()          # 截至上月末、下月收益已知（即第 i 月之前）的样本
        tr = tr[tr.index >= pd.Timestamp("1996-01-01")]
        if len(tr) < 120 or not np.isfinite(df.X52.iloc[i]):
            continue
        Xm = np.column_stack([np.ones(len(tr)), tr.X52, tr.Xmax])
        b = np.linalg.lstsq(Xm, tr.y.values, rcond=None)[0]
        f = float(b @ [1, df.X52.iloc[i], df.Xmax.iloc[i]])
        v = float(df.ex.iloc[max(0, i - 59):i + 1].var())
        w = (1.0 if f > 0 else 0.0) if binary else float(np.clip(f / (3 * v), 0, 1.5))
        T.loc[d, "SPY"] = w
        rec[str(d.date())] = {"b": [round(x, 4) for x in b], "f": round(f, 5), "w": round(w, 3)}
    P = E.simulate(T, C, rf_d, long_short=False)
    # w>1 的部分 simulate 用 (1 − held) × rf 处理成负现金，即按 RF 融资
    if not binary:
        P["entries"] = P["rebalances"]
    ws = pd.Series({k: v["w"] for k, v in rec.items()})
    bs = np.array([v["b"] for v in rec.values()])
    out = E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                   "月末预测回归（下月超额 ~ X52 + Xmax，扩展窗口 1996 起）%s；w>1 部分按 RF 融资" %
                   ("，预测为正满仓 SPY、否则现金" if binary else "，仓位 = clip(预测/(3×60 月方差), 0, 1.5)"),
                   extra={"avg_weight": float(ws.mean()), "share_months_zero": float((ws == 0).mean()),
                          "share_months_levered": float((ws > 1).mean()),
                          "coef_X52_last": float(bs[-1][1]), "coef_Xmax_last": float(bs[-1][2]),
                          "share_coef_signs_as_paper": float(((bs[:, 1] > 0) & (bs[:, 2] < 0)).mean()),
                          "trade_count_rule": "二元版=进出场次数" if binary else "连续仓位=仓位有变动的调仓次数"})
    return out


if __name__ == "__main__":
    for v in (sys.argv[1:] or ["r620"]):
        run(v)
