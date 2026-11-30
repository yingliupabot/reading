# PRE_REGISTER — 点子挖掘日报 r25（2026-11-21 03:43 PST 轮次）

> 动手前定死，事后不改。所有数字、窗口、分割点、legs 口径均在本文件写死后才跑脚本。

## §0. 轮次前提（2026-11-21 03:43 PST）

- Pull-check：HEAD `19c1640`（2026-11-20 读 Blog 轮次，只改 `读blog/index.html`；
  父提交链含 `221372a` = r24 点子库发布 PR #26），live catalog 306 条
  （killed 250 / backlog 44 / published 12），与 r24 `catalog_post.json` 逐条一致，
  无第三方新提交。`lyra-killed.json` 21 条不变。
- 本地 ETF 日线已刷新至 2026-11-20 收盘（SPY 689.81，11-19 为 715.87、11-18 为 730.20，
  两日大跌；BTC 58,798.98）。QQQ OHLC 至 2026-11-20。S&P 500 panel（panel_close.pkl，
  516 只）最后一日 2026-11-06，11 月为不完整月，月频测试整月截止 2026-10-31。
- **FRED 不可达（本轮实测）**：fredgraph.csv 三次超时（T10Y3M/UNRATE/SAHM，
  60s/180s 均失败）；NAPM 返回 404 + bot 挑战页。本地沿用 r24 拉取的旧数
  （T10Y3M 至 2026-11-19、UNRATE/SAHM 至 2026-10）。本轮无主测条目需要 FRED；
  r25-ism-pmi-rotation 因此 blocked（见 §3h）。
- 用户待定项未变（截至 11-20 晚）：① Tiingo 免费档实测建号许可（Dogs 三选一，
  默认 (c) 放着）；② cash-and-carry 熊市段测量局限 (a)/(b)；③ r17/r18/r19 已发布
  EDGAR 条目是否按修复后解析器重算；④ TSMOM 与全球季节性是否进 backlog；
  ⑤ Deflated Sharpe 窄版提案；⑥ Supertrend 3D vs PutWrite 二选一；⑦ Sahm 交叉核对
  与 §3d 规则冲突（r23 新增，待 parent 裁定）。默认：Dogs 仍 blocked、规则不变、
  已发布数字不动、两篇论文本轮不测不进库、Supertrend 3D / PutWrite 本轮不测、
  Sahm 按书面 m-1 规则执行。
- Hunting 两路已分派并交回（route A：GitHub/TradingView，4 正式 + 1 条件；
  route B：论文/博客/Reddit/HN，4 条），查重均已做（catalog + lyra 全文 grep）。
  候选清单见 §3；处置见 §3h。

## §1. Backlog（44 条）— 全部结构性 blocked，不重测

- 与 r24 §1 同一批 44 条（p8-credit-spread、r3-attention-reversal、
  r5-short-interest-crosssection、r5-mortgage-homebuilder-rotation、r5-pead-microcap、
  r6-spy-tlt-relmom、r11-dogs-dow、r12-mom-rsi-vix、r12-tqqq-qqq-band、r13-noise-area-nq、
  r15-stacked-trend、r15-fed-model、r17-piotroski-fscore、r17-faber-tactical-yield、
  r17-triple-screen-elder、r18-gpa-long、r18-piotroski-f8、r18-move-duration、
  r19-commodity-carry、r20-shooting-star、r20-smc-bos、r20-breakeven-tip、r20-13f-sold、
  r20-lumber-gold、r21-quant-value、r21-lsv-contrarian-value、r21-qqq-qyld-switch、
  r21-ggc-enhanced、r22-orgcap、r22-ipo-short、r22-tqqq-quadrant-stack、
  r22-chimeric-alloc、r22-spinoff、r22-illiquid-exspecial、r22-market-extremes、
  r22-activist-13d、r22-stock-split、r23-cot-commercials、r23-scenario-opt、
  r23-predict-anomalies、r23-putcall-fear、r24-btc-macd-zeroline、r24-eth-sma-rsi、
  r24-penguin-vol）。
