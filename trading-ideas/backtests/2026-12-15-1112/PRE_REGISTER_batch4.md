```yaml
---
id: r568–r573（6 个版本）
batch: 4（前三批 56 条没有候选，继续）
date_frozen: 2026-12-15（跑任何本批回测之前写定）
gate_version: v2026-12-09
frequency: daily（80/20 切分，int()）
window_start: 2006-12-01
window_end: 2026-11-30
n_eff: 450；alpha_t_win 3.69；holdout_t_min 1.0；holdout_sharpe_min 0
cost_base_bps: 5；cost_stress_bps: 10（硬门）；min_trades: 100
---
```

## 1. 来源

Gayed, M. & Bilello, C.（2016-03）"Leverage for the Long Run – A Systematic Approach to Managing Risk and Magnifying Returns in Stocks"，SSRN abstract 2741701（2016 Charles H. Dow Award）。规则据 CXO Advisory 的论文摘要（https://www.cxoadvisory.com/volatility-effects/leveraging-the-u-s-stock-market-based-on-sma-rules/ ）：S&P 500 总收益指数日收盘高于 200 日均线时持有 1.25/2/3 倍日再平衡杠杆，否则持 T-bill；杠杆年成本假设 1%；1928-10→2015-10。QuantConnect 策略库实现（https://www.quantconnect.com/learning/articles/investment-strategy-library/leveraged-etfs-with-systematic-risk-management ）：SSO 自身 200 日均线，离场持 SHY。

查重：catalog 与 check-dupes 无 "Leverage for the Long Run"/LRS；亲戚 r10-hfea-quarterly（固定杠杆股债、无择时）、r12-tqqq-qqq-band（QQQ 带宽切换 TQQQ/QQQ，backlog）、r559（本轮 TQQQ/TLT 双门）、r467（1 倍 SPY 200 日均线、离场 TLT）。

## 2. 版本

| id | 规则 | 备注 |
|---|---|---|
| r568 | SPY > SMA200 → 1.25× SPY，否则现金 | 论文 |
| r569 | 同上 2× | 论文 |
| r570 | 同上 3× | 论文 |
| r571 | 2× SPY 自身 > 其 SMA200 → 持有，否则 SHY | QuantConnect 实现 |
| r572 | QQQ > SMA200 → 2× QQQ，否则现金 | 延伸，论文没有 |
| r573 | 同上 3× | 延伸，论文没有 |

## 3. 口径

- 杠杆资产用合成日收益：L × 指数 ETF 日收益 − (L−1) × 当日 RF − 1%/年（论文成本假设）。真实 SSO/UPRO/QLD/TQQQ 还有跟踪误差与互换成本，不建模。
- 信号：当日收盘定，下一交易日收盘成交（比论文的"当日收盘"保守一天）；离场持现金按 RF 计息，策略侧扣 RF。
- 交易次数 = 腿级交易（切换一次算 1 腿；r571 算 2 腿）。成本 5bps 基准 × 换手，10bps 硬门。
- 判定照门；抢救只给 t≥2.5、死在留出段或 10bps 的，每条一次。

## 4. 先验

β 会在 1.2–2 之间，过门也只能标「只当组合零件」；200 日均线不带宽，来回假突破多，成本敏感。
