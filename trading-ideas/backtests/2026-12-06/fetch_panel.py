"""r77 probe step 1: build the 12-indicator monthly panel, 2006-01 -> 2015-12.

FRED is DEAD in this environment (fredgraph.csv and downloaddata both
ReadTimeout at 20s and 60s, 2026-12-06 ~03:50 PT; matches prior rounds'
NAPM 404 / FRED timeout findings). Per task instruction, fall back to
Yahoo-only proxies and document each substitution.

Proxy map (paper series -> probe series):
  SPXT     -> SPY total return (Yahoo adj close)
  LUATTRUU -> TLT total return (20y+ duration vs aggregate ~6y: documented mismatch)
  YC_10Y_3M-> ^TNX - ^IRX month-end levels, first difference
  LF98TRUU -> HYG total return (inception 2007-04; 2006-01..2007-03 filled with
              LQD total return, documented; warm-up only, first signal 2009-05)
  LUACOAS  -> OAS-change proxy = IEF ret - LQD ret (IG spread widening makes
              corporates lag Treasuries). FRED BAMLC0A0CM unreachable.
              NOTE: this reuses LQD/IEF returns; collinear with HYG leg by
              construction -- documented limitation, probe only.
  VIX      -> ^VIX month-end level, % change
  BCOMTR   -> DBC total return (inception 2006-02; 2006-01 filled 0)
  BCIT1T   -> TIP total return
  DXY      -> DX-Y.NYB month-end level return
  MXEF     -> EEM total return
  NEIXCTAT -> paper Eq.(A.2)-style trend proxy (own construction, documented):
              0.5*sign(12m DBC mom at t-1)*DBC ret(t)
              + 0.5*sign(-12m change in 10y yield at t-1)*TLT ret(t)
  CU_AU    -> log-ret(HG=F copper) - log-ret(GC=F gold)
"""
import json
import numpy as np
import pandas as pd
import yfinance as yf

START = "2005-12-01"
END = "2016-01-31"
OUT = "panel_raw.csv"

PRICE_TICKERS = ["SPY", "TLT", "HYG", "LQD", "IEF", "TIP", "EEM", "DBC",
                  "DX-Y.NYB", "HG=F", "GC=F"]
LEVEL_TICKERS = ["^VIX", "^TNX", "^IRX"]

frames = {}
for tk in PRICE_TICKERS + LEVEL_TICKERS:
    try:
        h = yf.Ticker(tk).history(start=START, end=END, auto_adjust=True)
        if h.empty:
            print(f"{tk}: EMPTY")
            frames[tk] = None
            continue
        m = h["Close"].resample("ME").last()
        frames[tk] = m
        print(f"{tk}: {m.index[0].date()} -> {m.index[-1].date()} n={len(m)} "
              f"first={m.iloc[0]:.4f} last={m.iloc[-1]:.4f}")
    except Exception as e:
        print(f"{tk}: ERR {type(e).__name__} {e}")
        frames[tk] = None

idx = pd.period_range("2006-01", "2015-12", freq="M")
def monthly_ret(s):
    return s.pct_change()  # DatetimeIndex (month-end); converted by to_period_monthly

def to_period_monthly(s):
    s = s.copy()
    s.index = s.index.to_period("M")
    return s.reindex(idx)

panel = pd.DataFrame(index=idx)
ret = {}
for tk in PRICE_TICKERS:
    if frames[tk] is not None:
        ret[tk] = monthly_ret(frames[tk])

# 1 SPXT
panel["SPXT"] = to_period_monthly(ret["SPY"])
# 2 LUATTRUU -> TLT
panel["LUATTRUU"] = to_period_monthly(ret["TLT"])
# 3 YC_10Y_3M: ^TNX - ^IRX levels, first diff
yc = to_period_monthly(frames["^TNX"]) - to_period_monthly(frames["^IRX"])
panel["YC_10Y_3M"] = yc.diff()
# 4 LF98TRUU -> HYG, fill pre-inception with LQD
hyg = to_period_monthly(ret["HYG"])
lqd = to_period_monthly(ret["LQD"])
hyg_filled = hyg.fillna(lqd)  # only 2006-01..2007-03 are NaN in HYG
panel["LF98TRUU"] = hyg_filled
panel["LF98TRUU_filled_from_LQD"] = hyg.isna().astype(int)
# 5 LUACOAS -> IEF ret - LQD ret (OAS-change proxy)
panel["LUACOAS"] = to_period_monthly(ret["IEF"]) - lqd
# 6 VIX % change
vix = to_period_monthly(frames["^VIX"])
panel["VIX"] = vix.pct_change()
# 7 BCOMTR -> DBC, 2006-01 = 0 (inception 2006-02)
dbc = to_period_monthly(ret["DBC"])
panel["BCOMTR"] = dbc.fillna(0.0)
# 8 BCIT1T -> TIP
panel["BCIT1T"] = to_period_monthly(ret["TIP"])
# 9 DXY
panel["DXY"] = to_period_monthly(ret["DX-Y.NYB"])
# 10 MXEF -> EEM
panel["MXEF"] = to_period_monthly(ret["EEM"])
# 11 NEIXCTAT trend proxy (Eq A.2 style, own construction)
dbc_ret = panel["BCOMTR"]
tlt_ret = panel["LUATTRUU"]
mom12_dbc = dbc_ret.rolling(12).sum().shift(1)
chg12_10y = to_period_monthly(frames["^TNX"]).diff(12).shift(1)
trend = 0.5 * np.sign(mom12_dbc) * dbc_ret + 0.5 * np.sign(-chg12_10y) * tlt_ret
# no 12m history before 2007-02 -> neutral 0 (documented; keeps the panel
# start at 2006-01 instead of pushing first z-score to 2010-02)
panel["NEIXCTAT"] = trend.fillna(0.0)
# 12 CU_AU ratio: log-ret copper - log-ret gold
cu = np.log(to_period_monthly(frames["HG=F"])).diff()
au = np.log(to_period_monthly(frames["GC=F"])).diff()
panel["CU_AU_RATIO"] = cu - au

panel.to_csv(OUT)
print("\nPanel shape:", panel.shape)
print(panel.head(3).round(4).to_string())
print(panel.tail(3).round(4).to_string())
print("\nNaN counts per column:")
print(panel.isna().sum().to_string())
print("\nFirst/last non-NaN per column:")
for c in panel.columns:
    s = panel[c].dropna()
    print(f"{c:12s} n={len(s):3d} first {s.index[0]} {s.iloc[0]:+.4f}  last {s.index[-1]} {s.iloc[-1]:+.4f}")
