"""2026-12-13（claude，0445 PT）r347–r350 及预注册救援 b 版。规则见同目录 PRE_REGISTER_r34x.md / r350.md。
全部是月末定信号、下一交易日收盘按目标权重调仓的只做多 ETF 组合，月收益评估（70/30）。
用法：python3 backtest_r347_r350.py r347 [r347b ...]；不带参数跑全部主版本。"""
import os, sys
import numpy as np, pandas as pd
import lib, etf_engine as E

NAMES = {
    "r347": "r347-lethargic-asset-allocation", "r347b": "r347b-lethargic-asset-allocation-g4",
    "r348": "r348-vaa-g4", "r348b": "r348b-vaa-g4-top2",
    "r349": "r349-protective-asset-allocation", "r349b": "r349b-protective-asset-allocation-pf1",
    "r350": "r350-composite-dual-momentum", "r350b": "r350b-composite-dual-momentum-avg",
}
STARTS = {"r347": "2006-12-01", "r348": "2006-12-01", "r349": "2008-05-01", "r350": "2008-06-01"}
UNRATE = os.path.join(lib.WORK, "UNRATE.csv")


def next_day_targets(rows_by_me, idx):
    """月末 d 算出的目标权重挪到下一交易日（收盘成交）。"""
    out = {}
    for d, row in rows_by_me.items():
        i = idx.get_loc(d)
        if i + 1 < len(idx):
            out[idx[i + 1]] = row
    return pd.DataFrame(out).T.sort_index()


def setup(base, tickers):
    E.START = STARTS[base]
    C = E.load(tickers)
    rf_d, _ = lib.rf_daily_series(C.index)
    me = E.rebalance_dates(C.index)
    allme = E.month_ends(C.index)
    return C, rf_d, me, allme


def r347(VAR):
    g4 = VAR.endswith("b")
    tick = ["IWD", "GLD", "IEF", "QQQ", "SHY", "EFA", "EEM"]
    C, rf_d, me, allme = setup("r347", tick)
    spy_px = E.load(["SPY"], col="close")["SPY"].reindex(C.index)
    sma200 = spy_px.rolling(200).mean()
    ue = pd.read_csv(UNRATE, parse_dates=["date"]).set_index("date")["UNRATE"]
    ue.index = ue.index.to_period("M")
    rows, risk_on_flags = {}, []
    for d in me:
        pm = d.to_period("M") - 1                      # 发布滞后一个月：月末 d 只用到上个月的失业率
        hist = ue.loc[:pm].iloc[-12:]
        econ_good = hist.iloc[-1] < hist.mean()
        mkt_good = spy_px.loc[d] > sma200.loc[d]
        on = bool(econ_good or mkt_good)
        risk_on_flags.append(on)
        w = pd.Series(0.0, index=tick)
        w[["IWD", "GLD", "IEF"]] = 0.25
        if on:
            if g4:
                w["SPY"] = 0.25 * 3 / 6; w["EFA"] += 0.25 * 2 / 6; w["EEM"] += 0.25 * 1 / 6
            else:
                w["QQQ"] = 0.25
        else:
            w["SHY"] = 0.25
        rows[d] = w
    T = next_day_targets(rows, C.index).reindex(columns=C.columns).fillna(0.0)
    P = E.simulate(T, C, rf_d, long_short=False)
    share = float(np.mean(risk_on_flags))
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "IWD/GLD/IEF 各 25%% 常持；失业率低于 12 个月均值或 SPY 在 200 日均线上时第 4 个 25%% 持 %s，否则持 SHY；月末定信号、次日收盘成交"
                    % ("WRLD（SPY 3/6、EFA 2/6、EEM 1/6）" if g4 else "QQQ"),
                    extra={"share_months_risk_on": share, "risk_switches": int(np.sum(np.diff(np.array(risk_on_flags, int)) != 0))})


def mom13612w(Cm, d):
    i = Cm.index.get_loc(d)
    p0 = Cm.iloc[i]
    r = lambda k: p0 / Cm.iloc[i - k] - 1
    return (12 * r(1) + 4 * r(3) + 2 * r(6) + r(12)) / 4


