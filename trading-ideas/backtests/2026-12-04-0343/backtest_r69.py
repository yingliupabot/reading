"""r69 sector relative-strength rotation (Focus 5 proxy). See PRE_REGISTER_r62.md."""
import pandas as pd, numpy as np, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

BASE = os.path.dirname(os.path.abspath(__file__))
ETFS = ["XLB","XLE","XLF","XLI","XLK","XLP","XLU","XLV","XLY"]
COST = 0.0005

px = {}
for t in ETFS + ["SPY"]:
    px[t] = lib.load_daily(t)
prices = pd.DataFrame(px).sort_index()
rets = prices.pct_change()

# --- evaluation calendar: 2nd & 4th Friday-containing weeks per month (Dec: 2nd only) ---
def friday_weeks(year, month):
    """Weeks (Mon-Sun) containing a Friday, numbered within the month; return Tuesdays."""
    import datetime, calendar
    out = []
    cal = calendar.monthcalendar(year, month)  # Mon-first weeks
    n = 0
    for wk in cal:
        fri = wk[4]  # Friday day-of-month (0 if outside month)
        if fri:
            n += 1
            tue = wk[1]
            # Tuesday may belong to adjacent month; use the Tuesday of that week
            if tue == 0:
                # week starts in previous month: Tuesday is last day of prev month
                d = datetime.date(year, month, 1) - datetime.timedelta(days=1)
                while d.weekday() != 1:
                    d -= datetime.timedelta(days=1)
                out.append((n, d))
            else:
                out.append((n, datetime.date(year, month, tue)))
    return out

idx = prices.index
trading = pd.DatetimeIndex(idx)
def prev_trading_day(d):
    d = pd.Timestamp(d)
    pos = trading.searchsorted(d, side="right") - 1
    return trading[pos] if pos >= 0 else None
def next_trading_day(d):
    d = pd.Timestamp(d)
    pos = trading.searchsorted(d, side="right")
    return trading[pos] if pos < len(trading) else None

evals = []  # (reference_date, trade_date)
for y in range(2006, 2027):
    for m in range(1, 13):
        for n, tue in friday_weeks(y, m):
            if m == 12 and n != 2:
                continue
            if n not in (2, 4):
                continue
            ref = prev_trading_day(tue)
            if ref is None:
                continue
            trd = next_trading_day(ref)
            if trd is None:
                continue
            evals.append((ref, trd))
evals = sorted(set(evals))
print(f"evaluation events: {len(evals)}  first={evals[0]}  last={evals[-1]}")

# --- build holdings: at each trade date, top-5 by 126-trading-day total return at reference date ---
holdings = {}  # trade_date -> set of tickers
legs = 0
prev_set = set()
for ref, trd in evals:
    pos = trading.get_loc(ref)
    if pos < 126:
        continue
    window = prices.iloc[pos-125:pos+1]  # 126 trading days ending at ref
    tot = window.iloc[-1] / window.iloc[0] - 1
    top5 = set(tot[ETFS].nlargest(5).index)
    entries = len(top5 - prev_set)
    exits = len(prev_set - top5)
    legs += entries + exits
    holdings[trd] = top5
    prev_set = top5

# --- daily strategy returns ---
strat = pd.Series(0.0, index=idx)
cur = None
prev_w = pd.Series(0.0, index=ETFS)
for i, day in enumerate(idx):
    if day in holdings:
        new_set = holdings[day]
        new_w = pd.Series(0.0, index=ETFS)
        new_w[list(new_set)] = 0.20
        turnover = (new_w - prev_w).abs().sum() / 2
        cost = COST * turnover
        prev_w = new_w
        cur = new_set
    if cur is None or i == 0:
        continue
    r = (rets.loc[day, list(cur)] * 0.20).sum()
    if day in holdings:
        r -= cost
    strat.loc[day] = r
strat = strat[strat.index >= idx[126]]
spy = prices["SPY"].pct_change().dropna()
spy = spy[spy.index >= idx[126]]
strat = strat[strat.index.isin(spy.index)]
print(f"strategy daily obs: {len(strat)}  legs(entries+exits): {legs}  rebalance events: {len(holdings)}")
print(f"split date (80%): {strat.index[int(len(strat)*0.8)]}")

res = lib.report("r69-sector-rs-rotation", strat, strat, 252, prices["SPY"], spy,
                 legs, "2006-01-03->2026-12-03")
print(json.dumps(res, indent=2, default=str))
with open(os.path.join(BASE, "results_r62.json"), "w") as f:
    json.dump(res, f, indent=2, default=str)
