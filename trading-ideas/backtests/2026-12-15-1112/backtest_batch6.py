"""2026-12-15 加挖轮第六批（claude）：r580–r587，规则见 PRE_REGISTER_batch6.md。
用法：python3 backtest_batch6.py [r580 r581 ...]（不给参数跑全部）。"""
import sys, os
import numpy as np, pandas as pd
import lib, batch2_engine as E

# ---------------- 比特币（UTC 日片段） ----------------
BSTART, BEND = "2014-01-02", "2026-11-30"


def run_utc(NAME, pos, r, turn, note, frac=1.0):
    """pos/r/turn：按 UTC 日索引。日收益 = pos×r − 0（成本在 finish 里按 turn 扣）；现金部分按 RF。
    UTC 日 D 的收益记到第一个 ≥ D+1 的 SPY 交易日。"""
    C = E.load(["SPY"])
    rf_d, _ = lib.rf_daily_series(C.index)
    spy_days = C.index[C.index >= pd.Timestamp("2013-06-01")]
    ends = pos.index + pd.Timedelta(days=1)
    k = np.searchsorted(spy_days.values, ends.values, side="left")
    ok = k < len(spy_days)
    g = pd.Series(spy_days[k[ok]], index=pos.index[ok])
    df = pd.DataFrame({"g": g, "growth": 1 + (pos * r).reindex(g.index), "turn": turn.reindex(g.index), "pos": pos.reindex(g.index)})
    agg = df.groupby("g").agg(growth=("growth", "prod"), turn=("turn", "sum"), pos=("pos", "mean"))
    agg = agg.reindex(C.index).fillna({"growth": 1.0, "turn": 0.0, "pos": 0.0})
    gross = agg.growth - 1 + rf_d * (1 - agg.pos * frac)   # 持有期那部分不计 RF（frac = 持有时长占 UTC 日比例）
    win = (C.index >= pd.Timestamp(BSTART)) & (C.index <= pd.Timestamp(BEND))
    sub = pos.loc[BSTART:BEND]
    legs = int(round(turn.loc[BSTART:BEND].sum()))
    P = dict(gross=gross, turn=agg.turn, short_on=pd.Series(0.0, C.index), legs=legs,
             entries=int((sub > 0).sum()), rebalances=legs, avg_gross=float(sub.mean()), avg_net=float(sub.mean()),
             avg_w={"BTC_days_held_share": round(float(sub.mean()), 3)})
    return E.finish(P, C, NAME, "BTC 按 UTC 日片段持有；UTC 日 D 的收益记到 D+1 起第一个 SPY 交易日；现金按 RF 计息；" + note,
                    BSTART, extra={"btc_source": "github ff137/bitstamp-btcusd-minute-data 分钟线（make_btc_intraday.py）"}, freq="D")


def btc_intraday():
    return pd.read_csv(os.path.join(lib.WORK, "btc_intraday_utc.csv"), parse_dates=["date"]).set_index("date")


def r580():
    b = btc_intraday()
    pos = (b.first30 > 0).astype(float)
    return run_utc("r580-btc-intraday-momentum-first-last-30m", pos, b.last30, 2 * pos,
                   "第一个半小时（00:00–00:30 UTC）收益 > 0 则持有最后半小时（23:30–24:00 UTC），否则现金；每次持有进出各算一次换手", frac=1 / 48)


def r581():
    b = btc_intraday()
    pos = (b.index.dayofweek == 0).astype(float)
    pos = pd.Series(pos, index=b.index)
    return run_utc("r581-btc-monday-effect", pos, b.day, 2 * pos,
                   "只在 UTC 周一持有 BTC（周日 24:00 买、周一 24:00 卖），其余现金")


# ---------------- 标普 500 成分股截面 ----------------
_PAN = {}


def panel():
    if not _PAN:
        import xs_engine as xe
        C, mem = xe.load_panel()
        p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "close", "volume", "dividends"])
        p = p[(p.date >= "2000-01-01") & (p.date <= C.index[-1]) & p.ticker.isin(C.columns)]
        V = p.pivot(index="date", columns="ticker", values="volume").reindex(index=C.index, columns=C.columns)
        CL = p.pivot(index="date", columns="ticker", values="close").reindex(index=C.index, columns=C.columns)
        DV = p.pivot(index="date", columns="ticker", values="dividends").reindex(index=C.index, columns=C.columns)
        _PAN.update(C=C, mem=mem, V=V.where(V > 0), CL=CL, DV=DV.fillna(0.0), xe=xe)
    return _PAN


