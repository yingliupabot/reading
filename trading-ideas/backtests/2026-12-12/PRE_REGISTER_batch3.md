---
batch: 3
date_frozen: 2026-12-12
gate_version: v2026-12-09
n_eff: 450
bonferroni_threshold: 3.69
holdout_t_min: 1.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
min_trades: 100
split_rule: int
---

# PRE_REGISTER batch3 (2026-12-12, after batch1/2 results; new rules only)
Same gate/cost/RF/bear/FF conventions as batch1. Daily 80/20, monthly 70/30.

- r272-connors-double-7s-spy (E): SPY close>200d SMA and close==7d min close
  -> long; close==7d max close -> cash. Signal close, applied next day.
  2006-01..2026-11. Relatives sweep-rsi2-connors, r86.
- r273-vix9d-vix-contango-spy (H, adaptation disclosed): VIX9D<VIX -> SPY
  else cash, daily. CBOE CDN CSV. 2011-01..2026-11 (VIX9D start; no 2008).
- r274-skew140-timing-spy (H): SKEW<140 -> SPY else cash. 2006-01..2026-11.
- r275-kama-cross-spy (E): KAMA(10,2,30) Kaufman defaults; close>KAMA long
  SPY else cash. 2006-01..2026-11.
- r276-vvix-vix-ratio-spy (H, translation disclosed): VVIX/VIX<6 -> SPY else
  cash. VVIX<30 treated missing (early anomalies), forward-fill signal.
  2007-01..2026-11.
- r277-wiki-attention-btc-ls (H): delta Bitcoin pageviews>0 -> short BTC
  next day, else long; daily flip, 100% notional, borrow 0.5%/yr on short
  days, self-financing=False (capital occupied; cash collateral RF not
  credited to strategy, disclosed conservative). BTC Yahoo BTC-USD adj.
  2015-07..2026-11, contains 2018/2022 crypto bears. Pageviews lag: views
  for day t known end of t, position t+1.
- r278-btc-eth-leader-rotation (H, long/cash adaptation disclosed): leader
  by 20d return with 2pp hysteresis; hold leader if above 50d SMA else cash
  (original short-laggard leg dropped: perp funding history not in hand).
  Yahoo BTC-USD/ETH-USD. 2017-12..2026-11, contains 2022 bear.
- r279-uso-tlt-longonly-rescue (rescue of r235, killed t=1.87): diagnosis
  short TLT leg fought secular bond bull in screen segment; rescue holds
  +100% TLT when both below MA, cash when both above, keep otherwise.
  Same window/costs, no borrow.
- r280-snapback-fullnotional-rescue (rescue of r238, killed t=1.82):
  diagnosis 1% risk sizing shrinks alpha vs SPY to noise; rescue same
  signals/exits at 100% notional. Disclosed deviation from source sizing.
- r281-aqr-qmj-us / r282-aqr-qmj-global / r283-aqr-hml-devil-us (A):
  AQR official monthly long-short factor series, 100% notional,
  self-financing, costs as KF batch (10bp/month + borrow 0.5%/yr at base).
  Window 2006-01..latest common month with SPY (<=2026-10), 70/30.
  Relatives r2-qmj-multifactor (combination), r19-value-hml (self-built).
