# PRE_REGISTER — r103b Fear & Trend 组合版（r103 的抢救变体）

## 来源
- 与 r103 同一篇文章：AlgoEdge Insights〈Bitcoin Options Fear Gauge (DVOL) Trading Strategy〉，约 2026-11-14。
- 链接：https://algoedgeinsights.beehiiv.com/p/bitcoin-dvol-fear-gauge-trading-strategy
- 规则原文（文章 "The rule, in one line of math" 一节，已实读核对）："At each daily close t, for each coin: FearGauge[t] = mean over w in {14,30,60,90} of 1[DVOL[t] > average(DVOL, last w days)]; PlateauTrend[t] = mean over w in {30,50,75,100,125,150,200} of 1[Price[t] > average(Price, last w days)]; Weight[t] = 0.5 × FearGauge[t] + 0.5 × PlateauTrend[t], the rest in stablecoins. The weight is decided at the close and earns the next day's return. The portfolio is half Bitcoin, half Ether."
- 查重：与 r103 同来源、同家族（DVOL FearGauge），是 r103 的抢救变体，按任务体抢救规则新立 r103b，不另查重。

## 抢救逻辑（针对 r103 死因）
- r103 死因：全窗口 alpha t=1.65（离 2 差 0.35），留出段 alpha 年化 −32.54%；机制：恐惧信号在 2025–26 失效——恐惧持续高企而价格磨底，单纯"恐惧买入"在下跌趋势里接飞刀（留出段 Sharpe −0.991 对 SPY +0.503）。
- 抢救机制：加趋势腿 PlateauTrend（价格高于长期均线的比例），恐惧买入只在价格站上长期均线时才满配；趋势腿与恐惧腿相关性 +0.02（BTC）/+0.08（ETH），作者称"在不同日子进场、互相 cushion 坏 stretches"。这是作者自己发表的组合版，不是事后拼凑。
- 风险提示：组合版已发表 Sharpe 0.89 < 同期 SPY 门 0.937，且作者自承 2025 +7%、2026 −5%（留出段近乎平盘），新门第二关（留出段 alpha>0）同样危险；回测定夺，不预设结论。

## 规则（写死，动手前定）
- 数据：Deribit DVOL 日度（BTC 与 ETH 各自序列，currency=BTC/ETH，resolution=1D）；Binance BTCUSDT 与 ETHUSDT 日度收盘价（价格热身自 2020-06-01 起拉）；Yahoo SPY 日度复权收盘价（基准）。
- 信号（每币各自算）：FearGauge_coin[t] = mean over w ∈ {14,30,60,90} of 1[DVOL_coin[t] > MA_w(DVOL_coin)[t]]；PlateauTrend_coin[t] = mean over w ∈ {30,50,75,100,125,150,200} of 1[Price_coin[t] > MA_w(Price_coin)[t]]；MA 均为含当日收盘价在内的 trailing 均值。
- 仓位：Weight_coin[t] = 0.5 × FearGauge_coin[t] + 0.5 × PlateauTrend_coin[t]；组合 = 0.5 × Weight_BTC 的 BTC + 0.5 × Weight_ETH 的 ETH，其余稳定币（现金，收益 0）；t 日收盘定仓，吃 t+1 日收益。
- 成本：单边 5bps，按每币权重变化加权：0.0005 × (0.5×|ΔW_BTC| + 0.5×|ΔW_ETH|)，在新权重生效的首日扣除（本库口径；原文用 10bp，比本库更重）。
- 窗口：2021-07-02 → 2026-11-30（与 r103 同窗口：DVOL 90 日热身 + 价格 200 日均线热身后；首个收益日 2021-07-02）。分割点：收益序列前 80% 为筛选段、后 20% 为留出段（split_index = int(0.8 × N)，与 r103 同口径；留出段约自 2025-10-31 起）。
- 熊市段：窗口内 SPY 从高点回撤 ≥20% 的交易日，合并计算，日收益 √252 年化。
- 基准：同期 SPY buy-and-hold（新门规定）。
- 门：共用 gate.py evaluate（self_financing=False，策略占本金、含持现金时段，必须扣 RF；RF 为 Ken French 日度）。t = min(OLS, NW)，t≥3 且留出段 alpha>0 才算 win；2≤t<3 记候选；t<2 或留出段 alpha≤0 判 killed。标签：全窗口 Sharpe ≥ SPY+0.2 且熊市段 Sharpe ≥ SPY 熊市段 →「可替代 SPY」，否则「只当组合零件」。

## 已发表数字（原文，成本后，供对照，不作判定依据）
- Fear & Trend（50/50）：$1 → $3.42 对买入持有 $1.63；Sharpe 0.89 对买入持有 0.45；年化 26%；最大回撤 −39% 对 −76%；平均仓位 46%。
- 分腿：Fear Gauge only（50/50）Sharpe 0.79；Plateau Trend only Sharpe 0.75；买入持有 Sharpe 0.45。
- 分年：2022 −24% 对 −65%；2023 +82% 对 +123%；2025 +7% 对 −6%；2026 −5% 对 −17%。
- 作者六项检查：4 通过 2 失败——失败项为"运气检验"（约 70 个变体后运气 Sharpe 约 1.03 > 实测 0.89，DSR 置信度仅 37%）与"分段稳定性"（三分段 Sharpe 0.83/1.62/0.05，2025-01 以来近乎平盘），结论 "not ready to trade, yet"。
