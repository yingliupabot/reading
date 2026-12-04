# 2026-12-03 补跑轮（claude，太平洋时间 17:29 开工）预注册

当天 4:43 的定时例程没跑成，这是补跑。以下规则在看任何结果之前写死。
共同约定（同 2026-12-02-2217）：成本单边 5bps（按换手名义额）；Sharpe rf=0、日收益 ×√252；
基准一律同期 SPY buy-and-hold；门、80/20 分割（按观测数，分割点由窗口机械决定）、熊市段
（SPY 收盘低于 2006 年起前高 −20% 的日子，合并）全部用本目录 `lib.py` 的 `report()`
（照抄 2026-12-02-2217/lib.py，即 muse 2026-11-23/lib.py 只换读价格）。交易数 <100 判 blocked。

## r57-congress-home-state-buys（方向 3 国会）
- 来源：Eggers & Hainmueller (2013) "Capitol Losses: The Mediocre Performance of Congressional
  Stock Portfolios", Journal of Politics（https://www.mit.edu/~jhainm/Paper/CL.pdf）及同作者 2014 QJPS
  "Political Capital"：议员组合整体平庸，但偏重持有本州 / 有关联的公司，且这部分持仓相对表现较好
  （本轮未读全文逐数核对）。本条把它翻译成按申报日进场的跟单规则。
- 事件：与 r53 同一套清洗（两院 PTR，transaction_type=P，非期权，asset_type 空或 ST/CS，有 ticker，
  申报滞后 0–365 天，映射到申报后进场日的时点 S&P 500 成员）。
- 本州：议员州 = `state_dst` 前两位；公司总部州 = datasets/s-and-p-500-companies
  `data/constituents.csv` 各历史版本 "Headquarters Location" 最后一个逗号后的州名（新版本覆盖旧版本），
  转成邮政缩写；总部在美国以外或缺失 → 不算本州。二者相等 = 本州买入。
- 交易：申报日后第一个交易日收盘买入，等权，持有 21 个交易日（同 r53 的持仓簿）。
- 窗口 2016-01-04→2026-11-25（daily，含 2020-03、2022 熊市段）。
- 对照（只报告）：非本州买入。
- 抢救（预先定死）：r57 被杀时，若本州买入组的全窗口无成本日均收益高于对照组，跑 r57b
  （同一持仓 + 等名义做空 SPY 对冲，测的是相对选股）；否则放弃，不跑。

## r58-equity-pcr-10dma-contrarian（方向 1 期权）
- 来源：Simon & Wiggins (2001) "S&P futures returns and contrary sentiment indicators",
  Journal of Futures Markets 21(5):447–462（https://ideas.repec.org/a/wly/jfutmk/v21y2001i5p447-462.html）：CBOE put/call 比的 10 日均线高（恐慌）预示随后 S&P 收益更高。
- 数据：CBOE 官方 equitypc.csv（Equity P/C，2006-11-01→2019-10-04）的 GitHub 公开副本
  （jonaslffr-ship-it/trading-library，保留 CBOE 原表头；用 achl0902-web/back-testing 的副本逐日核对）。
  2019-10 之后的分项 PCR 云端拿不到（GitHub 上没有、CBOE 连不上），窗口止于 2019-10-04。
- 信号：S_t = Equity P/C 的 10 日简单均线；z_t = (S_t − 过去 252 个交易日 S 的均值) / 同期标准差
  （含当天，滚动标准化以消除 2012-06 剔除 ETP 造成的水平断点）。
- 交易：z_t > 0（恐慌高于近一年常态）→ t+1 日持有 SPY，否则现金（0 收益）；t 日收盘调仓。
- 窗口：第一个有效 z 的次日 → 2019-10-04（daily，约 12 年，含 2008–09 熊市段）。
- 交易数 = 现金→SPY 的进场次数。
- 抢救（预先定死）：r58 被杀时，若无成本版筛选段 Sharpe 过了筛选段门（死在换手成本），跑 r58b
  周频版（每周最后一个交易日按当天 z 定下一周仓位）；否则信号本身不够，放弃。

## r59-kalshi-fedpath-repricing-tlt（方向 2 预测市场，探索性）
- 来源：r48 的同一信号（Kalshi KXFED 全部在市会议隐含利率的 5 个交易日变化取平均，
  按实际档距积分的 gapfix 公式），换成直接受利率影响的资产：变化 <0（往鸽派修）时次日持有 TLT，
  否则现金。问题是"预测市场利率重定价后债券有没有漂移"（猎场方向 2 的"概率跳变后的漂移"）。
- 数据：fcela/frb-heat-index `data/predmarkets/fed_funds.csv`（2025-08-06 起）。
- 窗口：第一个有效信号次日 → 2026-12-02。基准 SPY（过门）+ TLT buy-and-hold（只报告）。
- 样本约 16 个月，远低于 daily 10 年下限、窗口内无熊市段：只作 exploratory，不合规、不记 win，
  catalog 记 backlog/blocked。不立抢救。

---
## 追加（r57–r59 跑完后、r60/r61 动手前写死）

## r60-congress-majority-party-buys（方向 3 国会）
- 来源：Karadas (2019) "Trading on Private Information: Evidence from Members of Congress",
  Financial Review 54(1):85–131（https://ideas.repec.org/a/bla/finrev/v54y2019i1p85-131.html）：政治权力更大的议员（多数党等）交易更有信息。本条按申报日口径测"多数党"这一维。
- 事件：与 r53/r57 同一套清洗；议员身份用 r53 的姓名匹配（filer_name → bioguide，congress-legislators），
  党派取申报日所在任期的 party（Independent 按其党团算民主党）。
- 多数党（按院、按申报日）：众议院 2015-01-03→2019-01-03 共和党、2019-01-03→2023-01-03 民主党、
  2023-01-03 起共和党；参议院 2015-01-03→2021-01-20 共和党、2021-01-20→2025-01-03 民主党、2025-01-03 起共和党。
- 交易：申报日后第一个交易日收盘买入，等权，持有 21 个交易日；窗口 2016-01-04→2026-11-25。
- 对照（只报告）：少数党买入；匹配不到议员或党派的事件两边都不进。
- 抢救：r60 被杀且多数党组无成本日均收益高于少数党组 → 跑 r60b 对冲 SPY 版；否则放弃。

## r61-equity-call-volume-surge-exit（方向 1 期权）
- 来源：Lakonishok, Lee, Pearson & Poteshman (2007) "Option Market Activity", Review of Financial Studies 20(3):813–857
  （https://www.nber.org/papers/w10264）  （散户/非做市商的投机性买 call 在泡沫期激增）。翻译成大盘规则：个股期权 call 成交量异常放大 = 投机过热，离场。
- 数据：同 r58 的 CBOE equitypc.csv（CALL 列，2006-11-01→2019-10-04）。
- 信号：C_t = 个股 call 成交量 20 日均值；z_t = (ln C_t − 过去 252 个交易日 ln C 的均值) / 同期标准差（含当天）。
  z_t > 1 → t+1 日现金，否则持有 SPY；t 日收盘调仓。2012-06-11 起 Equity 量剔除 ETP 的水平断点由滚动标准化吸收
  （断点后约一年 z 偏低，即偏向持有，不修正）。
- 窗口：第一个有效 z 的次日 → 2019-10-04。交易数 = 现金→SPY 的进场次数。
- 抢救：被杀且无成本版筛选段 Sharpe 过筛选段门 → 跑周频版；否则放弃。
