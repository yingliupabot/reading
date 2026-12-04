"""r70 BTC Crabel ORB (intraday, flat overnight). See PRE_REGISTER_r63.md."""
import pandas as pd, numpy as np, json, os, sys, zipfile, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "..", "btc1m")
COST = 0.0005

def load_day(d):
    p = os.path.join(DATA, f"BTCUSDT-1m-{d.isoformat()}.zip")
    if not os.path.exists(p):
        return None
    z = zipfile.ZipFile(p)
    lines = z.read(z.namelist()[0]).decode().splitlines()
    rows = []
    for ln in lines:
        f = ln.split(",")
        ts = int(f[0])
        while ts > 9999999999999:
            ts //= 1000
        rows.append((ts, float(f[1]), float(f[2]), float(f[3]), float(f[4]), float(f[5])))
    a = np.array(rows, dtype=float)
    # clean zero-volume bars: o/h/l/c := prev close
    vol = a[:, 5]
    close = a[:, 4].copy()
    for i in range(len(a)):
        if vol[i] == 0 and i > 0:
            a[i, 1:5] = close[i-1]
    return a  # ts, open, high, low, close, volume

start, end = datetime.date(2017, 8, 18), datetime.date(2026, 12, 3)
results = []  # (date, ret_net, ret_gross, side) side: 1 long, -1 short, 0 none
trades = 0
wins = 0
missing = []
d = start
while d <= end:
    a = load_day(d)
    if a is None:
        missing.append(d.isoformat())
        results.append((d, 0.0, 0.0, 0))
        d += datetime.timedelta(days=1)
        continue
    if len(a) < 31:
        results.append((d, 0.0, 0.0, 0))
        d += datetime.timedelta(days=1)
        continue
    or_high = a[:30, 2].max()
    or_low = a[:30, 3].min()
    side, entry = 0, None
    exit_px, exit_reason = None, None
    for i in range(30, len(a)):
        hi, lo, cl = a[i, 2], a[i, 3], a[i, 4]
        if side == 0:
            if hi >= or_high:
                side, entry = 1, or_high
                if lo <= or_low:  # same bar hits opposite extreme: stopped immediately
                    exit_px, exit_reason = or_low, "stop"
                    break
            elif lo <= or_low:
                side, entry = -1, or_low
                if hi >= or_high:
                    exit_px, exit_reason = or_high, "stop"
                    break
        elif side == 1 and lo <= or_low:
            exit_px, exit_reason = or_low, "stop"
            break
        elif side == -1 and hi >= or_high:
            exit_px, exit_reason = or_high, "stop"
            break
    if side != 0 and exit_px is None:
        exit_px, exit_reason = a[-1, 4], "eod"
    if side == 0:
        results.append((d, 0.0, 0.0, 0))
    else:
        gross = (exit_px / entry - 1) * side
        net = gross - 2 * COST
        trades += 1
        if net > 0:
            wins += 1
        results.append((d, net, gross, side))
    d += datetime.timedelta(days=1)

print(f"days: {len(results)}  trades: {trades}  win rate: {wins/max(trades,1):.3f}  missing: {missing}")
df = pd.DataFrame(results, columns=["date", "ret", "gross", "side"])
df["date"] = pd.to_datetime(df["date"])
strat = pd.Series(df["ret"].values, index=df["date"])
print(f"gross mean daily ret: {df['gross'].mean():.6f}  net: {df['ret'].mean():.6f}")
print(f"trade days: {(df['side']!=0).sum()}  long={(df['side']==1).sum()} short={(df['side']==-1).sum()}")

spy_px = pd.read_csv(os.path.join(BASE, "..", "r69", "SPY_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
spy_px_cal = spy_px.reindex(strat.index, method="ffill")
spy_a = spy_px_cal.pct_change().dropna()
spy_a = spy_a.loc[strat.index.intersection(spy_a.index)]
strat = strat.loc[spy_a.index]
print(f"strategy daily obs: {len(strat)}  split date (80%): {strat.index[int(len(strat)*0.8)].date()}")

res = lib.report("r70-btc-crabel-orb", strat, strat, 365, spy_px_cal, spy_a,
                 trades, "2017-08->2026-12", strat_freq=365, spy_freq=365)
btc = pd.read_csv(os.path.join(BASE, "..", "r74", "BTC_daily.csv"), index_col=0, parse_dates=True)["Adj Close"]
btc_r = btc.pct_change().dropna()
_common_btc = strat.index.intersection(btc_r.index)  # BTC daily starts 2018-02-01
btc_r = btc_r.loc[_common_btc]
res["btc_bh"] = {"window": "2018-02->2026-12", "sharpe": lib.sharpe(btc_r, 365), "cum": lib.cumret(btc_r), "maxdd": lib.maxdd(btc_r)}
res["win_rate"] = wins / max(trades, 1)
res["gross_sharpe"] = lib.sharpe(df.set_index("date")["gross"].loc[strat.index], 365)
print(json.dumps(res, indent=2, default=str))
with open(os.path.join(BASE, "results_r63.json"), "w") as f:
    json.dump(res, f, indent=2, default=str)
