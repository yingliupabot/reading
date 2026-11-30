# PRE_REGISTER — 点子挖掘日报 r24（2026-11-20 03:43 PST 轮次）

> 动手前定死，事后不改。所有数字、窗口、分割点、legs 口径均在本文件写死后才跑脚本。

## §0. 轮次前提（2026-11-20 03:43 PST）
- Pull-check：HEAD `8b42858`（2026-11-20 读 Blog 轮次，只改 `读blog/index.html`；
  父提交链含 `94970a3` = r23 点子库发布 PR #25），live catalog 293 条
  （killed 240 / backlog 41 / published 12），与 r23 `catalog_post.json` 逐条一致，
  无第三方新提交。`lyra-killed.json` 21 条不变。
- 本地 ETF 日线已刷新至 2026-11-19 收盘（SPY 715.87，11-18 为 730.20）；BTC 至 2026-11-19
  （61,901.82）。FRED 已拉：T10Y3M 至 2026-11-19（0.70）、UNRATE 至 2026-10（4.1）、
  SAHMREALTIME 至 2026-10（0.00）。
- 用户待定项未变（截至 11-19 晚）：① Tiingo 免费档实测建号许可（Dogs 三选一，默认 (c) 放着）；
  ② cash-and-carry 熊市段测量局限 (a)/(b)；③ r17/r18/r19 已发布 EDGAR 条目是否按
  修复后解析器重算；④ TSMOM 与全球季节性是否进 backlog；⑤ Deflated Sharpe 窄版提案；
  ⑥ Supertrend 3D vs PutWrite 二选一；⑦ Sahm 交叉核对与 §3d 规则冲突（r23 新增，待 parent 裁定）。
  默认：Dogs 仍 blocked、规则不变、已发布数字不动、两篇论文本轮不测不进库、Supertrend 3D /
  PutWrite 本轮不测、Sahm 按书面 m-1 规则执行。
- Hunting 两路已分派（route A：GitHub/TradingView；route B：论文/博客/Reddit/HN），
  查重均须做（catalog + lyra 全文 grep）。候选清单待 hunting 交回后写入 §3。

## §1. Backlog（41 条）— 全部结构性 blocked，不重测
- p8-credit-spread、r3-attention-reversal、r5-short-interest-crosssection、
  r5-mortgage-homebuilder-rotation、r5-pead-microcap、r6-spy-tlt-relmom、
  r11-dogs-dow、r12-mom-rsi-vix、r12-tqqq-qqq-band、r13-noise-area-nq、
  r15-stacked-trend、r15-fed-model、r17-piotroski-fscore、
  r17-faber-tactical-yield、r17-triple-screen-elder、r18-gpa-long、
  r18-piotroski-f8、r18-move-duration、r19-commodity-carry、r20-shooting-star、
  r20-smc-bos、r20-breakeven-tip、r20-13f-sold、r20-lumber-gold、r21-quant-value、
  r21-lsv-contrarian-value、r21-qqq-qyld-switch、r21-ggc-enhanced、
  r22-orgcap、r22-ipo-short、r22-tqqq-quadrant-stack、r22-chimeric-alloc、
  r22-spinoff（事件层）、r22-illiquid-exspecial、r22-market-extremes、
  r22-activist-13d、r22-stock-split、r23-cot-commercials、r23-scenario-opt、
  r23-predict-anomalies、r23-putcall-fear。
- **数据关重测（本轮，2026-11-20 03:55 实测）**：
  - Nasdaq CHRIS：nasdaq.com 连接失败（000），jsdelivr 镜像 404
    → r19-commodity-carry 继续 blocked。
  - Stooq `d/l` 端点：HTTP 200 但返回 JS 验证页（"This site requires JavaScript
    to verify your browser"）→ r20-lumber-gold 继续 blocked。
  - 本轮无 backlog 解 block。

