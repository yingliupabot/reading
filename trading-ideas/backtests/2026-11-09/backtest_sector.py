"""r13-sector-intramonth: Quantpedia Sectoral Intramonth Momentum Cycle, Strat2 (long-short).
Ranking at month-end close (trailing 252 trading days), top-3 long / bottom-3 short.
Legs: (a) D-10 close -> D-5 close momentum (ranking from PREVIOUS month-end);
      (b) month-end close -> D+1 close momentum (new ranking);
      (c) D+1 close flip -> D+3 close reversal (long bottom-3 / short top-3).
Cash otherwise. Cost 5bps one-way on traded notional at each entry/exit/flip.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
import lib

SECTORS = ['XLB', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLU', 'XLV', 'XLY']
px = {t: lib.load_daily(t).loc['2005-12-01':'2026-10-31'] for t in SECTORS}
spy = lib.load_daily('SPY').loc['2005-12-01':'2026-10-31']
close = pd.DataFrame(px)
ret = close.pct_change()
spy_ret = spy.pct_change()

# trading-day index (all ETFs share SPY calendar here)
days = close.index
# month-end positions
periods = days.to_period('M')
month_ends_idx = [days.get_loc(days[periods == p][-1]) for p in sorted(set(periods))]
# map: position index -> month period
month_of_pos = {}
for i, p in enumerate(sorted(set(periods))):
    month_of_pos[i] = p

# ranking at each month-end: trailing 252 trading days total return
def ranking_at(me_pos):
    window = close.iloc[me_pos - 251:me_pos + 1]
    if len(window) < 252:
        return None
    tr = window.iloc[-1] / window.iloc[0] - 1
    tr = tr.dropna()
    if len(tr) < 9:
        return None
    s = tr.sort_values(ascending=False)
    return list(s.index[:3]), list(s.index[-3:])

rankings = {}
for k, me_pos in enumerate(month_ends_idx):
    r = ranking_at(me_pos)
    if r:
        rankings[k] = r
print('rankings:', len(rankings), 'first month-end',
      days[month_ends_idx[list(rankings)[0]]].date(), flush=True)

# Build daily position: for each trading day, signed weights dict or None.
# Position events: (entry_pos, exit_pos, longs, shorts) with entry at close of entry_pos.
# Leg (a) month k: entry close D-10(k), exit close D-5(k), ranking from month k-1.
#   D-n(k) = me_pos[k] - n + 1 ... careful: D-1 = last trading day = me_pos[k].
#   D-10 = me_pos[k]-9, D-5 = me_pos[k]-4.
# Leg (b) month k: entry close me_pos[k], exit close D+1(k+1) = me_pos[k]+1... D+1 of
#   next month = first trading day after me_pos[k] = me_pos[k]+1. ranking month k.
# Leg (c): entry close D+1(k+1) = me_pos[k]+1, exit close D+3 = me_pos[k]+3.
#   (flip: close leg b, open reversed leg c at same close.)
events = []  # (entry_pos, exit_pos, longs, shorts)
for k in range(1, len(month_ends_idx)):
    me = month_ends_idx[k]
    # leg (a) with previous month ranking
    if (k - 1) in rankings:
        lg, sh = rankings[k - 1]
        events.append((me - 9, me - 4, lg, sh))
    # leg (b) + (c) with this month ranking
    if k in rankings:
        lg, sh = rankings[k]
        events.append((me, me + 1, lg, sh))        # leg b: enter me close, exit D+1 close
        events.append((me + 1, me + 3, sh, lg))    # leg c: reversed, enter D+1 close, exit D+3 close
events = [e for e in events if 0 <= e[0] < e[1] < len(days)]
print('events:', len(events), flush=True)

# daily strategy returns
strat = pd.Series(0.0, index=days)
legs = 0
# position state: dict ticker -> signed weight; NAV = 1 long notional
pos = {}
for (entry_pos, exit_pos, lg, sh) in events:
    # entry at close of entry_pos: trade from pos -> new
    new = {}
    for t in lg:
        new[t] = new.get(t, 0.0) + 1.0 / len(lg)
    for t in sh:
        new[t] = new.get(t, 0.0) - 1.0 / len(sh)
    # turnover at entry: 0.5*sum|new - old|
    all_t = set(new) | set(pos)
    turn_in = 0.5 * sum(abs(new.get(t, 0.0) - pos.get(t, 0.0)) for t in all_t)
    legs += len([t for t in new if abs(new[t] - pos.get(t, 0.0)) > 1e-12]) + \
            len([t for t in pos if abs(pos[t]) > 1e-12 and abs(new.get(t, 0.0)) < 1e-12])
    # apply returns for holding days entry_pos+1 .. exit_pos; cost on first holding day
    for dpos in range(entry_pos + 1, exit_pos + 1):
        r = 0.0
        for t, w in new.items():
            r += w * ret.iloc[dpos][t]
        if dpos == entry_pos + 1:
            r -= lib.COST * turn_in
        strat.iloc[dpos] += r
    # exit at close of exit_pos: trade new -> cash (cost on last holding day? No:
    # exit cost applies to the trade at exit close; attribute to exit day return)
    turn_out = 0.5 * sum(abs(v) for v in new.values())  # back to 0
    strat.iloc[exit_pos] -= lib.COST * turn_out
    legs += len(new)
    pos = {}
strat = strat.loc['2007-01-01':'2026-10-31']
spy_s = spy.loc[strat.index[0]:strat.index[-1]]
print('legs:', legs, 'active days:', int((strat != 0).sum()))
rep = lib.report('r13-sector-intramonth', strat, strat, 252, spy_s,
                 spy_ret.loc[strat.index[0]:strat.index[-1]],
                 legs, '2007-01->2026-10 daily')
print(json.dumps(rep, indent=1, default=str))
json.dump(rep, open('results_sector.json', 'w'), indent=1, default=str)
