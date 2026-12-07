# PRE_REGISTER — r89-keel-carver-acceleration-crypto（暂编号 r89，发布前以 --next-id 复核）

## 候选
Keel《Do Robert Carver's trading rules work on crypto?》（2026-12-03）中的 Trend Acceleration 规则（Carver《Advanced Futures Trading Strategies》），用 Binance 现货全历史重跑。
来源：https://usekeel.io/strategies/carver-acceleration-crypto（规则页全文实读）
与原发表的区别（写死在先）：原发表是 2024-08-15→2026-12-01、Hyperliquid 永续、20 只币（2026-12 回望选出的 top20，含 HYPE/PUMP 等 2017 年不存在的币）；本轮按本库 crypto 规则走**全历史含 2022 熊市**，宇宙换成 2017 年即存在的 10 只主流币（见下），不是原发表的复现——原发表数字只作先验/量级 sanity check。

## 已发表数字（原 2.3 年窗口，仅作先验）
- 默认设置（speed 16，top20）：Sharpe 0.75，+53.4%，最大回撤 −28.7%，3,592 笔交易，543 个仓位，2024-08-15→2026-12-01，费后（4.5bp 费 + 4.5bp 滑点 + funding）。
- 设置网格：speed 16 在 3 majors 上 Sharpe 0.93（+76.3%）；speed 8/32/64 多数更差（−0.37 ~ +0.67）。本轮只测默认 speed 16，不挑最优。

## 规则（按 Keel 规则页逐条抠出；与原文不同的地方在"简化"一节写明）

宇宙（10 只，2017-11-09 起 Yahoo 日线全有，固定名单、时点安全——全部在窗口起点前已存在）：
BTC、ETH、XRP、BCH、LTC、ADA、XLM、NEO、EOS、XMR（现货，Yahoo -USD 收盘价）。

每只币每日信号（speed = 16）：
- trend[t] = (EWMA16(close) − EWMA64(close)) / std36(Δclose)——EWMA 为 span 口径（α=2/(span+1)，adjust=False）；分母是 36 日价格变化（非收益）的标准差（price points，照 Keel 配置 VolatilityStandardizer）。
- raw[t] = trend[t] − trend[t−16]。
- scale[t] = 过去 90 日 |raw| 的均值（不足 90 日时用已有值 expanding）。
- forecast[t] = clip(raw[t] / scale[t] × 10, −20, +20)。

仓位：
- σ_i[t] = 36 日日收益标准差（ReturnVolatility，window 36d）。
- weight_i[t] = (forecast_i[t] / 10) × (0.25/√365) / σ_i[t]（每只币目标年化波动 25%，crypto 按 365 日年化）。
- 总杠杆上限 2.0：若 Σ|weight_i| > 2，等比缩放至 2。
- 每日再平衡；warmup 250 日。

执行时滞（与 r88 同口径，无前视）：
- forecast[d] 用截至第 d 日收盘的数据；第 d 日持仓 = weights(forecast[d−2])（信号日收盘后算出、次日收盘执行、再下一日开始计收益的等价写法与 r88 lag=2 一致）。
- 首个收益日为窗口下标 251。

## 简化（相对 Keel 配置，写死在先）
1. 无 IDM 聚合：Keel 用 IDMPortfolioAggregator（币间相关低时放大仓位）；本轮不用 IDM，单币 25% 目标波动 + 总杠杆 2.0 上限。信号本身不变，只影响仓位大小；省略 IDM 是保守方向（不放大杠杆）。
2. 无 10% 缓冲带：Keel 只在偏离目标 >10% 时调回带边；本轮每日再平衡到目标权重。缓冲只降换手，省略会略高估成本（成本按 5bps/边实算）。
3. 现货日线替代永续：无 funding 成本；现货无杠杆但权重公式本身可超 1（总上限 2.0，与 Keel 的 max_leverage 2 一致）。
4. 宇宙不同：Keel 的 top20（2026-12 回望）→ 本轮 2017 年即存在的 10 只主流币。结论只针对"加速信号在主流币全历史上的 edge"，不宣称复现 Keel 的 0.75。

## 窗口与分割（动手前定死）
- 窗口：2018-01-01 → 2026-11-30（日频，crypto 365 日；含 2022 熊市；2020-03、2022 均在内）。
- 策略收益日：2018-09-08 → 2026-11-30，共 3005 日（warmup 250 日后）。
- 分割点（按收益日 80/20）：筛选段 2404 日（2018-09-08 → 2025-04-08），留出段 601 日（2025-04-09 → 2026-11-30）。
- 熊市段：窗口内 SPY 回撤 ≥20% 的交易日（SPY 日历），映射到 crypto 日历（取当日 SPY 回撤状态，前值填充）；合并计算。

## 成本与基准
- 成本：单边 5bps；每次再平衡按权重变化量计：cost = 0.0005 × Σ|Δw|。
- 基准：每段同期 SPY buy-and-hold Sharpe 重算（SPY 自身交易日，√252）；策略 Sharpe 按 crypto 日收益 √365。
- Sharpe 口径：rf=0。熊市段策略 Sharpe 同样 √365，SPY 熊市段 √252。

## 过关门（2026-12-05 起的新门）
- 筛选段与留出段：策略 Sharpe ≥ max(0.6, 同期 SPY Sharpe + 0.2)；熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe；两段都过才算合规。
- 交易数 legs ≥ 100（每日再平衡多币种，legs 预计数千；另报告 switches 天数）。

## Sanity check（不是复现校验——宇宙不同，做不成复现）
同一实现跑 Keel 窗口 2024-08-15 → 2026-12-01（warmup 250 日，首收益日约 2025-04）：量级对照发表值 Sharpe 0.75 / +53.4% / MaxDD −28.7%。
宇宙不同（本轮 10 只 2017 主流币 vs Keel 20 只 2026 top20），对不上不说明实现错、对上了也不说明复现成功；只看量级是否同阶、实现有无数量级 bug。