## §2. 通用口径（沿用 r21/r22/r23）
- 成本单边 5bps（每次进/出各计一次）；Sharpe rf=0；基准一律同期 SPY buy-and-hold；
  有效门 = max(0.6, 同期 SPY Sharpe + 0.5)；筛选段前 80% / 留出段后 20%
  （观测数切，lib.split80 作用于收益序列，分割后实际日期在报告里写清）；
  熊市段 = 窗口内 SPY 回撤 ≥20% 的时段合并（lib.bear_mask），日收益 √252；
  legs 口径沿用 r22/r23：月频/日频持仓策略按持有期 entries 计；
  日内短线策略按实际交易笔数计；**切换次数与 episode 数另行报告**，
  开关类策略须在 notes 里写明独立样本数弱的 caveat。
- 月频策略日收益均匀摊分口径同 r20 §2；执行口径：月末收盘定信号、
  次月首个交易日收盘执行；日线策略信号日收盘确认、次日开盘执行（除非本节另有写明）。
- 独立复核：本轮从有数字条目中随机抽 1 条，用不 import lib 的独立脚本重算，
  16 项全对才算通过。

## §3. 测试顺序（写死，按优先级：先快后重）
r24-country-momentum → r24-teo-etf-momentum → r24-btc-rsi70 → r24-bool-mom-lowvol →
r24-hqm-top50 → r24-crypto-mom14 → r24-chart-rhyme。
测到合规即停；全 killed 则继续直到 7 条测完。
其余候选处置见 §3h（blocked 记 backlog，不硬测）。

### §3a. r24-country-momentum — 国家 ETF 动量轮动（Asness, Moskowitz & Pedersen 2013）
- 来源：Asness et al.《Value and Momentum Everywhere》(2013)；实施细则见 ETFIQ
  https://etfiq.com/methodology/strategies （2026-11-18 更新）；稳健性见 Quantpedia。
- 规则（monthly）：宇宙 = 14 只 iShares 单一国家 ETF：EWA/EWC/EWJ/EWS/EWT/EWU/EWW/
  EWY/EWZ/EZA/EZU/FXI/EPI/EIS（本地已有全部 14 只日线 OHLC）。每月末收盘算 12-1m
  收益率（月末收盘价 t-1m / t-13m - 1，复权价）；有资格须 ≥252 个交易日历史
  （EPI/EIS 2009-11 上市，约 2010-11 起有资格）；取前 5 只等权；次月首个交易日
  收盘执行（§2 月频口径）；月频再平衡。
- 窗口：monthly，首个信号 2007-02 月末（12-1m 需 t-13m 月末价，数据自 2006-01 起）、
  首个持有月 2007-03 → 2026-11-19（237 个月，含 2008/2020/2022 熊市）。
  legs = 月持有 entries ×5（约 1185）。
- 注：ETFIQ 自家同规则长期回测 Sharpe 仅 0.31、MaxDD -66.1%，纯多头无现金腿，
  熊市段是已知风险点，照测不回避。

### §3b. r24-teo-etf-momentum — Rayner Teo 四 ETF 动量系统（GLD/SPY/TLT/DBC 取前 2）
- 来源：Rayner Teo 2025-07 视频；独立复现 https://www.edgeandnoise.com/p/rayner-teo-etf-momentum-system-backtest
  （Ben，2026-11 更新：总回报 +512% vs Teo 称 +535%，MaxDD 23% vs 22%，基本对上）。
- 规则（monthly）：每月末收盘：资格 = 收盘价 > 200 日均线（200 个交易日，截至当月末）；
  资格者按 12 个月收益率（当月末收盘 / 12 个月前月末收盘 - 1）排序，持有前 2 只
  各 50%；不足 2 只合格时剩余资金放 BIL（T-bills 代理）；0 只合格时 100% BIL。
  次月首个交易日收盘执行；月频再平衡。
- 改编披露：来源原文是“每月第一个交易日”定信号，本轮为与库内月频口径一致改用
  月末收盘定信号（§2），相差约 1 个交易日，机制不变。
- 窗口：monthly，首个信号 2007-02 月末（DBC 2006-02-06 上市 + 12 个月历史 +
  200 日均线）、首个持有月 2007-03 → 2026-11-19（237 个月）。
  legs = 每月持有仓位 entries 之和（每月 2–3 个仓位，约 500–700）。
  注：复现称 2016 年以来年化 10.6% vs SPY 14.4%，留出段门陡，照测不回避。

