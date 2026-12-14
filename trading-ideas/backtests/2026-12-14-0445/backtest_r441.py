"""2026-12-14（claude，0445 PT）第二批：r441 财报公告溢价（Frazzini & Lamont 2007），云端没有财报日期，
用成交量峰值推断每季公告月；预注册救援 r441b（3 个月滞后预测）。规则见 PRE_REGISTER_r441.md。
用法：python3 backtest_r441.py r441 [r441b]。"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r441": "r441-sp500-earnings-announcement-premium-volume",
         "r441b": "r441b-sp500-earnings-announcement-premium-3m-lag"}
C, mem = xe.load_panel()
idx = C.index
Cv = C.values
col = {t: i for i, t in enumerate(C.columns)}
p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "volume"])
p = p[(p.date >= xe.LOAD_FROM) & (p.date <= idx[-1])]
Vol = p.pivot(index="date", columns="ticker", values="volume").reindex(index=idx, columns=C.columns)
Vol = Vol.where(Vol > 0)
AV = (Vol / Vol.shift(1).rolling(63, min_periods=50).median()).values
# 2026-12-14 预注册修订（跑收益前、信号抽查后）：纯成交量峰值多落在季末四巫日/指数调仓日，改用隔夜跳空峰值。
q = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "open", "close"])
q = q[(q.date >= xe.LOAD_FROM) & (q.date <= idx[-1])]
O = q.pivot(index="date", columns="ticker", values="open").reindex(index=idx, columns=C.columns)
CL = q.pivot(index="date", columns="ticker", values="close").reindex(index=idx, columns=C.columns)
del q
adjO = O * (C / CL)                                          # 复权开盘价
gap = (adjO / C.shift(1) - 1).abs()
AG = (gap / gap.shift(1).rolling(63, min_periods=50).median()).values
SCORE = np.where(AV >= 1.5, AG, np.nan)
mon = idx.year.values * 12 + idx.month.values - 1          # 月序号
qtr = mon // 3                                              # 日历季度序号
LAG = 12


def quarter_peak_month(q, F, ci):
    """季度 q（只用 ≤F 的日子）每只股票异常隔夜跳空（AG，且当日 AV≥1.5）峰值所在月序号；峰值 <3 或无数据记 -1。"""
    rows = np.where((qtr == q) & (np.arange(len(idx)) <= F))[0]
    if len(rows) == 0:
        return np.full(len(ci), -1)
    a = SCORE[rows][:, ci]
    a = np.where(np.isfinite(a), a, -np.inf)
    j = a.argmax(axis=0)
    pk = a[j, np.arange(len(ci))]
    return np.where(pk >= 3.0, mon[rows][j], -1)


def pick(d):
    F = d - 1
    t = mon[d] + 1                       # 持有月
    m = xe.members_at(mem, idx[F], C.columns)
    ci = np.array([col[s] for s in m])
    ok = ~np.isnan(Cv[F - 63:F + 1][:, ci]).any(axis=0)
    ci = ci[ok]; names = [s for s, o in zip(m, ok) if o]
    lags = (12, 9, 6, 3)
    peaks = {L: quarter_peak_month((t - L) // 3, F, ci) for L in lags}
    elig = np.all([peaks[L] >= 0 for L in lags], axis=0)
    exp = elig & (peaks[LAG] == t - LAG)
    L_ = [names[i] for i in np.where(exp)[0]]
    S_ = [names[i] for i in np.where(elig & ~exp)[0]]
    if len(L_) < 10 or len(S_) < 10:
        return None, None
    return L_, S_


if __name__ == "__main__":
    for v in sys.argv[1:] or ["r441"]:
        LAG = 12 if v == "r441" else 3
        pos = cr.rebalance_positions(idx)
        P = xe.run_portfolio(C, pos, pick, long_only=False)
        sizes = []
        for d in pos[:-1]:
            a, b = pick(d)
            sizes.append((len(a), len(b)) if a else (0, 0))
        out = cr.finish(C, P, NAMES[v], v, False,
                        "隔夜跳空峰值推断公告月（AG=|隔夜跳空|/前 63 日中位数，季内峰值≥3 且当日量≥前 63 日中位数 1.5 倍），%d 个月滞后预测本月公告者，多预计公告者、空预计不公告者，等权" % LAG,
                        extra={"long_short_counts_median": [float(np.median([s[0] for s in sizes])), float(np.median([s[1] for s in sizes]))],
                               "months_flat": int(sum(1 for s in sizes if s[0] == 0))})
        f, h = out["full"], out["holdout"]
        print(v, out["tier"], "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"] * 100, 2), "beta", round(f["beta"], 2),
              "| hold", round(h["alpha_annual"] * 100, 2), round(h["t_gate"], 2), "| entries", out["stock_entries"],
              "| sizes med", out["long_short_counts_median"], "flat", out["months_flat"])
