"""2026-12-15 加挖轮第三批（claude）：BestFolio 库里剩下规则写得全的 12 条（r556–r567），含合成 3 倍 QQQ 与
S&P 500 时点成分股动量袖。规则见 PRE_REGISTER_batch3.md（跑前冻结）。用法：python3 backtest_batch3.py [键 ...]。"""
import sys, os
import numpy as np, pandas as pd
import lib, batch2_engine as E
from backtest_batch2 import base, sma, vol, mret, run_rows, S0

TQQQ_FEE = 0.009   # 合成 3 倍 QQQ 年费（事先定）


def r556():
    U = ["SPY", "TLT", "HYG", "IEF"]
    start = "2008-04-01"
    C, rf_d, me_all, me = base(U, start=start)
    ratio = (C["HYG"] / C["IEF"]).loc[me_all].dropna()
    rows = {}
    for d in me:
        i = ratio.index.get_loc(d)
        g = ratio.iloc[i] > ratio.iloc[i - 11:i + 1].mean()
        t = C.loc[d, "SPY"] > sma(C, "SPY", d, 200)
        w = pd.Series(0.0, index=U)
        n = int(g) + int(t)
        w["SPY"], w["TLT"] = n / 2, 1 - n / 2
        rows[d] = w
    return run_rows(rows, C, rf_d, "r556-philosophical-economics-growth-trend-timing",
                    "增长信号 HYG/IEF 月末比值 > 其 12 个月均值、趋势信号 SPY > 200 日均线；两个都好 100% SPY，一好一坏 50/50 SPY/TLT，都坏 100% TLT；月调；窗口自 2008-04 起",
                    start=start)