def xs_run(NAME, pick, note, freq="M"):
    import common_run as cr
    P0 = panel(); C, xe = P0["C"], P0["xe"]
    idx = C.index
    if freq == "M":
        pos = cr.rebalance_positions(idx)
    else:
        allp = xe.period_end_positions(idx, "W")
        p_start = allp[idx[allp] < pd.Timestamp(cr.START)][-1]
        p_end = allp[idx[allp] >= pd.Timestamp(cr.END)][0]
        pos = allp[(allp >= p_start) & (allp <= p_end)]
    P = xe.run_portfolio(C, pos, pick, long_only=False)
    return cr.finish(C, P, NAME, NAME.split("-")[0], False, note)


def members(d):
    P0 = panel(); C = P0["C"]
    m = P0["xe"].members_at(P0["mem"], C.index[d - 1], C.columns)
    Cv = C.values; col = {t: i for i, t in enumerate(C.columns)}
    ci = np.array([col[t] for t in m])
    ok = np.isfinite(Cv[d - 1, ci]) & np.isfinite(Cv[d, ci])
    return [t for t, o in zip(m, ok) if o]


def deciles(s, q=10, high_long=True):
    s = s.dropna().rank(method="first")
    n = len(s); k = int(n / q)
    if k < 5:
        return None, None
    lo = list(s[s <= k].index); hi = list(s[s > n - k].index)
    return (hi, lo) if high_long else (lo, hi)


def r582():
    P0 = panel(); C = P0["C"]
    R = C.pct_change(fill_method=None)
    def pick(d):
        m = members(d)
        W = R.iloc[d - 20:d + 1][m]
        ok = W.notna().sum() >= 15
        sk = W.loc[:, ok].skew()
        return deciles(sk, high_long=False)
    return xs_run("r582-sp500-realized-skewness-weekly", pick,
                  "每周末用过去 21 个交易日日收益算偏度（≥15 个有效值），最低十分位多、最高十分位空，周调", freq="W")


def monthly_tables():
    P0 = panel()
    if "MR" not in P0:
        C, V = P0["C"], P0["V"]
        me = C.groupby(C.index.to_period("M")).tail(1)
        P0["MR"] = me.pct_change(fill_method=None)
        P0["MR"].index = P0["MR"].index.to_period("M")
        P0["MV"] = V.groupby(V.index.to_period("M")).sum(min_count=1)
        P0["MV"] = P0["MV"].where(P0["MV"] > 0)
    return P0["MR"], P0["MV"]


def r583():
    P0 = panel(); C = P0["C"]
    MR, MV = monthly_tables()
    w = np.arange(12, 0, -1, dtype=float)       # j=1 → 12 … j=12 → 1
    def pick(d):
        m = members(d)
        per = C.index[d].to_period("M")
        j = MR.index.get_loc(per)
        r = MR.iloc[j - 11:j + 1][m].values[::-1]     # j=1..12：本月（含调仓日所在月）往回
        v = MV.iloc[j - 11:j + 1][m].values[::-1]
        ok = np.isfinite(r) & np.isfinite(v)
        vbar = np.nanmean(np.where(ok, v, np.nan), axis=0)
        co = np.nansum(np.where(ok, w[:, None] * np.sign(r) * v, 0.0), axis=0) / (78.0 * vbar)
        co[ok.sum(axis=0) < 10] = np.nan
        return deciles(pd.Series(co, index=m), high_long=True)
    return xs_run("r583-sp500-continuing-overreaction", pick,
                  "CO = Σ_{j=1..12}(13−j)·sign(月收益)·月成交量 /(78·12 个月平均月成交量)，≥10 个有效月；最高十分位多、最低十分位空，月调")


def r584():
    P0 = panel(); C = P0["C"]
    MR, _ = monthly_tables()
    def pick(d):
        m = members(d)
        per = C.index[d].to_period("M")
        j = MR.index.get_loc(per)
        W = MR.iloc[j - 11:j][m]                  # t−11…t−1 相对调仓月；调仓月是 t（月末），12−1 = t−11..t−1
        cum = (1 + W).prod(min_count=11) - 1
        npos = (W > 0).sum()
        cum = cum.dropna()
        if len(cum) < 50:
            return None, None
        hi = cum.quantile(0.7); lo = cum.quantile(0.3)
        L = [t for t in cum.index if cum[t] >= hi and npos[t] >= 8]
        S = [t for t in cum.index if cum[t] <= lo and npos[t] <= 3]
        if len(L) < 5 or len(S) < 5:
            return None, None
        return L, S
    return xs_run("r584-sp500-consistent-momentum", pick,
                  "12−1 累计收益前 30% 且这 11 个月里 ≥8 个月为正做多，后 30% 且 ≤3 个月为正做空，两腿各 ≥5 只，等权月调")


