# PRE_REGISTER — 点子挖掘日报 2026-11-15 轮次（r19）

## 0. 轮次基线（动手前定死）
- Pull-check（2026-11-15 03:44 PST）：`yingliupabot/reading` main 分支
  `trading-ideas/ideas/catalog.json`，总计 215 条（killed 185 / published 12 /
  backlog 18），updated 2026-11-14，与 11-14 发布后（commit 98a7506）一致。
  HEAD 现为 0db9f8a（11-14 读 Blog 轮次提交，只改 读blog/index.html），catalog
  无第三方新提交。lyra-killed.json 21 条不变。
- Backlog 18 条全部仍 blocked，不重复测（理由见 r18 RUN_LOG §1 与本轮核对：
  12 条旧 backlog 结构性原因未变；r17 新增 3 条与 r18 新增 3 条交易数 <100
  是机制本身）。Dogs 三选一、Supertrend 3D vs PutWrite、lyra 21 条是否纳入重筛、
  cash-and-carry 测量局限 (a)/(b)、回测代码上仓库均等用户定，不动。
- 抢救队列：11-02 用户定的值得抢救六项已全部在 r8 测过并 killed；r15 的 4 条
  抢救变体与 r16 的 10 条 killed、r17 的 9 条 killed、r18 的 11 条 killed 均已
  放弃抢救（理由各见 catalog notes）。本轮无遗留待抢救项；新 killed 按失败
  原因逐条判定抢救/放弃。
- 重筛已关闭（步骤 2 不重复）。
- Hunting 两路（GitHub/TradingView、论文/Reddit/HN/博客）共交 14 条候选，
  合并同义项后 12 条：B/M 价值（两路同报，合并为 r19-value-hml）、FX 价值
  （两路同报，合并为 r19-fx-value）。其余 10 条各一路。

## 1. 通用口径（与 r15/r16/r17/r18 一致）
- 成本：每次换仓按换手名义 × 单边 5bps。
- Sharpe：rf=0（平均收益/标准差 × √年化）。基准一律同期 SPY buy-and-hold。
- 过关门：筛选段（前 80%）与留出段（后 20%）都要过两门（策略 Sharpe ≥ 同期
  SPY Sharpe + 0.5 且绝对值 > 0.6，有效门 = max(0.6, 同期 SPY Sharpe + 0.5)）；
  熊市段 Sharpe 不低于同期 SPY 熊市段。全窗口数字只报告、不作过关依据。
  交易数 <100 直接判 blocked。
- 执行（textbook，r16 起统一）：信号日收盘定、次交易日收盘执行建仓、从执行日
  下一交易日起赚收益；成本扣在执行日（旧持仓那天的收益上）。执行日取法：
  `searchsorted(d, side="right")` 取严格下一交易日，超范围时 clamp 到最后一天
  （禁用 bfill+1）。月频策略：月末信号、次交易日收盘执行。
- 月末取交易日：禁用 MonthEnd 偏移；持有月按月末清单位置取 (m, 下一月末] 的交易日。
- 熊市段：窗口内 SPY 回撤 ≥20% 的时段合并计算；熊市段 Sharpe 一律按日收益 √252。
- 分割点：native 频率收益序列前 80% / 后 20%，按观测数切，动手前定死。
- 窗口封顶：最早 2006 年起；monthly 15–20 年、daily 10–20 年、日内 ≥3 年；
  crypto 全历史含 2022 熊市。
- 全现金前缀截断：回测序列从首个有持仓日开始。
- EDGAR 时点：只用 submissions 原始披露日（10-Q/10-K 的 reportDate=季末/年末日
  对应的最早 filingDate），覆盖不足时用季末 +45 天（10-Q）/ 年末 +60 天（10-K）；
  禁用 companyfacts 的 filed 日期（系统性晚近一年）。
