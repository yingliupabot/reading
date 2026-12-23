"""2026-12-23（claude，0445 PT）第一批：r878 已实现 semibeta（Bollerslev, Patton & Quaedvlieg 2022）
押高 β^N + 反押 β^{M−} 等权组合；r878b 63 日窗口；r878c 63 日窗口周度调仓。规则见 PRE_REGISTER_batch1.md。
用法：python3 backtest_batch1.py r878 r878b r878c"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, run_common as rc

NAMES = {"r878": "r878-sp500-realized-semibeta-mix", "r878b": "r878b-sp500-realized-semibeta-mix-63d",
         "r878c": "r878c-sp500-realized-semibeta-mix-63d-weekly"}


def semibetas(r, f):
    """r: T×N 个股日收益（可含 NaN），f: T 市场日收益。返回 (β^N, β^{M−}, 有效日数)。"""
    ok = np.isfinite(r)
    rz = np.where(ok, r, 0.0)
    f2 = (f[:, None] ** 2 * ok).sum(0)
    fm = np.minimum(f, 0)[:, None]
    bN = (np.minimum(rz, 0) * fm).sum(0) / f2
    bMm = -(np.maximum(rz, 0) * fm).sum(0) / f2
    return bN, bMm, ok.sum(0)


def run(VAR, C, mem):
    idx = C.index
    R = C.pct_change(fill_method=None).values
    spy = C["SPY"].pct_change(fill_method=None).values
    cols = np.array(C.columns); colidx = {t: i for i, t in enumerate(cols)}
    freq = "W" if VAR == "r878c" else "M"
    reb = rc.rebalance_positions(idx, freq)
    me_all = xe.period_end_positions(idx, "M")
    cache = {}

    def sig(d):
        if d in cache:
            return cache[d]
        names = xe.members_at(mem, idx[d], C.columns)
        ci = np.array([colidx[t] for t in names])
        if VAR == "r878":
            prev = me_all[me_all < d][-1]
            lo, minv = prev + 1, 15
        else:
            lo, minv = d - 62, 45
        bN, bM, n = semibetas(R[lo:d + 1][:, ci], spy[lo:d + 1])
        good = (n >= minv) & np.isfinite(bN) & np.isfinite(bM) & np.isfinite(C.values[d, ci])
        out = (pd.Series(bN[good], index=cols[ci][good]), pd.Series(bM[good], index=cols[ci][good]))
        cache[d] = out
        return out

    pickA = lambda d: rc.quint(sig(d)[0], lo_good=False)   # 高 β^N 多、低 β^N 空
    pickB = lambda d: rc.quint(sig(d)[1], lo_good=True)    # 低 β^{M−} 多、高 β^{M−} 空
    PA = xe.run_portfolio(C, reb, pickA, long_only=False)
    PB = xe.run_portfolio(C, reb, pickB, long_only=False)
    P = rc.combine([PA, PB], [0.5, 0.5])
    win = "当月日收益（≥15 日）" if VAR == "r878" else "过去 63 个交易日（≥45 日）"
    desc = ("用%s算已实现 semibeta：一半资金 β^N 最高 1/5 多、最低 1/5 空，一半资金 β^{M−} 最低 1/5 多、最高 1/5 空，等权，%s调仓"
            % (win, "周度" if freq == "W" else "月度"))
    # 两条腿各自的毛版诊断（不算试验）
    diag = {}
    for k, Pk in (("legA_betaN", PA), ("legB_betaMminus", PB)):
        gk = lib.evaluate(Pk["gross"], pd.Series(spy, index=idx).fillna(0.0), C[["SPY"]], rc.START, rc.END, freq,
                          NAMES[VAR] + "_" + k, n_eff=450, cost_bps=0, self_financing=True)
        import os; os.remove(os.path.join(lib.HERE, "returns_%s_%s.csv" % (NAMES[VAR], k)))
        diag[k] = {"gross_t": gk["full"]["t_gate"], "gross_alpha_annual": gk["full"]["alpha_annual"],
                   "gross_sharpe": gk["segments"]["full"]["sharpe"]}
    print("leg diag:", diag)
    return rc.finish(C, P, NAMES[VAR], VAR, False, desc, extra={"leg_diagnostics_gross": diag}, freq=freq)


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C, mem = xe.load_panel()
    for v in (sys.argv[1:] or ["r878"]):
        rc.summary(v, run(v, C, mem))
