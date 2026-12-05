"""OSAP 212 long-short portfolios bulk screen, per idea-catalog gates.
Window 2006-01 -> 2025-12 (240 months, monthly, 20y).
Split: selection 2006-01..2021-12 (192m, 80%), holdout 2022-01..2025-12 (48m, 20%).
Bear segment: months where SPY monthly close is >=20% below trailing peak.
Sharpe rf=0, monthly mean/std * sqrt(12). OSAP LS returns are cost-BEFORE.
"""
import json, numpy as np, pandas as pd

W = "."
df = pd.read_parquet(f"{W}/PredictorLSretWide.parquet")
print("shape:", df.shape)
print("date range:", df.iloc[:, 0].min(), df.iloc[:, 0].max())
# first column is date
date_col = df.columns[0]
df[date_col] = pd.to_datetime(df[date_col])
df = df.set_index(date_col).sort_index()
# SPY monthly adjusted close from Yahoo
raw = json.load(open(f"{W}/spy_mo.json"))
res = raw["chart"]["result"][0]
ts = res["timestamp"]
adj = res["indicators"]["adjclose"][0]["adjclose"]
spy = pd.Series(adj, index=pd.to_datetime(ts, unit="s")).resample("ME").last()
spy_ret = spy.pct_change().dropna()
spy_ret.index = spy_ret.index.to_period("M").to_timestamp("M")
# align monthly: OSAP index is month-end
osap = df.copy()
osap.index = osap.index.to_period("M").to_timestamp("M")
common = osap.index.intersection(spy_ret.index)
print("common months:", common.min(), common.max(), len(common))
osap = osap.loc[common]
spy_ret = spy_ret.loc[common]

def sharpe(r):
    r = r.dropna()
    if len(r) < 12 or r.std(ddof=1) == 0:
        return np.nan
    return r.mean() / r.std(ddof=1) * np.sqrt(12)

# bear months: SPY close >=20% below trailing peak
peak = spy.cummax()
dd = spy / peak - 1
dd_m = dd.copy(); dd_m.index = dd_m.index.to_period("M").to_timestamp("M")
dd_m = dd_m.loc[common]
bear_mask = dd_m <= -0.20
print("bear months:", bear_mask.sum())

sel = slice("2006-01-31", "2021-12-31")
hold = slice("2022-01-31", "2025-12-31")
win = slice("2006-01-31", "2025-12-31")

spy_full, spy_sel, spy_hold = sharpe(spy_ret.loc[win]), sharpe(spy_ret.loc[sel]), sharpe(spy_ret.loc[hold])
spy_bear = sharpe(spy_ret.loc[win][bear_mask.loc[win]])
print(f"SPY full {spy_full:.3f} sel {spy_sel:.3f} hold {spy_hold:.3f} bear {spy_bear:.3f}")
print(f"effective gates: sel {max(0.6, spy_sel+0.5):.3f}  hold {max(0.6, spy_hold+0.5):.3f}")

rows = []
for col in osap.columns:
    s = osap[col]
    f, s1, h = sharpe(s.loc[win]), sharpe(s.loc[sel]), sharpe(s.loc[hold])
    b = sharpe(s.loc[win][bear_mask.loc[win]])
    n = s.loc[win].count()
    rows.append(dict(signal=col, n=n, sharpe_full=f, sharpe_sel=s1, sharpe_hold=h,
                     sharpe_bear=b, mean_m=s.loc[win].mean(),
                     gate_sel=max(0.6, spy_sel+0.5), gate_hold=max(0.6, spy_hold+0.5),
                     pass_sel=(s1 >= max(0.6, spy_sel+0.5)) if pd.notna(s1) else False,
                     pass_hold=(h >= max(0.6, spy_hold+0.5)) if pd.notna(h) else False,
                     pass_bear=(b >= spy_bear) if pd.notna(b) else False))
res_df = pd.DataFrame(rows)
res_df["pass_both"] = res_df.pass_sel & res_df.pass_hold & res_df.pass_bear
res_df = res_df.sort_values("sharpe_full", ascending=False)
res_df.to_csv(f"{W}/osap_screen_2006_2025.csv", index=False)
print("total screened:", len(res_df))
print("pass selection gate:", res_df.pass_sel.sum())
print("pass holdout gate:", res_df.pass_hold.sum())
print("pass both + bear:", res_df.pass_both.sum())
print("\nTOP 20 by full-window Sharpe:")
print(res_df.head(20).to_string(index=False))
print("\nPass both gates:")
print(res_df[res_df.pass_both].to_string(index=False))
print("\nPass selection gate only:")
print(res_df[res_df.pass_sel & ~res_df.pass_hold].to_string(index=False))
