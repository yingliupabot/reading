"""2026-12-23（claude，0445 PT）第六批：r883 TradingView ETF Rotation Momentum Volatility（Konscio）4 只股票 ETF 风险调整动量取 1；
r883b 加 SPY 200 日均线过滤。规则见 PRE_REGISTER_batch6.md。用法：python3 backtest_batch6.py r883 r883b"""
import sys
import numpy as np, pandas as pd
import lib, etf_engine as ee

NAMES = {"r883": "r883-tv-etf-rotation-momentum-volatility", "r883b": "r883b-tv-etf-rotation-momentum-volatility-200dma"}
U = ["SPY", "QQQ", "EFA", "EEM"]


def run(VAR, C):
    rf, _ = lib.rf_daily_series(C.index)
    R = C.pct_change(fill_method=None)
    sma200 = C["SPY"].rolling(200).mean()
    tgt = pd.DataFrame(np.nan, index=C.index, columns=U)
    picks = []
    for d in ee.rebalance_dates(C.index):
        i = C.index.get_loc(d)
        mom = np.mean([C.iloc[i][U] / C.iloc[i - n][U] - 1 for n in (21, 63, 126, 252)], axis=0)
        vol = R.iloc[i - 251:i + 1][U].std() * np.sqrt(252)
        sc = pd.Series(mom, index=U) / vol
        best = sc.idxmax()
        if VAR == "r883b" and C["SPY"].iloc[i] < sma200.iloc[i]:
            best = "SPY"
        row = pd.Series(0.0, index=U); row[best] = 1.0
        tgt.loc[d] = row; picks.append(best)
    P = ee.simulate(tgt, C, rf, long_short=False)
    cnt = pd.Series(picks).value_counts().to_dict()
    expl = P["entries"] < 100
    desc = ("SPY/QQQ/EFA/EEM 按 (1/3/6/12 月收益均值)/252 日年化波动 取最高 1 只满仓，月调"
            + ("；SPY 低于 200 日均线时改持 SPY" if VAR == "r883b" else ""))
    print("picks:", cnt, "entries", P["entries"], "exploratory", expl)
    return ee.finish(P, C, NAMES[VAR], VAR, False, desc, extra={"pick_counts": cnt, "exploratory": expl})


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    C = ee.load(U, start="2004-01-01")
    for v in (sys.argv[1:] or ["r883"]):
        o = run(v, C)
        f = o["full"]; h = o["holdout"]
        print(v, "t", round(f["t_gate"], 2), "alpha", round(f["alpha_annual"], 4), "beta", round(f["beta"], 2),
              "HO alpha", round(h["alpha_annual"], 4), "HO t", round(h["t_gate"], 2), "tier", o["tier"])