### §3c. r24-btc-rsi70 — BTC RSI>70 动量延续（日线改编版）
- 来源：TradingView 脚本（作者 Boubizee）；Minara 复现 Case 3（BTCUSDT 4h：RSI(14)
  上穿 70 买入、跌回 70 之下离场，142 笔、胜率 35.2%、Sharpe 1.85、MaxDD 14.8%），
  见 https://minara.ai/blog/we-found-21-money-makers-after-backtesting-236-tradingview-strategies/
- 规则（daily）：标的 BTC-USD（Yahoo 日线）。RSI(14) Wilder 平滑、日线收盘价。
  入场：RSI 前日 ≤70、当日 >70 → 次日开盘买入；离场：RSI 前日 ≥70、当日 <70 →
  次日开盘卖出为空仓（现金）。只做多头。信号日收盘确认、次日开盘执行。
- 改编披露：原版 4h，Yahoo 只有日线，改编为日线版（机制“买超买、动量延续”不变）。
- 窗口：crypto 全历史 2014-09-17→2026-11-19（含 2022 熊市）。legs = 实际交易笔数，
  预检 109 次上穿（≥100 门，刚过）。
- 注：与已杀 sweep-rsi14-3070（RSI 30/70 均值回归，SPY）方向相反；与已杀
  sweep-macd-strategy 同属指标族但标的与信号不同。

### §3d. r24-bool-mom-lowvol — 布尔因子交互：动量 ∩ 低波（Wang, Rachev & Fabozzi 2026）
- 来源：Wang, Rachev, Fabozzi《The Logic of Factor Portfolios》，arXiv:2611.09834
  （2026-11-06）。论文图 1/Table 1 以“高动量且低波动”为例。
- 规则（monthly，S&P 500 panel）：每月末：动量 = 12-1m 收益率截面排名；
  波动率 = 过去 12 个月日收益标准差截面排名（panel 日收盘价，须 ≥150 个有效
  日收益）。多头 = 动量最高十分位 **且** 波动率低于中位数；空头 = 动量最低十分位
  **且** 波动率高于中位数；每腿内等权；组合 = 50% 多头腿 / 50% 空头腿（美元中性）。
  有资格须 ≥252 个交易日历史。次月首个交易日收盘执行；月频调仓。
- 窗口：monthly，首个信号 2007-02 月末（12-1m 需 t-13m 月末价，数据自 2006-01 起）、
  首个持有月 2007-03 → 2026-10-31（236 个月，整月；panel 最后一日为 2026-11-06，
  11 月为不完整月，不计入）。
  legs = 每月多空仓位 entries 之和（约 40/月 × 236）。
- 注：panel 为现成分股（survivorship 偏差，notes 披露；与 Minervini/Clenow 等
  既往截面测试同一口径）。论文自报样本外 tangency Sharpe 0.48（成本后 0.32），
  本条是“交集多空组合可能表现不同”的假说，未被论文直接背书。

### §3e. r24-hqm-top50 — Quantitative Momentum HQM Top-50（Gray & Vogel 2016）
- 来源：Gray & Vogel《Quantitative Momentum》(Wiley 2016)；实现版见 ferranfont/
  Introduccion_al_trading_algoritmico 的 Quant_momentum.ipynb。
- 规则（monthly，S&P 500 panel）：每月末对每只有资格股票算 1 年、6 个月、1 个月
  收益率的截面百分位，取三者均值 = HQM 分数；持有前 50 只等权。有资格须 ≥252
  个交易日历史。次月首个交易日收盘执行；月频再平衡。
- 窗口：monthly，首个信号 2007-01 月末、首个持有月 2007-02 → 2026-10-31
  （237 个月，整月；panel 最后一日为 2026-11-06，11 月为不完整月，不计入）。
  legs = 50 × 月数（约 11,850）。
- 注：与已杀 r2-volmanaged-momentum（25 只 + 波动率管理）、r15-minervini-template
  （前 20 + 8 条件趋势模板）、r16-clenow（回归斜率 × R²）同属美股截面动量族，
  区别在无过滤器 canonical 版 + N=50；panel survivorship 偏差 notes 披露。

