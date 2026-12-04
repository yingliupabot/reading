"""r73 BTC US-hours holding: long 09:30-16:00 ET on NYSE days. See PRE_REGISTER_r66.md."""
import pandas as pd, numpy as np, json, os, sys, zipfile, datetime
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "..", "btc1m")
COST = 0.0005
NY = ZoneInfo("America/New_York")
UTC = ZoneInfo("UTC")

def load_day_closes(d):
    """Return dict {open_timestamp_ms: close} for one UTC date."""
    p = os.path.join(DATA, f"BTCUSDT-1m-{d.isoformat()}.zip")
    if not os.path.exists(p):
        return None
    z = zipfile.ZipFile(p)
    out = {}
    prev_close = None
    for ln in z.read(z.namelist()[0]).decode().splitlines():
        f = ln.split(",")
        ts = int(f[0])
        while ts > 9999999999999:
            ts //= 1000
        vol = float(f[5])
        cl = float(f[4])
        if vol == 0 and prev_close is not None:
            cl = prev_close
        out[ts] = cl
        prev_close = cl
    return out

# sanity: print a few conversions
for probe in ("2026-01-15", "2026-07-15", "2020-03-12"):
    dt = datetime.datetime.fromisoformat(probe)
    t1 = datetime.datetime(dt.year, dt.month, dt.day, 9, 30, tzinfo=NY).astimezone(UTC)
    t2 = datetime.datetime(dt.year, dt.month, dt.day, 16, 0, tzinfo=NY).astimezone(UTC)
    print(f"{probe}: 09:30 ET = {t1} UTC, 16:00 ET = {t2} UTC")

spy_px = pd.read_csv(os.path.join(BASE, "..", "r69", "SPY_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
us_days = [d.date() for d in spy_px.index if datetime.date(2017, 8, 18) <= d.date() <= datetime.date(2026, 12, 3)]
print(f"US trading days in window: {len(us_days)} first={us_days[0]} last={us_days[-1]}")

results, missing, skipped = [], [], 0
for d in us_days:
    t1 = datetime.datetime(d.year, d.month, d.day, 9, 30, tzinfo=NY).astimezone(UTC)
    t2 = datetime.datetime(d.year, d.month, d.day, 16, 0, tzinfo=NY).astimezone(UTC)
    day = load_day_closes(d)
    if day is None:
        missing.append(d.isoformat())
        results.append((d, 0.0, 0.0))
        continue
    ms1 = int(t1.timestamp() * 1000)
    ms2 = int(t2.timestamp() * 1000)
    if ms1 not in day or ms2 not in day:
        skipped += 1
        results.append((d, 0.0, 0.0))
        continue
    gross = day[ms2] / day[ms1] - 1
    results.append((d, gross - 2 * COST, gross))

df = pd.DataFrame(results, columns=["date", "ret", "gross"])
df["date"] = pd.to_datetime(df["date"])
strat = pd.Series(df["ret"].values, index=df["date"])
print(f"trades: {len(df)}  missing days: {missing}  skipped (bar absent): {skipped}")
print(f"gross mean daily ret: {df['gross'].mean():.6f}  net: {df['ret'].mean():.6f}")
print(f"positive days: {(df['gross']>0).mean():.3f}")

spy_px_cal = spy_px.reindex(strat.index, method="ffill")
spy_a = spy_px_cal.pct_change().dropna()
spy_a = spy_a.loc[strat.index.intersection(spy_a.index)]
strat = strat.loc[spy_a.index]
print(f"strategy daily obs: {len(strat)}  split date (80%): {strat.index[int(len(strat)*0.8)].date()}")

res = lib.report("r73-btc-us-hours", strat, strat, 365, spy_px_cal, spy_a,
                 len(df), "2017-08->2026-12", strat_freq=365, spy_freq=365)
btc = pd.read_csv(os.path.join(BASE, "..", "r74", "BTC_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
btc_r = btc.pct_change().dropna()
_cb = strat.index.intersection(btc_r.index)
res["btc_bh"] = {"window": "2018-02->2026-12", "sharpe": lib.sharpe(btc_r.loc[_cb], 365),
                 "cum": lib.cumret(btc_r.loc[_cb]), "maxdd": lib.maxdd(btc_r.loc[_cb])}
res["gross_sharpe"] = lib.sharpe(df.set_index("date")["gross"].loc[strat.index], 365)
print(json.dumps(res, indent=2, default=str))
with open(os.path.join(BASE, "results_r66.json"), "w") as f:
    json.dump(res, f, indent=2, default=str)
