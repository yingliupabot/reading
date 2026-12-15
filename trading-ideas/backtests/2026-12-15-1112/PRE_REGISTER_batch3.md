```yaml
---
id: r556–r567（12 个版本，见 §2 表）
batch: 3（第一批 31 条、第二批 13 条都没有候选，继续）
date_frozen: 2026-12-15（跑任何本批回测之前写定）
gate_version: v2026-12-09
frequency: monthly（r559 为 daily）
window_start: 2006-12-01（r556 例外：2008-04-01，HYG/IEF 比值的 12 个月均值要到那时才算得出）
window_end: 2026-11-30
split_ratio: 月频 0.7 / 日频 0.8，int()
n_eff: 450；alpha_t_win 3.69；holdout_t_min 1.0；holdout_sharpe_min 0
cost_base_bps: 5；cost_stress_bps: 10（硬门）；min_trades: 100
---
```

## 1. 来源与查重

来源仍是 BestFolio 策略库（https://bestfolio.app/strategies ）里本库没测过的条目，规则照各策略页。查重排除：Gold Cross-Asset（= r124 / r124b）、SPY 200MA Band（= r23-sadek-band）、Regime Detector / Vol-Target 2x QQQ / White Knuckle / A-RVol Shifter / Trend Shield / AWEA / Predicting Treasury（页面规则不全或缺数据）、Golden Ratio（DBMF 无历史）。Paired Switching 与 r6-spy-tlt-relmom 同为 SPY/TLT 相对动量，但回看 3 个月而非 12 个月，按亲戚记。

## 2. 本批 12 条

| id | BestFolio 页（slug） | 规则 | 事先定的改动 / 代理 | 亲戚 |
|---|---|---|---|---|
| r556 | growth-trend-timing（Philosophical Economics 2016-01-18） | HYG/IEF 比值 > 12 个月均值 且 SPY > 200 日均线 → 100% SPY；一好一坏 → 50/50 SPY/TLT；都坏 → 100% TLT；月调 | 窗口 2008-04 起 | r117 HYG/IEF 信用开关、r347 LAA |
| r557 | paired-switching（Glenn 2011） | SPY/TLT 3 个月收益高者满仓，平局归 SPY；月调 | — | r6-spy-tlt-relmom（12 个月版） |
| r558 | rp3-trend-tilted-core（Beyond Passive 2026） | SPY/TLT/GLD 逆波动加权 × (0.5+0.5×趋势)，余额现金；月调 | 页面未给参数：波动回看 63 日；趋势 = clip((价/200 日均线 −1)/5%, −1, 1) | r544、r517 |
| r559 | tqqq-tlt-dual-gate（u/HBCTIA 2026） | SPY > SMA200×1.04 且 QQQ ≥ SMA200×0.97 → 60% TQQQ/40% TLT；SPY 或 QQQ 跌破各自 SMA200×0.97 → 100% TLT；中间保持；日频 | TQQQ 用合成：3×QQQ 日收益 − 2×RF − 0.9%/年；切换日与月末再平衡 | r12-tqqq-qqq-band、r10-hfea |
| r560 | sector-rotation（Faber QTAA-Sectors） | 9 只 SPDR 行业按 1/3/6/12 月收益平均取前 3 等权，低于 10 个月均线那份持现金；月调 | 页面说 8 只、只列 7 只（含 XLRE）；用 9 只老 SPDR（XLRE/XLC 历史太短） | r506、r529 |
| r561 | century-momentum 的动量袖单独 | S&P 500 当时成分股，3/9 月末按 (12-1 月收益 ÷ 252 日波动) 取前 100 等权，其间漂移 | SPMO 代理：无市值数据，改等权；退市股停牌后按 0 收益挂到下次调仓 | r123/r351（S&P 500 动量多空） |
| r562 | century-momentum（BestFolio Research 2026） | 动量袖月末净值 > 10 个月均线持袖子，否则 100% IEF；月调 | 袖子同 r561 | r561 |
| r563 | all-weather-dalio（Dalio 2012） | SPY30/TLT40/IEI15/GLD7.5/DBC7.5，年调 | IEI→IEF；DBC 无数据该份持现金 | r7-permanent-portfolio |
| r564 | swensen-yale（Swensen 2005） | VTI30/VEA15/VWO5/IEI15/TIP15/VNQ20，年调 | VEA→EFA，IEI→IEF | r563 |
| r565 | coffeehouse（Schultheis 1998） | AGG40；SPY/IVE/IJR/IJS/EFA/VNQ 各 10，年调 | IVE→IWD，IJS→IWN | r563 |
| r566 | core-four-ferri（Ferri） | VTI48/VXUS24/BND20/VNQ8，年调 | VXUS→EFA，BND→AGG | r563 |
| r567 | no-brainer-bernstein（Bernstein 2000） | VOO/VB/VEA/BND 各 25，年调 | VOO→SPY，VB→IWM，VEA→EFA，BND→AGG | r563 |

年调都在 12 月末收盘定、下一交易日成交，其间漂移。静态组合大概率被交易次数（<100 笔）拦下，照样记台账。

## 3. 口径、判定、抢救

同 PRE_REGISTER_batch2.md §2、§4（batch2_engine.py 漂移引擎，只做多，现金按 RF，策略侧扣 RF；5bps 基准、10bps 硬门；腿级交易计数；抢救只给 t≥2.5 且死在留出段或 10bps 的，每条一次，另写预注册）。

## 4. 先验

静态组合 alpha 接近 0；r559（3 倍杠杆）β 会在 1.5 以上，若过门只能标「只当组合零件」；r561/r562 在 2021 年后的动量行情里留出段可能好，但 2009 年动量崩盘会拖全窗口。
