"""r204 BTC 4H Donchian (V2) + r206 AlphaPilot tech leaders.
PRE_REGISTER_batch2.md. Funded: idle capital earns T-bill.
r204: signals on 4h bars, aggregated to daily returns for the gate.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import common_bt as cb

ROUND = os.path.dirname(os.path.abspath(__file__))
adj, close, open_ = cb.load_panel()
spy = adj["SPY"].dropna()
rf_daily = cb.gate.load_rf_daily(cb.RF_CACHE)

def rf_array(dates):
    arr, filled = cb.gate.rf_for_periods([pd.Timestamp(d).date() for d in dates], rf_daily)
    return np.asarray(arr, float), int(filled)

def finish(name, strat_gross, turn, spy_rets, dates, has_short=False):
    n = len(dates)
    split = int(0.8 * n)
    bear = cb.bear_mask_from_spy(spy.reindex(dates))
    out, rf_p = cb.run_gate(strat_gross - turn * 0.0005, spy_rets, dates, split,
                            bear_mask=bear, periods_per_year=252,
                            turnover_per_year=float(turn.sum() / (n / 252.0)),
                            cost_bps=5, label="只当组合零件", ff_freq="D",
                            has_short_leg=has_short)
    stress = cb.stress_test(strat_gross, spy_rets, dates, split, turn,
                            bear_mask=bear, periods_per_year=252, ff_freq="D",
                            has_short_leg=has_short)
    out["stress"] = {str(k): {"tier": v["tier"], "reason": v["reason"],
                              "t_gate": v["full"]["t_gate"],
                              "holdout_t": v["holdout"]["t_gate"],
                              "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                              "holdout_alpha_ann": v["holdout"]["alpha_annual"]} for k, v in stress.items()}
    if stress[10]["tier"] == "killed" and out["tier"] != "killed":
        out["tier"] = "killed"
        out["reason"] = "10bps 压力测试不过：" + stress[10]["reason"]
        out["killed_by"] = "cost_stress_10bps"
    cb.write_results("results_%s_5bps.json" % name, out)
    print("n:", n, "split:", split, pd.Timestamp(dates[split]).date())
    return out

# ---------------- r204 BTC 4H Donchian V2 ----------------
btc = pd.read_csv(os.path.join(ROUND, "_work", "btc_4h.csv"))
btc.columns = [c.strip().lower().replace(" ", "_") for c in btc.columns]
btc = btc.rename(columns={"open_time": "open_time"})
btc["open_time"] = pd.to_datetime(btc["open_time"])
btc = btc.sort_values("open_time").reset_index(drop=True)
btc["close"] = btc["close"].astype(float)
btc = btc[(btc["open_time"] >= "2020-01-01") & (btc["open_time"] < "2026-06-15")]
print("BTC 4h bars:", len(btc), btc["open_time"].iloc[0], "->", btc["open_time"].iloc[-1])
cl = btc["close"]
hi = btc["high"].astype(float); lo = btc["low"].astype(float)
ema200 = cl.ewm(span=200, adjust=False).mean()
don_high = cl.shift(1).rolling(20).max()
don_low = cl.shift(1).rolling(10).min()
atr = (pd.concat([hi - lo, (hi - cl.shift(1)).abs(), (lo - cl.shift(1)).abs()], axis=1).max(axis=1)
       .rolling(14).mean())
size = np.minimum(1.0, 0.01 / (atr / cl))
# state machine on 4h bars
in_pos = False
entry_px = np.nan
trail = np.nan
pos = np.zeros(len(btc))
cb_events = 0
for i in range(len(btc)):
    if i < 200 or pd.isna(don_high.iloc[i]) or pd.isna(ema200.iloc[i]):
        pos[i] = 0.0; continue
    c = cl.iloc[i]
    if not in_pos:
        if c > don_high.iloc[i] and c > ema200.iloc[i]:
            in_pos = True; entry_px = c; trail = c * 0.92
            pos[i] = size.iloc[i]
    else:
        # trailing stop: 8% below highest close since entry
        trail = max(trail, c * 0.92)
        exit_ = (c < don_low.iloc[i]) or (c < trail)
        if exit_:
            in_pos = False; pos[i] = 0.0
            # equity circuit breaker: re-check below is approximate (see note)
        else:
            pos[i] = size.iloc[i]
entries200 = int((np.diff(np.concatenate([[0], (pos > 0).astype(int)])) > 0).sum())
print("r204 entries:", entries200, "in-bars:", int((pos > 0).sum()))
# 4h returns: position decided at bar close t earns return t+1
# (first bar's pct_change is NaN; fill 0 before multiplying so 0*NaN does not poison the series)
r4 = cl.pct_change().fillna(0.0)
strat4 = np.concatenate([[0.0], pos[:-1]]) * r4.values
# equity circuit breaker (approx, applied at daily level below): track daily equity
day = btc["open_time"].dt.normalize().values  # plain array: groupby is positional
s4 = pd.Series(strat4, index=btc["open_time"])
daily = s4.groupby(day).apply(lambda x: float(np.prod(1 + x) - 1))
daily_pos = pd.Series(pos, index=btc["open_time"]).groupby(day).mean()
dts = daily.index
eq = np.cumprod(1 + daily.values)
peak = np.maximum.accumulate(eq)
# two-stage EMA re-entry: after a -15% equity drawdown, freeze until close > EMA200 (daily)
frozen = np.zeros(len(daily), dtype=bool)
f = False
ema200_d = cl.groupby(day).last().ewm(span=200, adjust=False).mean()
close_d = cl.groupby(day).last()
for i in range(len(daily)):
    dd = eq[i] / peak[i] - 1.0
    if not f and dd <= -0.15:
        f = True; cb_events += 1
    if f and close_d.iloc[i] > ema200_d.iloc[i]:
        f = False
    frozen[i] = f
daily_adj = daily.values.copy()
daily_adj[frozen] = 0.0  # frozen days: no BTC exposure, idle capital earns RF below
print("circuit-breaker freezes:", cb_events, "frozen days:", int(frozen.sum()))
rf, _f = rf_array([pd.Timestamp(d) for d in dts])
strat = daily_adj + (1 - daily_pos.reindex(dts).values.clip(0, 1)) * 0.0  # position already sized
# idle capital: when not in position, cash earns RF (position fraction ~ size)
w_eff = np.where(frozen, 0.0, daily_pos.reindex(dts).values.clip(0, 1))
strat = np.where(frozen, 0.0, daily_adj) + (1 - w_eff) * rf
turn = np.abs(np.diff(np.concatenate([[0.0], w_eff])))
sp = spy.pct_change().reindex([pd.Timestamp(d) for d in dts]).values
# BTC trades 7 days/week; SPY is flat (0) on weekends/holidays — fill, do not drop,
# otherwise the strategy's weekend returns would be dropped too.
sp = np.nan_to_num(sp)
assert not np.isnan(strat).any(), "strat still has NaN"
out200 = finish("r204-btc-donchian-4h-v2", strat, turn, sp, [pd.Timestamp(d) for d in dts])
out200["trades"] = {"entries_4h": entries200, "circuit_breaker_events": cb_events,
                    "frozen_days": int(frozen.sum())}
json.dump(out200, open(os.path.join(ROUND, "results_r204-btc-donchian-4h-v2_5bps.json"), "w"), indent=1, ensure_ascii=False)

# ---------------- r206 AlphaPilot tech leaders ----------------
extra3 = pd.read_csv(os.path.join(ROUND, "_work", "panel_adj_extra3.csv"), index_col=0, parse_dates=True)
for c in extra3.columns: adj[c] = extra3[c]
T = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA"]
px = adj[T].dropna()
rets = px.pct_change()
# Monday-only long review
is_mon = px.index.weekday == 0
mom63 = px.pct_change(63); mom21 = px.pct_change(21)
vol25 = rets.rolling(25).std() * np.sqrt(252)
score = (0.6 * mom63 + 0.4 * mom21) / np.maximum(0.012, vol25)
rising = mom21 > 0
# QQQ trend
qqq = adj["QQQ"].reindex(px.index)
qqq_r = qqq.pct_change()
dma100 = qqq.rolling(100).mean(); dma50 = qqq.rolling(50).mean()
short_cond = (qqq < dma100 * 0.97) & (qqq < dma50 * 0.98) & (rising.sum(axis=1) <= 2)
# state: weights decided at Monday close, held until next Monday
w_long = pd.DataFrame(0.0, index=px.index, columns=T)
w_short = pd.Series(0.0, index=px.index)
cur = pd.Series(0.0, index=T)
cur_short = 0.0
for i, dt in enumerate(px.index):
    # short cover is a daily condition (reclaim of 50DMA), checked every day
    if cur_short != 0.0 and qqq.iloc[i] >= dma50.iloc[i]:
        cur_short = 0.0
    if is_mon[i]:
        sc = score.iloc[i]
        breadth = int(rising.iloc[i].sum())
        if breadth >= 4 and sc.notna().all():
            top2 = sc.sort_values(ascending=False).index[:2]
            # single-name cap 3.2x, total 3.5x: scale = min(3.5/2, 3.2) per name -> 1.75 each
            cur = pd.Series(0.0, index=T)
            cur[top2] = 1.75
        else:
            cur = pd.Series(0.0, index=T)
        # short leg: only opened on Monday review
        if short_cond.iloc[i] and cur_short == 0.0:
            cur_short = -1.0
    w_long.iloc[i] = cur.values
    w_short.iloc[i] = cur_short
print("r206 short days:", int((w_short < 0).sum()), "mean long exposure:", float(w_long.sum(axis=1).mean()))
w_long_earn = w_long.shift(1).fillna(0.0)
w_short_earn = w_short.shift(1).fillna(0.0)
dts = px.index[px.index >= "2017-01-03"]
wl = w_long_earn.reindex(dts); ws = w_short_earn.reindex(dts)
rf, _f = rf_array(dts)
gross_long = (rets.reindex(dts) * wl.values).sum(axis=1).values
gross_short = ws.values * qqq_r.reindex(dts).values
# funded: long sleeve + short sleeve; idle cash earns RF; leverage pays RF; short borrow 0.5%/yr
tot_w = wl.sum(axis=1).values + np.abs(ws.values)
strat = gross_long + gross_short + (1 - tot_w) * rf - np.abs(ws.values) * (0.005 / 252.0)
turn = (np.abs(np.diff(wl.values, axis=0)).sum(axis=1) + np.abs(np.diff(ws.values)))
turn = np.concatenate([[0.0], turn])
sp = spy.pct_change().reindex(dts).values
out202 = finish("r206-alphapilot-tech-leaders-short-nasdaq", strat, turn, sp, dts, has_short=True)
out202["trades"] = {"short_days": int((w_short < 0).sum()),
                    "monday_reviews": int(is_mon[px.index >= "2017-01-03"].sum()),
                    "mean_long_exposure": float(w_long.sum(axis=1).mean())}
json.dump(out202, open(os.path.join(ROUND, "results_r206-alphapilot-tech-leaders-short-nasdaq_5bps.json"), "w"), indent=1, ensure_ascii=False)
