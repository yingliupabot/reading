# PRE_REGISTER — r103 DVOL Fear Gauge (BTC 单币版)

## 来源
- AlgoEdge Insights（beehiiv newsletter）〈Bitcoin Options Fear Gauge (DVOL) Trading Strategy〉，约 2026-11-14 发布。
- 链接：https://algoedgeinsights.beehiiv.com/p/bitcoin-dvol-fear-gauge-trading-strategy
- 查重：2026-12-08 check-dupes --remote --url/--title 均未出现过（exit 0）。

## 亲戚（库内区别）
- r74-fng-timing（Crypto Fear & Greed 择时，killed）：信号源是 alternative.me 情绪指数（问卷/社媒合成），不是期权市场定价；机制不同。
- p1-vix-term-structure、p12-vix-spike-dip、r2-vix-premium、sweep-vixfix（均 killed）：全是美股 VIX（期限结构/尖峰抄底/卖 vol），标的与信号源都不同；本条是 crypto 期权隐含波动率 DVOL 做 BTC 择时。
- r20-ibs-country（killed）：同一 newsletter 的另一篇文章（国家 ETF IBS 日频反转），不是本条；同作者、不同策略。

## 规则（写死，动手前定）
- 数据：Deribit DVOL 日度（公开 API `public/get_volatility_index_data?currency=BTC&resolution=1D`，历史自 2021-03-23）；Binance BTCUSDT 日度收盘价；Yahoo SPY 日度复权收盘价（基准）。
- 信号：FearGauge[t] = mean over w ∈ {14, 30, 60, 90} of 1[DVOL_close[t] > MA_w(DVOL_close)[t]]，MA 为含当日收盘价在内的 trailing 均值。取值 {0, 0.25, 0.5, 0.75, 1}。
- 仓位：BTC 权重 = FearGauge[t]，其余为稳定币（现金，收益 0）；在 t 日收盘定仓，吃 t+1 日收益。首次定仓需 90 日均线热身。
- 成本：单边 5bps，按权重变化 |Δw| × 0.0005，在新权重生效的首日扣除（本库口径；原文用 10bp/单位交易量，比本库更重，原文数字偏保守）。
- 窗口：2021-07-01 → 2026-11-30（DVOL 全历史，含 2022 熊市，符合 crypto 全历史规则；2021-07-01 为 90 日热身后首个可交易日）。分割点：收益序列前 80% 为筛选段、后 20% 为留出段（split_index = int(0.8 × N)，N 为收益日数，动手前定死、由数据长度唯一确定）。
- 熊市段：窗口内 SPY 从高点回撤 ≥20% 的交易日，合并计算，日收益 √252 年化。
- 基准：同期 SPY buy-and-hold（新门规定，不管策略自然基准是什么）。
- 门：共用 gate.py evaluate（self_financing=False，策略占本金、含持现金时段，必须扣 RF；RF 为 Ken French 日度，文件滞后月份按末值补）。t = min(OLS, NW)，t≥3 且留出段 alpha>0 才算 win；2≤t<3 记候选；t<2 或留出段 alpha≤0 判 killed。标签：全窗口 Sharpe ≥ SPY+0.2 且熊市段 Sharpe ≥ SPY 熊市段 →「可替代 SPY」，否则「只当组合零件」。

## 已发表数字（原文，成本后，供对照，不作判定依据）
- $1 → $4.72（2021-07 起），BTC 买入持有 $2.21；Sharpe 1.01 对 BTC 买入持有 0.55；最大回撤 −44% 对 −77%；平均仓位 39%。
- 同期 SPY Sharpe 0.737（猎手实测）→ 旧 Sharpe 门 0.937，1.01 过门 +0.073。
- 试验次数：作者自述研究过程试过约 70 个变体（只记录不加码）。作者自评：三分段 Sharpe 0.83/1.62/0.05，2025-01 以来近乎平盘，结论 "not ready to trade, yet"；DSR 置信度仅 37%。

## 先验风险（写进 notes）
- 留出段（约 2025-08 起）策略近乎平盘而 SPY 约 +11%，留出段 alpha 很可能 ≤0，新门第二关可能直接判 killed——回测定夺，不预设结论。
- 样本约 5.3 年、一个完整熊市（2022），误差棒宽；DVOL 单一交易所（Deribit）数据源。
- ETH 单币版 Sharpe 仅 0.53，不测。