- **数据关重测（本轮，2026-11-21 04:0x 实测）**：
  - Nasdaq CHRIS：nasdaq.com 连接失败（000）、jsdelivr 镜像 404、
    data.nasdaq.com API 返回 Incapsula 拦截页 → r19-commodity-carry 继续 blocked。
  - Stooq `d/l` 端点：HTTP 200 但返回 JS 验证页 → r20-lumber-gold 继续 blocked。
  - 本轮无 backlog 解 block。

## §2. 通用口径（沿用 r21/r22/r23/r24）

- 成本单边 5bps（每次进/出各计一次，按实际换手额计）；Sharpe rf=0；基准一律同期
  SPY buy-and-hold；有效门 = max(0.6, SPY+0.5)；筛选段前 80% / 留出段后 20%
  （观测数切，lib.split80 作用于收益序列，分割后实际日期在报告里写清）；
  熊市段 = 窗口内 SPY 回撤 ≥20% 的时段合并（lib.bear_mask），日收益 √252；
  legs 口径沿用 r22/r23/r24：月频/日频持仓策略按持有期 entries 计；
  日内短线策略按实际交易笔数计；**切换次数与 episode 数另行报告**，
  开关类策略须在 notes 里写明独立样本数弱的 caveat。
- 月频策略日收益均匀摊分口径同 r20 §2；执行口径：月末收盘定信号、
  次月首个交易日收盘执行；日线策略信号日收盘确认、次日开盘执行（除非本节另有写明）。
- 月末偏移一律用 Period 算术，DateOffset 月份算术禁止用于月末表查找
  （r24 教训：DateOffset 从月末出发常落到非交易日，致 153/237 个信号月丢失）。
- 独立复核：本轮从有数字条目中随机抽 1 条（seed 20261121），用不 import lib 的
  独立脚本重算，全对才算通过。

## §3. 测试顺序（写死，按优先级：先快后重）

r25-gap-go-daily → r25-cppi → r25-qqq-dip-topup-williams →
r25-dynamic-momentum → r25-crypto-rev24h → r25-aegis。
测到合规即停；全 killed 则继续直到 6 条测完。
其余候选处置见 §3h（blocked 记 backlog，不硬测；dropped 写明理由）。

### §3a. r25-gap-go-daily — SPY 跳空延续（日线版 Gap-and-Go）

- 来源：crosstrade.io Gap-and-Go 规则与 Pine 脚本
  https://crosstrade.io/learn/trading-strategies/gap-and-go
  （minGap 0.4%、开盘 5 分钟确认、ATR 止损）；质量门控版仅作机制参考
  https://forexr.com/pine-scripts/quality-trend-join-long-gap-and-go-jonjinadsf
- 规则（daily）：标的 SPY 日线 OHLC（Yahoo，现成）。
  gap_t = (Open_t − Close_{t−1}) / Close_{t−1}。
  gap ≥ +0.4% → 当日开盘价做多；gap ≤ −0.4% → 当日开盘价做空；
  |gap| < 0.4% 不交易。当日收盘价平仓，不持仓过夜。
  当日收益 = 方向 × (Close_t − Open_t)/Open_t − 0.001（每笔往返单边 5bps × 2）。
  不设 FOMC 过滤（基础版；FOMC 日跳过可作抢救变体，来源页明确写了 FOMC 日效果差）。
- 改编披露：日内 5 分钟开盘确认 + VWAP 确认被省略——无免费 10–20 年分钟线
  （与 r16-nr7 notes 里“明确不用 Crabel 原版日内 ORB”同一数据约束）。
  本条是日线近似，机制“隔夜跳空顺势做当日”不变，信号质量打折已明写。
- 窗口：daily，2006-01-03 → 2026-11-20（约 20 年，含 2008/2020/2022 熊市）。
  legs = 实际交易日数（预估 |gap| ≥ 0.4% 的交易日约 1,300–1,800，脚本先数，
  <100 则 blocked）。Native freq 日频 252。
- 注：与已杀 r15-oops-spy（跳空反做）是镜像假设；与已杀 r20-dual-thrust
  （日内区间突破的日线近似）信号源不同（隔夜跳空 vs 日内区间），不收敛。

### §3b. r25-cppi — CPPI 底线保护（Constant Proportion Portfolio Insurance）

