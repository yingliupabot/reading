---
batch: 2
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
family: backlog-r285-r288
---

# PRE_REGISTER batch2: r285 GLD/GDX Johansen pairs + r288 GARCH vol-target

Both registered backlog 2026-12-12, untested. Data: Yahoo adj close
(GLD/GDX/SPY), evaluation through 2026-11-30 (last complete month).

r285-gld-gdx-johansen-pairs (daily):
- Warmup 252 trading days from GDX start; evaluation from next day.
- Each close t: Johansen (statsmodels coint_johansen, det_order=0,
  k_ar_diff=1) on log(GLD),log(GDX) trailing 252d. Hedge h from first
  eigenvector normalized GLD coeff=1: spread = logGLD - h*logGDX.
  Bollinger: mean/std of spread over trailing 20d using today's h;
  z=(spread_t-mean)/std.
- State machine: flat & z<-1 -> long spread; flat & z>1 -> short spread;
  long & z>=0 -> flat; short & z<=0 -> flat. No same-day flip.
- Weights gross=1: w_GLD=s/(1+|h|), w_GDX=-s*h/(1+|h|), s=+1/-1/0;
  residual cash earns RF. Costs 5bps one-way on |dw| (10/20 stress),
  short borrow 0.5%/yr. Split 80/20 daily. Trades = leg changes.
- Relatives r15-gatev-pairs, r128-ewa-ewc-pairs. Trials: 1 (+rescue if killed
  and mechanism suggests one; rescue gets own pre-register note in catalog).

r288-garch-vol-target-spy (monthly decision, daily evaluation):
- Month-end: GARCH(1,1) MLE (scipy, omega>0, alpha,beta>=0, alpha+beta<0.999)
  on SPY daily log returns expanding from 2005-01. Forecast variance =
  one-step-ahead; ann vol = sqrt(252*var). Target weight
  w=min(1.5, 0.15/vol). Trade only if |w - current w| > 0.10, else hold.
  Cash (1-w, can be negative = margin charged RF) earns/pays RF.
- Evaluation 2006-01..2026-11 daily returns, split 80/20. Costs 5bps
  one-way on |dw| at rebalance (10/20 stress). Trades = rebalances.
  If trades <100 -> blocked/exploratory per rules.
- Relatives r110-vol-target-60-40, r21-trend-vol-target. Trials: 1.
