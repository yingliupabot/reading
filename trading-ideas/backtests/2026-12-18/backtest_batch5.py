"""Batch5: r668 gold COT, r669 treasury COT, r670 BTC 4h EMA+VHF."""
import io, json, time, urllib.request, zipfile
import numpy as np, pandas as pd
import common_bt as cb
exec(open("backtest_batch2.py").read().split("# r647")[0])

UA = {"User-Agent": "Mozilla/5.0"}
def cot_series(kind, match):
    rows = []
    for y in range(2006, 2027):
        url = "https://www.cftc.gov/files/dea/history/%s_%d.zip" % (kind, y)
        try:
            req = urllib.request.Request(url, headers=UA)
            data = urllib.request.urlopen(req, timeout=60).read()
            z = zipfile.ZipFile(io.BytesIO(data))
            name = z.namelist()[0]
            df = pd.read_csv(io.BytesIO(z.read(name)), low_memory=False)
        except Exception as e:
            print(kind, y, "FAIL", e); continue
        cols = {c.strip().lower(): c for c in df.columns}
        name_c = cols[[k for k in cols if "market_and_exchange" in k][0]]
        date_c = cols[[k for k in cols if "report_date" in k and "yyyy" in k][0]]
        sub = df[df[name_c].str.contains(match, case=False, na=False)]
        if len(sub) == 0:
            print(kind, y, "no match"); continue
        rows.append(sub.assign(_date=pd.to_datetime(sub[date_c])))
        time.sleep(0.3)
    out = pd.concat(rows).sort_values("_date").drop_duplicates("_date")
    print(kind, match, len(out), out["_date"].min(), out["_date"].max())
    print([c for c in out.columns if "M_Money" in c or "Asset_Mgr" in c or "Open_Interest" in c][:12])
    return out

def cot_strategy(rid, df, long_c, short_c, oi_c, ticker):
    s = pd.DataFrame({"date": df["_date"].values,
                      "net": (df[long_c].values - df[short_c].values) / df[oi_c].values})
    s = s.dropna().sort_values("date")
    s["pct"] = s["net"].rolling(52).rank(pct=True)
    s["pos"] = (s["pct"] > 0.5).astype(float)
    # release Friday after Tuesday report: position effective next Monday (date+6d approx, use date+3=Friday close decision, held from next trading day)
    s["eff"] = s["date"] + pd.Timedelta(days=3)
    switches = int((s["pos"].diff().abs() > 0).sum())
    print(rid, "switches", switches, "weeks", len(s), "in-market share", s["pos"].mean())
    panel = cb.load_panel([ticker, "SPY"], start="2006-01-01", end="2026-12-17")
    ret = panel[ticker].pct_change()
    pos = pd.Series(0.0, index=ret.index)
    eff = s.set_index("eff")["pos"]
    pos = eff.reindex(ret.index, method="ffill").fillna(0.0)
    held = pos.shift(1)
    legs = int((held.diff().abs() > 0).sum())
    finish_daily(rid, lambda bps: pos_returns(held, ret, bps), legs,
                 {"id": rid, "switches": switches, "turnover_total": legs})

gold = cot_series("fut_disagg_txt", "GOLD - COMMODITY EXCHANGE")
cot_strategy("r668", gold, "M_Money_Positions_Long_All", "M_Money_Positions_Short_All",
             "Open_Interest_All", "GLD")
treas = cot_series("fut_fin_txt", "10-YEAR U.S. TREASURY NOTES|UST 10Y NOTE")
cot_strategy("r669", treas, "Asset_Mgr_Positions_Long_All", "Asset_Mgr_Positions_Short_All",
             "Open_Interest_All", "TLT")

# r670 BTC 4h
bars = []
start = int(pd.Timestamp("2017-08-01", tz="UTC").timestamp() * 1000)
while True:
    url = ("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=4h"
           "&limit=1000&startTime=%d" % start)
    data = json.loads(urllib.request.urlopen(url, timeout=60).read())
    if not data: break
    bars += data
    start = data[-1][0] + 1
    if len(data) < 1000: break
    time.sleep(0.2)
btc = pd.DataFrame(bars, columns=["t", "o", "h", "l", "c", "v", "ct", "qv", "n", "tb", "tq", "x"])
btc.index = pd.to_datetime(btc["t"], unit="ms", utc=True).tz_localize(None)
btc = btc[~btc.index.duplicated()].sort_index()
close = btc["c"].astype(float)
print("BTC 4h", len(close), close.index[0], close.index[-1])
ema20 = close.ewm(span=20, adjust=False).mean(); ema50 = close.ewm(span=50, adjust=False).mean()
vhf = (close - close.shift(28)).abs() / close.diff().abs().rolling(28).sum()
pos = ((ema20 > ema50) & (vhf > 0.4)).astype(float)
held = pos.shift(1)
ret = close.pct_change()
# daily aggregation for gate (crypto daily freq, split 80/20)
def make(bps):
    dw = held.diff().abs().fillna(0)
    r = held * ret - dw * bps / 10000
    return r.resample("D").apply(lambda x: float(np.prod(1 + x.dropna()) - 1))
legs = int((held.diff().abs() > 0).sum())
print("r670 legs", legs)
strat = {bps: make(bps).dropna() for bps in (5, 10, 20)}
panel_spy = cb.load_panel(["SPY"], start="2017-01-01", end="2026-12-17")
spy_d = panel_spy["SPY"].pct_change().dropna()
idx = strat[5].index.intersection(spy_d.index)
strat = {k: v.loc[idx] for k, v in strat.items()}; spy = spy_d.loc[idx]
bear = cb.bear_mask_daily(panel_spy["SPY"], idx)
out = cb.run_gate(strat[5], spy, freq="D", strat_by_cost={10: strat[10], 20: strat[20]},
                  turnover_per_year=legs / (len(idx)/252), bear=bear)
out = cb.add_bear(out, strat[5], spy, bear); out["legs"] = legs
out["cash_convention"] = "cash earns 0 in crypto account (conservative, no RF)"
print("\n=== r670"); cb.summarize(out)
cb.write_results("results_r670.json", out, {"id": "r670"})
