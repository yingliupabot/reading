"""r16-darvas: Darvas Box Theory (3-day confirmed box, breakout + volume).
Pre-registered in PRE_REGISTER.md. Per-stock state machine -> round trips ->
portfolio (max 5 positions, 20% each, same-day signals ranked by breakout
magnitude). Buy: close breaks confirmed box top with volume > 20d avg volume,
entry next day open. Stop: box bottom x 0.99; new higher box while holding moves
the stop up to the new box bottom x 0.99. Exit: low touches stop (at stop, or at
open if gapped through) or close breaks the box bottom. Cash earns 0%.
Costs: 5bps one-way on traded notional, deducted from cash at execution.
"""
import pandas as pd, numpy as np, json, sys, pickle
sys.path.insert(0, ".")
from lib import report

with open("panel_ohlcv.pkl", "rb") as f:
    raw = pickle.load(f)
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
cal = spy_px.index
n = len(cal)
tickers = sorted(raw.keys())
tix = {t: j for j, t in enumerate(tickers)}

def load_matrices():
    P = np.full((n, len(tickers)), np.nan)
    O = np.full((n, len(tickers)), np.nan)
    H = np.full((n, len(tickers)), np.nan)
    L = np.full((n, len(tickers)), np.nan)
    V = np.full((n, len(tickers)), np.nan)
    for j, t in enumerate(tickers):
        d = raw[t].copy()
        d.index = pd.to_datetime(d.index)
        fac = (d["Adj Close"] / d["Close"]).to_numpy()
        df = pd.DataFrame({
            "P": d["Adj Close"].to_numpy(), "O": d["Open"].to_numpy() * fac,
            "H": d["High"].to_numpy() * fac, "L": d["Low"].to_numpy() * fac,
            "V": d["Volume"].to_numpy(),
        }, index=d.index).reindex(cal)
        P[:, j] = df["P"].to_numpy(); O[:, j] = df["O"].to_numpy()
        H[:, j] = df["H"].to_numpy(); L[:, j] = df["L"].to_numpy()
        V[:, j] = df["V"].to_numpy()
    return (pd.DataFrame(P, index=cal).ffill().to_numpy(),
            pd.DataFrame(O, index=cal).ffill().to_numpy(),
            pd.DataFrame(H, index=cal).ffill().to_numpy(),
            pd.DataFrame(L, index=cal).ffill().to_numpy(),
            pd.DataFrame(V, index=cal).to_numpy())

P, O, H, L, V = load_matrices()
high52 = pd.DataFrame(H, index=cal).rolling(252, min_periods=252).max().shift(1).to_numpy()
vol20 = pd.DataFrame(V, index=cal).rolling(20, min_periods=20).mean().to_numpy()

