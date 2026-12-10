"""r128: EWA/EWC pairs trading (hmaquant). PRE_REGISTER_r128.md. Gate v2026-12-09, n_eff=450.
Daily: 2y rolling OLS log(EWA)~log(EWC) -> hedge ratio beta; spread = log EWA - beta*log EWC;
z = 6m rolling z-score of spread. z>+1 short spread, z<-1 long spread, exit on z crossing 0.
Execution next-day close. Gross exposure 1 (long leg 1/(1+beta), short leg beta/(1+beta)).
Self-financing long/short: strategy side NOT charged RF, only SPY side (gate self_financing=True).
"""
import sys, os
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common_bt import bear_mask_from_spy, run_gate, write_results

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")

import yfinance as yf
df = yf.download(["EWA", "EWC", "SPY"], start="2006-01-01", end="2026-12-10", auto_adjust=False, progress=False)
adj = df["Adj Close"].copy()
adj.columns = [str(c) for c in adj.columns]
adj.to_csv(os.path.join(WORK, "panel_ewa_ewc.csv"))
print("panel:", adj.shape, adj.index[0].date(), "->", adj.index[-1].date(), "NaNs:", adj.isna().sum().to_dict())

ewa = adj["EWA"].dropna()
ewc = adj["EWC"].dropna()
spy = adj["SPY"].dropna()
idx = ewa.index.intersection(ewc.index).intersection(spy.index)
ewa, ewc, spy = ewa.loc[idx], ewc.loc[idx], spy.loc[idx]
print("common idx:", len(idx), idx[0].date(), "->", idx[-1].date())

lewa, lewc = np.log(ewa.values), np.log(ewc.values)
n = len(idx)
BETA_WIN, Z_WIN = 504, 126
beta = np.full(n, np.nan)
for i in range(BETA_WIN, n):
    x = lewc[i - BETA_WIN:i]
    y = lewa[i - BETA_WIN:i]
    xm, ym = x.mean(), y.mean()
    denom = ((x - xm) ** 2).sum()
    beta[i] = ((x - xm) * (y - ym)).sum() / denom if denom > 0 else np.nan
spread = lewa - beta * lewc
# z-score of spread over trailing Z_WIN (including today)
z = np.full(n, np.nan)
for i in range(BETA_WIN + Z_WIN, n):
    w = spread[i - Z_WIN:i]
    z[i] = (spread[i] - np.nanmean(w)) / np.nanstd(w)

ewa_ret = ewa.pct_change().values
ewc_ret = ewc.pct_change().values
spy_ret = spy.pct_change().values

# state machine on close signals; execution next-day close.
# pos: +1 long spread, -1 short spread, 0 flat. pos_for_day[i] = position held during day i.
# signal at close i -> trade executed at close i+1 -> position effective day i+2? No:
# "次日收盘成交": decide at close i, trade at close i+1, so returns from day i+2 onward reflect
# the new position... Actually buying at close of i+1 means you earn returns starting day i+2.
# Standard: position set at close i+1, held during i+2... => pos_for_day[i] uses signal from i-2.
# Simpler faithful implementation: target decided at close i; effective position for day i+1
# uses target from i (i.e., trade at close i, earn from i+1). To honor next-day execution,
# shift by one more day: effective from i+2.
# We implement: target[i] from z[i]; pos_for_day[i] = target[i-2] (trade at close i-1, earn day i).
target = np.zeros(n)
holding = 0
for i in range(BETA_WIN + Z_WIN, n):
    if holding == 0:
        if z[i] > 1:
            holding = -1
        elif z[i] < -1:
            holding = 1
    elif holding == 1:
        if z[i] >= 0:
            holding = 0
    elif holding == -1:
        if z[i] <= 0:
            holding = 0
    target[i] = holding
pos_for_day = np.zeros(n)
pos_for_day[2:] = target[:-2]  # next-day-close execution: 1-day lag

def build(cost_bps):
    # spread return per day: long EWA leg w_l, short EWC leg w_s (long-spread direction)
    b = np.where(np.isnan(beta), 1.0, beta)
    wl = 1.0 / (1.0 + b)
    ws = b / (1.0 + b)
    spr = wl * ewa_ret - ws * ewc_ret  # long-spread daily return
    strat = pos_for_day * spr
    # borrow fee on short leg: 0.5%/yr on short notional while holding either direction
    short_notion = np.where(pos_for_day > 0, ws, np.where(pos_for_day < 0, wl, 0.0))
    strat = strat - np.abs(pos_for_day) * short_notion * (0.005 / 252.0)
    # costs on position-change days (charged on the day the new position starts earning)
    chg = np.abs(np.diff(np.concatenate([[0.0], pos_for_day]))) > 0
    # each change = exit old + enter new: 2 trades, but a flat->pos or pos->flat is 1 trade each side...
    # count legs: entering a spread = 2 legs (buy one, sell other); exiting = 2 legs.
    strat = strat - np.where(chg, 2 * cost_bps / 10000.0, 0.0)
    n_trades = int((np.abs(np.diff(np.concatenate([[0.0], pos_for_day])))).sum() * 2)  # legs
    n_roundtrips = int((np.abs(np.diff(np.concatenate([[0.0], pos_for_day])))).sum() / 2)
    return strat, n_trades, n_roundtrips

spy_rets = spy_ret
dates = [d.date() for d in idx]
# drop first row (NaN returns) for alignment
strat_dates = dates[1:]
spy_rets = spy_rets[1:]
bear = bear_mask_from_spy(spy)[1:]
n_eff = len(strat_dates)
split_idx = int(0.8 * n_eff)
print("strategy days:", n_eff, "start:", strat_dates[0], "end:", strat_dates[-1], "split:", strat_dates[split_idx])
print("first signal day:", idx[BETA_WIN + Z_WIN].date())

for cost in (5, 10):
    strat_full, n_trades, n_rt = build(cost)
    strat = strat_full[1:]
    print(f"--- cost {cost}bps: roundtrips={n_rt}, trade legs={n_trades}")
    out = run_gate(strat, spy_rets, strat_dates, split_idx, bear_mask=bear, self_financing=True)
    out["strategy"] = "r128-ewa-ewc-pairs"
    out["cost_bps_one_way"] = cost
    out["trades"] = n_rt  # round trips
    out["trade_legs"] = n_trades
    out["roundtrips"] = n_rt
    out["turnover_per_year"] = float(n_trades / ((idx[-1] - idx[0]).days / 365.25))
    out["cost_drag_bps_per_year"] = float(2 * cost * n_trades / ((idx[-1] - idx[0]).days / 365.25))
    out["rf_source"] = "Ken French official direct download 2026-12-10 (through 2026-10-30, last-value filled after)"
    write_results(f"results_r128_{cost}bps.json", out)
