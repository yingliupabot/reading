# 预测市场衰退概率跳升：预注册（2026-11-30，跑之前写定）

条目：r42、r43（catalog.json）。探索性（exploratory）：数据只有约 1.4 年，不到 daily 10 年下限，不算合规。

## 数据
- 衰退概率：fcela/frb-heat-index（MIT）`data/predmarkets/recession.csv`，Kalshi KXRECSSNBER-26 / -27 日收盘价，2025-07-14 起。
  简报里提过的 2023-07 起 Polymarket + Kalshi 缓存这次没找到，只用这份。
- SPY：Johnbrick123/sp500-data `prices.parquet` 的 SPY adj_close。

## 规则
- 当前合约：2026-08-31（含）之前用 KXRECSSNBER-26，之后用 KXRECSSNBER-27；跳升只在同一合约内算，换合约那天不算。
- 跳升：当前合约 5 个交易日内概率上升 ≥ 5 个百分点。信号在当天收盘后可知，次日收盘进场。
- r42 避险：跳升后 21 个交易日空仓（收益 0），其余时间持有 SPY。
- r43 抄底：跳升后 21 个交易日持有 SPY，其余时间空仓。
- 成本单边 5bps；Sharpe 日频、rf=0、√252；基准同期 SPY buy-and-hold。
- 窗口 = 概率数据首日 → 2026-11-25；前 80% 筛选段、后 20% 留出段；门 = max(0.6, 同段 SPY Sharpe + 0.5)。
- 交易数 = 信号段数（连续跳升合并成一段）。

## 2026-11-30 晚补记：口径对齐 muse（用户同意）
- 熊市段改用本目录 `lib.py`（照抄 muse `2026-11-23/lib.py`）的 `bear_mask`：只算 SPY 收盘低于前高 −20% 的交易日，前高从 2006-01-03 起算；
  原先写的"前高 → 谷底整段"作废。筛选段/留出段改用 `lib.split80`（前 int(0.8n) 个交易日）。
- 这次改口径时各条筛选段都已经没过门，改动不影响任何结论；改前改后的熊市段数字都记在 catalog notes 里。
