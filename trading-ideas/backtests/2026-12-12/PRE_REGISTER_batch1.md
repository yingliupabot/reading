---
batch: 1
date_frozen: 2026-12-12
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
---

# PRE_REGISTER batch1 (2026-12-12, frozen before running)

Gate: AGENT.md v2026-12-09. evaluate(n_eff=450), win t>=3.69, provisional
3<=t<3.69, candidate 2<=t<3, killed t<2 or holdout alpha<=0 / holdout t<1 /
holdout Sharpe<=0; 10bps one-way stress is a hard gate; 20bps downgrade only.
Monthly split 70/30, daily 80/20, int() floor. RF Ken French (monthly factor
file RF for monthly, daily RF for daily), last-value fill reported. Sharpe rf=0.
Bear segment = SPY >=20% below trailing peak (month-end for monthly, daily
for daily), merged. FF5+Mom alpha reported, t<2 => factor_tilt.
Costs: one-way bps * sum|delta w| on first holding day. Short legs borrow
0.5%/yr. Cash earns RF. Trade count = weight-change legs (precedent r195);
round trips also reported where meaningful. <100 legs => blocked.
Rescue rule: each killed gets one mechanism-targeted rescue or a written
abandon reason; rescue is a new entry, full gate, counts in test volume.
No parameter tuning: only the published default settings below.

## r214-haa-gated-triplet (backlog, priority)
Source: BestFolio blog 2026-11-24 (upd 2026-12-10) + strategy page
https://bestfolio.app/strategies/haa-gated-triplet (read 2026-12-12).
Parents r17-haa (killed), r18-triplet (killed); this is the combination.
Rule (month-end close signal, held next month):
- TIP canary score = sum of 1/3/6/12-month returns. If <=0: hold 100% of
  better of IEF/BIL on same score.
- Else score 10 assets [SPY,QQQ,IWM,VNQ,IEF,TLT,EFA,EEM,DBC,GLD] (page:
  US large, Nasdaq-100, US small, US REIT, interm/long Treasuries, developed,
  emerging, commodities, gold; EFA for IEFA, DBC for PDBC per stand-in list)
  by mean of 3/6/12-month returns; keep those beating BIL's same score;
  top 5; among them pick 3 with lowest average pairwise correlation of daily
  returns over trailing 252 trading days; 1/3 each. <3 qualifiers: each 1/3,
  remainder BIL.
Window: monthly returns 2008-06..2026-11 (first decision 2008-05, BIL 12m
warmup), 70/30. Data Yahoo adj close downloaded 2026-12-12.

## r213-qs-calendar-rotation (backlog)
Source: Quantified Strategies Substack 2026-12-04. Rule: hold GLD Jan-Mar,
SPY Apr, TLT May-Sep, SPY Oct-Dec; switch on first trading day of Jan/Apr/
May/Oct. Author executes at open; we execute at close of last trading day
before switch month (signal is calendar, no lookahead either way; disclosed).
Daily returns 2006-01..2026-11, 80/20. Legs = 2 per switch.
Defect pre-registered: switch months chosen in-sample by author on
1980-2026 data; whole window is in-sample for the rule choice.

## r235-uso-tlt-position-timing (new, cat B)
Source: notfinancial Substack (2026-12). Daily: TLT close vs 14d SMA and
USO close vs 30d SMA; both below => +100% TLT; both above => -100% TLT;
disagree => keep previous. Signal close t, applied t+1 (author: next open;
close-to-close disclosed). Window 2006-06..2026-11 (USO listed 2006-04,
30d warmup), 80/20. Short borrow 0.5%/yr.

## r236-msft-dip-buy-ibs-atr (new, cat B)
Source: EmpiricaLab 2026-11-30. Daily MSFT all-in/out: buy at close if
close < max(high,10d) - 1*ATR25 and IBS=(close-low)/(high-low)<0.3;
sell at first close > prior day high. OHLC unadjusted for signal (ATR/IBS
scale), returns from adj close; disclosed vs author adjusted OHLC.
Window 2006-01..2026-11, 80/20. Cash earns RF when out.

## r237-tech-top2-weekly-momentum (new, cat B)
Source: Masterful Capital quant page (data to 2026-12-04). Universe fixed
META,AMZN,GOOGL,TSLA,NVDA,MU. Each Friday close rank by past 6-month
(126 trading day) return; keep only close>200d SMA; hold top2 50% each;
shortfall to cash (RF). Weekly signal, daily returns, window 2016-01..
2026-11 (author window; daily-frequency rule, >=10y; no 2008 bear -
pre-registered defect; pool is ex-post winners - first-order defect).

## r238-snapback-gradea-ibs-spy (new, cat D)
Source: TradingView AlgoNexta Snapback Grade-A. Daily SPY: enter next day
if IBS<0.2, close>200d SMA, close < max(high,10d)-2.5*mean(range,25d).
Stop = entry - 2.5*ATR10; position = 1% risk / (2.5*ATR10/entry) notional,
rest cash. Exit half at +1R (close basis), rest on close>prior high or
10 bars; stop exit on close<=stop. Window 2006-01..2026-11, 80/20.
Pre-registered defect: 1% risk sizing makes portfolio alpha tiny vs SPY.
