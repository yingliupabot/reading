"""批2：期货五条。用法 python3 backtest_batch2.py。规则见 PRE_REGISTER_batch2.md。"""
import numpy as np, pandas as pd
import futures_lib as fl
AG = ["CORN_mini", "WHEAT_mini", "REDWHEAT", "SOYBEAN_mini", "SOYMEAL", "SOYOIL", "OATIES", "RICE", "COTTON2", "SUGAR11", "COFFEE", "COCOA", "OJ",
      "LIVECOW", "LEANHOG", "FEEDCOW", "GOLD", "SILVER", "COPPER", "PLAT", "PALLAD", "CRUDE_W_micro", "HEATOIL", "GASOILINE", "GAS_US_mini", "MILK"]
BP = [x for x in AG if x not in ("REDWHEAT", "PLAT", "PALLAD", "GAS_US_mini", "MILK")]
SK = [x for x in AG if x not in ("REDWHEAT", "MILK")]


def ranked(F, S, cols):
    """当天有收益、有信号的合约，按信号从小到大。"""
    live = F["r"][cols].rolling(20).count() >= 15
    def g(d):
        s = S.loc[d, cols][live.loc[d]].dropna()
        return s.sort_index().sort_values(kind="mergesort")
    return g


def main():
    F = fl.load(AG); idx = F["r"].index
    R = F["R"].ffill(limit=10); g = ranked(F, R, AG); q = lambda s: max(1, int(round(len(s) / 5)))
    w = fl.ls(lambda d: list(g(d).index[-q(g(d)):]), lambda d: list(g(d).index[:q(g(d))]), idx, AG)
    fl.grade("r19-commodity-carry", F, w, "2010-10-31", "月频")
    cum = lambda x: np.expm1(np.log1p(x.fillna(0.0)).rolling(252).sum())
    bm = (cum(F["near"]) - cum(F["far"])).where(F["near"].rolling(252).count() >= 100); g2 = ranked(F, bm, BP)
    w = fl.ls(lambda d: list(g2(d).index[-4:]), lambda d: list(g2(d).index[:4]), idx, BP)
    fl.grade("r944-boons-prado-basis-momentum", {k: v[BP] for k, v in F.items()}, w, "2015-12-31", "月频", extra={"near_far_coverage": F["near"].loc["2006":].notna().mean().round(2).to_dict()})
    sk = np.log1p(F["r"]).rolling(252, min_periods=200).skew(); g3 = ranked(F, sk, SK)
    w = fl.ls(lambda d: list(g3(d).index[:q(g3(d))]), lambda d: list(g3(d).index[-q(g3(d)):]), idx, SK)
    fl.grade("r945-commodity-skewness", {k: v[SK] for k, v in F.items()}, w, "2015-12-31", "月频")
    m1 = np.expm1(np.log1p(F["r"]).rolling(21, min_periods=15).sum())

    def dbl(d, hi):
        s = g(d); n = int(round(len(s) / 3)); names = list(s.index[-n:]) if hi else list(s.index[:n])
        x = m1.loc[d, names].sort_index().sort_values(kind="mergesort"); h = max(1, len(x) // 2)
        return list(x.index[-h:]) if hi else list(x.index[:h])
    w = fl.ls(lambda d: dbl(d, True), lambda d: dbl(d, False), idx, AG)
    fl.grade("r946-commodity-carry-momentum-double-sort", F, w, "2010-10-31", "月频")
    carver()


GROUPS = {"eq": ["SP500", "NASDAQ", "DOW", "VIX"], "bond": ["US5", "US10", "US20"], "metal": ["GOLD", "SILVER", "COPPER", "PLAT", "PALLAD"],
          "energy": ["CRUDE_W", "HEATOIL", "GASOILINE", "GAS_US"],
          "ag": ["CORN", "WHEAT", "REDWHEAT", "SOYBEAN", "SOYMEAL", "SOYOIL", "COTTON2", "SUGAR11", "COFFEE", "COCOA", "LIVECOW", "LEANHOG", "FEEDCOW"]}


def carver_forecast(F):
    a, px = F["adj"], F["px"]; vol = a.diff().ewm(span=35, min_periods=10).std()
    fc = 0
    for (x, y), k, wt in (((16, 64), 3.75, .21), ((32, 128), 2.65, .08), ((64, 256), 1.87, .21)):
        fc = fc + wt * (k * (a.ewm(span=x, min_periods=1).mean() - a.ewm(span=y, min_periods=1).mean()) / vol).clip(-20, 20)
    # raw carry = (近 − 远) ÷ 年数 ÷ 年化价差波动；R 是对数差，乘在手价格还原成价差
    raw = (F["R"].ffill(limit=10) * px) / (vol * 16)
    fc = fc + .50 * (30 * raw.ewm(com=90).mean()).clip(-20, 20).fillna(0.0)
    return (1.31 * fc).clip(-20, 20), vol * 16 / px


def carver():
    names = sum(GROUPS.values(), []); F = fl.load(names); fc, pv = carver_forecast(F)
    iw = pd.Series({n: .2 / len(v) for v in GROUPS.values() for n in v})
    unit = (iw * 2.5 * .20 / pv).where(F["r"].notna() & (F["adj"].notna().cumsum() > 256))     # 预测值 = 10 时的仓位
    tgt = (unit * fc / 10).fillna(0.0).values; buf = (0.1 * unit).fillna(0.0).values
    pos = np.zeros_like(tgt)
    for i in range(1, len(tgt)):
        lo, hi = tgt[i] - buf[i], tgt[i] + buf[i]
        pos[i] = np.clip(pos[i - 1], lo, hi)
    fl.grade("r947-carver-trend-carry-us-futures", F, pd.DataFrame(pos, F["r"].index, names), "2026-12-25", "日频", ours=True)


if __name__ == "__main__":
    main()