def r585():
    P0 = panel(); C, mem = P0["C"], P0["mem"]
    def pick(d):
        dt = C.index[d - 1]
        m = set(members(d))
        add = mem[(mem.start > dt - pd.Timedelta(days=365)) & (mem.start <= dt) & (mem.start >= "2001-01-01")].ticker
        S = sorted(set(add) & m)
        if len(S) < 5:
            return None, None
        return ["SPY"], S
    return xs_run("r585-sp500-post-inclusion-short", pick,
                  "做空过去 12 个月内新纳入 S&P 500 的成分股（等权，≥5 只），多头为等名义 SPY，月调")


def r586():
    P0 = panel(); C, CL, DV = P0["C"], P0["CL"], P0["DV"]
    D12 = DV.rolling(252, min_periods=200).sum()
    def pick(d):
        m = members(d)
        y = (D12.iloc[d][m] / CL.iloc[d][m])
        y = y[(y > 0) & (y < 0.25)]
        return deciles(y, high_long=True)
    return xs_run("r586-sp500-dividend-yield-ls", pick,
                  "过去 252 个交易日现金股息合计/当日未复权收盘价，只在派息股里排序（剔除 >25% 异常值），最高十分位多、最低十分位空，月调")


# ---------------- 国家宏观动量 ----------------
def r587():
    import xs_engine as xe, common_run as cr
    MAP = {"EWA": "AU", "EWC": "CA", "EWG": "DE", "EWU": "GB", "EWJ": "JP", "EWY": "KR"}
    U = {}
    for tk, c in MAP.items():
        f = os.path.join(lib.WORK, "fred", "LRHUTTTT%sM156S.csv" % c)
        s = pd.read_csv(f, parse_dates=["date"]).set_index("date").iloc[:, 0]
        U[tk] = pd.to_numeric(s, errors="coerce").dropna()
    C = E.load(list(MAP) + ["SPY"])
    C = C.loc[C["SPY"].dropna().index]
    def pick(d):
        dt = C.index[d]
        last_ok = (dt.to_period("M") - 3).to_timestamp()
        sig = {}
        for tk, s in U.items():
            s2 = s[s.index <= last_ok]
            if len(s2) < 13 or not np.isfinite(C[tk].iloc[d]):
                continue
            cur_dt = s2.index[-1]
            prev = s.get(cur_dt - pd.DateOffset(months=12))
            if prev is None or not np.isfinite(prev):
                continue
            sig[tk] = -(s2.iloc[-1] - prev)
        if len(sig) < 6:
            return None, None
        r = pd.Series(sig).sort_values()
        return list(r.index[-2:]), list(r.index[:2])
    pos = cr.rebalance_positions(C.index)
    P = xe.run_portfolio(C, pos, pick, long_only=False)
    return cr.finish(C, P, "r587-country-unemployment-macro-momentum", "r587", False,
                     "6 只国家 ETF，信号 = −(失业率最新可用值 − 12 个月前)，发布滞后按 3 个月；最好 2 只多、最差 2 只空，等权月调；用的是修订后数据")


REG = {k: globals()[k] for k in ["r580", "r581", "r582", "r583", "r584", "r585", "r586", "r587"]}

if __name__ == "__main__":
    rows = []
    keys = sys.argv[1:] or list(REG)
    for k in keys:
        o = REG[k](); f, h = o["full"], o["holdout"]
        rows.append(dict(key=k, name=o["strategy"], tier=o["tier"], t=f["t_gate"], alpha=f["alpha_annual"], beta=f["beta"],
                         ho_alpha=h["alpha_annual"], ho_t=h["t_gate"], ho_sh=o["segments"]["holdout"]["sharpe"],
                         t10=o["cost_sensitivity"]["10bps"]["t_gate"], tier10=o["cost_sensitivity"]["10bps"]["tier"],
                         legs=o.get("leg_trades", o.get("stock_entries")), reason=o["reason"]))
        print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv("screen_summary_batch6%s.csv" % ("" if not sys.argv[1:] else "_" + "_".join(keys)), index=False)
    print(df.round(3).to_string())