- EDGAR 年度策略统一口径：只用年度 frame（CY<year>）的 10-K 值；重排日（5 月首个
  交易日 / 6 月末）只用该日前已披露的最近财年数据。公司 facts 只保留最近一次
  申报版本（重述覆盖）为已知局限，notes 写明。
- 宇宙：S&P 500 成分股 = 本地 panel（516 只，2026-11 现行成分，含 survivorship
  bias，notes 写明）；sector 映射取 Wikipedia S&P 500 现行成分表（GICS sector）。
  panel_close.pkl 为 r17 版（截至 2026-11-12），本轮截面策略沿用该 panel（差 1 个
  交易日，不改判决，notes 写明）。EDGAR 年度数据为 annual_r18.pkl + 本轮新增
  inv/rnd 两列（parse_edgar_r19.py 由 r18 解析器扩展，同一口径）。

## 2. 测试顺序与预注册规则
测试顺序：minvar → monday-short → industry-momentum → value-hml →
distress-oscore → inventory-growth → rnd-intensity → fundamental-index →
bac → fx-value → commodity-carry（先过数据关）。

### r19-minvar — 长-only 最小方差组合（Clarke, de Silva & Thorley 2011，行业 ETF 版）
- 来源：Clarke et al. (2011) JPM；方法源头 Jagannathan & Ma (2003)。
- 宇宙：11 只 GICS 行业 ETF（XLB、XLE、XLF、XLI、XLK、XLP、XLU、XLV、XLY、
  XLC、VNQ；XLC 2018-06-19 前缺失，之前按 10 只计，沿用 r18-sector-daily-reversal 先例）。
- 每月末用过去 36 个月月收益估计样本协方差（奇异时加 ridge 1e-6，notes 写明），
  解 min w′Σw，约束 w≥0、Σw=1，无杠杆、无单只上限（集中度如实报告）。
- 执行：月末信号、次交易日收盘执行；成本单边 5bps 按换手计。
- 窗口：月频 2009-01 → 2026-10（2006-01 起 36 个月协方差 warmup，约 17.8 年），
  含 2008（部分）、2020、2022 熊市。
- 交易数 = 持仓进入腿数（r15 口径：新进入的持仓计 1 腿，续持不计）。
- 与已杀亲戚区别：r14-kda 只把最小方差当作金丝雀门控策略里的一条防守腿，从未
  单独测最小方差本身对 SPY 门；r7-invvol-unlevered / r8-invvol-tilt 是 1/σ 加权
  （忽略协方差），最小方差用完整协方差矩阵优化——构造不同。

### r19-monday-short — 周末效应做空（French 1980）
- 来源：French (1980) JFE 8(1)。
- 标的：SPY。每个周五收盘做空 100% SPY，周一收盘平仓；其余时间持现金
  （BIL 日收益，BIL 上市前记 0）。
- 执行假设（与库内惯例不同，写死）：以周五收盘价成交（MOC 指令可实现），
  不走"信号日收盘、次交易日收盘执行"惯例，notes 写明；融券成本未建模
  （SPY 融券便宜，约 0.3%/年量级，notes 写明为局限）。
- 节假日：周一休市则顺延至下一交易日收盘平仓；周五休市则该周无交易。
- 窗口：日频 2006-01 → 2026-10（20 年）。交易数 ≈ 52 次/年 × 20 年 ≈ 1,040 笔。
- 与已杀亲戚区别：r2-overnight-longshort 是每天做隔夜多 + 日内空（双腿天天交易）；
  本条只做周五→周一一个窗口、只做空；r6-tom-spy 是月末转折（月频 4 天/月），
  本条是周频。先验弱：周末效应在 1980 年代后大幅衰减，本条大概率是证伪项，排第二
  （轻量，先测）。

