"""r14-stride: STRIDE Turtle 55/20 across 8 core macro ETFs, 1x, no leverage.
Pre-registered in PRE_REGISTER.md (+ execution-note addendum).
Signal close s -> execute close s+1. Entry: close > prior-55d highest high AND close > SMA200.
Exit: close < prior-20d lowest low OR close < highest-high-since-entry - 2N (N = ATR20).
Sizing at signal: w = min(1%/(N/close), 25%, room to 100%); room < 2% -> skip entry.
Weights fixed at entry; no pyramiding. Cost 5bps on entry/exit notional.
OHLC adjusted by AdjClose/Close factor.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report

ASSETS = ["SPY", "EFA", "IEF", "TLT", "GLD", "SLV", "DBC", "UUP"]

def load(t):
    d = pd.read_csv(f"{t}_ohlc.csv", index_col=0, parse_dates=True)
    f = d["AdjClose"] / d["Close"]
    return pd.DataFrame({
        "close": d["AdjClose"],
        "high": d["High"] * f,
        "low": d["Low"] * f,
    })

spy_px = load("SPY")["close"]
cal = spy_px.loc["2006-01-03":"2026-10-30"].index
spy_ret = spy_px.pct_change()

data = {}
for a in ASSETS:
    df = load(a).reindex(cal)
    c, h, l = df["close"], df["high"], df["low"]
    prev_c = c.shift(1)
    tr = pd.concat([h - l, (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 20, adjust=False, min_periods=20).mean()
    data[a] = {
        "close": c, "high": h, "low": l, "ret": c.pct_change(),
        "atr": atr,
        "sma200": c.rolling(200).mean(),
        "hh55": h.rolling(55).max().shift(1),
        "ll20": l.rolling(20).min().shift(1),
    }
    print(a, "first valid signal day:",
          data[a]["sma200"].first_valid_index().date() if data[a]["sma200"].first_valid_index() is not None else None)

# state per asset
st = {a: {"active": False, "w": 0.0, "N": None, "hh": None} for a in ASSETS}
pending = {}   # asset -> ("enter", w, N) | ("exit",)
strat = pd.Series(0.0, index=cal)
trades = 0
entries = exits = 0

for i, d in enumerate(cal):
    if i == 0:
        continue
    # 1. today's return from positions active during day d (entered at close < d,
    #    not exited at close < d); costs for executions happening at close d.
    r_today = 0.0
    cost_today = 0.0
    for a in ASSETS:
        if st[a]["active"]:
            r_today += st[a]["w"] * data[a]["ret"].loc[d]
    for a, p in list(pending.items()):
        if p[0] == "enter":
            cost_today += p[1] * 0.0005
        else:
            cost_today += st[a]["w"] * 0.0005
    strat.loc[d] = r_today - cost_today
    # 2. apply executions at close d
    entered_today = set()
    for a, p in list(pending.items()):
        if p[0] == "enter":
            st[a] = {"active": True, "w": p[1], "N": p[2], "hh": data[a]["high"].loc[d]}
            entered_today.add(a)
            entries += 1
        else:
            st[a] = {"active": False, "w": 0.0, "N": None, "hh": None}
            exits += 1
        trades += 1
    pending = {}
    # 3. signals at close d for execution at close d+1 (skip if no next day)
    if i + 1 >= len(cal):
        break
    # room: 1 - sum of weights active after today's executions
    room = 1.0 - sum(st[a]["w"] for a in ASSETS if st[a]["active"])
    for a in ASSETS:
        dd = data[a]
        c, hh55, ll20, sma, atr, hi = (dd["close"].loc[d], dd["hh55"].loc[d],
                                       dd["ll20"].loc[d], dd["sma200"].loc[d],
                                       dd["atr"].loc[d], dd["high"].loc[d])
        if st[a]["active"]:
            if a not in entered_today:
                st[a]["hh"] = max(st[a]["hh"], hi)
                if pd.notna(ll20) and c < ll20:
                    pending[a] = ("exit",)
                elif pd.notna(st[a]["hh"]) and pd.notna(atr) and c < st[a]["hh"] - 2 * st[a]["N"]:
                    pending[a] = ("exit",)
        else:
            if (pd.notna(hh55) and pd.notna(sma) and pd.notna(atr)
                    and c > hh55 and c > sma and atr > 0):
                w = min(0.01 / (atr / c), 0.25, room)
                if w >= 0.02:
                    pending[a] = ("enter", w, atr)
                    room -= w

print("entries:", entries, "exits:", exits, "trades:", trades)
strat = strat.loc["2006-01-03":"2026-10-30"]
spy_base = spy_ret.loc[strat.index]
print("strat daily n:", len(strat.dropna()), "nonzero days:", int((strat != 0).sum()))

out = report("r14-stride", strat, strat, 252, spy_px, spy_base, trades,
             "2006-01-03->2026-10-30")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_stride.json", "w"), indent=2, ensure_ascii=False)
