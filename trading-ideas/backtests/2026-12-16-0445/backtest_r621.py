"""2026-12-16（claude，0445 PT）第三批：r621 动量缺口择时（Huang 2022 RFS）S&P 500 版，及预注册救援 r621b（MGidr 90−10 分位）。
规则见 PRE_REGISTER_r621.md。用法：python3 backtest_r621.py r621 [r621b base]
base = 不择时底座（诊断用，不算试验）。"""
import os, sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r621": "r621-sp500-momentum-gap-timed", "r621b": "r621b-sp500-momentum-gap-idr-timed",
         "base": "diag-sp500-mom-12-1-base"}


def load_long():
    p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "adj_close"])
    p = p[(p.date >= "1968-01-01") & (p.date <= "2026-12-10")]
    C = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    mem = pd.read_parquet(os.path.join(lib.WORK, "data", "sp", "membership_intervals.parquet"))
    return C, mem


def run(VAR):
    CL, mem = load_long()
    me_pos = np.where(np.asarray(lib.month_end_mask(CL.index)))[0]
    me = CL.index[me_pos]
    Pm = CL.iloc[me_pos]
    mg = {}; form = {}
    for j in range(12, len(me)):
        d = me[j]
        names = xe.members_at(mem, d, CL.columns)
        p_a = Pm.iloc[j - 12][names]; p_b = Pm.iloc[j - 1][names]; p_c = Pm.iloc[j][names]
        ok = p_a.notna() & p_b.notna() & p_c.notna()
        r = (p_b[ok] / p_a[ok] - 1)
        if len(r) < 50:
            continue
        q = r.quantile([0.10, 0.25, 0.75, 0.90])
        mg[d] = (q[0.75] - q[0.25], q[0.90] - q[0.10])
        form[d] = r
    MG = pd.DataFrame(mg, index=["mg", "mgidr"]).T
    MG = MG[MG.index >= pd.Timestamp("1970-01-01")]
    col = "mgidr" if VAR == "r621b" else "mg"
    thr = MG[col].expanding(min_periods=120).quantile(0.80)
    on = (MG[col] < thr) if VAR != "base" else pd.Series(True, index=MG.index)
    # 回测只用 2000-06 起的面板（与 xs_engine 一致）
    C, _ = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    state = {}

    def pick(d):
        date = C.index[d]
        if date not in form or not bool(on.get(date, False)):
            state[date] = False
            return None, None
        r = form[date]
        r = r[[t for t in r.index if t in C.columns and np.isfinite(C.iloc[d][t])]]
        n = max(1, int(len(r) * 0.1))
        s = r.sort_values()
        state[date] = True
        return list(s.index[-n:]), list(s.index[:n])

    P = xe.run_portfolio(C, reb, pick, long_only=False)
    # 离场换手：上期持仓、本期转空仓 → 两腿各 1
    prev = False; exits = 0
    for d in reb[:-1]:
        date = C.index[d]
        cur = state.get(date, False)
        if prev and not cur:
            P["turn"].iloc[d] += 2.0; exits += 1
        prev = cur
    win = [C.index[d] for d in reb[:-1] if C.index[d] >= pd.Timestamp(cr.START) and C.index[d] < pd.Timestamp(cr.END)]
    share_on = float(np.mean([state.get(d, False) for d in win]))
    out = cr.finish(C, P, NAMES[VAR], VAR, False,
                    "12-1 动量等权十分位多空；%s；离场转空仓时两腿各计换手 1" % (
                        "不择时（诊断底座）" if VAR == "base" else
                        "%s 低于 1970 年起扩展 80 分位时才持有下月" % ("MGidr（90−10 分位）" if VAR == "r621b" else "MG（75−25 分位）")),
                    extra={"share_months_on": share_on, "exits_to_cash": exits,
                           "mg_last": float(MG[col].iloc[-1]), "threshold_last": float(thr.iloc[-1])})
    return out


if __name__ == "__main__":
    for v in (sys.argv[1:] or ["r621"]):
        run(v)
