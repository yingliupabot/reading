"""2026-12-15 加挖轮第二批（claude）：BestFolio 策略库里本库没测过、规则写得出来的 13 条战术/静态配置（r543–r555）。
规则见 PRE_REGISTER_batch2.md（跑前冻结）。用法：python3 backtest_batch2.py [键 ...]。"""
import sys
import numpy as np, pandas as pd
import lib, batch2_engine as E

S0 = "2006-12-01"


def base(univ, start=S0, every=1, months=None):
    C = E.load(univ)
    rf_d, _ = lib.rf_daily_series(C.index)
    me_all = E.month_ends(C.index)
    me = E.rebalance_dates(C.index, start, months=months)
    return C, rf_d, me_all, me


def sma(C, t, d, n):
    i = C.index.get_loc(d)
    return C[t].iloc[i - n + 1:i + 1].mean()


def vol(C, ts, d, n):
    i = C.index.get_loc(d)
    return C[ts].iloc[i - n:i + 1].pct_change(fill_method=None).iloc[1:].std() * np.sqrt(252)


def mret(C, me_all, t, d, k):
    i = me_all.get_loc(d)
    return C.loc[d, t] / C.loc[me_all[i - k], t] - 1


def dret(C, t, d, n):
    i = C.index.get_loc(d)
    return C[t].iloc[i] / C[t].iloc[i - n] - 1


def avail(C, t, d, n):
    i = C.index.get_loc(d)
    return i - n >= 0 and C[t].iloc[i - n:i + 1].notna().all()


def run_rows(rows, C, rf_d, NAME, note, start=S0, extra=None, freq="M"):
    P = E.simulate_drift(E.to_trades(rows, C), C, rf_d, start)
    return E.finish(P, C, NAME, note, start, extra=extra, freq=freq)