def r348(VAR):
    top = 2 if VAR.endswith("b") else 1
    off, dfn = ["SPY", "EFA", "EEM", "AGG"], ["LQD", "IEF", "SHY"]
    C, rf_d, me, allme = setup("r348", off + dfn)
    Cm = C.loc[allme]
    rows, nbad = {}, []
    for d in me:
        m = mom13612w(Cm, d)
        b = int((m[off] <= 0).sum())
        nbad.append(b)
        w = pd.Series(0.0, index=off + dfn)
        if b >= 1:                                      # B=1：任一进攻资产动量 ≤0 → 全仓防守最佳
            w[m[dfn].idxmax()] = 1.0
        else:
            for t in m[off].sort_values(ascending=False).index[:top]:
                w[t] = 1.0 / top
        rows[d] = w
    T = next_day_targets(rows, C.index).reindex(columns=C.columns).fillna(0.0)
    P = E.simulate(T, C, rf_d, long_short=False)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "VAA-G4：13612W 动量，进攻 SPY/EFA/EEM/AGG 全为正时持前 %d 名等权，否则全仓 LQD/IEF/SHY 中动量最高者" % top,
                    extra={"share_months_defensive": float(np.mean(np.array(nbad) >= 1))})


def r349(VAR):
    pf = 1 if VAR.endswith("b") else 2
    risky = ["SPY", "QQQ", "IWM", "EFA", "EWJ", "EEM", "IYR", "GLD", "HYG", "LQD", "TLT"]
    safe = ["SHY", "IEF"]
    C, rf_d, me, allme = setup("r349", risky + safe)
    Cm = C.loc[allme]
    N, TOP = len(risky), 6
    rows, bfs = {}, []
    for d in me:
        i = Cm.index.get_loc(d)
        win = Cm.iloc[i - 12:i + 1]
        mom = Cm.iloc[i] / win.mean() - 1
        assert win[risky + safe].notna().all().all(), d
        nbad = int((mom[risky] <= 0).sum())
        bf = min(1.0, nbad / (N - pf * N / 4))
        bfs.append(bf)
        good = mom[risky][mom[risky] > 0].sort_values(ascending=False).index[:TOP]
        w = pd.Series(0.0, index=risky + safe)
        for t in good:
            w[t] = (1 - bf) / TOP
        w[mom[safe].idxmax()] += 1 - w.sum()
        rows[d] = w
    T = next_day_targets(rows, C.index).reindex(columns=C.columns).fillna(0.0)
    P = E.simulate(T, C, rf_d, long_short=False)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "PAA（pf=%d，N=11，Top6）：MOM=p0/SMA13−1，债券比例=非正动量数/(N−pf·N/4)，安全资产 SHY/IEF 取动量高者；VGK→EFA、去掉 GSG" % pf,
                    extra={"avg_bond_fraction": float(np.mean(bfs)), "share_months_bf_100": float(np.mean(np.array(bfs) >= 1))})


def r350(VAR):
    avg = VAR.endswith("b")
    mods = [("SPY", "EFA"), ("HYG", "LQD"), ("VNQ", "REM"), ("GLD", "TLT")]
    tick = [t for m in mods for t in m]
    C, rf_d, me, allme = setup("r350", tick)
    Cm = C.loc[allme]
    cum = (1 + rf_d).cumprod()
    cum_m = cum.loc[allme]
    looks = [3, 6, 12] if avg else [12]
    rows, ncash = {}, []
    for d in me:
        i = Cm.index.get_loc(d)
        sc = sum(Cm.iloc[i] / Cm.iloc[i - k] - 1 for k in looks) / len(looks)
        tb = sum(cum_m.iloc[i] / cum_m.iloc[i - k] - 1 for k in looks) / len(looks)
        w = pd.Series(0.0, index=tick)
        nc = 0
        for a, b in mods:
            assert np.isfinite(sc[a]) and np.isfinite(sc[b]), (d, a, b)
            best = a if sc[a] >= sc[b] else b
            if sc[best] > tb:
                w[best] = 0.25
            else:
                nc += 1                                  # 该模块 25% 留现金，simulate 里按 RF 计息
        ncash.append(nc)
        rows[d] = w
    T = next_day_targets(rows, C.index).reindex(columns=C.columns).fillna(0.0)
    P = E.simulate(T, C, rf_d, long_short=False)
    return E.finish(P, C[["SPY"]], NAMES[VAR], VAR, False,
                    "Antonacci 复合双动量：四模块各 25%%（SPY/EFA、HYG/LQD、VNQ/REM、GLD/TLT），%s 收益较高者且高过国库券才持有，否则该模块持现金"
                    % ("3/6/12 月平均" if avg else "12 个月"),
                    extra={"avg_modules_in_cash": float(np.mean(ncash))})


if __name__ == "__main__":
    vs = sys.argv[1:] or ["r347", "r348", "r349", "r350"]
    for v in vs:
        out = globals()[v.rstrip("b")](v)
        f = out["full"]; h = out["holdout"]
        print(v, "tier", out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold a", round(h["alpha_annual"] * 100, 2), "t", round(h["t_gate"], 2), "| trades", out["etf_entries"])