### §3f. r24-crypto-mom14 — 加密货币截面 14 日动量、5 日持有（AlphaPilot 2026-11）
- 来源：AlphaPilot《test a momentum factor》（2026-11，测试区间 2025-01-01→2026-10-31），
  https://www.alphapilot.tech/share/fjBMHuqsoaRZoqhd 。作者自报：109 只币动态宇宙，
  mom_14 Rank IC 5 日 0.046 / 10 日 0.051；多空 Sharpe 5 日 3.29 / 10 日 4.07
  （作者本人明言被重叠持有窗口夸大、不可信）；信号 2026 年已衰减（2026-10 的 10 日
  IC 约 -0.17）。
- 规则（daily）：宇宙定死 17 只币（Yahoo 日线，见下方修正）：BTC、ETH、XRP、SOL、
  DOGE、ADA、LTC、LINK、AVAX、DOT、ATOM、XLM、ALGO、FIL（≥2020-10-15）、NEAR、
  OP（≥2022-05-31）、AAVE。
  每日算 14 日收益率截面排名；做多最高五分位、做空最低五分位，等权；持有 5 个
  交易日；重叠 cohort（每日新开一 cohort，组合 = 5 个在途 cohort 等权平均）。
  美元中性 50/50。成本单边 5bps（按 cohort 换手计）。
  有资格须 ≥14 日价格历史（新币上市后即进入宇宙，动态 N）；另设 cohort 形成门槛
  ≥10 只合资格币（五分位每腿至少 2 只，否则噪声过大）——该门槛使首个 cohort
  推迟至 2019-07-06（此前仅 8 只币有 14 日历史），实际窗口 2019-07→2026-11。
- **宇宙修正（动手前，数据质检后写死，非事后改规则）**：2026-11-20 拉数质检发现
  Yahoo 币种序列有三类问题，修正如下（修正后宇宙 17 只）：
  - ARB-USD 排除：序列 2017-11 起、价格 $0.001–0.006、末值 0.0，是另一同名代币，
    不是 Arbitrum（2023-03-23 上线，约 $1+）；Yahoo 无 ARB 真实序列。
  - MATIC-USD、UNI-USD 排除：Yahoo 均已下架（MATIC→POL 迁移后 POL-USD 亦拉不到），
    无数据。
  - FIL-USD 截断至 2020-10-15 起（主网上线日；此前为 SAFT/IOU 价，非真实代币）。
  - OP-USD 截断至 2022-05-31 起（代币上线日；此前 $0.0009 为垃圾价）。
  - 其余 15 只序列与上线时间吻合（BTC/ETH/XRP/DOGE/ADA/LTC/LINK/XLM 自 2017-11；
    SOL 2020-04、AVAX 2020-07、DOT 2020-08、ATOM 2019-03、ALGO 2019-06、
    NEAR 2020-10、AAVE 2020-10），原样采用。
- 窗口：crypto 全历史 2018-01-01→2026-11-19（含 2022 熊市；2018-01 起 ≥10 只币
  有数据）。legs = cohort 仓位 entries（每日约 4–12 个 × 约 2200 日，数万）。
- 注：作者原宇宙 109 只币无法复制，本轮用定死的 20 只名单（选择自由度已写死）。

### §3g. r24-chart-rhyme — Chart Rhyme 历史图表近邻检索（日线近似版）
- 来源：Chen, Liu, Wu, Zhou《When Price Charts Rhyme》，arXiv:2611.23723
  （2026-11-18）。论文自报：20 日图表 + 1,000 最近邻、预测未来 5 日收益，
  等权 high-minus-low，2001–2025 样本外：预训练 DINOv2 Sharpe 2.81；
  微调 FT-DINO Sharpe 6.37；成本后周频 Sharpe 4.12。
