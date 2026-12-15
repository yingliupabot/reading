```yaml
---
id: r574–r579（6 个版本，同一家族）
batch: 5（前四批 62 条 + 3 条抢救都没有候选，换到加密：β 低、与已测战术配置不相关）
date_frozen: 2026-12-15（跑任何本批回测之前写定）
gate_version: v2026-12-09
family: btc-xday-extreme（Quantpedia）
relatives: r24-btc-rsi70 / r24-btc-rsi60（BTC 动量延续，RSI 门）、r12-qqq-btc-donchian（20 日突破，QQQ/BTC 三态）、r278（BTC/ETH 领导者轮动）
frequency: daily（80/20 切分，int()）
window_start: 2014-01-02（Bitstamp 2013 年后流动性才够；日频窗口 10–20 年，本窗 12.9 年，含 2018、2022、2026 三段加密熊市与 2020、2022 SPY 熊市）
window_end: 2026-11-30
n_eff: 450；alpha_t_win 3.69；holdout_t_min 1.0；holdout_sharpe_min 0
cost_base_bps: 5；cost_stress_bps: 10（硬门）；20bps 只降级标注；min_trades: 100
---
```

## 1. 来源

- Padyšák, M. & Vojtko, R.（Quantpedia，2022-03-15）"Trend-following and Mean-reversion in Bitcoin"：每天算过去 10/20/30/40/50 日最高（MAX）与最低（MIN），比特币处在 x 日新高时买（趋势），处在新低时买（均值回归）；组合版 10 日"新高或新低时持有、否则空仓"；最短回看最好。
- Beluska, S.（Quantpedia，2024-09-12）"Revisiting Trend-following and Mean-reversion Strategies in Bitcoin"：2022-02→2024-08 样本外 MAX 各回看仍有效、MIN 失效。
- 原文持有期没写明（公式是图片）。本批事先定：当天收盘处在 x 日极值 → 下一日历日持有，否则现金（逐日重判）。

查重：catalog 无 Padyšák / "x 日新高" 比特币规则。

## 2. 数据

BTC/USD：GitHub ff137/bitstamp-btcusd-minute-data（历史包 2012-01→2025-01-07 + 每日更新文件到 2026-12-15），取每个日历日 20:59 UTC 前最后一分钟收盘（约等于美股收盘），缺日前值填充。首尾核对：2013 年末 733.98、2017 年末 14111、2021 年末 45876、2024 年末 93415、2026-12-14 46461。

## 3. 口径

- BTC 按日历日交易（周末照常），收益在两个 SPY 交易日收盘之间复利汇总，再与 SPY 日收益回归；未持有部分按当日 RF 计息，策略侧扣 RF。
- 成本：5bps 基准 × 每次进出（|Δ仓位|），10bps 硬门，20bps 降级标注。注意现实中 BTC 现货手续费常在 10–25bps，10/20bps 档才是更接近现实的数。
- 交易次数 = 进出各算一笔。

## 4. 版本

r574 MAX10、r575 MAX20、r576 MAX30、r577 MAX40、r578 MAX50、r579 MAX10 或 MIN10（组合）。

## 5. 判定、抢救、先验

照门；抢救只给 t≥2.5 且死在留出段或 10bps 的。先验：β 很低（<0.3），全窗口 alpha 大概率显著；风险在 2024-05 以后的留出段（BTC 2025 横盘、2026 年腰斩）和成本。