### r19-industry-momentum — 行业动量（Moskowitz & Grinblatt 1999，GICS 11 行业改编版）
- 来源：Moskowitz & Grinblatt (1999) JF 54(4)。
- **改编声明（动手前写死）**：原文用 Ken French 49 行业价值加权月收益；本机到
  Dartmouth 的直连已断（curl exit 52、urllib RemoteDisconnected、wget exit 4，
  三路实测），French 数据不可得。本条测的是 GICS 改编版，不是原文实现：
  宇宙为本地 panel 的 11 个 GICS 行业，等权行业组合（行业内成分等权，月收益由
  panel 日收益复合），现行成分（survivorship bias + 行业归属时点漂移，notes 写明）。
- 信号：每月末算 11 个行业过去 6 个月累计收益（含最近一个月，MG 原文发现行业动量
  在 1 个月尺度最强，故不 skip）。
- 持仓：做多前 5 名行业、做空后 5 名行业，等权；6 个月持有、重叠组合（每月 1/6
  资金进入新 cohort，JT 式滚动）。
- 执行：月末信号、下月收益（JT 式）；成本单边 5bps 按换手计（cohort 换手）。
- 窗口：月频 2006-07 → 2026-10（panel 自 2006-01，6 个月形成期，首个持有月
  2006-07，约 20.3 年），含 2008、2020、2022 熊市。
- 交易数 = 每月新进入 cohort 的腿数（10 腿/月 × 244 月 ≈ 2,440 腿）。
- 与已杀亲戚区别：r6-sector-xsmom-top3 是 11 只行业 ETF、只做多 top3、月频 1 个月
  持有；本条是 11 个股票级行业组合、做多 5 / 做空 5、6-6 重叠持有——方向（带做空腿）、
  持有期不同。

### r19-value-hml — Fama-French B/M 价值因子（股票层面十分位多空）
- 来源：Fama & French (1992) JF；FF (1993) JF。
- 宇宙：S&P 500 成分股，剔除金融股（FF 1992 原口径，B/M 对银行无意义）。
- 信号：B/M = 账面权益 / 市值。账面权益取 EDGAR 年度 frame（StockholdersEquity，
  只用重排日前已披露的最近财年，沿用 r17/r18 的 EDGAR 时点规则）；市值 = 重排日
  收盘价 × 流通股数（mktcap() helper：CommonStockSharesOutstanding，缺失时 fallback
  WeightedAverageNumberOfSharesOutstandingBasic）。
- 持仓：每年 6 月末重排（FF 惯例），做多 B/M 最高十分位、做空最低十分位，等权，
  持有 12 个月；同时报多空组合与多头腿。
- 执行：重排日次交易日收盘执行；成本单边 5bps。
- 窗口：年频重排，2009-06 → 2026-06（EDGAR XBRL 覆盖自 2009 起稳定，沿用 r17/r18
  先例，约 17 年；2026 年重排多沿用 FY2024，facts 缓存 FY2025 覆盖仅 65 只，notes 写明）。
- 交易数 = 每年两腿进入只数之和（≈ 100 腿/年 × 18 年 ≈ 1,800 腿）。
- 与已杀亲戚区别：r2-value-momentum / r2-qmj-multifactor / r2-conditional-volmanage
  测的是 Ken French 因子收益序列本身（把 HML 当可交易资产），不是股票层面 B/M 排序；
  r17-magic-formula 是 EBIT/EV + 资本回报率双排名，不是单变量 B/M。

### r19-distress-oscore — Ohlson O-Score 财务困境异象（十分位多空）
- 来源：Ohlson (1980) JAR；Dichev (1998) 困境异象。
- 宇宙：S&P 500，剔除金融股（Ohlson 原样本为工业企业，沿用 GP/A、Sloan 的剔金融口径）。
- 信号 O-score（Ohlson 1980，9 变量 logit，系数冻结原文）：
  O = −1.32 − 0.407·log(TA) + 6.03·(TL/TA) − 1.43·(WC/TA) + 0.0757·(CL/CA)
      − 2.37·(NI/TA) − 1.83·(FFO/TL) + 0.285·INTWO − 1.72·OENEG − 0.521·CHIN；
  其中 SIZE 用 log(TA)（GNP 指数在同一年截面内为常数，不影响排序，notes 写明）；
  TL = 总资产 − 股东权益；WC = 流动资产 − 流动负债；FFO 用经营活动现金流
  （EDGAR cfo）代理原文"funds from operations"，notes 注明偏离；INTWO = 最近两年
  净利润是否均为负（1/0）；OENEG = TL > TA（即权益为负，1/0）；CHIN =
  (NI_t − NI_{t−1}) / (|NI_t| + |NI_{t−1}|)。
