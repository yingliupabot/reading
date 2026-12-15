"""2026-12-15（claude，0445 PT）第一批：r505（GLD Forecast-to-Fill 趋势区制）、r506（行业 ETF 动量 + 择时空头），及预注册救援 b 版。
规则见同目录 PRE_REGISTER_r505.md / PRE_REGISTER_r506.md。
用法：python3 backtest_r505_r506.py r505 [r505b r506 r506b]；不带参数跑两个主版本。"""
import sys
import numpy as np, pandas as pd
import lib, etf_engine as E

NAMES = {"r505": "r505-gld-forecast-to-fill-trend", "r505b": "r505b-gld-forecast-to-fill-trend-fullsize",
         "r506": "r506-sector-momentum-selective-short", "r506b": "r506b-sector-momentum-top4-selective-short"}


def r505(VAR):
    rescue = VAR.endswith("b")
    C = E.load(["GLD"])
    rf_d, _ = lib.rf_daily_series(C.index)
    hi = E.load(["GLD"], col="high")["GLD"].reindex(C.index)
    lo = E.load(["GLD"], col="low")["GLD"].reindex(C.index)
    cl = E.load(["GLD"], col="close")["GLD"].reindex(C.index)
    px = C["GLD"]
    ok = px.notna()
    px, hi, lo, cl = px[ok], hi[ok], lo[ok], cl[ok]
    L = np.log(px)
    ema = L.ewm(span=20, adjust=False).mean()
    slope = ema.diff()
    z = ((slope - slope.rolling(252).mean()) / slope.rolling(252).std()).clip(-3, 3)
    p_trend = (z + 3) / 6
    m = (px > px.shift(50)).astype(float)
    p_bull = 0.6 * p_trend + 0.4 * m
    tr = pd.concat([hi - lo, (hi - cl.shift(1)).abs(), (lo - cl.shift(1)).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    sig20 = px.pct_change(fill_method=None).rolling(20).std() * np.sqrt(252)

    idx = px.index
    w_sig = pd.Series(0.0, index=idx)      # 信号日收盘定的目标仓位（次日收盘成交）
    pos, w, entry_px, entry_atr, peak, held_days = False, 0.0, np.nan, np.nan, np.nan, 0
    start_i = idx.get_loc(idx[idx >= pd.Timestamp("2006-06-01")][0])
    exits = {"hard_stop": 0, "trail_stop": 0, "timeout": 0, "regime": 0}
    pending_entry = None
    for i in range(start_i, len(idx) - 1):
        d = idx[i]
        if pending_entry is not None:          # 昨天的信号今天收盘成交
            pos, w, entry_atr = True, pending_entry[0], pending_entry[1]
            entry_px, peak, held_days = px.iloc[i], px.iloc[i], 0
            pending_entry = None
        elif pos:
            held_days += 1
            peak = max(peak, px.iloc[i])
            reason = None
            if px.iloc[i] <= entry_px - 2 * entry_atr * px.iloc[i] / cl.iloc[i]:
                reason = "hard_stop"
            elif px.iloc[i] <= peak - 1.5 * atr.iloc[i] * px.iloc[i] / cl.iloc[i]:
                reason = "trail_stop"
            elif (not rescue) and held_days >= 30:
                reason = "timeout"
            elif p_bull.iloc[i] < 0.5:
                reason = "regime"
            if reason:
                exits[reason] += 1
                pos, w = False, 0.0
                w_sig.iloc[i] = 0.0
                continue
        if pos:
            w_sig.iloc[i] = w
            continue
        if p_bull.iloc[i] >= 0.52 and slope.iloc[i] > 0 and np.isfinite(sig20.iloc[i]) and np.isfinite(atr.iloc[i]):
            size = 1.0 if rescue else float(min(1.0, 0.15 / sig20.iloc[i]))
            pending_entry = (size, atr.iloc[i])
            w_sig.iloc[i] = size
        else:
            w_sig.iloc[i] = 0.0
    # 信号日 i 的目标在 i+1 收盘成交：目标权重序列整体后移一天
    T = w_sig.shift(1).fillna(0.0).to_frame("GLD")
    P = E.simulate(T, C.loc[idx], rf_d.loc[idx], long_short=False)
    gld_bh = px.pct_change(fill_method=None).loc[E.START:E.END]
    avg_w = float(T["GLD"].loc[E.START:E.END].mean())
    extra = {"exit_reasons": exits, "avg_weight": avg_w,
             "share_days_invested": float((T["GLD"].loc[E.START:E.END] > 0).mean()),
             "gld_buy_hold": {"annualized": float((1 + gld_bh).prod() ** (252 / len(gld_bh)) - 1),
                              "sharpe": float(gld_bh.mean() / gld_bh.std() * np.sqrt(252)),
                              "max_drawdown": lib.max_dd(gld_bh.values)}}
    note = ("EMA(span20) 对数价斜率按 252 日滚动均值/标准差标准化、截断 ±3 → p_trend；p_bull=0.6p_trend+0.4·1{P>P[-50]}；"
            "p_bull≥0.52 且斜率>0 进多；2×ATR14 硬止损、1.5×ATR14 跟踪止损、%sp_bull<0.5 出；仓位 %s；T+1 收盘成交"
            % ("" if rescue else "30 日超时、", "满仓 1.0" if rescue else "min(1, 15%/20 日实现波动)"))
    return E.finish(P, C.loc[idx, ["SPY"]], NAMES[VAR], VAR, False, note, extra=extra, freq="D")


SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


def r506(VAR):
    ntop = 4 if VAR.endswith("b") else 5
    C = E.load(SECT)
    rf_d, _ = lib.rf_daily_series(C.index)
    allme = E.month_ends(C.index)
    me = E.rebalance_dates(C.index)
    Cm = C.loc[allme, SECT]
    rm = Cm.pct_change(fill_method=None)
    ew = (1 + rm.mean(axis=1).fillna(0.0)).cumprod()
    sma12 = ew.rolling(12).mean()
    rows, short_flags = {}, []
    for d in me:
        i = Cm.index.get_loc(d)
        mom = (Cm.iloc[i] / Cm.iloc[i - 12] - 1).sort_values(ascending=False)
        w = pd.Series(0.0, index=SECT)
        w[mom.index[:ntop]] = 1.0 / ntop
        short_on = bool(ew.loc[d] < sma12.loc[d])
        short_flags.append(short_on)
        if short_on:
            w[mom.index[-1]] = -0.25
        rows[d] = w
    out = {}
    for d, row in rows.items():
        k = C.index.get_loc(d)
        out[C.index[k + 1]] = row
    T = pd.DataFrame(out).T.sort_index().reindex(columns=C.columns).fillna(0.0)
    P = E.simulate(T, C, rf_d, long_short=True)      # 不给现金/空头所得计息；评估时按非 self-financing 扣 RF
    note = ("9 只 SPDR 行业 ETF 12 个月动量；多前 %d 名等权、合计 100%%；9 只等权指数低于 12 月均线时空最后 1 名 25%%；"
            "空头所得不计息、借券 GC 0.5%%/年；月末定信号、次日收盘成交；策略侧扣 RF（多头占用本金）" % ntop)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False, note,
                    prefix="多头满仓占用本金、策略侧扣 RF（非 self-financing），择时空头腿借券费 GC 0.5%/年逐日计提、空头所得不计息", extra={"share_months_short_on": float(np.mean(short_flags)),
                           "short_switches": int(np.sum(np.diff(np.array(short_flags, int)) != 0))}, freq="M")


if __name__ == "__main__":
    args = sys.argv[1:] or ["r505", "r506"]
    for a in args:
        (r505 if a.startswith("r505") else r506)(a)