- 来源：Perold (1986) / Black & Jones (1987) 原始框架；规则写法见
  https://www.getswoopr.com/strategies/constant-proportion-portfolio-insurance/ ；
  乘数与缺口风险见 https://kaisquant.com/posts/cppi-portfolio-insurance-gap-risk/ ；
  框架对照见 https://ryanoconnellfinance.com/rebalancing-disciplines/
- 规则（daily）：标的 SPY（风险腿）/ SHY（安全腿，T-bill 代理，Yahoo 日线现成）。
  - 每年 1 月首个交易日重置：底线 F = 当年组合价值 V 的 90%；年内 F 按 SHY 收益增值，
    即 F_t = F_reset × (SHY_t / SHY_reset)。
  - 乘数 m = 5；股票敞口上限 100%、下限 0%。
  - 每日收盘调仓：目标股票敞口 E_t = min(max(5 × (V_t − F_t), 0), V_t)，其余放 SHY。
    组合价值 V_t 用当日收盘价算（无前视：调仓价即当日收盘价）。
  - 成本单边 5bps，按实际换手额计（|ΔE| × 0.0005，同 r7 GTAA 口径）。
  - 组合演化：V_{t+1} = E_t×(1+r_SPY,t+1) + (V_t−E_t)×(1+r_SHY,t+1) − 成本。
  - Cash-lock 说明：若 V_t ≤ F_t 则 E=0 全仓 SHY，cushion 不再恢复，直至次年 1 月重置。
    这是 CPPI 的标准行为，不是 bug。
- 窗口：daily，2006-01-03 → 2026-11-20（约 20 年，含三轮熊市）。
  legs = |ΔE| > 0 的调仓日数（预估约 5,000）。Native freq 日频 252。
- 注：全库唯一带硬底线的机制。熊市段亏损被底线框在约 −10%/年；
  牛市 cushion 膨胀后敞口顶到 100% 上限、基本等于满仓 SPY——与 GTAA/GEM
  在牛市反复下车的关键区别。最接近的亲戚 r2-risk-parity-levered 是 constant-mix
  （凹性 payoff，卖保险），CPPI 是凸性（买保险），机制相反，不收敛。

### §3c. r25-qqq-dip-topup-williams — QQQ 抄底杠杆顶仓

- 来源：Past Performance Lab Issue 13《Buy the Dip Strategy Backtest:
  4 Rules vs QQQ and Leverage》，2026-11-15，
  https://www.pastperformancelab.com/p/buy-the-dip-strategy-backtest-leverage
- 规则（daily）：标的 QQQ（Yahoo OHLC Adj Close，含分红总收益）。
  - 信号：Williams %R(2) = (HH(2) − Close)/(HH(2) − LL(2)) × (−100)，
    HH/LL 为过去 2 日（含当日）最高/最低价；%R < −90 为信号日（收盘确认）。
  - 入场：信号日次日开盘顶仓至 2×（借 1×）；持有期间若当日收盘价 > 前一日最高价，
    则当日收盘退出顶仓（该日仍按 2× 计收益），次日开盘恢复 1×。
    已在顶仓期间的新信号不重复入场。
  - 借贷成本：顶仓日按 BIL 日收益 + 0.015/252 计（T-bill + 1.5pp，BIL 日收益代理
    T-bill 日利率；FRED 不可达，见 §0）。
  - 交易成本：每次进/出顶仓按 1× 名义额单边 5bps（本库口径；原文 0.02%/笔，差异披露）。
  - 执行：次日开盘（原文口径；Williams %R 版收盘成交年化 32% vs 次日开盘 29%，
    本文用次日开盘，与原文主表一致）。
- 窗口：daily，信号自 2013-01-09 起，策略收益 2013-01-09 → 2026-11-20
  （原文窗至 2026-09-30，本轮延至数据最新日，披露）。
  含 2020/2022 熊市。legs = 顶仓 episode 数，预检 267 个（≥100，见 check_qqq_panel.py；
  信号日 321 天、在 2× 天数 1,311 天、占 24.95%）。Native freq 日频 252。
