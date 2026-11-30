"""r15-minervini-market: Minervini Trend Template (SEPA first screen only).
Pre-registered in PRE_REGISTER.md. Monthly: 8 conditions (MA alignment, 52w
position, RS proxy = 12-1m return cross-sectional percentile >= 70); hold top 20
by RS equal weight; 7.5% stop (close-based check, exit next close, no re-entry
that month). Entry price carried forward for names held across months.
Universe: panel tickers (current S&P 500 constituents; survivorship bias disclosed).
Month-end signal, next trading day close execution. Cost: turnover x 5bps one-way.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

panel = pd.read_pickle("panel_close.pkl").loc["2006-01-03":"2026-10-30"]
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"].loc["2006-01-03":"2026-10-30"]
bil_px = pd.read_csv("BIL_daily.csv", index_col=0, parse_dates=True)["Adj Close"]
bil_ret = bil_px.pct_change()
spy_ma200 = spy_px.rolling(200).mean()
panel = panel.reindex(spy_px.index)
P = panel
tdays = P.index
me = pd.DatetimeIndex([g.iloc[-1] for _, g in pd.Series(tdays).groupby(tdays.to_period("M"))])
decisions = [m for m in me if m >= pd.Timestamp("2007-01-31") and m <= pd.Timestamp("2026-09-30")]
print("decisions:", len(decisions), decisions[0].date(), "->", decisions[-1].date())

sma50 = P.rolling(50).mean()
sma150 = P.rolling(150).mean()
sma200 = P.rolling(200).mean()
hi52 = P.rolling(252).max()
lo52 = P.rolling(252).min()
ret_12_1 = P.shift(21) / P.shift(252) - 1  # return from 252d ago to 21d ago
dret = P.pct_change()

holdings = {}  # month-end -> list of top20 tickers
prev_w = {}
trades = 0
sel_counts = []
for m in decisions:
    pos = tdays.get_loc(m)
    if pos < 252:
        continue
    px = P.loc[m]
    ok = (
        (px > sma150.loc[m]) & (px > sma200.loc[m]) &
        (sma150.loc[m] > sma200.loc[m]) &
        (sma200.loc[m] > sma200.iloc[pos - 21]) &
        (sma50.loc[m] > sma150.loc[m]) & (sma50.loc[m] > sma200.loc[m]) &
        (px > sma50.loc[m]) &
        (px > lo52.loc[m] * 1.30) &
        (px > hi52.loc[m] * 0.75)
    )
    cand = P.columns[ok.fillna(False)]
    rs = ret_12_1.loc[m, cand].dropna()
    pct = rs.rank(pct=True)
    elig = pct[pct >= 0.70]
    top20 = elig.sort_values(ascending=False).head(20).index.tolist()
    # market gate (rescue): SPY close > 200d MA at month-end, else 100% BIL
    mkt_up = bool(P.loc[m, "SPY"] > spy_ma200.loc[m]) if "SPY" in P.columns else True
    if not mkt_up:
        top20 = []
    sel_counts.append(len(top20))
    w = {t: 1.0 / len(top20) for t in top20} if top20 else {}
    keys = set(prev_w) | set(w)
    trades += sum(1 for k in keys if abs(w.get(k, 0.0) - prev_w.get(k, 0.0)) > 1e-9)
    holdings[m] = top20
    prev_w = w
print("trades:", trades, "| avg selected:", float(np.mean(sel_counts)),
      "| months with 0:", sum(1 for c in sel_counts if c == 0))

# holding month for decision m = trading days (m, next month-end]
# (do NOT use m + MonthEnd(1): from a non-calendar month-end it returns the
# end of the SAME month, silently emptying ~30% of holding months)
me_list = list(me)
def holding_days(m):
    try:
        p = me_list.index(m)
    except ValueError:
        return []
    end = me_list[p + 1] if p + 1 < len(me_list) else tdays[-1]
    return [d for d in tdays if m < d <= end]

# daily simulation with stops
strat_daily = pd.Series(0.0, index=tdays)
cost_day = {}
# monthly rebalance turnover cost (charged first day of holding month)
prev_w = {}
for m in decisions:
    top20 = holdings.get(m, [])
    w = {t: 1.0 / len(top20) for t in top20} if top20 else {}
    keys = set(prev_w) | set(w)
    buys = sum(max(w.get(k, 0.0) - prev_w.get(k, 0.0), 0.0) for k in keys)
    sells = sum(max(prev_w.get(k, 0.0) - w.get(k, 0.0), 0.0) for k in keys)
    days = holding_days(m)
    if len(days):
        cost_day[days[0]] = (buys + sells) * 0.0005
    prev_w = w

active = {}   # ticker -> (weight, entry_price)
entry_px = {}  # carried entry prices
for m in decisions:
    top20 = holdings.get(m, [])
    days = holding_days(m)
    if len(days) == 0:
        continue
    # rebalance: keep entry price for continuing names, new names enter at month-end close
    if not top20:
        # cash month: earn BIL daily returns
        for d in days:
            r = bil_ret.get(d, np.nan)
            if pd.notna(r):
                strat_daily.loc[d] += r
        entry_px = {}
        active = {}
        continue
    new_entry = {}
    for t in top20:
        new_entry[t] = entry_px.get(t, P.loc[m, t])
    entry_px = new_entry
    w = 1.0 / len(top20) if top20 else 0.0
    active = {t: (w, entry_px[t]) for t in top20}
    pending_stop = set()
    for d in days:
        # 1. today's return for all active names (pending stops still hold thru today)
        ret_today = 0.0
        for t, (wt, entry) in active.items():
            r = dret.loc[d, t]
            if pd.notna(r):
                ret_today += wt * r
        strat_daily.loc[d] += ret_today
        # 2. names whose stop triggered yesterday exit at today's close: charge cost
        if pending_stop:
            c = sum(active[t][0] for t in pending_stop if t in active) * 0.0005
            cost_day[d] = cost_day.get(d, 0.0) + c
            for t in pending_stop:
                active.pop(t, None)
            pending_stop = set()
        # 3. evaluate stop triggers at today's close (close-based; intraday dips unseen)
        for t, (wt, entry) in list(active.items()):
            if P.loc[d, t] < entry * 0.925:
                pending_stop.add(t)

strat_daily = strat_daily.loc["2007-02-01":"2026-10-31"]
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change().loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r15-minervini-market", strat_daily, strat_m, 12, spy_px, spy_m, trades,
             "2007-02->2026-10")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_minervini_mkt.json", "w"), indent=2, ensure_ascii=False)
