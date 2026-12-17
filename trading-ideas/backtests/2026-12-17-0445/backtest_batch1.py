"""2026-12-17（claude，0445 PT）第一批：r639 价格路径凸性（JFQA）+ r639b 10 日版；r640 SMAD（FAJ 2025）+ r640b 十分位。
规则见 PRE_REGISTER_batch1.md。用法：python3 backtest_batch1.py r639 r639b r640 r640b"""
import sys
import numpy as np, pandas as pd
import lib, xs_engine as xe, common_run as cr

NAMES = {"r639": "r639-sp500-price-path-convexity", "r639b": "r639b-sp500-price-path-convexity-10d",
         "r640": "r640-sp500-smad-10d-ma-distance", "r640b": "r640b-sp500-smad-decile"}
DESC = {"r639": "当月日收盘的凸性 CON=(首末中点−月均价)/中点，最低 1/5 多、最高 1/5 空",
        "r639b": "最后 10 个交易日的凸性，最低 1/5 多、最高 1/5 空",
        "r640": "SMAD=月末价/10 日均价−1，最低 1/5 多、最高 1/5 空",
        "r640b": "SMAD=月末价/10 日均价−1，最低 1/10 多、最高 1/10 空"}


def run(VAR, C, mem, reb):
    me_pos = np.where(np.asarray(lib.month_end_mask(C.index)))[0]
    prev_me = {p: me_pos[i - 1] for i, p in enumerate(me_pos) if i > 0}
    V = C.values
    cols = np.array(C.columns)
    colidx = {t: i for i, t in enumerate(cols)}

    def pick(d):
        date = C.index[d]
        names = xe.members_at(mem, date, C.columns)
        ci = np.array([colidx[t] for t in names])
        if VAR == "r639":
            lo = prev_me[d] + 1
        else:
            lo = d - 9
        W = V[lo:d + 1][:, ci]
        ok = np.isfinite(W).all(axis=0)
        W = W[:, ok]; nm = cols[ci][ok]
        if VAR in ("r639", "r639b"):
            mid = (W[0] + W[-1]) / 2
            sig = (mid - W.mean(axis=0)) / mid
        else:
            sig = W[-1] / W.mean(axis=0) - 1
        s = pd.Series(sig, index=nm).sort_values()
        q = 10 if VAR == "r640b" else 5
        n = max(1, int(len(s) / q))
        return list(s.index[:n]), list(s.index[-n:])

    P = xe.run_portfolio(C, reb, pick, long_only=False)
    return cr.finish(C, P, NAMES[VAR], VAR, False, DESC[VAR] + "；等权、只限 S&P 500 时点成分（原文全美股价值加权）")


if __name__ == "__main__":
    C, mem = xe.load_panel()
    reb = cr.rebalance_positions(C.index)
    for v in (sys.argv[1:] or ["r639"]):
        o = run(v, C, mem, reb)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"], o.get("verdict"))