- 对照诊断（只报告，不作过关条件）：steady leverage = 每天固定 1.2495× QQQ
  （E = 24.95% 平均顶仓比例），同借贷成本、无交易成本（原文口径）。
- 注：与已杀 sweep-williams-r（Williams %R 超买超卖独立反转交易）机制不同：
  本条是核心仓永远 100% QQQ、信号只决定杠杆顶仓，不丢牛市 beta；
  notes 里写明区别。KAMA 版（同文终值最高）规则未在文中写全，不测。

### §3d. r25-dynamic-momentum — Daniel & Moskowitz (2016) 动态动量

- 来源：Kent Daniel & Tobias Moskowitz《Momentum Crashes》, JFE 122 (2016) 221–247。
  原文 PDF 已取（kentdaniel.net，本地 dm_momentum_crashes.pdf + .txt）。
  机制综述：https://www.quantsportal.com/momentum-crashes/ ；
  Alpha Architect 综述：https://alphaarchitect.com/cross-sectional-momentum/
- 基础 WML（monthly，S&P 500 panel = panel_close.pkl，516 只，现时成分，
  survivorship 偏差明示，同 r24-hqm-top50 口径）：
  每月末按 12-1m 收益率（月末收盘 t−1m / t−13m − 1，PeriodIndex 月度查找）
  排序，做多最高十分位、做空最低十分位，等权，持有 1 个月；
  月末收盘定信号、次月首个交易日收盘执行（§2 月频口径）。
  有资格须 ≥252 个交易日历史。成本：Σ|Δw| × 0.0005（mirror r24-hqm-top50，
  多空两腿权重变化绝对值之和）。
  首个信号 2007-02 月末（12-1m 需 t−13m 月末价，数据自 2006-01 起）、
  首个持有月 2007-03 → 2026-10-31（236 个月，整月；panel 最后一日 2026-11-06，
  11 月为不完整月，不计入）。legs = 每月多空仓位 entries 之和（约 100/月 × 236）。
- 动态权重（论文 Eq. 6 + Table 5 第 4 列 + §4.1/§4.3 OOS 做法，改编处逐条披露）：
  - 市场状态（SPY 日线 Adj Close + BIL 日线）：IB_{t−1} = 1 若过去 24 个月
    SPY 累计总收益（月末收盘对月末收盘）< 0，否则 0；
    σ̂²_{m,t−1} = 前 126 个交易日 SPY 日超额收益（SPY 日收益 − BIL 日收益）
    的方差（截至形成月末）。
  - 归一化：v̄B = 筛选段（前 80% 持有月）内 IB=1 的月份的 σ̂²_m 均值；
    IBσ²_norm = IB_{t−1} × σ̂²_{m,t−1} / v̄B（论文 Eq. 5 的归一化，
    使熊市月该变量均值为 1；v̄B 只用筛选段算，留出段不动）。
  - 均值预测（论文发表系数，不在我们的数据上拟合）：
    μ̂_t = 0.01973 − 0.00397 × IBσ²_norm（小数/月；论文 Table 5 第 4 列
    γ̂0=1.973%/月、γ̂int=−0.397%/月，t 值 7.1/−5.7）。
    **披露**：该系数由 Daniel & Moskowitz 在 1927–2013 CRSP 数据上估计，
    与我们窗口 2007–2013 部分重叠——用发表系数是预注册的干净选择，
    但 2007–2013 段相对论文估计窗不是样本外，判决时记住这一层。
  - 方差预测：GJR-GARCH(1,1)（Glosten-Jagannathan-Runkle，论文 Eq. 7–8），
    正态新息，scipy 手写 MLE（`arch` 包未装、pip 被 PEP 668 挡住）。
    拟合只用筛选段月度 WML 收益（约 188 个月），参数冻结；
    留出段方差预测用冻结参数 + 已实现残差递推（标准 OOS 预测）。
    校验：平稳性 α+β+γ/2<1、预测方差恒正、与已实现波动率量级一致。
  - 权重：w_t = μ̂_t / (2λσ̂²_{WML,t})，无 clip（论文无 clip；论文权重
    最高 5.37、最低 −0.604，允许负权重即恐慌态反向做空动量）。
    λ 校准：只在筛选段上选 λ 使动态策略筛选段月收益波动率 = 基准 WML
    筛选段月收益波动率（论文 §4.1 的缩放口径，改全样本为筛选段以防
    留出段泄漏）；同一 λ 用于留出段。
  - 动态月收益：r_dyn,t = w_{t−1} × r_WML,net,t − 0.001 × |w_t − w_{t−1}|
    （第二项为杠杆缩放换手成本：多空两腿各 |Δw| 名义额 × 单边 5bps；
    与 WML 自身换手成本略有重叠，取保守口径，披露）。
