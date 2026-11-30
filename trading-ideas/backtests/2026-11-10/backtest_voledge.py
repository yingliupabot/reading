"""r14-vol-edge: Volatility Edge dual-signal VIX ETN strategy.
Pre-registered rules in PRE_REGISTER.md. Signal close t -> position held t+1.
Short leg: SVXY (-1x thru 2018-02-27 close, -0.5x from 2018-02-28 -> 2x dollars).
Long leg: VIXY (1x). Cash: 0. Band +-2pp on instrument dollar weight. Cost 5bps one-way.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import load_daily, report, sharpe, cumret, maxdd

BASE = "."
spy = load_daily("SPY")
vix = pd.read_csv("VIX_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
vix3m = pd.read_csv("VIX3M_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
svxy = pd.read_csv("SVXY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
vixy = pd.read_csv("VIXY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

# master calendar: SPY trading days, window start 2011-10-04 (SVXY inception)
start = pd.Timestamp("2011-10-04")
end = pd.Timestamp("2026-10-30")
cal = spy.loc[start:end].index
for name, s in [("VIX", vix), ("VIX3M", vix3m), ("SVXY", svxy), ("VIXY", vixy)]:
    miss = cal.difference(s.index)
    print(name, "missing on SPY days:", len(miss), miss[:5].tolist() if len(miss) else "")
    assert len(miss) == 0, name

spy_r = spy.pct_change()
# align everything to the master calendar before any comparison
vix = vix.reindex(cal)
vix3m = vix3m.reindex(cal)
svxy = svxy.reindex(cal)
vixy = vixy.reindex(cal)
spy = spy.reindex(cal)
spy_r = spy_r.reindex(cal)
# eRV30: 10-day rolling std of SPY daily returns ending day t
erv = spy_r.rolling(10).std() * np.sqrt(252) * 100
evrp = vix - erv
contango = vix < vix3m

svxy_r = svxy.pct_change()
vixy_r = vixy.pct_change()

SWITCH = pd.Timestamp("2018-02-28")  # SVXY -1x -> -0.5x from this date

rows = []
pos = None          # ('short'|'long'|None, dollar weight)
trades = 0
mix = {"short": 0, "long": 0, "cash": 0}
deployed = []
for t in cal:
    if pd.isna(evrp.loc[t]) or pd.isna(vix.loc[t]) or pd.isna(vix3m.loc[t]):
        continue
    e = evrp.loc[t]
    c = bool(contango.loc[t])
    vx = float(vix.loc[t])
    if e > 0 and c:
        tgt = ("short", vx / 100.0)
    elif e <= 0 and c:
        tgt = ("short", 0.5 * vx / 100.0)
    elif e <= 0 and not c:
        tgt = ("long", vx / 100.0)
    else:
        tgt = ("cash", 0.0)
    # dollar weight of target instrument
    mult = 2.0 if (tgt[0] == "short" and t >= SWITCH) else 1.0
    tgt_w = tgt[1] * mult
    cur_w = 0.0 if pos is None else pos[1]
    cur_kind = None if pos is None else pos[0]
    if pos is None or cur_kind != tgt[0] or abs(tgt_w - cur_w) > 0.02:
        # trade: exit old instrument fully, enter new
        cost = (abs(cur_w) + abs(tgt_w)) * 0.0005 if pos is not None and cur_kind != tgt[0] else abs(tgt_w - cur_w) * 0.0005
        if pos is None:
            cost = abs(tgt_w) * 0.0005
        trades += 1
        pos = (tgt[0], tgt_w)
        cost_today = cost
    else:
        cost_today = 0.0
    mix[tgt[0] if tgt[0] in ("short", "long") else "cash"] += 1
    deployed.append(abs(pos[1]) if pos else 0.0)
    rows.append((t, pos[0], pos[1], cost_today))

sig = pd.DataFrame(rows, columns=["date", "kind", "w", "cost"]).set_index("date")
# strategy daily return: position set at close t earns instrument return t -> t+1, minus cost at t
ret = pd.Series(index=sig.index, dtype=float)
for i, t in enumerate(sig.index):
    nxt = sig.index[i + 1] if i + 1 < len(sig) else None
    if nxt is None:
        continue
    k, w = sig.loc[t, "kind"], sig.loc[t, "w"]
    if k == "short":
        r = svxy_r.loc[nxt]
    elif k == "long":
        r = vixy_r.loc[nxt]
    else:
        r = 0.0
    # index by REALIZATION date (nxt) so baseline + bear mask align on the same day
    ret.loc[nxt] = w * r - sig.loc[t, "cost"]
ret = ret.dropna()
# align SPY baseline to same days
spy_base = spy_r.loc[ret.index]
print("n days:", len(ret), "trades:", trades)
print("mix:", mix, "avg deployed $ weight:", round(float(np.mean(deployed)), 4))
print("volmageddon check:")
for d in ["2018-02-01", "2018-02-02", "2018-02-05", "2018-02-06"]:
    ts = pd.Timestamp(d)
    if ts in sig.index:
        print(" ", d, sig.loc[ts].to_dict(), "VIX", round(float(vix.loc[ts]), 2),
              "VIX3M", round(float(vix3m.loc[ts]), 2), "eVRP", round(float(evrp.loc[ts]), 2))

out = report("r14-vol-edge", ret, ret, 252, spy, spy_base, trades,
             "2011-10-04->2026-10-30")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_voledge.json", "w"), indent=2, ensure_ascii=False)
sig.to_csv("signals_voledge.csv")