- 规则（weekly，S&P 500 panel，日线近似版）：每周五收盘形成：
  对每只股票取过去 20 个交易日的归一化 log 价格路径（z-score 标准化）；
  在 trailing 104 周的周五图表库中（每只股票每周五一张 20 日图表；图表须在
  形成日至少 5 个交易日前结束、即随后 5 日收益已实现，防前视）找 k=1,000 个
  最近邻（距离 = z-score 路径欧氏距离）；预测值 = 这些近邻随后 5 日收益的均值；
  做多预测最高十分位、做空最低十分位，等权；持有 5 个交易日（至下周五）；
  每周调仓。成本单边 5bps（按换手计）。
- 近似披露：论文用视觉编码器（DINOv2）编码图表图像，本轮无视觉编码器，
  改用 20 日归一化价格路径的相关距离做 k-NN（机制“跨股图表形状近邻 → 均值回归”
  不变，数字不保证复现）；成交量形态省略（panel_close.pkl 无成交量）。
  论文诊断信号抓的是暂时性卖压的部分反转，与 plain 周反转（r15-week-reversal
  已杀）区别在按 20 日完整路径形状 + 跨股近邻匹配，而非只看上周收益率排序。
- 窗口：weekly，首个形成日约 2008-02（须 104 周图表库 + 20 日预热）→ 2026-10-30
  （最后一个周五形成日，持有至 panel 最后一日 2026-11-06；约 975 周）。
  legs = 每周多空仓位 entries 之和（约 100/周 × 975）。
- 注：panel 为现成分股（survivorship 偏差，notes 披露）。k=1,000 为论文值；
  预训练版 Sharpe 2.81 是更现实的参照上限，6.37 为微调视觉模型数字、近似版
  大概率复现不了。

### §3h. 其余候选处置（blocked 记 backlog，不硬测）
- **r24-btc-macd-zeroline** — BLOCKED（交易数门）：BTC MACD(12/26/9) 零线穿越
  预检 63 个 round trip < 100（2014→2026）。来源：TradingView parrinton
  MACD Zero-Line Strategy (Long Only)；Minara Tier 1（BTC 1d，+34.5% APR）。
  与已杀 sweep-macd-strategy（MACD 直方图符号持仓，SPY）区别在标的 BTC 且为
  零线穿越，notes 写清。
- **r24-eth-sma-rsi** — BLOCKED（交易数门）：ETH 50/200 SMA + RSI(21) 9 日均值
  >57 入场策略，预检全历史仅 19 笔 < 100（2017-11→2026-11）。来源：TradingView
  muratkbesiroglu；Minara Case 4（ETH 买入持有 -22.1% vs 策略 +95.1%，Sharpe 1.16）。
- **r24-penguin-vol** — BLOCKED（实现门）：Penguin Volatility State Strategy
  （TradingView waranyutrkm；Minara Tier 1）来源未披露具体配置（BB/KC/EMA 参数、
  diff>0 判定细节），测了等于编规则；且同为低频 BTC 趋势，交易数大概率 <100。
- **r24-country-value-momentum** — 不进本轮主测：与 §3a 同一宇宙的变体
  （价值腿 stand-in 需另拉 12 个月股息率历史），作为 §3a 的指定抢救方向保留：
  若 §3a 死因诊断指向“纯动量缺价值锚”，再按抢救流程立新条目测。
- **r24-network-momentum** — DROPPED（不测、不进 backlog）：Li & Ferreira
  arXiv:2501.07135（2025-01 首发、2026-08 修订），违反本周新出偏好（非经典重读）；
  且核心机制（凸优化图学习）须简化为相关邻接矩阵，等于测另一个策略。

## §4. 抢救预注册（补写于 2026-11-20 主测进行中、抢救动手前定死，事后不改）
主测 7 条全部 killed 后的抢救（每条 killed 只抢救一次；放弃的写清理由）。
抢救顺序：country-value-momentum → teo-100d → btc-rsi60。测到合规即停。

### §4a. r24-country-value-momentum — §3a 的抢救：国家价值 + 动量综合排名
- 诊断（§3a 死因）：纯动量、无现金腿，MaxDD -64.1%，筛选段差 0.913 / 留出段差 0.811；
  价值锚可能改变回报流（便宜国家），属机制级抢救，非参数微调。
