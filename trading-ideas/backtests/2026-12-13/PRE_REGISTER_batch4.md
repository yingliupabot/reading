---
batch: 4
date_frozen: 2026-12-13
gate_version: v2026-12-09
n_eff: 450
bonferroni_threshold: 3.69
alpha_t_win: 3.69
holdout_t_min: 1.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
min_trades: 100
split_rule: int
family: cef-daily-rules
---

# PRE_REGISTER batch4: C/E candidates + r286/r287 (2026-12-13)

Sources/rules verbatim from HUNT_catCEF.md. Data Yahoo OHLC+adjclose
(SPY/QQQ/IWM/DIA/^VIX/VIXY), akshare sina index daily (CSI300/CSI500,
price index, no dividends — disclosed). Evaluation to 2026-11-30.
Daily split 80/20 int(). Costs 5bps one-way (10/20 stress), short
borrow 0.5%/yr pro-rated. Cash earns RF. Trades<100 -> blocked.

r331-sp500-dynamic-veqtor: RV22 ann., VIX 5d vs 20d DIVT, IVT 10d
confirmation, weight table per HUNT_catCEF (vol leg VIXY proxy from
2011-01, stock leg SPY, residual cash); 5d SPY return <=-2% -> all
cash next day until 5d return >-2%. Decision close t, applied t+1.
Window 2011-02..2026-11 (VIXY start + warmup).
r332-nasdaq-risk-control-40: EWMA vol half-lives 6.5/10d (W=45/70,
weights 0.5^(x/h), denominator sum w - sum w^2/sum w), exposure =
clip(round(0.40/min vol,2),0,4), daily change <=20pp, QQQ leg,
residual cash/margin at RF. Window 2006-06..2026-11 (warmup 70d+).
r333-raschke-80-20-spy: setup day open in one 20% end of range, close
in opposite 20%, range >= prior 10d avg range. Next day: if price
pierces setup extreme and trades back through it, enter opposite
setup direction at extreme price, exit same close. Daily OHLC approx:
long trigger low<setup_low and high>=setup_low (entry setup_low);
short mirror. No stop (path invisible, disclosed). Notional 1.
r334-williams-smash-day-spy: setup close < prior low -> next day buy
if high>setup high at setup high, exit close; mirror short. Notional 1.
r335-williams-vol-breakout-spy: long only; buy stop open+0.5*prior
range, fill at stop if high>=stop, exit next open. Notional 1.
r336-cooper-expansion-breakout: SPY/QQQ/IWM/DIA sleeves 25% each;
setup close 42d closing high + range >= prior 9d max range -> next
day buy at setup high+0.15 if high reaches it; exit 2nd trading day
close, or stop at setup range midpoint if low<=midpoint first
(daily approx: stop checked on entry day after entry and day 2).
Mirror short. 
r286-rsrs-csi500-timing: 18d OLS high~low slope beta, z vs trailing
600d mean/std; state long CSI500 when z>0.7, cash when z<-0.7, else
hold. Daily check, applied next day. Window after 600d warmup.
r287-cn-28-rotation: weekly (last trading day) hold CSI300 or CSI500
with higher past 20-trading-day return, applied next day. Window
2006-02..2026-11.
Rescue: none pre-registered; killed entries get rescue-or-abandon note.
