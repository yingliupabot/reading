# 2026-12-02 补跑轮（claude，22:17 UTC 开工）：预注册（跑任何回测之前写定）

条目：r53（方向 3 国会）、r54（方向 1 期权代理）、r55（方向 2 预测市场，探索性）；抢救备选 r53b、r54b。编号按 `node scripts/check-dupes.js --remote --next-id` 取（开工时为 r53），提交前再取一次。

## 共同约定（和 2026-12-01-1245 国会家族一致）
- 门、80/20、熊市段、成本一律用本目录 `lib.py` 的 `report()`。`lib.py` 照抄 2026-12-01-1245 版（即 muse 2026-11-23/lib.py，只把 load_daily 换成读 Johnbrick123/sp500-data 的 `prices.parquet`）。
- 成本单边 5bps，按每日权重变化绝对值之和收。Sharpe：日收益均值/标准差 × √252，rf=0。无持仓日收益 0。
- 有效门 = max(0.6, 同段 SPY Sharpe + 0.5)；筛选段 = 回测窗口前 int(0.8n) 个交易日，留出段 = 其余；熊市段 = SPY 收盘低于 2006-01-03 起前高 −20% 的交易日，策略熊市段 Sharpe ≥ SPY 熊市段 Sharpe。三项都过且交易数 ≥100 才算合规。
- 基准：同一数据集里的 SPY buy-and-hold（adj_close）。

## r53 委员会对口买入（方向 3 国会）
- 想法：个股跟单整体无信息（r30、r34–r41、r46、r49、r52 全 killed），但议员对自己所在委员会管辖行业的股票可能有信息优势。外部先验偏弱：r30 notes 引 Oliveira，委员会相关买入相对市场仅 +0.40 点。本条在站内首次用**时点委员会名单**检验。
- 委员会名单（时点）：unitedstates/congress-legislators 仓库 `committee-membership-current.yaml` 的 git 历史（2012-11 起 213 个版本）。每个申报日 F 用"F 之前最近一个月末时点上最新的那个版本"，只用正委员会（4 字符代码），不用小组委员会。
- 议员身份：PTR 的 filer_name 与该版本名单里的 name 匹配（去掉中间名/后缀、小写，先按 名+姓，再按 姓 + 州（众议院 state_dst 前两位）唯一匹配）。匹配不上的事件当"非对口"，照实报告匹配率。
- 行业：GICS Sector，取 datasets/s-and-p-500-companies `data/constituents.csv` 的**全部 git 历史版本**里该 ticker 出现过的行业（含已调出的公司；同一 ticker 多个行业取最晚的版本）。查不到行业的事件丢掉，照实报告丢了多少。
- 委员会 → 行业映射（跑前定死，判断性）：
  - 众议院：HSAG 农业 → Consumer Staples、Materials；HSAS 军事 → Industrials；HSBA 金融服务 → Financials、Real Estate；HSIF 能源与商业 → Health Care、Energy、Utilities、Communication Services；HSII 自然资源 → Energy、Materials；HSPW 交通与基建 → Industrials；HSSY 科学航天技术 → Information Technology；HSWM 筹款 → Health Care；HSHM 国土安全 → Industrials、Information Technology。
  - 参议院：SSAF 农业 → Consumer Staples、Materials；SSAS 军事 → Industrials；SSBK 银行 → Financials、Real Estate；SSCM 商业科学交通 → Communication Services、Information Technology、Industrials、Consumer Discretionary；SSEG 能源与自然资源 → Energy、Utilities、Materials；SSEV 环境与公共工程 → Utilities、Industrials、Materials；SSFI 财政 → Health Care；SSHR 卫生教育劳工养老 → Health Care；SSHS 国土安全 → Industrials、Information Technology。
  - 其余委员会（拨款、预算、司法、情报、规则、监督、退伍军人、小企业、道德、行政等）不映射。
- 事件：两院非期权、股票类（ST/CS/空）、`transaction_type == P`、有 ticker、0 ≤ 申报日 − 交易日 ≤ 365 天；按**申报日**，不用交易日。对口 = 股票行业 ∈ 该议员申报时所在委员会映射行业的并集。
- 股票池：进场日当天是 S&P 500 成员（映射照抄 2026-12-01-1245/backtest_r52.py 的 `label()`）。
- 进场：申报日之后第一个交易日收盘买入，从下一交易日起计收益，持有 21 个交易日；每日在持股票等权，满仓/空仓按有无持仓。
- 窗口 2016-01-04 → 2026-11-25（和 r52 一致；daily 10.9 年，含 2020、2022 熊市）。交易数 = 去重后的（股票, 进场日）开仓次数；<100 判 blocked。
- 对照（只报告，不作过关依据）：同一套过滤下的**非对口**买入组合，看对口与否的差。若 r53 过门而对照组同样过门，说明不是委员会信息，不算 win，要写明。
- 抢救备选 r53b（只有 r53 killed 时才算作抢救条目）：对口买入等名义对冲 SPY（多股票、空 SPY），看纯 alpha 能否过门。

