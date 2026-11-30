"""r8-filing-tone-surprise (transcribed from the 2026-11-03 run; same logic,
pre-registered in SUPPLEMENT_PRE_REGISTER.md). Only the ranking metric differs
from backtest_q.py: surprise = neg_share - expanding mean of strictly earlier
filings of the same ticker, requiring >= 3 priors. Everything else identical
(quarterly first-trading-day rebalance, >=20 surprise names, quintile long/short,
same cost formula, 80/20 split by strategy trading days, bear = SPY DD>=20%).
"""
import pandas as pd, numpy as np, json, math
SRC = "_work/2026-11-01-daily-digging-1100/filing-tone-q"
OUT = "_work/2026-11-03-daily-digging"
px = pd.read_csv(f'{SRC}/prices_q.csv', index_col=0, parse_dates=True)
rets = px.pct_change()
panel = pd.read_csv(f'{SRC}/panel_q.csv', parse_dates=['filingDate', 'effective_date', 'next_effective_date'])
panel = panel.sort_values(['ticker', 'filingDate'])
panel['prior_mean'] = panel.groupby('ticker')['neg_share'].transform(lambda s: s.expanding().mean().shift(1))
panel['prior_n'] = panel.groupby('ticker').cumcount()
panel['surprise'] = panel['neg_share'] - panel['prior_mean']
reb_dates = []
for Y in range(2011, 2027):
    for M in (1, 4, 7, 10):
        cand = px.index[(px.index.year == Y) & (px.index.month == M)]
        if len(cand):
            dd = cand[0]
            if dd >= pd.Timestamp('2011-07-01') and dd <= pd.Timestamp('2026-10-30'):
                reb_dates.append(dd)
reb_dates = sorted(set(reb_dates))
holdings = {}; skipped = []
for dd in reb_dates:
    sub = panel[(panel.effective_date < dd) & ((panel.next_effective_date.isna()) | (panel.next_effective_date >= dd))]
    sub = sub.sort_values('effective_date').drop_duplicates('ticker', keep='last')
    sub = sub[(sub.prior_n >= 3) & sub.surprise.notna()]
    if len(sub) < 20:
        skipped.append((str(dd.date()), len(sub))); continue
    sub = sub.sort_values('surprise')
    k = max(1, int(round(len(sub) * 0.2)))
    holdings[dd] = (list(sub.ticker.head(k)), list(sub.ticker.tail(k)))
strat = pd.Series(index=px.index, dtype=float)
cur = None; entries = 0; cost_drag = {}
for dd in px.index:
    if dd in holdings:
        prev = cur; cur = holdings[dd]
        if prev is None:
            entries += len(cur[0]) + len(cur[1]); cost_drag[dd] = 0.0005 * 2
        else:
            lc = len(set(cur[0]) - set(prev[0])); sc = len(set(cur[1]) - set(prev[1]))
            entries += lc + sc; cost_drag[dd] = 0.0005 * (lc / len(cur[0]) + sc / len(cur[1]))
    if cur is None: continue
    lr = rets.loc[dd, cur[0]].mean(); sr = rets.loc[dd, cur[1]].mean()
    if pd.isna(lr) or pd.isna(sr): continue
    strat[dd] = lr - sr - cost_drag.get(dd, 0.0)
strat = strat.dropna()
_w0, _w1 = strat.index[0], strat.index[-1]
spy_ret = rets['SPY'].dropna(); spy_ret = spy_ret[(spy_ret.index >= _w0) & (spy_ret.index <= _w1)]
def sharpe(s):
    s = s.dropna(); return float(s.mean() / s.std() * math.sqrt(252)) if len(s) > 10 and s.std() > 0 else float('nan')
def cum(s): return float((1 + s).prod() - 1)
def maxdd(s):
    w = (1 + s).cumprod(); return float((w / w.cummax() - 1).min())
spy_px = px['SPY']; ddown = spy_px / spy_px.cummax() - 1; bear = ddown <= -0.20
cut_idx = int(len(strat) * 0.8) - 1; cut = strat.index[cut_idx]
sel = strat[strat.index <= cut]; hold = strat[strat.index > cut]
sel_spy = spy_ret[spy_ret.index <= cut]; hold_spy = spy_ret[spy_ret.index > cut]
bear_strat = strat[bear.reindex(strat.index).fillna(False)]; bear_spy = spy_ret[bear.reindex(spy_ret.index).fillna(False)]
out = {'window': [str(_w0.date()), str(_w1.date())], 'n_days': len(strat), 'entries': int(entries),
       'n_rebalances': len(holdings), 'skipped_quarters': skipped, 'cut_date': str(cut.date()),
       'selection': {'strat_sharpe': sharpe(sel), 'spy_sharpe': sharpe(sel_spy), 'gate': max(0.6, sharpe(sel_spy) + 0.5)},
       'holdout': {'strat_sharpe': sharpe(hold), 'spy_sharpe': sharpe(hold_spy), 'gate': max(0.6, sharpe(hold_spy) + 0.5)},
       'full': {'strat_sharpe': sharpe(strat), 'spy_sharpe': sharpe(spy_ret), 'strat_cum': cum(strat), 'spy_cum': cum(spy_ret), 'strat_maxdd': maxdd(strat)},
       'bear': {'n_days': int(len(bear_strat)), 'strat_sharpe': sharpe(bear_strat), 'spy_sharpe': sharpe(bear_spy)}}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open(f'{OUT}/filing-tone-surprise-results.json', 'w'), indent=2, ensure_ascii=False)