- 每年 6 月末重排（只用已披露最近财年数据）；做多 O-score 最低十分位、做空最高
  十分位，等权，持有 12 个月；同时报多空与多头腿。
- 窗口：2009-06 → 2026-06 首重排待定——INTWO 与 CHIN 需 FY_{t−1} 数据，annual
  覆盖多自 FY2008 起，故首个完整 O-score 为 FY2009 → 首重排 2010-06；
  若实测 FY2008 已可算（有 FY2007 NI 者），则首重排 2009-06，以实测覆盖为准、
  动手前定死（见 §1b）。
- 交易数 = 每年两腿进入只数之和（≈ 1,800 腿）。
- 与已杀亲戚区别：Piotroski（r17 backlog / r18 f8 backlog）是价值桶内的 9 项二值
  健康分，不是破产概率 logit 排序；Sloan、GP/A、资产增长均为单比率因子，
  O-score 是九变量合成困境概率。

### r19-inventory-growth — 存货增长异象（Belo & Lin 2012，十分位多空）
- 来源：Belo & Lin, "The Inventory Growth Spread", RFS 25(1) 2012；
  Thomas & Zhang (2002) 首记。
- 宇宙：S&P 500（全行业，含金融——存货信号对制造业外企业多为零/缺失，缺失者
  不纳入排序，notes 写明）。
- 信号 = 存货增长率 (Inv_t − Inv_{t−1}) / Inv_{t−1}，用最新年报存货
  （EDGAR InventoryNet，年度 frame）。
- 每年 6 月末重排（只用已披露最近财年数据）；做多增长率最低十分位、做空最高
  十分位，等权，持有 12 个月；同时报多空与多头腿。
- 窗口：首重排待定——需 FY_{t−1} 存货，annual 覆盖多自 FY2008 起，故首个完整
  增长率為 FY2009 → 首重排 2010-06；以实测覆盖为准、动手前定死（见 §1b）。
- 交易数 = 每年两腿进入只数之和（≈ 1,800 腿）。
- 与已杀亲戚区别：r17-asset-growth（资产增长，投资因子）测的是总资产增速，
  不是存货单项；r18-sloan（应计）是利润与现金流之差；存货增长是独立的实物
  投资变量。r4-crude-inventory-surprise 是 EIA 原油库存周频事件，完全不同。

### r19-rnd-intensity — 研发强度溢价（Chan, Lakonishok & Sougiannis 2001，五分位多空）
- 来源：Chan et al., "The Stock Market Valuation of R&D Expenditures", JF 56(6) 2001。
- 宇宙：S&P 500 中披露研发费用的公司（无 R&D 者不纳入排序，notes 写明）。
- 信号 = 当年研发费用 / 市值（市值取重排日收盘价 × 流通股数，mktcap() helper；
  论文验证"效果最好"的版本为 R&D 支出 / 市值）。
- 每年 6 月末重排（只用已披露最近财年数据）；做多 R&D/市值最高五分位、做空最低
  五分位，等权，持有 12 个月；同时报多空与多头腿。注：论文另有 R&D 资本化（RDC）
  版，本条只测简单 R&D/市值版（notes 写明）。
- 窗口：2009-06 → 2026-06，约 17 年。
- 交易数 = 每年两腿进入只数之和（S&P 500 中约 200–250 只披露 R&D，五分位每腿
  约 45 只 × 18 年 × 2 腿 ≈ 1,600 腿）。