- 规则（monthly）：宇宙同 §3a（14 只国家 ETF）。每月末：
  - 价值分 = 以下两项截面百分位均值：(a) 过去 12 个月股息率（trailing 12m 现金分红
    之和 / 当月末复权价，越高越便宜）；(b) 5 年价格涨幅的反向（价格 5 年涨幅越低
    越便宜，即对 -5y 收益率取百分位）。
  - 动量分 = 12-1m 收益率截面百分位（同 §3a）。
  - 综合分 = (价值分 + 动量分) / 2；取前 5 只等权。有资格须同时有 12-1m 动量、
    股息率与 5 年涨幅（EPI/EIS 须满 5 年历史才进入价值排名）。
  - 次月首个交易日收盘执行；月频再平衡。
- 窗口：monthly，首个信号 2011-01 月末（5 年涨幅须 2006-01 起的价格历史）、
  首个持有月 2011-02 → 2026-11-19（190 个月，15.8 年，满足 monthly ≥15 年下限）。
  legs = 月持有 entries ×5（约 950）。
- 注：股息用 Yahoo 现金分红除以复权价（复权价含分红调整，老日期收益率略低估，
  属排名口径近似，notes 披露）。

### §4b. r24-teo-etf-momentum-100d — §3b 的抢救：100 日均线趋势过滤
- 诊断（§3b 死因）：熊市段 +0.622 大幅过关、全窗口 Sharpe 0.917 反超 SPY、累计打平、
  MaxDD 砍半；死在两段门（筛选段差 0.279、留出段差 0.576），主因 200 日均线过滤
  在牛市里离场过久、错过 SPY  compounding。改 100 日均线是让过滤更快跟上牛市。
- 规则：与 §3b 完全相同，唯独趋势过滤由 200 日均线改为 100 日均线。
  窗口、执行、宇宙、BIL 腿均不变（2007-03→2026-11）。

### §4c. r24-btc-rsi60 — §3c 的抢救：RSI 阈值 70 → 60
- 诊断（§3c 死因）：筛选段过关（1.366 vs 门 1.038），但只做多 12.1% 的日子，
  留出段差 0.920——牛市里大部分时间空仓、错过涨幅。降阈值至 60 增加在场时间。
- 规则：与 §3c 完全相同，唯独 RSI(14) 阈值由 70 改为 60（上穿 60 买入、下穿 60 离场）。
  窗口、OHLC 精确执行、成本均不变（2014-09→2026-11）。
  注：原版熊市段 Sharpe 未定义（56 个熊市日全部空仓、日收益恒 0）；60 版熊市段
  可能在场，熊市门照常判定。

### §4d. 放弃抢救（理由写进 notes，不硬救）
- **r24-bool-mom-lowvol**：无信号——plain 动量十分位多空 spread 本身 Sharpe -0.098
  （诊断复核：多头腿 +3554%、空头腿做多 +3961%，末位股反弹更强）；低波 AND 过滤
  反而把空头腿集中在高波末位反弹股上，使 Sharpe 恶化至 -0.769。改法（反转信号、
  去掉过滤）等于换策略或收敛到已杀截面动量族。
- **r24-hqm-top50**：绑定死因是留出段差 0.623（SPY 留出段 Sharpe 1.476、门 1.976），
  任何趋势/波动率过滤在牛市留出段里都不改变在场收益；波动率管理版收敛到已杀
  r2-volmanaged-momentum。熊市段差仅 0.131 但非绑定死因。
- **r24-crypto-mom14**：信号本身在留出段已死（Sharpe 0.160，作者亦称 2026 年 IC
  已衰减至约 -0.17）；换 lookback（7 日/30 日）是新假设、不是针对诊断的抢救，
  且留出段差 1.405 无法靠参数微调弥合。
r24-country-momentum → r24-teo-etf-momentum → r24-btc-rsi70 → r24-bool-mom-lowvol →
r24-hqm-top50 → r24-crypto-mom14 → r24-chart-rhyme。
测到合规即停；全 killed 则继续直到 7 条测完。
其余候选处置见 §3h（blocked 记 backlog，不硬测）。
