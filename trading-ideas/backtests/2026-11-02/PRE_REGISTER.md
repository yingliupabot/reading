# PRE_REGISTER — 2026-11-02 新点子实测（事前定死，跑任何策略前锁定）

## 通用规则（全部 3 条共用）
- 数据：Yahoo Adj Close（yfinance, auto_adjust=True），新下载 common/prices_daily.csv
  与 common/prices_monthend.csv。样本一律拉到最长，不挑段。
  2026-11-02 03:43 PST 为盘前，本轮最后一个完整交易日为 2026-10-30（周五收盘），
  因此持有月末月为 2026-10，与 11-01 午间批窗口末端一致，可比。
- 成本：单边 5bps，按 drift 调整后换手计（沿用 11-01 午间批 common/lib.py 的
  monthly_weights_sim：cost = 0.0005 × Σ|Δw|，首仓按 0.0005 × 1 计）。
- Sharpe 口径：rf=0，月频 ×√12。比较基准一律同期 SPY buy-and-hold，同窗口、同分段重算。
- 分割（动手前定死，80% 持有月数切分，不许事后挑段）：见各条。
- 过关（缺一不可）：筛选段策略 Sharpe ≥ max(0.6, 同期 SPY 筛选段 Sharpe+0.5)
  且 留出段策略 Sharpe ≥ max(0.6, 同期 SPY 留出段 Sharpe+0.5)
  且 熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe。
  全窗口数字只报告、不作为过关依据。交易数 <100 直接判 blocked（点估计照常报告）。
- 熊市段定义（沿用 11-01 午间批）：月频 = 当月内任一交易日 SPY 相对历史最高收盘价
  回撤 ≥20% 的持有月（用日频 SPY 序列算峰值回撤，再映射到月，比月末回撤口径更忠实）。
- 执行口径：月末收盘定信号、次月持有，信号月收益不计入持有期；信号一律用
  信号月末及之前的数据（SMA、波动率窗口均不含持有月本身），无前视。
- 交易数口径（沿用午间批）：每月权重变化 ≠0 的腿数求和（含现金腿 SHY 的变化）。

## 1. r7-gtaa-absolute-momentum — Faber Ivy / GTAA 绝对动量（月频）
- 来源：Meb Faber《A Quantitative Approach to Tactical Asset Allocation》(2007)。
  catalog 全文关键词 Faber / GTAA / Ivy / absolute momentum / 10-month 均 0 命中，
  与已杀 p2-GEM 的区别：GEM 是相对动量（资产间比强弱）+ AGG 避险腿；
  本条是绝对动量（每只资产只跟自己的 10 月均线比，跌破即换现金），无相对排序。
- 宇宙（事前固定 5 只 + 现金腿）：SPY（美股）、EFA（发达海外股）、IEF（7-10Y 国债）、
  VNQ（REIT）、DBC（大宗商品）；现金腿 SHY（1-3Y 国债，代 T-bill）。
- 规则：每月末算每只资产过去 10 个月末收盘价的简单均线（含当月末）；
  价格 > 均线则次月持有，否则该份换现金。持有资产间等权；5 只全跌破则 100% SHY。
- 窗口：DBC 2006-02 上市，10 个月末形成期后首个持有月由代码算出
  （首个 5 只均有 10 个月末价的次月，预计 2007-01 附近），末月 2026-10。
  月频 ≥15 年下限，含 2008/2020/2022 熊市。
- 分割：持有月数 80% 切分，代码打印分割点后不再改动。

## 2. r7-invvol-unlevered — 无杠杆逆波动率多资产组合（月频）
- 与已杀 r2-risk-parity-levered 的区别：r2 是逆波动率配权 + 缩放到 10–12% 年化 vol
  + 期货杠杆实现；本条无任何杠杆、无 vol 目标缩放，纯粹检验“逆波动率配权本身”
  是否有 edge。r2 的杠杆/缩放腿不进入本条。
- 宇宙（事前固定 4 只）：SPY、TLT、GLD、EFA。
- 规则：每月末用过去 63 个交易日（约 3 个月）日收益算每只资产年化波动率
  σ_i = std(日收益) × √252；次月权重 w_i = (1/σ_i) / Σ(1/σ_j)，月末再平衡。
  首个持有月为 4 只均有 63 个交易日历史的次月（GLD 2004-11 上市，预计 2005-03 附近）。
- 窗口：首个持有月→2026-10，月频 ≥15 年下限，含 2008/2020/2022 熊市。

## 3. r7-permanent-portfolio — 永久组合跨资产等权（月频）
- 来源：Harry Browne 永久组合思想。与 11-01 午间批 r6-sector-equal-weight 的区别：
  r6 是 9 只行业 ETF 的股内等权；本条是跨资产类别等权（股/长债/黄金/短债），
  检验的是跨资产分散本身，不是行业分散。
- 宇宙（事前固定 4 只）：SPY、TLT、GLD、SHY，各 25%，每月末再平衡回等权。
- 窗口：GLD 2004-11 上市，首个持有月 2004-12（首月权重即等权，无形成期），
  末月 2026-10，月频 ≥15 年下限，含 2008/2020/2022 熊市。

## 储备候选（仅当 3 条主测全部有结论且仍有预算时才启动，另写补充预注册）
- VIX 水平分档降仓（SPY 暴露随 VIX 分档变化）：与已杀 p12-VIX-spike-dip 的区别
  须在补充预注册中写清——p12 是 spike 后抄底买入（事件驱动做多），储备条是
  水平分档持续降仓（风险管理减仓），机制方向相反；若写不清区别则不测。

## 查重结论（跑策略前已做）
- 线上 catalog.json（2026-11-02 11:43 UTC 版，已含 11-01 午间 diff）：backlog 仅剩
  6 条且全部 blocked（p8 FRED key、r3 pytrends 限流、r5-short FINRA 5 年、
  r5-mortgage 69 次切换、r5-pead IBES/CRSP、r6-spy-tlt-relmom 61 腿），无可测 backlog。
- 关键词查重：Faber/GTAA/Ivy/absolute momentum/10-month/200-day/low-vol/divided
  均无对应条目；Moreira-Muir 朴素市场缩放只是 r2-conditional-volmanage 的
  baseline 袖套（全样本 Sharpe 0.484 ≈ 市场 0.482，无 edge），故本轮不重测
  任何 SPY 波动率管理变体；信用 ETF 动量 r2-credit-etf-momentum 已杀，
  故不测 HYG/LQD 相对动量变体；单标的 SPY 趋势跟随按 11-01 午间批跳过清单
  （sweeps + p12 已有定论）不测；Halloween、52 周高点、GEM、税损 1 月仍跳过。
- lyra-killed.json（19 条，2026-10-26 版，见 11-01 午间批 SOURCES_AND_DEDUP.md）：
  无多资产绝对动量、无逆波动率组合、无跨资产等权条目。