- 诊断（只报告，不单独成条目；见 §3h 对 r25-volscaled-mom 的处置）：
  (a) 静态 WML 净收益（预期与 r24-bool-mom-lowvol 诊断复核的 plain 十分位
  spread Sharpe −0.098 对得上，交叉核对）；
  (b) cvol 版（论文常数波动率基准）：权重按 126 交易日已实现 WML 日收益
  波动率缩放，缩放系数在筛选段上校准至与基准 WML 同波动率；
  (c) Gupta 版（r25-volscaled-mom 原规则）：exposure = min(2, 0.12/σ̂_6m)，
  σ̂_6m = 过去 6 个月 WML 日收益年化波动率。
  三个诊断各出一份完整门报告；任一诊断全过门则在 RUN_LOG  flag，
  由 parent 定是否立新条目（诊断本身不自动成条目）。
- Native freq 月频 12；月频策略日收益均匀摊分口径同 r20 §2（熊市段用）。
- 注：与已杀 r2-volmanaged-momentum（Barroso & Santa-Clara 2015，
  Ken French 25 组合固定波动率缩放）正面区分三点（写进 notes）：
  ① D-M 预测均值+方差双矩、权重可负，Barroso 只缩放到固定波动率、权重恒正；
  ② 股票级十分位（r2 的 notes 自己承认 25 组合粒度下 2009 崩盘机制根本没出现）；
  ③ r2 死因含“2010–2026 动量 edge 已死”，D-M 的均值预测项正是要在这个窗口里
  被检验的——不是已证伪，是待检验。
  抢救方向（诊断 gated，见 §4）：Cooper-Gutierrez-Hameed 市场状态过滤
  （牛市态才持动量、否则现金）。

### §3e. r25-crypto-rev24h — 加密货币 24h 截面反转（美元中性、12h 再平衡）

- 来源：AlphaPilot 用户 playbook《Fading 24h Crypto Moves:
  Dollar-Neutral Reversal, +432% Backtest》，2026-11-18，
  https://www.alphapilot.tech/playbooks/fading-24h-crypto-moves-dollar-neutral-reversal-432-backtest-94ed80
  （全文已读：规则、+432%/Sharpe 1.96/MaxDD −46.44%/26,235 笔/费用 −152.9% 本金
  均以该页为准）
- 规则（12h 再平衡）：标的 `top50pct` 市值宇宙，4h K 线。
  rev_i = −(P_{i,t}/P_{i,t−6} − 1)（24h 收益取反，6 根 4h K 线 = 24h）。
  每天 00:00 与 12:00 UTC 两根 4h K 线处再平衡：
  有效评分币 <32 只时跳过本次；做多评分最高的 8 只（跌最惨）、
  做空最低的 8 只（涨最猛）；每只 12.5% 权益（100% 多 + 100% 空，毛 2×）。
  执行价 = 再平衡 4h K 线收盘价；持有至下次再平衡收盘价。
  成本单边 5bps（原文 0.03%/笔，改本库口径并注明）；funding 不计
  （现货空头代理，无永续 funding 数据；原文 funding −8.5% 本金/17 个月，量级小，披露）。
