"""2026-12-17（claude，0445 PT）第四批：r643c 协偏度季度调仓（r643 的按死因救援）；r644 下尾相依 LTD（Chabi-Yo, Ruenzi & Weigert 2018）+ r644b 504 日窗口。
规则见 PRE_REGISTER_batch4.md。用法：python3 backtest_batch4.py r643c r644 r644b"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr
import backtest_batch3 as b3

NAMES = {"r643c": "r643c-sp500-coskewness-quarterly", "r644": "r644-sp500-lower-tail-dependence",
         "r644b": "r644b-sp500-lower-tail-dependence-24m"}


def run_ltd(VAR, C, mem, reb):
    idx = C.index
    R = C.pct_change(fill_method=None).values
    spy = R[:, list(C.columns).index("SPY")]
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    L = 252 if VAR == "r644" else 504
    MINN = 200 if VAR == "r644" else 400

    def pick(d):
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        A = R[d - L + 1:d + 1][:, ci]; m = spy[d - L + 1:d + 1]
        ok = np.isfinite(A).sum(0) >= MINN
        A = A[:, ok]; nm = cols[ci][ok]
        qm = np.nanquantile(m, 0.10); qi = np.nanquantile(A, 0.10, axis=0)
        mt = m <= qm
        ltd = ((A <= qi[None, :]) & mt[:, None]).sum(0) / mt.sum()
        s = pd.Series(ltd, index=nm).sort_values(kind="mergesort")
        n = max(1, int(len(s) / 5))
        return list(s.index[-n:]), list(s.index[:n])

    P = xe.run_portfolio(C, reb, pick, long_only=False)
    return cr.finish(C, P, NAMES[VAR], VAR, False,
                     "过去 %d 日经验下尾相依 LTD=P(个股≤自身10%%分位 | SPY≤10%%分位)，最高 1/5 多、最低 1/5 空，等权" % L)


def run_cosk_q(C, mem, reb):
    allm = xe.period_end_positions(C.index, "M")
    q = [d for d in allm if C.index[d].month in (3, 6, 9, 12)
         and pd.Timestamp("2006-09-01") <= C.index[d] < pd.Timestamp(cr.END)]
    qa = np.array(q + [reb[-1]])          # 最后一个元素只作期末标记
    return b3.run_coskew("r643", C, mem, qa, name_override=NAMES["r643c"], var="r643c",
                         note="（季度调仓：只在 3/6/9/12 月末调仓，季度内漂移；r643 的按死因救援）")


if __name__ == "__main__":
    C, mem = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    for v in (sys.argv[1:] or ["r644"]):
        o = run_cosk_q(C, mem, reb) if v == "r643c" else run_ltd(v, C, mem, reb)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"],
              "cost10", o["cost_sensitivity"]["10bps"]["t_gate"], o["cost_sensitivity"]["cost_verdict"])