def r543():
    U = ["SPY", "EFA", "EEM", "VNQ", "TLT", "IEF", "GLD"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        if C.loc[d, "SPY"] > sma(C, "SPY", d, 200):
            m = pd.Series({t: mret(C, me_all, t, d, 8) for t in U})
            pos = m[m > 0].sort_values(ascending=False).index[:4]
            if len(pos):
                iv = 1 / vol(C, list(pos), d, 63)
                w[pos] = iv / iv.sum()
                rows[d] = w; continue
        w["IEF"], w["GLD"] = 0.6, 0.4
        rows[d] = w
    return run_rows(rows, C, rf_d, "r543-bestfolio-composite-momentum",
                    "SPY>200 日均线时：7 资产 8 个月收益为正者取前 4、63 日逆波动加权；否则 60% IEF + 40% GLD；月调")


def r544():
    U = ["QQQ", "GLD", "TLT"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        q = [t for t in U if C.loc[d, t] > sma(C, t, d, 200)]
        w = pd.Series(0.0, index=U)
        if q:
            iv = 1 / vol(C, q, d, 60); w[q] = iv / iv.sum()
        rows[d] = w
    return run_rows(rows, C, rf_d, "r544-schwoerer-risk-parity-momentum",
                    "QQQ/GLD/TLT 收盘高于 200 日均线者入选，60 日逆波动加权；都不入选持现金；月调")


def r545():
    U = ["SPY", "GLD", "IEF"]
    start = "2011-11-01"
    C, rf_d, me_all, me = base(U, start=start)
    ratio = (C["GLD"] / C["IEF"]).loc[me_all].dropna()
    rows = {}
    for d in me:
        i = ratio.index.get_loc(d)
        ma = ratio.iloc[i - 83:i + 1].mean()
        w = pd.Series(0.0, index=U); w["SPY"] = 1 / 3
        if ratio.iloc[i] > ma:
            w["GLD"] = 1 / 3
        else:
            w["IEF"] = 1 / 3
        rows[d] = w
    return run_rows(rows, C, rf_d, "r545-gave-permanent-portfolio",
                    "1/3 SPY + 1/3 现金 + 1/3 GLD 或 IEF（GLD/IEF 月末比值高于其 84 个月均线持 GLD，否则 IEF）；月调；窗口自 2011-11 起",
                    start=start)


def r546():
    U = ["GLD", "IWN", "IEF"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        q = [t for t in U if C.loc[d, t] > sma(C, t, d, 200)]
        w = pd.Series(0.0, index=U)
        if q:
            iv = 1 / vol(C, q, d, 60); w[q] = iv / iv.sum()
        rows[d] = w
    return run_rows(rows, C, rf_d, "r546-schwoerer-rp-gold-small-value",
                    "GLD/IWN（代 VIOV 小盘价值）/IEF 高于 200 日均线者 60 日逆波动加权，都不入选持现金；月调")


def r547():
    RISK = ["VTI", "EFA", "VNQ", "GLD"]; SAFE = ["IEF", "TLT", "TIP", "AGG", "SHY"]
    U = RISK + SAFE
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        best = max(SAFE, key=lambda t: mret(C, me_all, t, d, 12))
        for t in RISK:
            if mret(C, me_all, t, d, 12) > 0:
                w[t] += 0.25
            else:
                w[best] += 0.25
        rows[d] = w
    return run_rows(rows, C, rf_d, "r547-gray-robust-asset-allocation",
                    "VTI/EFA/VNQ/GLD 各 25% 槽位（DBC 无数据删去），12 个月收益 ≤0 的槽位换成 IEF/TLT/TIP/AGG/SHY 中 12 个月收益最高者；月调")


def r548():
    U = ["SPY", "TLT", "GLD"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        for t in U:
            if mret(C, me_all, t, d, 12) > 0:
                w[t] = 0.25
        rows[d] = w
    return run_rows(rows, C, rf_d, "r548-butler-tactical-permanent",
                    "永久组合 SPY/TLT/GLD/现金各 25%，SPY/TLT/GLD 12 个月收益 ≤0 的那份转现金；月调")


def r549():
    U = ["SPY", "TLT", "HYG", "SHY"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        if C.loc[d, "SPY"] > sma(C, "SPY", d, 200):
            w["SPY"] = 1.0
        else:
            pool = [t for t in ["TLT", "HYG", "SHY"] if avail(C, t, d, 63)]
            w[max(pool, key=lambda t: dret(C, t, d, 63))] = 1.0
        rows[d] = w
    return run_rows(rows, C, rf_d, "r549-carter-cash-trigger",
                    "SPY>200 日均线持 SPY，否则持 TLT/HYG/SHY 中 63 日收益最高者（MUB 无数据删去，HYG 满 63 日后才入池）；月调")


def r550():
    U = ["SPY", "QQQ", "IWM", "MDY", "SHY", "TLT", "HYG"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        eq = max(["SPY", "QQQ", "IWM", "MDY", "SHY"], key=lambda t: dret(C, t, d, 63))
        if eq != "SHY":
            w[eq] = 0.6
        pool = [t for t in ["TLT", "HYG"] if avail(C, t, d, 63)]
        w[max(pool, key=lambda t: dret(C, t, d, 63))] += 0.4
        rows[d] = w
    return run_rows(rows, C, rf_d, "r550-carter-12pct-solution",
                    "60%：SPY/QQQ/IWM/MDY/SHY 63 日收益最高者（SHY 最高则这 60% 持现金）；40%：TLT/HYG 63 日收益较高者（HYG 满 63 日前只有 TLT）；月调")


def r551():
    U = ["XLP", "XLU", "XLV", "IEF", "GLD"]
    C, rf_d, me_all, me = base(U, months=(3, 6, 9, 12))
    rows = {d: pd.Series(0.2, index=U) for d in me}
    return run_rows(rows, C, rf_d, "r551-dong-cockroach-portfolio",
                    "XLP/XLU/XLV/IEF（代 GOVT）/GLD 各 20%，季末再平衡，其间漂移")


def r552():
    U = ["VTI", "IEF", "GLD"]
    C, rf_d, me_all, me = base(U, months=(12,))
    rows = {d: pd.Series([0.3, 0.6, 0.1], index=U) for d in me}
    return run_rows(rows, C, rf_d, "r552-gyroscopic-desert-portfolio",
                    "VTI 30% / IEF 60%（代 VGIT）/ GLD 10%，每年 12 月末再平衡，其间漂移")


def r553():
    U = ["SPY", "IEF", "GLD", "TLT", "VNQ"]
    C, rf_d, me_all, me = base(U)
    idx = C.index
    pairs = [("SPY", "IEF", 126, 252), ("GLD", "TLT", 252, 126), ("VNQ", "IEF", 126, 252)]
    state = {}
    rows = {}
    s0 = idx.get_loc(idx[idx >= pd.Timestamp(S0)][0]) - 1
    mem = np.asarray(lib.month_end_mask(idx))
    for i in range(s0, len(idx) - 1):
        d = idx[i]
        changed = False
        for risk, safe, nup, ndn in pairs:
            c = C[risk].iloc[i]
            hi = C[risk].iloc[i - nup:i].max(); lo = C[risk].iloc[i - ndn:i].min()
            st = state.get(risk)
            if st is None:
                st = c > C[risk].iloc[i - 200:i + 1].mean()   # 起始状态：200 日均线上方为风险腿（事先定）
            elif c > hi:
                st = True
            elif c < lo:
                st = False
            if state.get(risk) is None or st != state[risk]:
                changed = True
            state[risk] = st
        if changed or mem[i]:
            w = pd.Series(0.0, index=U)
            for risk, safe, _, _ in pairs:
                w[risk if state[risk] else safe] += 1 / 3
            rows[d] = w
    return run_rows(rows, C, rf_d, "r553-stoken-aca-channels",
                    "三对各 1/3：SPY/IEF、VNQ/IEF 风险腿收盘破前 126 日最高转进攻、破前 252 日最低转防守；GLD/TLT 反过来（破 252 日高进、破 126 日低退）；其间保持；日频检查，切换日与每月末再平衡",
                    freq="D")


def r554():
    U = ["SPY", "EFA", "TLT", "GLD"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        w["SPY"] += 0.12; w["EFA"] += 0.08; w["TLT"] += 0.2; w["GLD"] += 0.2
        rs, re = mret(C, me_all, "SPY", d, 12), mret(C, me_all, "EFA", d, 12)
        if rs > 0:
            w["SPY" if rs >= re else "EFA"] += 0.4
        rows[d] = w
    return run_rows(rows, C, rf_d, "r554-lequeux-permanent-portfolio",
                    "固定 60%：20% VT（按 60/40 SPY/EFA 代）+20% TLT+20% GLD；动态 40%：SPY 12 月 ROC>0 且 ≥EFA 持 SPY，>0 但 <EFA 持 EFA，≤0 持现金；月调")


def r555():
    U = ["VTI", "EFA", "AGG"]
    C, rf_d, me_all, me = base(U)
    rows = {}
    for d in me:
        w = pd.Series(0.0, index=U)
        for t in U:
            if C.loc[d, t] > sma(C, t, d, 200):
                w[t] = 1 / 3
        rows[d] = w
    return run_rows(rows, C, rf_d, "r555-three-asset-trend-vti-veu-agg",
                    "VTI/EFA（代 VEU）/AGG 各 1/3，月末收盘不高于 200 日均线的那份持现金；月调")


REG = {k: globals()[k] for k in ["r543", "r544", "r545", "r546", "r547", "r548", "r549", "r550", "r551", "r552",
                                  "r553", "r554", "r555"]}


def main(keys):
    rows = []
    for k in keys:
        out = REG[k]()
        f, h, sg = out["full"], out["holdout"], out["segments"]
        rows.append(dict(key=k, name=out["strategy"], tier=out["tier"], t=f["t_gate"], alpha=f["alpha_annual"],
                         beta=f["beta"], ho_alpha=h["alpha_annual"], ho_t=h["t_gate"], ho_sharpe=sg["holdout"]["sharpe"],
                         t10=out["cost_sensitivity"]["10bps"]["t_gate"], tier10=out["cost_sensitivity"]["10bps"]["tier"],
                         legs=out["leg_trades"], reason=out["reason"]))
    df = pd.DataFrame(rows)
    df.to_csv("screen_summary_batch2%s.csv" % ("" if len(keys) == len(REG) else "_" + "_".join(keys)), index=False)
    print(df.drop(columns=["name", "reason"]).round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:] or list(REG))