- 数据源（动手前定死）：Binance API 返回 HTTP 451（本机不可达）；Kraken 公开 OHLC
  实测只返回最近 721 根 4h K 线、`since` 参数无法向前翻页取旧数据（2026-11-21
  实测：since=2022-01-01 仍只返回 2026-07-24 起的 721 根），无法覆盖 2022 窗口，
  弃用。改用 OKX 公开 candles（/api/v5/market/history-candles，免 key，已验证
  可取 BTC-USDT 4H；用 before 分页向后回溯至 2022-01-01，每币约 36 次调用）。
  宇宙规则（定死，名单机械生成、跑回测前写入 crypto_universe.json）：
  CoinGecko 市值前 500（2026-11-21 当前快照；原写前 150，实测前 150 只筛出
  30 只、取前 50% 仅 15 只，永远达不到策略自带的 ≥32 只有效评分门、
  测试本身无意义——改前 500 是让宇宙规模与策略的 32 只门槛相称，
  改动在回测运行前定死并记于此）→ 有 OKX USDT 现货对 →
  4h K 线自 2022-01-01 起连续（首根 ≤ 2022-01-05）→ 剔除法币锚定稳定币
  （USDT/USDC/DAI 等，24h 收益≈0 且不在交易宇宙含义内）→ 按 CoinGecko
  市值取前 50%（即 `top50pct`）。名单一经生成不再改。
- 窗口：crypto 全历史 2022-01-01 → 2026-11-20（含 2022 熊市；原文只测
  2025-06→2026-11 共 17 个月，不满足 crypto 全历史口径，本轮拉长重测是关键）。
  首个信号需 24h 历史，首个再平衡 2022-01-02 00:00 UTC。
  legs = 再平衡仓位 entries（2 次/日 × 16 只 × 约 1,784 日，约 57,000）。
  Native freq：12h 收益汇总为日收益（日历日）；Sharpe 年化按 crypto 口径
  365（lib.report strat_freq=365、spy_freq=252）。
- 注：与已杀 r24-crypto-mom14（14 日动量、顺势）与 r9-crypto-xsmom（截面动量）
  方向相反，是反转而非动量；与 r24-btc-rsi70/60（单币 RSI 择时）标的与机制都不同。

### §3f. r25-aegis — AEGIS 动量门控 + 极小极大相关免疫 + Sortino 优化

- 来源：Arya Chakraborty & Randhir Singh《Taming the Black Swan:
  A Momentum-Gated Hierarchical Optimisation Framework for Asymmetric Alpha
  Generation》，arXiv:2604.09060（2026-04-10 首发、2026-05-18 v2；
  非本周新论文，破例收录——本周 arXiv q-fin 无同等完整规则的新策略）。
  全文已读（arXiv HTML 1467 行；方法 §II–§III、结果 Table II–IV 已核对）。
  作者自报：20 年净累计 +1657.17%、CAGR 15.41%、Sharpe 0.72（Rf=4% 口径）、
  MaxDD −28.89%、2022 年 −5.10%、2008 年 −20.94%、2020 年 +53.06%。
- 规则（monthly，S&P 500 panel = panel_close.pkl，516 只，现时成分，
  survivorship 偏差明示——论文本身亦用 Wikipedia 现时成分 + Yahoo 复权价，
  同一口径）：
  - 宇宙：panel 与 Wikipedia 当前 S&P 500 名单（503 只，带 GICS Sector，
    本地 /tmp/sp500wiki.html 已取）的交集；有资格须 ≥252 个交易日历史。
    （改编披露：论文宇宙为 S&P 500 + MidCap 400 + SmallCap 600 +
    NASDAQ-100 + DJIA；本轮只有 S&P 500 panel，名单已缩小，披露。）
  - 选篮（每年一次，Fig. 2 外层年度循环；每年 12 月月末定篮、下一年持有）：
    形成窗 = 12 个月、跳过最近 1 个月（12-1m）：
    R_i = 月末收盘（当年 11 月 / 去年 11 月）− 1；
    σ_i = 同窗每日对数收益年化波动率（√252·std）；
    VAM S_i = R_i / σ_i（论文 Eq. 11/24）。
    每 GICS 行业取 R_i 最高者为行业龙头，算 VAM 效率分，前 3 名为 Anchor Triad。
    （论文 Eq. 23 写 R_{i,t−L:t}、Eq. 24 写 R_{i,t−L:t−1}，口径不一致；
    本轮统一用 12-1m，披露。）
    动量门：R_i > 0 才合格；贪心补仓至 N=50：每步选与当前篮子最大绝对相关系数
    最小的候选（相关系数用同形成窗每日对数收益算，论文 Algorithm 2）。
    池子耗尽则篮子 <50 只，照常跑（log 实际篮子数）。
    首个选篮 2007-12 月末（形成窗需 2006-11 月末价，panel 自 2006-01 起可得），
    首个持有年 2008-01。
  - 配权（每月一次，内层月度循环）：每月末用篮子过去 3 个月每日简单收益
    SLSQP 最大化 Sortino（论文 Algorithm 3 原样：Ann_Ret = 日均收益 × 252；
    Downside = min(日收益 − 0.04/252, 0)；LPM_2 = √Mean(Downside²) × √252；
    目标 = −(Ann_Ret − 0.04)/(LPM_2 + ε)，ε=1e−8；
    约束 Σw=1、0≤w≤0.05；初值等权；求解失败则用等权并 log）。
  - 执行：月末收盘定权、次月首个交易日收盘执行（§2 月频口径；与论文 [t,t+1]
    相差约 1 个交易日，披露）。月收益 = Σ w_i × r_i,月（执行收盘价之间持有）。
  - 成本：0.0005 × Σ|w − w_prev| 每次再平衡（论文 δ=10bps × turnover，
    改本库单边 5bps，披露）。