def r557():
    U = ["SPY", "TLT"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        s, t = mret(C, me_all, "SPY", d, 3), mret(C, me_all, "TLT", d, 3)
        w["SPY" if s >= t else "TLT"] = 1.0
        rows[d] = w
    return run_rows(rows, C, rf_d, "r557-glenn-paired-switching-3m",
                    "SPY 与 TLT 比过去 3 个月（月末到月末）总收益，高者满仓，平局归 SPY；月调")


def r558():
    U = ["SPY", "TLT", "GLD"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        iv = 1 / vol(C, U, d, 63)
        b = iv / iv.sum()
        tr = pd.Series({t: float(np.clip((C.loc[d, t] / sma(C, t, d, 200) - 1) / 0.05, -1, 1)) for t in U})
        rows[d] = b * (0.5 + 0.5 * tr)
    return run_rows(rows, C, rf_d, "r558-beyondpassive-rp3-trend-tilted-core",
                    "SPY/TLT/GLD 63 日逆波动加权，各乘 (0.5+0.5×趋势)，趋势 = clip((价/200 日均线−1)/5%, −1, 1)（原文没给参数，事先定）；余额持现金；月调")


def add_tqqq(C, rf_d):
    q = C["QQQ"].pct_change(fill_method=None).fillna(0.0)
    r = 3 * q - 2 * rf_d.shift(1).fillna(0.0) - TQQQ_FEE / 252
    C = C.copy()
    C["TQQQ_SYN"] = (1 + r).cumprod()
    return C


def r559():
    U = ["SPY", "QQQ", "TLT"]
    C, rf_d, me_all, me = base(U)
    C = add_tqqq(C, rf_d)
    idx = C.index
    s200 = C["SPY"].rolling(200).mean(); q200 = C["QQQ"].rolling(200).mean()
    mem = np.asarray(lib.month_end_mask(idx))
    s0 = idx.get_loc(idx[idx >= pd.Timestamp(S0)][0]) - 1
    on = None; rows = {}
    for i in range(s0, len(idx) - 1):
        sp, qq = C["SPY"].iloc[i], C["QQQ"].iloc[i]
        up = sp > 1.04 * s200.iloc[i] and qq >= 0.97 * q200.iloc[i]
        dn = sp < 0.97 * s200.iloc[i] or qq < 0.97 * q200.iloc[i]
        prev = on
        if on is None:
            on = bool(up)
        elif up:
            on = True
        elif dn:
            on = False
        if on != prev or mem[i]:
            w = pd.Series(0.0, index=["TQQQ_SYN", "TLT"])
            if on:
                w["TQQQ_SYN"], w["TLT"] = 0.6, 0.4
            else:
                w["TLT"] = 1.0
            rows[idx[i]] = w
    return run_rows(rows, C, rf_d, "r559-hbctia-tqqq-tlt-dual-gate",
                    "合成 TQQQ（3×QQQ 日收益 − 2×RF − 0.9%/年）；SPY 收盘 > 200 日均线×1.04 且 QQQ ≥ 200 日均线×0.97 转进攻 60% TQQQ/40% TLT；SPY 或 QQQ 低于各自 200 日均线 3% 以上转 100% TLT；中间保持；日频检查，切换日与月末再平衡",
                    freq="D")


def r560():
    U = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        sc = pd.Series({t: np.mean([mret(C, me_all, t, d, k) for k in (1, 3, 6, 12)]) for t in U})
        top = sc.sort_values(ascending=False).index[:3]
        i = me_all.get_loc(d)
        w = pd.Series(0.0, index=U)
        for t in top:
            if C.loc[d, t] > C.loc[me_all[i - 9:i + 1], t].mean():
                w[t] = 1 / 3
        rows[d] = w
    return run_rows(rows, C, rf_d, "r560-faber-qtaa-sectors-top3-sma",
                    "9 只 SPDR 行业按 1/3/6/12 个月收益平均分取前 3，各 1/3；月末收盘低于 10 个月均线的那份持现金；月调")


# ---------- S&P 500 时点成分股动量袖 ----------
_MOM = {}


def mom_sleeve():
    if "s" in _MOM:
        return _MOM["s"]
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "adj_close"])
    p = p[p.date >= "2004-06-01"]
    C = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    spy_days = C["SPY"].dropna().index
    C = C.loc[spy_days].loc[:"2026-12-10"]
    mem = pd.read_parquet(os.path.join(os.path.dirname(lib.PRICES), "membership_intervals.parquet"))
    idx = C.index
    me_all = E.month_ends(idx)
    first = me_all[me_all < pd.Timestamp(S0)][-1]
    rb = [d for d in me_all if d >= pd.Timestamp("2006-09-01") and d.month in (3, 9) and d <= pd.Timestamp("2026-11-30")]
    rb = [first] + [d for d in rb if d > first]
    R = C.pct_change(fill_method=None)
    rows = {}
    for d in rb:
        i = idx.get_loc(d)
        live = mem[(mem.start <= d) & (mem.end.isna() | (mem.end > d))].ticker
        live = [t for t in live if t in C.columns]
        win = C[live].iloc[i - 252:i + 1]
        ok = win.notna().all()
        live = [t for t in live if ok[t]]
        ret = C[live].iloc[i - 21] / C[live].iloc[i - 252] - 1
        sd = R[live].iloc[i - 251:i + 1].std()
        score = (ret / sd).dropna()
        top = score.sort_values(ascending=False).index[:100]
        rows[d] = pd.Series(1 / len(top), index=top)
    trades = E.to_trades(rows, C)
    rf_d, _ = lib.rf_daily_series(C.index)
    P = E.simulate_drift(trades, C, rf_d, S0)
    _MOM["s"] = (C, rf_d, rows, P)
    return _MOM["s"]


def r561():
    C, rf_d, rows, P = mom_sleeve()
    return E.finish(P, C, "r561-sp500-momentum-top100-sleeve",
                    "S&P 500 当时成分股，3 月末、9 月末按 12-1 个月收益 ÷ 过去 252 日日收益标准差打分，取前 100 等权（SPMO 的无市值代理，事先定），其间漂移；退市股停牌后按 0 收益挂到下次调仓",
                    S0, extra={"sleeve_rebalances": len(rows)})


