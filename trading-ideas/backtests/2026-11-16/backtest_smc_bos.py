"""r20-smc-bos — Smart Money Concepts BOS/CHoCH 结构翻转，SPY 日线版（LuxAlgo）。
Spec: PRE_REGISTER.md §3g. 摆动高点 High[i] > 其后 50 根最高价；摆动低点 Low[i] < 其后 50 根
最低价；摆动点在 i+50 日才确认。收盘突破最近已确认摆动高点 -> 次日开盘做多 SPY；
收盘跌破最近已确认摆动低点 -> 次日开盘转 SHY。日频，2006-01 -> 2026-11。
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, '.')
from lib import report

spy_px = pd.read_csv('SPY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
shy_px = pd.read_csv('SHY_daily.csv', index_col=0, parse_dates=True)['Adj Close']
cal = spy_px.index
spy_ret = spy_px.pct_change()
shy_ret = shy_px.pct_change().reindex(cal).fillna(0.0)
bil = pd.read_csv('BIL_daily.csv', index_col=0, parse_dates=True)['Adj Close']
bil_ret = bil.pct_change().reindex(cal).fillna(0.0)

H, L, C = spy_px.index, None, None
# use unadjusted OHLC for swing detection (structure is about traded prices)
ohlc = pd.read_csv('SPY_ohlc.csv', index_col=0, parse_dates=True)
hi, lo, cl = ohlc['High'], ohlc['Low'], ohlc['Close']
N = 50
# swing high at i: High[i] > max(High[i+1..i+50]); swing low: Low[i] < min(Low[i+1..i+50])
# shift(-N).rolling(N) at row i covers original rows i+1..i+N (forward window).
roll_max_fwd = hi.shift(-N).rolling(N).max()
roll_min_fwd = lo.shift(-N).rolling(N).min()
is_sh = (hi > roll_max_fwd).fillna(False)
is_sl = (lo < roll_min_fwd).fillna(False)
print('swing highs:', int(is_sh.sum()), '| swing lows:', int(is_sl.sum()))

# most recent CONFIRMED swing high/low as of day t: swing at i confirmed at i+N
# confirmed swing high value available at t: latest i <= t-N with is_sh[i]
sh_idx = np.where(is_sh.values)[0]
sl_idx = np.where(is_sl.values)[0]
strat = bil_ret.copy()
legs = 0
pos = 0  # 0 cash, 1 SPY, -1 SHY (use -1 for SHY leg)
prev_w = {}
# position changes take effect at next open; implement via daily returns:
# decide at close t -> position for days (t, next decision...]: simpler: track target position
# and apply returns from the day after the signal day.
target = 0  # 1 SPY, -1 SHY, 0 cash
positions = pd.Series(0, index=cal, dtype=int)  # position held DURING day d (decided before open)
cur = 0
n_flip = 0
for j in range(len(cal)):
    t = cal[j]
    # confirmed swings as of t: i <= j-N
    cand_h = sh_idx[sh_idx <= j - N]
    cand_l = sl_idx[sl_idx <= j - N]
    last_h = hi.iloc[cand_h[-1]] if len(cand_h) else np.nan
    last_l = lo.iloc[cand_l[-1]] if len(cand_l) else np.nan
    new_target = cur
    if not pd.isna(last_h) and cl.iloc[j] > last_h:
        new_target = 1
    elif not pd.isna(last_l) and cl.iloc[j] < last_l:
        new_target = -1
    # position during day j+1 onward is new_target (set at close j, effective next open)
    # record position for day j+1
    if j + 1 < len(cal):
        positions.iloc[j + 1] = new_target
    if new_target != cur:
        n_flip += 1
    cur = new_target
# positions[0] stays 0 (cash); fill forward the initial segment: positions were set per-day
# as new_target each day -> positions already holds the target for each day. But days before
# the first signal keep 0. However positions.iloc[j+1] is overwritten every day by the loop,
# so each day's position = target decided at prior close. Correct.
print('flips:', n_flip, '| days long SPY:', int((positions == 1).sum()),
      '| days SHY:', int((positions == -1).sum()), '| days cash:', int((positions == 0).sum()))

# build daily returns + costs on switch days
prev_pos = 0
for j, d in enumerate(cal):
    p = positions.iloc[j]
    if p == 1:
        strat.loc[d] = spy_ret.loc[d] if not pd.isna(spy_ret.loc[d]) else 0.0
    elif p == -1:
        strat.loc[d] = shy_ret.loc[d]
    # cost when position changes at open of day d (vs previous day's position):
    # turnover = sum |dw|: cash<->asset = 1.0 -> 5bps; SPY<->SHY = 2.0 -> 10bps
    if p != prev_pos:
        turnover = 2.0 if (prev_pos != 0 and p != 0) else 1.0
        strat.loc[d] -= turnover * 0.0005
        legs += 1
    prev_pos = p

strat = strat.loc['2006-01-03':'2026-11-13'].dropna()
print('legs (switches):', legs)
print('strat daily n:', len(strat), strat.index.min().date(), '->', strat.index.max().date())
out = report('r20-smc-bos', strat, strat, 252, spy_px, spy_ret.loc[strat.index], legs,
             '2006-01->2026-11')
out['flips'] = int(n_flip)
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open('results_smc_bos.json', 'w'), indent=2, ensure_ascii=False)
