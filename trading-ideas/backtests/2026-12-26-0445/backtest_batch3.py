"""批3：新找的三条。规则见 PRE_REGISTER_batch3.md。用法 python3 backtest_batch3.py <r961|r962|r963>"""
import sys
import numpy as np, pandas as pd


def r961():
    import futures_lib as fl
    N = ["CORN_mini", "WHEAT_mini", "SOYBEAN_mini", "SOYMEAL", "SOYOIL", "OATIES", "COTTON2", "SUGAR11", "COFFEE", "COCOA", "OJ", "LIVECOW", "LEANHOG", "FEEDCOW",
         "CRUDE_W_micro", "HEATOIL", "GAS_US_mini", "GOLD", "SILVER", "COPPER", "PLAT", "PALLAD"]
    F = fl.load(N); idx = F["r"].index; live = F["r"].rolling(20).count() >= 15
    sk = np.log1p(F["r"]).rolling(252, min_periods=200).skew(); R = F["R"].ffill(limit=10)

    def score(d):
        ok = live.loc[d] & sk.loc[d].notna() & R.loc[d].notna(); n = list(ok.index[ok])
        s = 0.5 * (-sk.loc[d, n]).rank(pct=True) + 0.5 * R.loc[d, n].rank(pct=True); return s.sort_index().sort_values(kind="mergesort")
    w = 0.5 * fl.ls(lambda d: list(score(d).index[-4:]), lambda d: list(score(d).index[:4]), idx, N)
    fl.grade("r961-gqresearch-commodity-skew-carry", F, w, "2026-09-19", "月频")


def r962():
    import xs
    me = xs.month_ends("2004-06-01"); m = xs.C.loc[me].pct_change(fill_method=None); v = m.rolling(12, min_periods=12).std(); rows = {}
    for d in me:
        if d < pd.Timestamp("2005-12-01"):
            continue
        s = v.loc[d, xs.names_at(d)].dropna().sort_values(kind="mergesort"); k = len(s) // 10
        rows[d] = pd.concat([pd.Series(1 / k, s.index[-k:]), pd.Series(-1 / k, s.index[:k])])
    xs.judge("r962-sun-sp500-volatility-decile", rows, "2026-09-22", "月频")


def r963():
    import futures_lib as fl
    from scipy.stats import norm
    N = ["COCOA", "COFFEE", "CRUDE_W_micro", "COPPER", "COTTON2", "GOLD", "LEANHOG", "HEATOIL", "LIVECOW", "GAS_US_mini", "SUGAR11", "SILVER", "CORN_mini", "SOYBEAN_mini", "WHEAT_mini"]
    F = fl.load(N); idx = F["r"].index; mr = {}
    for n in N:                                                    # 月收益要更早的历史：单独读，从有数据那天起
        k = fl.FULL.get(n, n)
        a = fl._daily(pd.read_csv(f"{fl.D}/adjusted_prices_csv/{k}.csv", index_col=0, parse_dates=True).iloc[:, 0].dropna())
        p = fl._daily(pd.read_csv(f"{fl.D}/multiple_prices_csv/{k}.csv", index_col=0, parse_dates=True)).PRICE.reindex(a.index).ffill()
        r = (a.diff() / p.shift(1)).dropna(); g = np.log1p(r.clip(lower=-0.99)); mr[n] = g.groupby(g.index.to_period("M")).sum()
    mr = pd.DataFrame(mr); w = pd.DataFrame(np.nan, idx, N); picks = {}; first = mr.apply(lambda s: str(s.first_valid_index()))
    for d in fl.month_ends(idx)[:-1]:
        q = d.to_period("M"); nm = (q + 1).month; best = None
        for n in N:
            y = mr[n].loc[:q].iloc[-120:]
            if len(y) < 120 or y.isna().any():
                continue
            X = np.column_stack([np.ones(120), (y.index.month == nm).astype(float)]); G = np.linalg.inv(X.T @ X); b = G @ X.T @ y.values; u = y.values - X @ b; Z = X * u[:, None]; S = Z.T @ Z
            for l in (1, 2, 3):
                H = Z[l:].T @ Z[:-l]; S += (1 - l / 4) * (H + H.T)
            p = 2 * (1 - norm.cdf(abs(b[1] / np.sqrt((G @ S @ G)[1, 1]))))
            if b[1] > 0 and p <= 0.10 and (best is None or b[1] > best[1]) and np.isfinite(F["r"].at[d, n]):
                best = (n, b[1])
        w.loc[d] = 0.0
        if best:
            w.loc[d, best[0]] = 1.0; picks[best[0]] = picks.get(best[0], 0) + 1
    fl.grade("r963-commodity-seasonal-dummy-top1", F, w.ffill().fillna(0.0), "2026-09-30", "月频", extra={"picks": picks, "first_month": first.to_dict()})


if __name__ == "__main__":
    for k in sys.argv[1:]:
        globals()[k]()
