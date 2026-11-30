"""r16-nr7: Crabel NR7 narrow-range breakout (daily swing version, Clear Tape).
Pre-registered in PRE_REGISTER.md. Per-stock scan -> round trips -> portfolio
(max 5 positions, 20% each, same-day signals ranked by smallest signal-day
range). Signal day: range strictly smallest of past 7 days OR inside day;
trend filter close > MA50 > MA200. Entry: next day close > signal-day high,
buy at that close; else signal void. Stop: signal-day low x 0.99; after entry
trailing stop = max(22d high - 3x ATR22, initial stop), ratchet up only.
Target: entry + 2R (R = entry - initial stop). Exit on target hit (at target)
or stop hit (at stop, or at open if gapped through). Cash earns 0%.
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
    for j, t in enumerate(tickers):
        d = raw[t].copy()
        d.index = pd.to_datetime(d.index)
        fac = (d["Adj Close"] / d["Close"]).to_numpy()
        df = pd.DataFrame({
            "P": d["Adj Close"].to_numpy(), "O": d["Open"].to_numpy() * fac,
            "H": d["High"].to_numpy() * fac, "L": d["Low"].to_numpy() * fac,
        }, index=d.index).reindex(cal)
        P[:, j] = df["P"].to_numpy(); O[:, j] = df["O"].to_numpy()
        H[:, j] = df["H"].to_numpy(); L[:, j] = df["L"].to_numpy()
    return (pd.DataFrame(P, index=cal).ffill().to_numpy(),
            pd.DataFrame(O, index=cal).ffill().to_numpy(),
            pd.DataFrame(H, index=cal).ffill().to_numpy(),
            pd.DataFrame(L, index=cal).ffill().to_numpy())

P, O, H, L = load_matrices()
RANGE = H - L
prevC = np.vstack([np.full((1, len(tickers)), np.nan), P[:-1]])
TR = np.maximum.reduce([H - L, np.abs(H - prevC), np.abs(L - prevC)])
TR = np.where(np.isnan(TR), np.nan, TR)
ma50 = pd.DataFrame(P, index=cal).rolling(50, min_periods=50).mean().to_numpy()
ma200 = pd.DataFrame(P, index=cal).rolling(200, min_periods=200).mean().to_numpy()
atr22 = pd.DataFrame(TR, index=cal).rolling(22, min_periods=22).mean().to_numpy()
high22 = pd.DataFrame(H, index=cal).rolling(22, min_periods=22).max().to_numpy()
# smallest range of past 7 days (incl. today): range < min of previous 6
range_min6 = pd.DataFrame(RANGE, index=cal).rolling(6, min_periods=6).min().shift(1).to_numpy()

def scan_stock(j):
    trips = []
    holding = False; stop = None; target = None
    entry_px = None; entry_idx = None; rng = None
    for i in range(200, n - 1):
        h, l, c, o = H[i, j], L[i, j], P[i, j], O[i, j]
        if np.isnan(h) or np.isnan(c):
            continue
        # --- holding exit checks (from the day after entry) ---
        if holding and i > entry_idx:
            if l <= stop:
                ex_px = stop if o > stop else o
                trips.append({"entry_idx": entry_idx, "entry_px": entry_px,
                              "exit_idx": i, "exit_px": ex_px, "mag": rng})
                holding = False; stop = None; target = None
                continue
            if h >= target:
                trips.append({"entry_idx": entry_idx, "entry_px": entry_px,
                              "exit_idx": i, "exit_px": target, "mag": rng})
                holding = False; stop = None; target = None
                continue
            # trailing stop ratchet (only up)
            if not np.isnan(high22[i, j]) and not np.isnan(atr22[i, j]):
                trail = high22[i, j] - 3 * atr22[i, j]
                if trail > stop:
                    stop = trail
            continue
        # --- signal day? ---
        if holding:
            continue
        is_nr7 = (RANGE[i, j] < range_min6[i, j])
        is_inside = (h < H[i - 1, j]) and (l > L[i - 1, j])
        if not (is_nr7 or is_inside):
            continue
        if np.isnan(ma50[i, j]) or np.isnan(ma200[i, j]):
            continue
        if not (c > ma50[i, j] and ma50[i, j] > ma200[i, j]):
            continue
        # entry: next day close > signal-day high
        if P[i + 1, j] > h:
            entry_px = P[i + 1, j]
            entry_idx = i + 1
            stop = l * 0.99
            R = entry_px - stop
            target = entry_px + 2 * R
            rng = RANGE[i, j]
            holding = True
    if holding:
        trips.append({"entry_idx": entry_idx, "entry_px": entry_px,
                      "exit_idx": n - 1, "exit_px": P[n - 1, j], "mag": rng})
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
pos = {}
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
        # smallest signal-day range first
        cands = sorted(by_entry[i], key=lambda z: z["mag"])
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
first_pos = int(np.argmax(acct_val != 1.0))
strat_daily = strat_daily.iloc[first_pos:]
print("trades:", trades, "| strat daily n:", len(strat_daily),
      strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_d = strat_daily
spy_d = spy_px.pct_change(fill_method=None).reindex(strat_daily.index).fillna(0.0)

out = report("r16-nr7", strat_daily, strat_d, 252, spy_px, spy_d, trades,
             "2006-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_nr7.json", "w"), indent=2, ensure_ascii=False)