def scan_stock(j):
    """Round trips for one stock. cur_bot = box bottom defining the live stop
    (separate from the box currently being formed, so a new higher high mid-hold
    cannot wipe out the live stop)."""
    trips = []
    top_cand = None; top_days = 0
    bot_min = np.inf; bot_days = 0
    box_top = None; box_bot = None; armed = False
    holding = False; stop = None; cur_bot = None
    entry_px = None; entry_idx = None; mag = None
    for i in range(252, n - 1):
        h, l, c, o, v = H[i, j], L[i, j], P[i, j], O[i, j], V[i, j]
        if np.isnan(h) or np.isnan(c):
            continue
        # --- holding exit checks (live stop from cur_bot) ---
        if holding:
            if l <= stop:
                ex_px = stop if o > stop else o
                trips.append({"entry_idx": entry_idx, "entry_px": entry_px,
                              "exit_idx": i, "exit_px": ex_px, "mag": mag})
                holding = False; stop = None; cur_bot = None
                top_cand = None; top_days = 0; bot_min = np.inf; bot_days = 0
                box_top = None; box_bot = None; armed = False
            elif c < cur_bot:
                trips.append({"entry_idx": entry_idx, "entry_px": entry_px,
                              "exit_idx": i, "exit_px": c, "mag": mag})
                holding = False; stop = None; cur_bot = None
                top_cand = None; top_days = 0; bot_min = np.inf; bot_days = 0
                box_top = None; box_bot = None; armed = False
        # --- armed breakout -> buy signal (entry tomorrow open) ---
        # NOTE: this must be checked BEFORE the formation logic below: a close
        # above the box top necessarily has High > top_cand, which the formation
        # logic would otherwise treat as "new high, void the box". Once the box
        # is complete (armed), a close above the top IS the buy signal, not a
        # new box. (Before the bottom is confirmed, a break of the top does void
        # the box — handled in the formation branch.)
        if armed and not holding:
            if c > box_top and v > vol20[i, j]:
                ep = O[i + 1, j]
                if not np.isnan(ep):
                    holding = True
                    entry_idx = i + 1; entry_px = ep
                    stop = box_bot * 0.99; cur_bot = box_bot
                    mag = (c - box_top) / box_top
                # box consumed: reset formation so a fresh (trailing) box can
                # form from the breakout day's new 52-week high
                armed = False
                top_cand = None; top_days = 0; bot_min = np.inf; bot_days = 0
                box_top = None; box_bot = None
        # --- box formation ---
        if top_cand is None:
            if h > high52[i, j]:
                top_cand = h; top_days = 0; bot_min = np.inf; bot_days = 0
        else:
            if h > top_cand:
                top_cand = h; top_days = 0; bot_min = np.inf; bot_days = 0
                box_top = None; box_bot = None; armed = False
            else:
                top_days += 1
                if l < bot_min:
                    bot_min = l; bot_days = 0
                else:
                    bot_days += 1
                if top_days >= 3 and box_top is None:
                    box_top = top_cand
                if box_top is not None and bot_days >= 3 and box_bot is None:
                    box_bot = bot_min; armed = True
        # --- trailing stop: new higher box completed while holding ---
        if holding and armed and box_bot is not None:
            new_stop = box_bot * 0.99
            if new_stop > stop:
                stop = new_stop; cur_bot = box_bot
            armed = False
    if holding:
        trips.append({"entry_idx": entry_idx, "entry_px": entry_px,
                      "exit_idx": n - 1, "exit_px": P[n - 1, j], "mag": mag})
    return trips

all_trips = []
for j, t in enumerate(tickers):
    for x in scan_stock(j):
        x["ticker"] = t
        all_trips.append(x)
print("round trips:", len(all_trips))

by_entry = {}
for x in all_trips:
    by_entry.setdefault(x["entry_idx"], []).append(x)
exits = {}
for x in all_trips:
    exits.setdefault(x["exit_idx"], []).append(x)

cash = 1.0
pos = {}   # ticker -> shares
trades = 0
acct_val = np.full(n, np.nan)
for i in range(n):
    if i in exits:
        for x in exits[i]:
            t = x["ticker"]
            if t in pos:
                sh = pos.pop(t)
                cash += sh * x["exit_px"] * (1 - 0.0005)
                trades += 1
    if i in by_entry:
        cands = sorted(by_entry[i], key=lambda z: -z["mag"])
        acct_prev = cash + sum(sh * P[i - 1, tix[t]] for t, sh in pos.items()) if i > 0 else cash
        for x in cands:
            if len(pos) >= 5:
                break
            t = x["ticker"]
            if t in pos:
                continue
            sh = 0.20 * acct_prev / x["entry_px"]
            cs = sh * x["entry_px"]
            if cash < cs * 1.0005:
                continue
            cash -= cs * 1.0005
            pos[t] = sh
            trades += 1
    acct_val[i] = cash + sum(sh * P[i, tix[t]] for t, sh in pos.items())

acct_s = pd.Series(acct_val, index=cal)
strat_daily = acct_s.pct_change(fill_method=None).dropna()
# trim the all-cash prefix (identically zero returns before the first position)
first_pos = int(np.argmax(acct_val != 1.0))
strat_daily = strat_daily.iloc[first_pos:]
print("trades:", trades, "| strat daily n:", len(strat_daily),
      strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_d = strat_daily
spy_d = spy_px.pct_change(fill_method=None).reindex(strat_daily.index).fillna(0.0)

out = report("r16-darvas", strat_daily, strat_d, 252, spy_px, spy_d, trades,
             "2006-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_darvas.json", "w"), indent=2, ensure_ascii=False)
