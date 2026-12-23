"""Batch1 KF r854-r859. See PRE_REGISTER_batch1.md"""
import io, zipfile, urllib.request
import numpy as np, pandas as pd
import common_bt as cb

def kf_csv(name):
    url = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/%s_CSV.zip" % name
    data = urllib.request.urlopen(url, timeout=60).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    txt = z.read(z.namelist()[0]).decode("utf-8", "ignore")
    lines = txt.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(","))
    rows = []
    for l in lines[start+1:]:
        parts = [p.strip() for p in l.split(",")]
        if len(parts) < 2 or not parts[0].isdigit() or len(parts[0]) != 6:
            if rows: break
            continue
        rows.append(parts)
    header = [h.strip() for h in lines[start].split(",")[1:]]
    df = pd.DataFrame(rows, columns=["ym"] + header[:len(rows[0])-1])
    df.index = pd.PeriodIndex(pd.to_datetime(df["ym"], format="%Y%m"), freq="M")
    df = df.drop(columns=["ym"]).apply(pd.to_numeric, errors="coerce") / 100.0
    df = df.replace(-0.9999, np.nan)
    print(name, df.shape, df.index[0], df.index[-1], list(df.columns)[:8])
    return df

panel_spy = cb.load_panel(["SPY"], start="2005-01-01", end="2026-12-23")
spy_m = cb.to_monthly(panel_spy["SPY"].pct_change().dropna())

def finish_ls(rid, ls_gross, meta, turnover_series=None):
    ls = ls_gross.loc["2006-01":"2026-10"].dropna()
    idx = ls.index.intersection(spy_m.index); ls = ls.loc[idx]; spy = spy_m.loc[idx]
    strat = {}
    for bps in (5, 10, 20):
        if turnover_series is not None:
            to = turnover_series.reindex(idx).fillna(2.0)
            strat[bps] = ls - to * bps / 10000 - 0.005 / 12
        else:
            strat[bps] = ls - 2 * bps / 10000 - 0.005 / 12
    bear = cb.bear_mask_monthly(panel_spy["SPY"], list(idx))
    tpy = float((turnover_series.reindex(idx).mean() * 12)) if turnover_series is not None else 24.0
    out = cb.run_gate(strat[5], spy, freq="M", self_financing=False,
                      strat_by_cost={10: strat[10], 20: strat[20]},
                      turnover_per_year=tpy, bear=bear, has_short=True)
    out = cb.add_bear(out, strat[5], spy, bear)
    out["legs"] = int(2 * len(idx))
    out["cash_convention"] = "official LS, rebate=0 (self_financing=False), cash leg 0"
    out["turnover_per_year"] = tpy
    print("\n===", rid, "months", len(idx)); cb.summarize(out)
    cb.write_results("results_%s.json" % rid, out, meta)
    return out

# r854 industry momentum
ind = kf_csv("49_Industry_Portfolios")
# drop non-industry cols if any (Other etc keep as industry? KF 49 includes Other)
rets = ind.copy()
ls_vals, to_vals, months = [], [], []
prev_w = pd.Series(0.0, index=rets.columns)
for i in range(1, len(rets)):
    prev = rets.iloc[i-1].dropna()
    if len(prev) < 20: continue
    top = prev.nlargest(5).index; bot = prev.nsmallest(5).index
    w = pd.Series(0.0, index=rets.columns)
    w[top] = 0.2; w[bot] = -0.2
    r = (w * rets.iloc[i].fillna(0)).sum()
    ls_vals.append(r); months.append(rets.index[i])
    to_vals.append((w - prev_w).abs().sum()); prev_w = w
ls = pd.Series(ls_vals, index=pd.PeriodIndex(months, freq="M"))
to = pd.Series(to_vals, index=ls.index)
print("r854 ls", ls.loc["2006-01":"2026-10"].shape, "avg turnover/mo", to.loc["2006-01":"2026-10"].mean())
finish_ls("r854", ls, {"id": "r854", "rule": "KF49 top5-bot5 1m industry momentum"}, turnover_series=to)

specs = [("r855", "Portfolios_Formed_on_D-P", "hi"),
         ("r856", "Portfolios_Formed_on_RESVAR", "lo"),
         ("r857", "Portfolios_Formed_on_VAR", "lo"),
         ("r858", "Portfolios_Formed_on_AC", "lo"),
         ("r859", "Portfolios_Formed_on_NI", "lo")]
for rid, fname, side in specs:
    df = kf_csv(fname)
    cols = list(df.columns); print(rid, cols)
    lo_c = "Lo 10"
    hi_c = "Hi 10"
    ls = (df[hi_c] - df[lo_c]) if side == "hi" else (df[lo_c] - df[hi_c])
    finish_ls(rid, ls, {"id": rid, "file": fname, "long": hi_c if side=="hi" else lo_c,
                        "short": lo_c if side=="hi" else hi_c})
