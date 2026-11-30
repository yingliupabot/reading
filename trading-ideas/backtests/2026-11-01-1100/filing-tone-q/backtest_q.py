"""filing-tone quarterly broad-cross-section backtest (pre-registered 2026-11-01 midday round).
Universe: 52 = PCA45 + Dow-only 8. Signal: latest successful 10-K LM negative share (v2 extractor,
words>=1000), effective from filingDate+1 trading day until next successful filing; gap >400 days
drops the ticker until its next successful filing. Rebalance: first trading day of each calendar
quarter (Jan/Apr/Jul/Oct), signal as of day before rebalance (latest effective tone strictly
before rebalance date). Legs: bottom quintile long / top quintile short among toned names that
quarter (>=20 toned names required, else quarter skipped and recorded). Equal weight, dollar
neutral spread. Cost: 5bps one-way on turnover (same formula as Dow backtest.py: per leg,
0.0005 * (new entries / leg size); initial build = full legs). Execution: rebalance-day close.
Sharpe rf=0, daily x sqrt(252). Split: pre-locked by trading-day count 80/20 (computed, printed).
Bear days: SPY drawdown <= -20% from running peak, merged.
"""
import pandas as pd, numpy as np, json, math, os
D = os.path.dirname(os.path.abspath(__file__))
px = pd.read_csv(f'{D}/prices_q.csv', index_col=0, parse_dates=True)
rets = px.pct_change()
panel = pd.read_csv(f'{D}/panel_q.csv', parse_dates=['filingDate', 'effective_date', 'next_effective_date'])
tickers = [c for c in px.columns if c != 'SPY']
# quarter rebalance dates: first trading day of Jan/Apr/Jul/Oct, within window
reb_dates = []
for Y in range(2011, 2027):
    for M in (1, 4, 7, 10):
        cand = px.index[(px.index.year == Y) & (px.index.month == M)]
        if len(cand):
            d = cand[0]
            if d >= pd.Timestamp('2011-07-01') and d <= pd.Timestamp('2026-10-30'):
                reb_dates.append(d)
reb_dates = sorted(set(reb_dates))
holdings = {}; skipped = []
for d in reb_dates:
    sub = panel[(panel.effective_date < d) & ((panel.next_effective_date.isna()) | (panel.next_effective_date >= d))]
    # panel_q already encodes validity windows via effective_date/next_effective_date; the >=d check
    # keeps only the latest filing per ticker effective before d (next filing not yet effective).
    # Deduplicate per ticker: keep latest effective_date.
    sub = sub.sort_values('effective_date').drop_duplicates('ticker', keep='last')
    sub = sub.dropna(subset=['neg_share'])
    if len(sub) < 20:
        skipped.append((str(d.date()), len(sub))); continue
    sub = sub.sort_values('neg_share')
    k = max(1, int(round(len(sub) * 0.2)))
    long = list(sub.ticker.head(k)); short = list(sub.ticker.tail(k))
    holdings[d] = (long, short)
    print(d.date(), 'n_toned', len(sub), 'k', k, 'LONG', long, 'SHORT', short)
dates = px.index
strat = pd.Series(index=dates, dtype=float)
cur = None; entries = 0; changes = 0; cost_drag = {}
for d in dates:
    if d in holdings:
        prev = cur; cur = holdings[d]
        if prev is None:
            entries += len(cur[0]) + len(cur[1]); changes += len(cur[0]) + len(cur[1])
            cost_drag[d] = 0.0005 * 2
        else:
            lc = len(set(cur[0]) - set(prev[0])); sc = len(set(cur[1]) - set(prev[1]))
            entries += lc + sc; changes += lc + sc
            cost_drag[d] = 0.0005 * (lc / len(cur[0]) + sc / len(cur[1]))
    if cur is None:
        continue
    l, s = cur
    lr = rets.loc[d, l].mean(); sr = rets.loc[d, s].mean()
    if pd.isna(lr) or pd.isna(sr):
        continue
    strat[d] = lr - sr - cost_drag.get(d, 0.0)
strat = strat.dropna()
# Restrict baselines to the strategy window (first holding day .. last day); otherwise
# SPY segments would include pre-window 2010-2011 days that the strategy never traded.
_w0, _w1 = strat.index[0], strat.index[-1]
spy_ret = rets['SPY'].dropna()
spy_ret = spy_ret[(spy_ret.index >= _w0) & (spy_ret.index <= _w1)]
cohort_ret = rets[tickers].mean(axis=1).dropna()
cohort_ret = cohort_ret[(cohort_ret.index >= _w0) & (cohort_ret.index <= _w1)]
def sharpe(s):
    s = s.dropna()
    return float(s.mean() / s.std() * math.sqrt(252)) if len(s) > 10 and s.std() > 0 else float('nan')
def cum(s): return float((1 + s).prod() - 1)
def maxdd(s):
    w = (1 + s).cumprod(); return float((w / w.cummax() - 1).min())
spy_px = px['SPY']; dd = spy_px / spy_px.cummax() - 1; bear = dd <= -0.20
# split by trading-day count 80/20 on strategy series
cut_idx = int(len(strat) * 0.8) - 1
cut = strat.index[cut_idx]
sel = strat[strat.index <= cut]; hold = strat[strat.index > cut]
sel_spy = spy_ret[spy_ret.index <= cut]; hold_spy = spy_ret[spy_ret.index > cut]
bear_strat = strat[bear.reindex(strat.index).fillna(False)]
bear_spy = spy_ret[bear.reindex(spy_ret.index).fillna(False)]
out = {
    'window': [str(strat.index[0].date()), str(strat.index[-1].date())],
    'n_days': len(strat), 'entries': int(entries), 'position_changes': int(changes),
    'n_rebalances': len(holdings), 'skipped_quarters': skipped,
    'cut_date': str(cut.date()),
    'selection': {'dates': [str(sel.index[0].date()), str(sel.index[-1].date())], 'n': len(sel),
                  'strat_sharpe': sharpe(sel), 'spy_sharpe': sharpe(sel_spy),
                  'gate': max(0.6, sharpe(sel_spy) + 0.5),
                  'strat_cum_compounded': cum(sel), 'spy_cum': cum(sel_spy)},
    'holdout': {'dates': [str(hold.index[0].date()), str(hold.index[-1].date())], 'n': len(hold),
                'strat_sharpe': sharpe(hold), 'spy_sharpe': sharpe(hold_spy),
                'gate': max(0.6, sharpe(hold_spy) + 0.5),
                'strat_cum_compounded': cum(hold), 'spy_cum': cum(hold_spy)},
    'full': {'strat_sharpe': sharpe(strat), 'spy_sharpe': sharpe(spy_ret), 'cohort_sharpe': sharpe(cohort_ret),
             'strat_cum_compounded': cum(strat), 'spy_cum': cum(spy_ret), 'cohort_cum': cum(cohort_ret),
             'strat_maxdd': maxdd(strat), 'spy_maxdd': maxdd(spy_ret), 'cohort_maxdd': maxdd(cohort_ret)},
    'bear': {'n_days': int(len(bear_strat)), 'strat_sharpe': sharpe(bear_strat), 'spy_sharpe': sharpe(bear_spy)},
    'nonbear': {'strat_sharpe': sharpe(strat[~bear.reindex(strat.index).fillna(False)]),
                'spy_sharpe': sharpe(spy_ret[~bear.reindex(spy_ret.index).fillna(False)])},
}
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open(f'{D}/backtest_results_q.json', 'w'), indent=2, ensure_ascii=False)
strat.to_csv(f'{D}/strategy_series_q.csv')
print('SKIPPED', skipped)