def r562():
    C, rf_d, rows, P = mom_sleeve()
    nav = (1 + P["gross"]).cumprod()
    B, rf2, me_all, me = base(["IEF"])
    B = B.copy(); B["MOM_SLEEVE"] = nav.reindex(B.index).ffill()
    rr = {}
    for d in me:
        i = me_all.get_loc(d)
        on = B.loc[d, "MOM_SLEEVE"] > B.loc[me_all[i - 9:i + 1], "MOM_SLEEVE"].mean()
        w = pd.Series(0.0, index=["MOM_SLEEVE", "IEF"])
        w["MOM_SLEEVE" if on else "IEF"] = 1.0
        rr[d] = w
    Q = E.simulate_drift(E.to_trades(rr, B), B, rf2, S0)
    # 袖内换手与腿数：只在持有袖子的日子计入
    held = pd.Series(0.0, index=B.index)
    cur = 0.0
    tds = sorted(E.to_trades(rr, B).items())
    k = 0
    for j, d in enumerate(B.index):
        held.iloc[j] = cur
        while k < len(tds) and tds[k][0] == d:
            cur = float(tds[k][1]["MOM_SLEEVE"]); k += 1
    inner = P["turn"].reindex(B.index).fillna(0.0) * held
    Q["turn"] = Q["turn"] + inner
    win = (B.index >= pd.Timestamp(S0)) & (B.index <= pd.Timestamp(E.END))
    sleeve_rb = [d for d in E.to_trades(rows, C)]
    inner_legs = sum(int(round(P["legs"] / max(len(sleeve_rb), 1))) for d in sleeve_rb if held.get(d, 0) > 0)
    Q["legs"] = Q["legs"] + inner_legs
    return E.finish(Q, B, "r562-bestfolio-century-momentum",
                    "动量袖（同 r561）月末净值高于其 10 个月均线持袖子，否则 100% IEF；月调；袖内调仓换手只在持有时计成本，腿数按袖内平均每次调仓腿数 × 持有时的调仓次数加总",
                    S0)


def static(NAME, W, note, months=(12,)):
    U = list(W)
    C, rf_d, me_all, me = base(U, months=months)
    rows = {d: pd.Series(W) for d in me}
    return run_rows(rows, C, rf_d, NAME, note)


def r563():
    return static("r563-dalio-all-weather", {"SPY": .30, "TLT": .40, "IEF": .15, "GLD": .075},
                  "SPY 30 / TLT 40 / IEF 15（代 IEI）/ GLD 7.5；DBC 7.5% 无数据改持现金；每年 12 月末再平衡，其间漂移")


def r564():
    return static("r564-swensen-yale-endowment", {"VTI": .30, "EFA": .15, "VWO": .05, "IEF": .15, "TIP": .15, "VNQ": .20},
                  "VTI 30 / EFA 15（代 VEA）/ VWO 5 / IEF 15（代 IEI）/ TIP 15 / VNQ 20；每年 12 月末再平衡")


def r565():
    return static("r565-schultheis-coffeehouse", {"AGG": .40, "SPY": .10, "IWD": .10, "IJR": .10, "IWN": .10, "EFA": .10, "VNQ": .10},
                  "AGG 40，SPY/IWD（代 IVE）/IJR/IWN（代 IJS）/EFA/VNQ 各 10；每年 12 月末再平衡")


def r566():
    return static("r566-ferri-core-four", {"VTI": .48, "EFA": .24, "AGG": .20, "VNQ": .08},
                  "VTI 48 / EFA 24（代 VXUS）/ AGG 20（代 BND）/ VNQ 8；每年 12 月末再平衡")


def r567():
    return static("r567-bernstein-no-brainer", {"SPY": .25, "IWM": .25, "EFA": .25, "AGG": .25},
                  "SPY（代 VOO）/ IWM（代 VB）/ EFA（代 VEA）/ AGG（代 BND）各 25；每年 12 月末再平衡")


REG = {k: globals()[k] for k in ["r556", "r557", "r558", "r559", "r560", "r561", "r562", "r563", "r564", "r565", "r566", "r567"]}


def main(keys):
    rows = []
    for k in keys:
        out = REG[k]()
        f, h, sg = out["full"], out["holdout"], out["segments"]
        rows.append(dict(key=k, tier=out["tier"], t=f["t_gate"], alpha=f["alpha_annual"], beta=f["beta"],
                         ho_alpha=h["alpha_annual"], ho_t=h["t_gate"], ho_sharpe=sg["holdout"]["sharpe"],
                         t10=out["cost_sensitivity"]["10bps"]["t_gate"], legs=out["leg_trades"]))
    df = pd.DataFrame(rows)
    df.to_csv("screen_summary_batch3%s.csv" % ("" if len(keys) == len(REG) else "_" + "_".join(keys)), index=False)
    print(df.round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:] or list(REG))
