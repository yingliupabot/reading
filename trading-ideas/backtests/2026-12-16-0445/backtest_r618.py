"""2026-12-16（claude，0445 PT）第一批：r618 Estrada 懒人国家动量（SSRN 5644131）及预注册救援 r618b（赢家减输家）。
规则见 PRE_REGISTER_r618.md。用法：python3 backtest_r618.py r618 [r618b]"""
import sys
import numpy as np, pandas as pd
import lib, etf_engine as E

NAMES = {"r618": "r618-lazy-man-country-momentum", "r618b": "r618b-lazy-man-country-momentum-wml"}
UNI = ["SPY", "EWA", "EWC", "EWG", "EWH", "EWJ", "EWS", "EWU"]
K = 4


def run(VAR):
    ls = VAR == "r618b"
    C = E.load(UNI)[UNI]
    rf_d, _ = lib.rf_daily_series(C.index)
    me = E.month_ends(C.index)
    reb = me[(me.month.isin([6, 12])) & (me >= pd.Timestamp("2006-06-01")) & (me < pd.Timestamp(E.END))]
    T = pd.DataFrame(np.nan, index=C.index, columns=UNI)
    picks = {}
    for d in reb:
        i = C.index.get_loc(d)
        r6 = C.iloc[i] / C.iloc[i - 126] - 1
        r6 = r6.dropna().sort_values(ascending=False)
        win, lose = list(r6.index[:K]), list(r6.index[-K:])
        row = pd.Series(0.0, index=UNI)
        row[win] = 1.0 / K
        if ls:
            row[lose] = -1.0 / K
        T.loc[d] = row
        picks[str(d.date())] = {"winners": win, "losers": lose}
    # 半年内漂移不再平衡：simulate 用 ffill 权重（等于每日再平衡到目标）。这里改成按持仓股数漂移：
    P = drift_sim(T, C, rf_d, ls)
    out = E.finish(P, C[["SPY"]], NAMES[VAR], VAR, ls,
                   "8 只（SPY+7 个发达国家 ETF）6 个月收益排序，6/12 月末调仓，前 4 等权%s，半年内漂移不再平衡" %
                   ("多、后 4 等权空" if ls else "多"),
                   extra={"picks": picks, "universe": UNI})
    return out


def drift_sim(T, C, rf_d, ls):
    """调仓日收盘按目标权重建仓，持有期内按价格漂移（每条腿相对期初本金 1）。"""
    idx = C.index
    R = C.pct_change(fill_method=None).fillna(0.0)
    reb = T.dropna(how="all").index
    gross = pd.Series(0.0, index=idx); turn = pd.Series(0.0, index=idx); short_on = pd.Series(0.0, index=idx)
    prev_w = pd.Series(0.0, index=C.columns)
    entries = 0
    for k, d in enumerate(reb):
        i0 = idx.get_loc(d)
        i1 = idx.get_loc(reb[k + 1]) if k + 1 < len(reb) else len(idx) - 1
        w = T.loc[d].fillna(0.0)
        turn.iloc[i0] += float((w - prev_w).abs().sum())
        if d >= pd.Timestamp(E.START) and d <= pd.Timestamp(E.END):
            entries += int(((np.sign(w) != np.sign(prev_w)) & (w != 0)).sum())
        seg = R.iloc[i0 + 1:i1 + 1]
        V = (1 + seg).cumprod() * w            # 每只持仓价值（空头为负值）
        Vp = pd.concat([w.to_frame().T, V]).values
        pnl = np.diff(Vp, axis=0).sum(axis=1)
        lv = np.clip(Vp[:-1], 0, None).sum(axis=1)
        if not ls:
            # 只做多、满仓：日收益 = 组合价值变化 / 前一日价值
            gross.iloc[i0 + 1:i1 + 1] = pnl / lv
        else:
            gross.iloc[i0 + 1:i1 + 1] = pnl
            short_on.iloc[i0 + 1:i1 + 1] = -np.clip(Vp[:-1], None, 0).sum(axis=1)
        end = Vp[-1]
        if ls:
            prev_w = pd.Series(end, index=C.columns)
        else:
            prev_w = pd.Series(end / end.sum(), index=C.columns)
    return dict(gross=gross, turn=turn, short_on=short_on, entries=entries,
                rebalances=int((turn.loc[E.START:E.END] > 1e-9).sum()))


if __name__ == "__main__":
    for v in (sys.argv[1:] or ["r618"]):
        run(v)
