# PRE_REGISTER — r104 Adaptive Asset Allocation (Butler, Philbrick & Gordillo 2012)

## 来源
- GitHub Essa-Shakeel/quant-100（2026-12-02 新仓库，100 策略），SPEC.md row 059；RESULTS.md row 12。
- 链接：https://github.com/Essa-Shakeel/quant-100
- 规则原文（SPEC.md L230，已实读核对）："Month-end: universe SPY IWM EFA EEM VNQ IEF TLT LQD DBC GLD; keep top 5 by ret(126); C = corr(60 days) scaled by vol(20) to a covariance; w = inv(C) @ ones; negatives to 0; normalize to sum 1." 来源：Butler, Philbrick, Gordillo 2012, "Adaptive Asset Allocation: A Primer".
- 查重：2026-12-08 check-dupes --remote --url/--title 均未出现过（exit 0）。

## 亲戚（库内区别）
- r7-permanent-portfolio、r7-invvol-unlevered、r14-holy-grail、r16-gtaa-weekly（均 killed）、r17-faber-tactical-yield（backlog）、r20-vaa-g12/r20-baa-g12（killed）：都是 GTAA/配置家族，但规则都不同——本条是"动量选 5 + 最小方差加权"，不是等权/逆波/固定组合/金丝雀轮动；库里无 Adaptive Asset Allocation 条目（grep "adaptive asset" 0 命中）。
- quant-100 同仓库其他策略（如 033 IBS SPY，Sharpe 0.76）不是本条；IBS 家族已杀两回，不测。

## 规则（写死，动手前定；按 quant-100 SPEC 通用约定）
- 数据：Yahoo 日频复权收盘价（Adj Close），10 只 ETF：SPY、IWM、EFA、EEM、VNQ、IEF、TLT、LQD、DBC、GLD；下载 2007-01-01 → 2026-11-30。
- 再平衡：每月最后一个交易日收盘定仓，权重吃下一交易日起的收益；每月权重在月内不变。
- 选股：ret(126) = close / close.shift(126) − 1（126 个交易日 = 6 个月），取最高的 5 只；不够 126 天历史的标的剔除（2008-01 首个再平衡时 10 只均有足够历史）。
- 协方差：C_ij = corr_ij × vol_i × vol_j；corr 为过去 60 个交易日的日收益相关系数矩阵，vol 为过去 20 个交易日的日收益标准差 × √252（年化；共同因子不影响归一化后的权重）。
- 权重：w = inv(C) @ ones（C 奇异时用 pinv）；负权重截 0；归一化使和为 1；其余 5 只权重 0；始终满仓（无现金）。
- 成本：单边 5bps，按权重变化 Σ|Δw| × 0.0005，在新权重生效的当月第一天扣除；首次建仓（2008-02）按从现金 0 权重计。
- 收益序列：月频。月收益 = 该月内 Σ(权重 · 日收益) 的日复利 − 当月成本。SPY 月收益 = 同月 SPY 日收益复利。首个收益月 2008-02，末月 2026-11，共 226 个月。
- 窗口：2008-02 → 2026-11（月频 18 年 10 个月，满足 15–20 年下限，含 2008/2020/2022 熊市）。分割点：收益序列前 80% 为筛选段、后 20% 为留出段（split_index = int(0.8 × 226) = 180，动手前定死）。
- 熊市段：某月月末 SPY 收盘价较其（日频）历史高点回撤 ≥20% 的月份，合并计算；Sharpe 按月收益 √12 年化（gate.py periods_per_year=12）。
- 基准：同期 SPY buy-and-hold（新门规定）。
- 门：共用 gate.py evaluate（self_financing=False，策略占本金，必须扣 RF；RF 为 Ken French 日度复利到月）。t = min(OLS, NW)，t≥3 且留出段 alpha>0 才算 win；2≤t<3 记候选；t<2 或留出段 alpha≤0 判 killed。标签：全窗口 Sharpe ≥ SPY+0.2 且熊市段 Sharpe ≥ SPY 熊市段 →「可替代 SPY」，否则「只当组合零件」。

## 已发表数字（quant-100 RESULTS.md row 12，成本后，供对照，不作判定依据）
- 全窗口 2008-01→2026-11：CAGR 10.4%、波动 9.5%、Sharpe 0.94、Sortino 1.33、MaxDD −18.0%；同期 SPY：CAGR 10.9%、Sharpe 0.55、MaxDD −51.9%。
- IS（2008–2016）Sharpe 1.23，OOS（2017–2026）Sharpe 0.70；延迟一天执行 Sharpe 0.91；DSR（100 次试验）0.90；年换手 10.9 倍；无前视（No lookahead: yes）。

## 先验风险（写进 notes）
- OOS Sharpe 从 1.23 衰到 0.70（作者自承部分是债券顺风）；DSR 0.90 未过 0.95 显著线。
- 2008–2026 窗口含两段债券牛市；2022 熊市段（股债同跌）表现须分段验。
- 试验次数：本条是 quant-100 仓库 100 条规则之一（notes 记录 100 次试验背景；只记录不加码）。
