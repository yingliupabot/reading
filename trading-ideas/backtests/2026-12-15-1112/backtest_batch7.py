"""2026-12-15 加挖轮第七批（claude）：r588–r591，规则见 PRE_REGISTER_batch7.md。用法：python3 backtest_batch7.py [r588 ...]"""
import sys, os
import numpy as np, pandas as pd
import lib, batch2_engine as E
import backtest_batch6 as B6

BSTART, BEND = B6.BSTART, B6.BEND


def fomc():
    return pd.to_datetime([x for x in open(os.path.join(lib.HERE, "fomc_dates.txt")).read().split() if x[:2] == "20"])


def btc_spy_interval(C):
    """BTC 21:00 UTC 收盘，日历日复利汇总到 SPY 交易日区间（与第五批同口径）。"""
    b = B6.pd.read_csv(os.path.join(lib.WORK, "btc_daily_bitstamp_2059utc.csv"), parse_dates=["date"]).set_index("date").close
    b = b.asfreq("D").ffill(); r = b.pct_change().fillna(0.0)
    spy_days = C.index[C.index >= pd.Timestamp("2013-06-01")]
    k = np.searchsorted(spy_days.values, r.index.values, side="left"); ok = k < len(spy_days)
    g = pd.Series(spy_days[k[ok]], index=r.index[ok])
    return (1 + r.reindex(g.index)).groupby(g.values).prod().reindex(C.index).fillna(1.0) - 1


def finish_spyday(NAME, C, w, rbtc, frac_held, turn, note, extra=None):
    rf_d, _ = lib.rf_daily_series(C.index)
    gross = w * rbtc + rf_d * (1 - frac_held)
    win = (C.index >= pd.Timestamp(BSTART)) & (C.index <= pd.Timestamp(BEND))
    legs = int(round(turn[win].sum()))
    P = dict(gross=gross, turn=turn, short_on=pd.Series(0.0, C.index), legs=legs,
             entries=int((w[win] > 0).sum()), rebalances=legs, avg_gross=float(frac_held[win].mean()),
             avg_net=float(frac_held[win].mean()), avg_w={"BTC": round(float(frac_held[win].mean()), 3)})
    ex = {"btc_source": "github ff137/bitstamp-btcusd-minute-data"}
    ex.update(extra or {})
    return E.finish(P, C, NAME, note, BSTART, extra=ex, freq="D")


def r588():
    C = E.load(["SPY"])
    ev = pd.read_csv(os.path.join(lib.WORK, "btc_prefomc_24h.csv"), parse_dates=["date"])
    w = pd.Series(0.0, C.index); r = pd.Series(0.0, C.index)
    for d, x in zip(ev.date, ev.ret):
        if d in C.index:
            w[d] = 1.0; r[d] = x
    return finish_spyday("r588-btc-pre-fomc-24h", C, w, r, w * 1.0, 2 * w,
                         "FOMC 决议日 14:00 美东前 24 小时到前 5 分钟持有 BTC（Bitstamp 分钟线），其余现金；收益记到决议日")


def r589():
    C = E.load(["SPY"])
    td = C.index; meet = fomc()
    m_idx = np.array([td.searchsorted(m) for m in meet]); pos = np.arange(len(td))
    k = np.searchsorted(m_idx - 1, pos, side="right") - 1
    t = np.where(k >= 0, pos - m_idx[np.clip(k, 0, None)], 10 ** 6)
    week = np.where((t >= -1) & (t <= 33), (t + 1) // 5, -1)
    w = pd.Series(((week >= 0) & (week % 2 == 0)).astype(float), index=td)
    rb = btc_spy_interval(C)
    turn = w.diff().abs().fillna(0.0)
    return finish_spyday("r589-btc-fomc-cycle-even-weeks", C, w, rb, w, turn,
                         "FOMC 周期偶数周（同 r67 定义，SPY 交易日计）的 SPY 交易日区间持有 BTC（21:00 UTC 收盘，区间内日历日复利），其余现金")


def r590():
    P0 = B6.panel(); C, mem = P0["C"], P0["mem"]
    Cv = C.values; col = {t: i for i, t in enumerate(C.columns)}
    def pick(d):
        dt = C.index[d - 1]
        dl = mem[(mem.end > dt - pd.Timedelta(days=365)) & (mem.end <= dt)].ticker
        cur = set(P0["xe"].members_at(mem, dt, C.columns))
        L = [x for x in sorted(set(dl)) if x in col and x not in cur and np.isfinite(Cv[d - 1, col[x]]) and np.isfinite(Cv[d, col[x]])]
        if len(L) < 5:
            return None, None
        return L, ["SPY"]
    return B6.xs_run("r590-sp500-deletion-rebound-long", pick,
                     "做多过去 12 个月内被剔除出 S&P 500、调仓日仍有价格的股票（等权，≥5 只），空头为等名义 SPY，月调")


def r591():
    C = E.load(["SPY", "SHY"])
    C = C.loc[C["SPY"].dropna().index]
    rf_d, _ = lib.rf_daily_series(C.index)
    h = pd.read_csv(os.path.join(lib.WORK, "fred", "HOUST.csv"), parse_dates=["date"]).set_index("date").iloc[:, 0]
    h = pd.to_numeric(h, errors="coerce").dropna()
    rows = {}
    for d in E.rebalance_dates(C.index, "2006-12-01"):
        lastobs = (d.to_period("M") - 1).to_timestamp()
        s = h[h.index <= lastobs]
        prev = h.get(s.index[-1] - pd.DateOffset(months=12))
        on = prev is not None and s.iloc[-1] > prev
        rows[d] = pd.Series({"SPY": 1.0 if on else 0.0, "SHY": 0.0 if on else 1.0})
    P = E.simulate_drift(E.to_trades(rows, C), C, rf_d, "2006-12-01")
    return E.finish(P, C, "r591-spy-housing-starts-timing", "月末 HOUST 最新可用值（观测月 ≤ 当月−1）高于 12 个月前则下一交易日起持 SPY，否则持 SHY；修订后数据",
                    "2006-12-01", extra={"data_source": "FRED HOUST via GitHub eitank123/InverterModel"})


REG = {k: globals()[k] for k in ["r588", "r589", "r590", "r591"]}
if __name__ == "__main__":
    rows = []
    keys = sys.argv[1:] or list(REG)
    for k in keys:
        o = REG[k](); f, h = o["full"], o["holdout"]
        rows.append(dict(key=k, name=o["strategy"], tier=o["tier"], t=f["t_gate"], alpha=f["alpha_annual"], beta=f["beta"],
                         ho_alpha=h["alpha_annual"], ho_t=h["t_gate"], ho_sh=o["segments"]["holdout"]["sharpe"],
                         t10=o["cost_sensitivity"]["10bps"]["t_gate"], legs=o.get("leg_trades", o.get("stock_entries")), reason=o["reason"]))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv("screen_summary_batch7%s.csv" % ("" if not sys.argv[1:] else "_" + "_".join(keys)), index=False)