- 窗口：monthly，持有月 2008-01 → 2026-10（238 个月，≥15 年下限，
  含 2008/2020/2022 熊市）。legs = 50 × 月数（约 11,900）。
  Native freq 月频 12。
- 注：2013 年 Sortino 82.61 等作者数字看起来有异常值问题，独立复核时留意；
  与已杀的 r16-gtaa-weekly、r15-vix-adaptive-mom 等“单腿择时”不同，
  这是 50 只分散持仓 + 优化配权的组合，不是择时开关。
  SLSQP 约 238 次优化，跑得慢则后台跑，不改规则。

### §3h. 其余候选处置（blocked 记 backlog，不硬测；dropped 写明理由）

- **r25-collar-cll** — BLOCKED（数据门）：CBOE 95-110 Collar 指数 ^CLL 历史
  拿不到 2006–2026 窗口。实测：Yahoo ^CLL 仅 1 行（2026-11-20）；
  investvio 归档页只含 2025–2026 两年（seedYears [2025,2026]）；
  CBOE 历史接口 307 → 跟随重定向后 403 Cloudflare；
  Barchart 价格历史页 202 空体。记 backlog。
- **r25-ism-pmi-rotation** — BLOCKED（数据门）：FRED 本轮不可达
  （§0 三次超时 + NAPM 404/挑战页），NAPM 系列 ID 未核实；ISM 官方归档
  未在本轮打开。记 backlog。
- **r25-volscaled-mom** — DROPPED（不单独成条目、不进 backlog）：
  机制 = D-M §3d 的 cvol 诊断（波动率缩放十分位多空）+ Gupta 12% 目标变体
  诊断；家族已杀 r2-volmanaged-momentum（25 组合版）。诊断数字在 §3d 里
  出完整门报告；任一诊断全过门则由 parent 定是否立新条目。

## §4. 抢救方向（诊断 gated，每条 killed 最多一次抢救尝试）

- gap-go：若死因是均值回归（筛选段 Sharpe 显著为负、与 Oops 同号）→ 放弃
  （镜像已杀）；若死因只是成本 → 抢救 0.8% 阈值版（更少、更大的跳空）。
- cppi：若死因是震荡 whipsaw → 抢救 m=3 版；若死因是 cash-lock → 抢救 floor 80% 版。
- qqq-dip-topup-williams：若熊市段不过但两段门过 → 抢救 1.5× 顶仓版。
- dynamic-momentum：抢救 Cooper-Gutierrez-Hameed 市场状态过滤
  （牛市态才持 WML、否则现金；route A 文件已述）。
- crypto-rev24h：若死因是换手成本 → 抢救 rank-buffer 版
  （排名留在前 12/后 12 内不交易；论文自家的改进建议 #1）。
- aegis：若死因指向优化器不稳定（权重剧烈抖动/换手畸高）→ 抢救等权篮子版
  （去掉 SLSQP，只保留选篮）。
- 其余放弃理由一律写进 notes；抢救出的新条目按新点子走完整流程。
