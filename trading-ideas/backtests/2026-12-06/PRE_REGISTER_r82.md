# PRE_REGISTER — r82 "In and Out" ROC cross-comparison bull/bear switch

- 候选编号：r82（动手前 `--next-id` 实测 = r82；2026-12-06 03:49 PT）
- 来源：Quantopian 论坛存档帖 https://quantopian-archive.netlify.app/forum/threads/new-strategy-in-and-out.html ；QuantConnect 论坛 discussion 10246；QC 嵌入回测 https://www.quantconnect.com/terminal/cache/embedded_backtest_da51d99dd0386904147a95a59085d030.html（2026-12-06 实读全文，main.py 代码逐条核对，见 _work/in-and-out.html）
- 已发表数字（QC 嵌入回测，2008-01-01→2021-01-01）：Sharpe 1.408、CAGR 22.46%、累计 +1296.25%、最大回撤 −16.5%、162 笔交易、胜率 76%、Alpha 0.18、Beta 0.125、费用 $1,421.64。终点按 CAGR 反推约 2021-01（SetEndDate 在代码里被注释掉，实际终点不确定——本轮以 2008→2026 全窗口重算为准）

## 规则（按 QC main.py 逐条冻结，不许事后改）

- 标的：信号池 SLV、GLD、XLI、XLU、DBB、UUP、SPY；牛市腿 SPY、QQQ；熊市腿 TLT、TLH。持仓上限 99%（每腿 49.5%，1% 现金），始终满仓，无现金腿。
- 参数：HISTORICAL_SAMPLE_SIZE = 126；time_constant = 85（代码默认值，原帖讨论过 50/85/100/200——本轮只用 85，不调参）。
- 每日信号（交易日 t，用截至 t−1 收盘的数据，无前视）：
  - σ = SPY 日收益过去 126 个交易日的标准差 × √252。
  - lookback = int((1−σ)×85)；settling = int(σ×85)。
  - ROC = 各信号标的过去 lookback 日涨跌幅（收盘价，截至 t−1）。
  - 熊市怀疑（三个同时成立）：GLD 涨幅 > SLV；XLU 涨幅 > XLI；UUP 涨幅 > DBB。
- 状态机（按代码顺序，两个 if 不是 elif）：
  - 若怀疑成立 → bull = False，last_downturn = day_count。
  - 若 day_count ≥ last_downturn + settling → bull = True。
  - day_count += 1。初始 bull = True，last_downturn = 0，day_count = 0。
- 交易：只在状态变化时调仓（代码用 Liquidate + SetHoldings，只在持仓与目标不一致时下单）。牛市 49.5% SPY + 49.5% QQQ；熊市 49.5% TLT + 49.5% TLH。
- 执行口径（日线复现简化，QC 原版是开盘后 60 分钟算信号、120 分钟交易）：信号用截至 t−1 收盘价算，t 日持仓按信号定，t 日收益 = 持仓从 t−1 收盘到 t 收盘的加权收益。日内开盘价差异忽略，属二阶误差，写进 notes。
- Warmup（按代码如实复现）：SetWarmUp(350 天)。策略从 2008-01-01 起算 350 个日历日后的首个交易日（2008-12-16）才出第一个信号，在此之前现金（0% 仓位，收益 0）。history 预加载 126+1 日。
- 成本：单边 5bps/腿。每次切换 = 卖 2 腿 + 买 2 腿，各 49.5% 权重 → 成本 ≈ 4 × 0.495 × 5bp ≈ 9.9bp/次（按 10bp 计，切换日扣除）；首次建仓 2 腿 ≈ 5bp。期末不平仓。
- 交易数口径：legs = 每次切换 4 腿 + 首次建仓 2 腿（与 QC 的 162 笔订单同口径）。

## 窗口与分段（动手前定死）

- 窗口：2008-01-01 → 2026-11-30，日频（18.9 年，含 2008、2020、2022 三轮熊市）。数据：Yahoo 调整收盘（yfinance），从 2007-06-01 起拉（留足 warmup + 126 日历史）。
- 分割点规则（机械，不挑段）：窗口内交易日的 80% 处——前 80% 为筛选段，后 20% 为留出段。分割日 = 窗口内第 ceil(0.8×N) 个交易日的次日（下载数据后按此规则算出具体日期，写进结果，不许改）。
- 熊市段：窗口内 SPY 从高点回撤 ≥20% 的所有交易日，合并计算；熊市段 Sharpe 按日收益 √252。
- 基准：同期 SPY buy-and-hold，日收益，rf=0，每段重算。
- 过关门（2026-12-05 起的新门）：筛选段与留出段均须策略 Sharpe ≥ max(0.6, 同期 SPY Sharpe + 0.2)；熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe；交易数 ≥100。

## 亲戚（notes 里点名）

- GTAA 家族 r7-gtaa-absolute-momentum、r8-gtaa-score、r16-gtaa-weekly（全杀）、r17-haa 系列（全杀）：区别是本条信号不是 SPY 自身趋势/动量，而是三组跨资产相对强弱 ROC 交叉（避险跑赢风险 = 熊市怀疑）；且无现金腿，熊市切长久期国债而非现金/短债。
- r12-tqqq-qqq-band（backlog，TQQQ/QQQ 均线切换）：同为 SPY/QQQ 牛市腿，但信号与熊市腿完全不同。
- r14-vol-edge（已杀）：本条不用波动率信号（σ 只定 lookback/settling 长度，不定方向）。

## 先验与风险（写进 notes）

- 成名策略幸存者筛选 + time_constant=85 调参嫌疑（原帖讨论过 50/85/100/200）。
- 最大风险点：留出段（2023–2026 强牛市）与熊市段——TLT 在 2022 加息年大跌，熊市段门可能过不了；2022 熊市段策略若切了 TLT/TLH 会与 SPY 一起跌。
- QC 分钟分辨率执行价细节与本轮日线复现有小差异，结论以本轮重算为准。
