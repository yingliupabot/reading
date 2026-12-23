"""r868 correction: perp prices + funding + weekend aggregation to SPY days.
Original spot/no-funding run t=4.03 was an upper bound omitting funding
(author reported funding drag) and dropping weekend crypto returns.
This is implementation correction to source (perp), not parameter rescue."""
import io, os, urllib.request, zipfile
import numpy as np, pandas as pd
import common_bt as cb

def fetch_zip_series(kind, symbol):
    cache = os.path.join("_work", f"binance_{kind}_{symbol}.csv")
    if os.path.exists(cache):
        s = pd.read_csv(cache, index_col=0, parse_dates=True).iloc[:,0]
        print(kind, symbol, "cache", len(s), s.index[0], s.index[-1]); return s
    rows = {}
    for year in range(2019, 2027):
        for month in range(1, 13):
            if year == 2026 and month > 11: continue
            if kind == "perp":
                path = f"data/futures/um/monthly/klines/{symbol}/1d/{symbol}-1d-{year}-{month:02d}.zip"
            else:
                path = f"data/futures/um/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{year}-{month:02d}.zip"
            try:
                data = urllib.request.urlopen("https://data.binance.vision/"+path, timeout=30).read()
            except Exception:
                continue
            z = zipfile.ZipFile(io.BytesIO(data))
            txt = z.read(z.namelist()[0]).decode()
            for line in txt.strip().splitlines()[1:]:
                p = line.split(",")
                ts = int(p[0]);  ts = ts//1000 if ts > 10**14 else ts
                val = float(p[4]) if kind == "perp" else float(p[2])
                if kind == "funding":
                    # sum funding payments per calendar day
                    d = pd.to_datetime(ts, unit="ms").normalize()
                    rows[d] = rows.get(d, 0.0) + val
                else:
                    rows[pd.to_datetime(ts, unit="ms").normalize()] = val
    s = pd.Series(rows).sort_index()
    s.to_csv(cache)
    print(kind, symbol, len(s), s.index[0], s.index[-1])
    return s

btc = fetch_zip_series("perp", "BTCUSDT"); eth = fetch_zip_series("perp", "ETHUSDT")
fbtc = fetch_zip_series("funding", "BTCUSDT"); feth = fetch_zip_series("funding", "ETHUSDT")
px = pd.DataFrame({"BTC": btc, "ETH": eth}).dropna()
fund = pd.DataFrame({"BTC": fbtc, "ETH": feth}).reindex(px.index).fillna(0.0)
px = px.loc[:"2026-11-30"]; fund = fund.loc[px.index]
print("px", px.shape, px.index[0], px.index[-1], "funding mean/day", fund.mean().to_dict())

rets = px.pct_change()
logret40 = np.log(px/px.shift(40))
smas = {n: px.rolling(n).mean() for n in (35,40,45,50)}
vol30 = rets.rolling(30).std()*np.sqrt(365)
weights = pd.DataFrame(0.0, index=px.index, columns=["BTC","ETH"])
for i in range(len(px)):
    if i < 50: continue
    lr = logret40.iloc[i]
    if lr.isna().any(): continue
    leader, laggard = lr.idxmax(), lr.idxmin()
    vl = sum(1 for n in (35,40,45,50) if px[leader].iloc[i] > smas[n][leader].iloc[i])/4
    vs = sum(1 for n in (35,40,45,50) if px[laggard].iloc[i] < smas[n][laggard].iloc[i])/4
    wl = vl*min(0.40/vol30[leader].iloc[i], 2) if vol30[leader].iloc[i] > 0 else 0
    ws = vs*min(0.40/vol30[laggard].iloc[i], 2) if vol30[laggard].iloc[i] > 0 else 0
    if wl+ws > 2.9: wl *= 2.9/(wl+ws); ws *= 2.9/(wl+ws)
    weights.loc[px.index[i], leader] = wl
    weights.loc[px.index[i], laggard] = -ws

panel_spy = cb.load_panel(["SPY"], start="2005-01-01", end="2026-12-23")
spy_d = panel_spy["SPY"].pct_change()

def strat_daily_calendar(bps, with_funding=True):
    w = weights.shift(1)
    cash = (1 - w.clip(lower=0).sum(axis=1)).clip(lower=0)
    rf_s = cb.rf_series(px.index)
    r = (w*rets).sum(axis=1) + cash*rf_s
    if with_funding:
        r = r - (w*fund).sum(axis=1)  # long pays positive funding, short receives
    dw = weights.diff().abs().sum(axis=1).shift(1).fillna(0)
    return r - dw*bps/10000

def aggregate_to_spy(r_cal):
    """Compound calendar-day strat returns over (prev SPY day, curr SPY day]."""
    idx = spy_d.index.intersection(
        pd.date_range(px.index[60], px.index[-1], freq="D"))
    # SPY days within crypto window
    spy_days = [d for d in spy_d.index if px.index[60] <= d <= px.index[-1]]
    out = {}
    prev = None
    for d in spy_days:
        seg = r_cal.loc[(r_cal.index > prev) & (r_cal.index <= d)] if prev is not None else r_cal.loc[r_cal.index <= d]
        if len(seg): out[d] = float(np.prod(1+seg.values)-1)
        prev = d
    return pd.Series(out)

for label, wf in [("with_funding", True), ("no_funding_diag", False)]:
    strat = {bps: aggregate_to_spy(strat_daily_calendar(bps, wf)) for bps in (5,10,20)}
    idx = strat[5].index.intersection(spy_d.index)
    strat = {k: v.loc[idx] for k,v in strat.items()}; spy_r = spy_d.loc[idx]
    bear = cb.bear_mask_daily(panel_spy["SPY"], idx)
    turn = float(weights.diff().abs().sum(axis=1).sum()/(len(px)/365))
    out = cb.run_gate(strat[5], spy_r, freq="D", strat_by_cost={10:strat[10],20:strat[20]},
                      turnover_per_year=turn, bear=bear, has_short=True)
    out = cb.add_bear(out, strat[5], spy_r, bear)
    out["legs"] = int((weights.diff().abs() > 1e-9).sum().sum())
    out["cash_convention"] = "CASH=max(0,1-long); perp funding charged on signed weights, short rebate 0"
    out["turnover_per_year"] = turn
    print("\n=== r868", label, "days", len(idx), "turnover/yr", round(turn,2))
    cb.summarize(out)
    if wf:
        cb.write_results("results_r868.json", out,
                         {"id":"r868","rule":"BTC/ETH leader laggard perp+funding, weekend-aggregated",
                          "spot_no_funding_upper_bound_t": 4.03})