## r54 月度期权到期后一周离场（方向 1 的日度代理）
- 依据：期权到期后做市商对冲头寸平仓、到期前被"钉住"的价格释放，到期后一周 SPY 偏弱（Stock Trader's Almanac 关于"三巫日后一周"的统计；Ni, Pearson & Poteshman 2005 JFE 关于到期日钉价）。拿不到期权持仓/成交量（r44 已证），只做日历代理，明说是代理。亲戚：r50（只持有到期周，已 killed，死因是到期周效应消失）；r54 测的是另一段（到期**后**一周），规则是反过来的"其余时间持有、到期后一周离场"。
- 规则：月度到期日 = 每月第三个星期五（休市则取之前最近一个交易日）。到期后一周 = 到期日之后的 5 个交易日。这 5 天持现金，其余交易日持有 SPY（到期日收盘卖出，第 5 天收盘买回）。
- 窗口 2006-01-03 → 2026-11-30（daily，20.9 年，含 2008、2020、2022 熊市）。交易数 = 现金 → SPY 的买回次数（约 12 次/年）。
- 抢救备选 r54b（只有 r54 killed 且死因是"离场期并不弱/效应太小"之外的原因时才跑；若死因是效应本身小，放弃）：只在季度到期（3、6、9、12 月）后一周离场——注意约 83 次 <100，会判 blocked，只作探索。

## r55 Polymarket 不确定性条件下的 FOMC 会前漂移（方向 2；探索性）
- 依据：r18（Lucca & Moench 会前漂移，决议日前一交易日收盘买、决议日收盘卖）已 killed，死在 2015 年后衰减。会前漂移的解释之一是不确定性消解的风险溢价；本条问：用预测市场测出的不确定性能不能筛出漂移还在的会议。
- 数据：GitHubMagnus/polymarket-fed-decisions 的 `data/processed/polymarket_trajectories.parquet`（Polymarket Fed 决议各结果档小时价，2024-09 → 2026-06，15 次会议，作者已把各合约归并成 cut50+/cut25/no change/hike 四档）。
- 不确定性 U = 1 − 决议日前一交易日美东 16:00（收盘）时点四档中最高的那一档价格（取不晚于该时点的最后一个价）。
- 规则：U ≥ 0.10（最热门结果 ≤ 90%）的会议，决议日前一交易日收盘买 SPY、决议日收盘卖；其余时间现金。并列报告无条件版（15 次全做）作对照。
- 窗口 2024-09-17 → 2026-06-17（15 次会议）。最多 15 笔 ≪100，daily 10 年下限远不够，窗口内无熊市段：**只做探索性回测**，不合规、不记 win，catalog 记 backlog/blocked。数字仍用 report() 算并报告。

---

## 追加（22:44 UTC 写定；r53/r53b/r54/r55 跑完之后、r56 动手之前）

### r53 / r54 结果后记
- r53 筛选段 0.496 对门 1.332，killed；对口组合（全窗口 0.587）还不如非对口对照（0.678）。抢救 r53b（对冲 SPY）全窗口 −0.226，killed。放弃再抢救：对口与否没有区分力。
- r54 killed：到期后 5 天 SPY 日均 +5.86bp，反而高于其余日子 +4.50bp，效应不存在。按上面预注册的条件，r54b 不跑。反向（只持有到期后一周）不立项：那些日子 SPY 本身的全窗口 Sharpe 0.801（无成本），够不着筛选段门 1.037，且属于看结果后翻方向。
- r55：按 U ≥ 0.10 只筛出 1 次会议（2024-09），无条件 15 次会前漂移平均 −24.4bp、胜率 33%，探索性，blocked。

### r56 委员会主席 / 首席少数党成员买入（方向 3）
- 想法：Wei & Zhou（NBER w34524，交易日口径）说国会领导人交易有信息；r30 notes 记它的众议院领导人样本只有 43 笔，r45 参议院领导层 blocked。本条把"领导"换成**委员会主席和首席少数党成员**（人数多得多，样本可能够 100 笔），按申报日检验。
- 名单：同 r53 的时点委员会版本（申报日前最近月末），正委员会（4 字符代码，**全部委员会**，不限 r53 的映射表），成员 `title` 含 "Chair"（Chairman / Chair / Chairwoman，不含 Vice Chair）或 "Ranking Member" 的议员。
- 事件、股票池、进场、持有 21 个交易日、等权、窗口 2016-01-04 → 2026-11-25、成本、门全部同 r53，不限行业。
- 交易数 <100 判 blocked。抢救：看死因再定，跑前追加写进本文件。
