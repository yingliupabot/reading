"""r112 VIX 对已实现波动率择时 SPY（日频）、r113 VIX 区制防御/周期行业切换（周频）、r114 已实现波动率区制 SPY/TLT（周频）。
规则见 PRE_REGISTER.md 第二批。"""
import numpy as np, pandas as pd
import lib

START, END = "2007-01-01", "2026-11-30"
T = ["SPY", "TLT", "XLP", "XLU", "XLV", "XLK", "XLY", "XLI"]
c = lib.load_closes(T)
rf_d, _ = lib.rf_daily_series(c.index)
r = c.pct_change(fill_method=None)
spy_d = r["SPY"].fillna(0.0)
vix, vix_filled, vix_last = lib.load_vix(c.index)
we = lib.week_end_mask(c.index)
sel = c.loc["2006-12-01":END].index

# r112
vol21 = r["SPY"].rolling(21).std() * np.sqrt(252)
on = (vix > 100 * vol21).astype(float).where(vol21.notna())
tgt = pd.DataFrame({"SPY": on}).loc[sel].dropna()
port, to, _ = lib.run_daily(tgt, c[["SPY"]], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
out = lib.evaluate(port, spy_d, c, START, END, "D", "r112-spy-vrp-timing", turnover=to, n_trades=tr,
                   extra={"vix_days_filled": vix_filled, "vix_last_date": vix_last, "exposure": float(tgt.SPY.loc[START:END].mean())})
lib.write("r112-spy-vrp-timing", out)

# r113
med = vix.rolling(252).median()
rows = {}
for d in sel[we.loc[sel].values]:
    if np.isnan(med.loc[d]):
        continue
    defn = vix.loc[d] > med.loc[d]
    picks = ["XLP", "XLU", "XLV"] if defn else ["XLK", "XLY", "XLI"]
    rows[d] = {t: (1 / 3 if t in picks else 0.0) for t in ["XLP", "XLU", "XLV", "XLK", "XLY", "XLI"]}
tgt = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(tgt, c[list(tgt.columns)], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
out = lib.evaluate(port, spy_d, c, START, END, "W", "r113-vix-defensive-cyclical-sectors", turnover=to, n_trades=tr,
                   extra={"vix_days_filled": vix_filled, "vix_last_date": vix_last,
                          "defensive_share": float((tgt.loc[START:END, "XLP"] > 0).mean())})
lib.write("r113-vix-defensive-cyclical-sectors", out)

# r114
v20 = r["SPY"].rolling(20).std(); v120 = r["SPY"].rolling(120).std()
rows = {}
for d in sel[we.loc[sel].values]:
    if np.isnan(v120.loc[d]):
        continue
    rows[d] = {"SPY": 1.0, "TLT": 0.0} if v20.loc[d] < v120.loc[d] else {"SPY": 0.0, "TLT": 1.0}
tgt = pd.DataFrame.from_dict(rows, orient="index")
port, to, _ = lib.run_daily(tgt, c[["SPY", "TLT"]], rf_d)
tr = int((to.loc[START:END] > 1e-9).sum())
out = lib.evaluate(port, spy_d, c, START, END, "W", "r114-vol-regime-spy-tlt", turnover=to, n_trades=tr,
                   extra={"spy_share": float((tgt.loc[START:END, "SPY"] > 0).mean())})
lib.write("r114-vol-regime-spy-tlt", out)