- 与已杀亲戚区别：GP/A（r18）是毛利润/总资产的盈利能力因子，与研发强度无关；
  库里无任何无形资产/研发类条目。

### r19-fundamental-index — 基本面加权指数（Arnott, Hsu & Moore 2005，RAFI 单年简化版）
- 来源：Arnott, Hsu & Moore, "Fundamental Indexation", FAJ 2005。
- 宇宙：S&P 500 现行成分。
- 权重 = 四项基本面指标的等权复合：销售额（rev）、现金流（cfo，经营现金流）、
  账面价值（equity）、股息（div，四项均取最新财年值）；每项先按截面总和归一化
  再等权平均。原文为 5 年均值；EDGAR XBRL 自 2009 年起稳定，5 年均值会把首个重排
  推到 2014 年、窗口不足 15 年下限，故本条预注册为单年版简化，notes 注明偏离。
- 规则细节（动手前定死）：四项中任一项缺失 → 该股不纳入；负值截断为 0（权益为负、
  现金流为负者该项贡献为 0）；每年 6 月末重排，等复合权重归一化持有 12 个月；
  纯多头加权方案，无做空腿，报告多头组合 vs SPY。
- 执行：次交易日收盘。成本单边 5bps 按换手计。
- 窗口：2009-06 → 2026-06，约 17 年，年调。
- 交易数 = 持仓进入腿数（r15 口径：权重由 0 变 >0 计 1 腿；每年约 500 只权重调整，
  远超 100）。
- 与已杀亲戚区别：库里无任何加权方案类条目（风险平价、永久组合是资产配置，
  不是成分股权重方案）；与价值因子相关但不等同——RAFI 是全市场加权，不做多空排序。
  诚实先验：其超额大概率只是价值+小盘 tilt 的再包装，Fama-French 视角下无 alpha，
  预期难过门，但作为"加权方案"拼图值得证伪。

### r19-bac — Betting Against Correlation（Asness, Frazzini, Gormsen & Pedersen 2017，JFE，简化版）
- 来源：Asness et al. (2017) JFE；规则骨架按 CXO 对原文的复述。
- **简化版声明（动手前定死）**：原文的组内排名加权 + beta 缩放过重，本轮预注册为
  简化版（hunting 汇报已授权动手前定死）：每月 (1) 按过去 252 个交易日日收益波动率
  分 5 组；(2) 每组内按过去 252 日对 SPY 的日收益相关系数分低/高五分位（不用中位数
  对半，取两端五分位以强化信号）；(3) 每组内做多最低相关五分位、做空最高相关五分位，
  等权；(4) 每边按事前 beta 缩放到 beta=1（边 beta = 成员 trailing beta 的等权平均，
  beta 由过去 252 日日收益对 SPY 回归）；(5) BAC = 5 组对冲组合的等权平均。
  组合收益为零净投资口径，按库内 r2 先例视作可交易代理（notes 写明杠杆/资本口径局限）。
- 宇宙：S&P 500 成分股（沿用库内 panel，幸存者偏差 notes 写明）。
- 执行：月末信号、次交易日收盘执行；成本单边 5bps 按换手计。
- 窗口：月频 2007-01 → 2026-10（2006 年为 1 年滚动估计 warmup，约 19.8 年）。
- 交易数：每月约 200 腿量级，远超下限。
- 与已杀亲戚区别：r10-bab-splv-sphb 是 BAB 的 ETF 版（按 beta 排序、long SPLV /
  short SPHB）；本条按相关系数排序且在波动率组内配对——信号是 beta 的另一个因子
  （相关性 ≠ beta），且是股票级截面而非 ETF 两腿。lyra 的 33 个单信号截面因子无 BAC。

