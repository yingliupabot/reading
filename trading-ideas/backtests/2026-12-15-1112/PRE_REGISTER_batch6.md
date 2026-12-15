# 加挖轮第六批预登记（claude，2026-12-15 约 12:10 PT，跑之前写）

背景：前五批 77 版全灭。coordinator 转达继续挖、换没测过的方向（标普 500 成分股多空截面、季节/日历、GitHub 上的新数据）。
本批每条都先用 `check-dupes.js --remote` 查过链接和标题，均"没出现过"。下一编号 r580。
门：`../common/gate.py` evaluate(n_eff=450)，规则不变。成本 5bps 单边基准，10/20bps 压力档。不看结果改规则；每条最多一次抢救（仅 t ≥ 2.5 且死在留出段或 10bps），抢救另写预登记。

## 比特币（Bitstamp 分钟线，make_btc.py 同源；UTC 日）

| id | 来源 | 规则 |
|---|---|---|
| r580 | Wen, Bouri, Xu & Zhao (2022) Intraday return predictability in the cryptocurrency markets, NAJEF/IREF 62（日内动量，结构同 Gao, Han, Li & Zhou 2018） | 每个 UTC 日：第一个半小时（00:00→00:30 收盘）收益 > 0 则持有最后半小时（23:30→24:00），否则现金。每次持有算进出两次换手。 |
| r581 | Caporale & Plastun (2019) The day of the week effect in the cryptocurrency market, FRL（CESifo WP 6716） | 只在 UTC 周一持有 BTC（周日 24:00 收盘买、周一 24:00 收盘卖），其余现金。 |

两条都把 UTC 日 D 的收益记到 D+1 当天或之后第一个 SPY 交易日区间；现金按 RF 计息；窗口 2014-01-02→2026-11-30，日度 80/20。

## 标普 500 成分股截面（point-in-time 成分，xs_engine.py / common_run.py，与 r505–r511 同口径：等权、持有期内漂移、退市后记 0，空头借券 0.5%/年，零成本多空；窗口 2006-12→2026-11，月度评估 70/30）

| id | 来源 | 规则 |
|---|---|---|
| r582 | Amaya, Christoffersen, Jacobs & Vasquez (2015) Does realized skewness predict the cross-section of equity returns? JFE 118 | 每周最后一个交易日，用过去 21 个交易日日收益算偏度（≥15 个有效值）；偏度最低十分位做多、最高十分位做空，周调。原文用日内 5 分钟收益，这里只能用日收益。 |
| r583 | Byun, Lim & Yun (2016) Continuing Overreaction and Stock Return Predictability, JFQA 51 | 月末算 CO = Σ_{j=1..12} (13−j)·sign(R_{t−j})·Vol_{t−j} / (78·过去 12 个月平均月成交量)（R、Vol 为月收益、月成交股数；线性递减权重是本库对"带权有向成交量"的实现，原文细节未读到）；≥10 个有效月。CO 最高十分位做多、最低十分位做空，月调。 |
| r584 | Grinblatt & Moskowitz (2004) Predicting stock price movements from past returns: the role of consistency and tax-loss selling, JFE 71 | 月末：12−1 累计收益前 30% 且 t−12…t−2 这 11 个月里 ≥ 8 个月为正 → 多头；后 30% 且 ≤ 3 个月为正 → 空头；两腿各 ≥ 5 只才建仓，否则空仓；等权月调。 |
| r585 | Bennett, Stulz & Wang (2020/2023) Does Joining the S&P 500 Index Hurt Firms?（NBER w27593，SSRN 3656628） | 月末：做空过去 12 个月内新纳入 S&P 500 的成分股（成分起始日在 (d−365 天, d] 且起始日 ≥ 2001-01-01），等权；多头为等名义 SPY。至少 5 只才建仓。月调。 |
| r586 | 股息率截面（Litzenberger & Ramaswamy 1979 思路；KMPV 2018 把股息率当股票 carry） | 月末：过去 12 个月现金股息合计 / 当日未复权收盘价；只在派息股里排序，最高十分位做多、最低十分位做空，月调。 |

## 国家宏观动量（FRED 统一口径失业率，GitHub 镜像 eitank123/InverterModel）

| id | 来源 | 规则 |
|---|---|---|
| r587 | Brooks (2017) A Half Century of Macro Momentum, AQR 白皮书（经济增长趋势一项） | 6 只国家 ETF：EWA(AU)、EWC(CA)、EWG(DE)、EWU(GB)、EWJ(JP)、EWY(KR)。月末 t 的信号 = −(U 最新可用值 − 12 个月前同口径值)，"可用"= 观测月 ≤ t−3（假定 3 个月发布滞后）；失业率下降最多的 2 只做多、上升最多的 2 只做空，等权月调（用 xs_engine 的多空两腿口径）。窗口 2006-12→2026-11，月度 70/30。用的是今天的修订后数据，不是当时的实时数据，这是已知偏差。 |

## 先写明的预期

本库已有大量标普 500 价格异象全灭，本批对大盘股截面不乐观；比特币日内动量成本可能吃掉全部收益。跑完不论结果都进目录。
