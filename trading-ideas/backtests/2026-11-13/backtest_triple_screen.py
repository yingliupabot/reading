"""r17-triple-screen-elder: Elder triple screen, SPY daily adaptation.
Pre-registered in PRE_REGISTER.md. Screen 1 (weekly tide): weekly MACD
histogram (12,26,9) rising week-over-week at the week's last trading day
close = long bias; falling = flat bias (long/flat only, no shorts).
Screen 2 (daily wave): in long bias, daily Stochastic(5,3,3) %K (slowed)
crossing back above 30 after having been below 30 = signal day.
Screen 3 (entry, daily adaptation of Elder's intraday screen): on the
trading day after the signal day, if that day's close > signal day's high,
buy at that close; else the signal is void. Stop: signal-day low x 0.99;
after entry the stop trails to the 2-day low (min low of prior 2 trading
days), only up. Hard exit: weekly MACD histogram turns down -> exit at the
next trading day close. A position bought at a day's close earns from the
next trading day; a stop touched intraday exits at the stop price that day;
entry/exit cost 5bps each. No pyramiding; signals only when flat.
Window 2006-2026 (MACD warmup -> first signals ~2007-01). All-cash prefix
truncated (r16 convention: series starts at first entry day).
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

ohlc = pd.read_csv("SPY_ohlc.csv", index_col=0, parse_dates=True, header=[0, 1])
ohlc.columns = ohlc.columns.get_level_values(0)
ohlc.index = pd.to_datetime(ohlc.index)
ohlc = ohlc.loc["2006-01-03":"2026-11-12"]
close = ohlc["Close"]  # unadjusted Close for levels AND returns (consistent)
high, low = ohlc["High"], ohlc["Low"]

# --- weekly MACD histogram (Friday closes) ---
wk = close.resample("W-FRI").last()
ema12 = wk.ewm(span=12, adjust=False).mean()
ema26 = wk.ewm(span=26, adjust=False).mean()
macd = ema12 - ema26
sig = macd.ewm(span=9, adjust=False).mean()
hist = macd - sig
hist_rising = hist > hist.shift(1)

# last trading day of each calendar week (W-FRI bins)
tdays = close.index
wk_id = tdays.to_period("W-FRI")
last_td_of_week = pd.Series(tdays).groupby(wk_id.values).max()
week_end_days = set(last_td_of_week.values)
# histogram verdict known at a week-end day's close: Friday label of that week
fri_of = {}
for d in last_td_of_week:
    f = hist.index[hist.index <= d]
    fri_of[d] = f[-1] if len(f) else None

def bias_on(d):
    """Long bias in effect on day d: latest completed week's histogram rising."""
    done = [w for w in last_td_of_week if w < d]
    if not done:
        return False
    f = fri_of[done[-1]]
    if f is None or f not in hist_rising.index:
        return False
    v = hist_rising.loc[f]
    return bool(v) if pd.notna(v) else False

# --- daily Stochastic(5,3,3), slowed %K ---
ll5 = low.rolling(5).min()
hh5 = high.rolling(5).max()
raw_k = 100 * (close - ll5) / (hh5 - ll5)
k = raw_k.rolling(3).mean()

strat_daily = pd.Series(0.0, index=tdays)
trades = 0
pos = 0
stop = np.nan
armed = False
signal_day = None
signal_high = np.nan
signal_low = np.nan
exit_next_close = False
prev_close = np.nan
first_entry_day = None

for i, d in enumerate(tdays):
    c, h, l = float(close.loc[d]), float(high.loc[d]), float(low.loc[d])
    if pos == 1:
        if i >= 2:
            two_day_low = float(min(low.iloc[i - 1], low.iloc[i - 2]))
            stop = max(stop, two_day_low)
        if l <= stop:
            strat_daily.loc[d] = stop / prev_close - 1 - 0.0005
            pos = 0
            exit_next_close = False
        elif exit_next_close:
            strat_daily.loc[d] = c / prev_close - 1 - 0.0005
            pos = 0
            exit_next_close = False
        else:
            strat_daily.loc[d] = c / prev_close - 1
    else:
        if signal_day is not None:
            if c > signal_high:
                pos = 1
                stop = signal_low * 0.99
                trades += 1
                if first_entry_day is None:
                    first_entry_day = d
                strat_daily.loc[d] = -0.0005
            signal_day = None
        else:
            strat_daily.loc[d] = 0.0
        if pos == 0 and signal_day is None:
            kv = k.loc[d]
            if pd.notna(kv):
                if kv < 30:
                    armed = True
                elif armed and kv >= 30 and bias_on(d):
                    signal_day = d
                    signal_high = h
                    signal_low = l
                    armed = False
    # end of day: weekly verdict known at week-end close -> hard exit next day
    if pos == 1 and d in week_end_days:
        f = fri_of.get(d)
        if f is not None and f in hist_rising.index:
            v = hist_rising.loc[f]
            if pd.notna(v) and not bool(v):
                exit_next_close = True
    prev_close = c

strat_daily = strat_daily.dropna()
if first_entry_day is not None:
    strat_daily = strat_daily.loc[first_entry_day:]
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
print("trades (entries):", trades)
print("first entry day:", first_entry_day.date() if first_entry_day is not None else None)

strat_m = monthly_returns(strat_daily)
spy_px = close.copy()
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r17-triple-screen-elder", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2006-01->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_triple_screen.json", "w"), indent=2, ensure_ascii=False)