### r19-fx-value — 外汇价值因子（Menkhoff, Sarno, Schmeling & Schrimpf 2017，RFS）
- 来源：Menkhoff et al., "Currency Value", RFS 2017；Quantpedia 规则页对照。
- 宇宙：G10 货币兑 USD（EUR、JPY、GBP、CHF、CAD、AUD、NZD、SEK、NOK，USD 为计价货币）。
- 信号：实际汇率 q = S × (CPI_foreign / CPI_US)，S 为月末即期（USD 每 1 单位外币）；
  价值分 = −(ln q_t − ln q_{t−60m})，即 5 年实际汇率变化取负。
- 持仓：每月末排序，做多价值分最高 3 只（最便宜）、做空最低 3 只，等权，持有 1 个月；
  名义等额多空（美元中性）。
- 数据链（动手前定死，fallback 一并定死）：即期用 FRED DEX 日频月末值（DEXUSEU/
  DEXUSUK/DEXALUS/DEXNZUS 为 USD 每 1 外币；DEXJPUS/DEXSZUS/DEXCAUS/DEXNOUS/DEXSDUS
  为外币每 1 USD，取倒数归一化）；某 DEX 序列拉不到时 fallback 为 yfinance 月末收盘价
  （EURUSD=X 等，yfinance 本轮实测可用）；CPI 用 FRED CPALTT01 系列（OECD，2015=100）
  + 美国 CPIAUCSL；某国 CPI 拉不到时该货币整条剔出宇宙（notes 写明）；carry 用 FRED
  IR3TIB01 3M 利率（月频），总收益 = 即期变化 + (i_f − i_us)/12；某国 3M 利率拉不到时
  该货币 carry 记 0（notes 写明）。
- 执行：月末信号、次交易日收盘执行；成本单边 5bps。
- 窗口：月频 2006-01 → 2026-10（20 年，含 2008/2020/2022；5 年回看用窗口前数据，
  DEX/CPI 历史自 1999/2000 年起，不涉前视）。
- 交易数 ≈ 每月 6 腿 × 240 月 ≈ 1,440 腿。
- 与已杀亲戚区别：FX carry（p3-fx-carry、r10-fx-carry-g10）与 FX 动量（r2-fx-momentum、
  r11-fx-mom-12m、r11-fx-carry-mom）都已杀；本条是第三个正交信号（估值/均值回归），
  与利差、趋势无关。诚实先验：弱——2022 年文献与 Alpha Architect 2026 复核均记录
  FX 价值发表后衰减（样本外 Sharpe 由 +0.39 转 −0.32），测它是为了补齐 FX 三风格拼图，
  不是预期过门。

### r19-commodity-carry — 商品期限结构 carry（Fuertes, Miffre & Rallis 2010）
- 来源：Fuertes et al. (2010) JBF 34；Quantpedia #22。
- 规则（预注册，待数据关）：宇宙约 20–28 种商品期货；信号滚动收益率
  R = (ln Pn − ln Pd) × 365/(Td − Tn)，Pn 近月价、Pd 远月价；每月末做多 R 最高 20%、
  做空 R 最低 20%，等权，持有 1 个月；月末信号、次日执行；成本单边 5bps。
- **数据关（动手前定死）**：Yahoo 期货代码只有近月连续合约，算不出 R 需要的双期限
  价差。先验证 Nasdaq Data Link CHRIS（CL1/CL2 等分期限连续序列）或 EODHD 的期货
  双期限历史能否免 key 覆盖 2006 起；验证失败直接判 blocked（记 backlog），不硬测。
- 与已杀亲戚区别：r18-commodity-tsmom 是时序动量（自身过去 12 个月收益符号）；
  r11-commod-mom 是截面动量（过去收益排序）；本条信号是期限结构斜率（展期收益），
  与过去收益无关。

## 1b. 首重排年份（EDGAR 三条，动手前由实测覆盖定死）
- r19-distress-oscore 与 r19-inventory-growth 的首重排取决于 annual 覆盖：
  annual_r18.pkl 的 FY 最小值分布：FY2008 占 182 只、FY2009 占 152 只；
  O-score 需 FY_{t−1} 的 NI（INTWO/CHIN），inventory 需 FY_{t−1} 的存货。
  判定规则：首重排 = 第一个满足"≥100 只可打分"的 6 月末；若 2009-06 即满足则
  首重排 2009-06，否则 2010-06。判定脚本先跑覆盖计数、再定死，不看回测结果。

## 3. 抢救标准（沿用 r15/r16/r17/r18）
- 抢救仅当：留出段差 <0.3，或单一可修缺陷（如参数/执行/过滤可改且改法不收敛到已杀条目）。
- 其余一律放弃抢救，放弃理由写进 notes。抢救变体按新点子走完整流程（预注册、两段门、熊市段、查重）。

## 4. 独立复核
- 本轮结束时随机抽签（seed 20261115）在有数字的条目中抽 1 条，用全新独立脚本
  （不 import lib）重算，与主脚本逐项对上（小数点后三位）才算通过。

## 5. 跳过 / 延期（本轮不测，理由写死）
- **r19-factor-momentum — 因子动量（Ehsani & Linnainmaa 2022，时序版）**：规则已钉死
  （French 6 因子月频，12-1 形成，符号多空等权），但数据门未过——Ken French
  因子月频 CSV 须从 Dartmouth 直连下载，本机三路实测均断（curl exit 52、
  urllib RemoteDisconnected、wget exit 4），无可用镜像（R 包 FFresearch 只有近
  10 年数据，不满足窗口下限）。判 blocked，记 backlog（规则与数据门写进 notes，
  待 Dartmouth 恢复后重跑）。
- **Multi-Asset Momentum（SSRN 4199648）**：仍钉不死——SSRN 全文 PDF 被挡回
  "Content Blocked" 拦截页；BestFolio 代理链只补到 12/13 只宇宙与 9 信号框架，
  仍缺 3 种动量的精确公式、3 个回看期取值、9 信号聚合方法与相关性扣分公式、
  现金比例公式。继续延期，等 SSRN 全文。
- **全球季节性集成因子（Butler et al. 2026-11-11, arXiv:2611.15657）**：11-14 已修订
  建议"进 backlog 但别插队进 2026-11-15 03:43 轮"，用户未定；本轮不测、不进库。
- **逐市场时序动量（arXiv 2611.15646）**：11-14 读 Blog 轮提议进 backlog 查重，
  用户未定；本轮不测、不进库。
- **Zweig Breadth Thrust / Sahm 规则 / Hindenburg Omen**：规则已核实但触发次数
  10–15 次 / 2–3 次，远低于 100 下限，判 blocked，不立条目。
- **大盘股 PEAD（季节性 SUE 版）**：与 backlog r5-pead-microcap 同一信号、不同宇宙，
  按去重规则不另立条目。
- **国家动量 / Weinstein 阶段分析 / Lumber-gold 风险开关 / 商品 carry（期货期限结构
  免费源）**：分别撞已杀 r6-sector-xsmom-top3 / r15-five-asset-mom、r15-minervini-template /
  r16-clenow / r16-darvas、p6-copper-gold，或数据门未过；不报。
- **Quantpedia "Silicon vs Satoshi" / BestFolio "RP Gold+SCV" / Sectoral Intramonth /
  Correlation Acceleration / Election Drift / BTC Halving Clock / Closing-Range Trade /
  Rebalancing Trade / Network Momentum / QQQ 0DTE 看跌价差**：分别撞已杀
  r12-qqq-btc-donchian、r7-invvol-unlevered / r8-invvol-tilt、r13-sector-intramonth、
  r12-corr-accel-overlay、交易数 <100、交易数 <100、已发布 close-near-low、
  r3-monthend-rebalance-reversal、动量家族、作者自否；均不报。
- **NOA（Hirshleifer 2004）/ coskewness（Harvey-Siddique 2000）**：分别与已杀
  r18-sloan（会计膨胀家族）/ MAX/IVOL/BAB（低风险家族）同族，按同一信号换实现的
  去重精神不报。
