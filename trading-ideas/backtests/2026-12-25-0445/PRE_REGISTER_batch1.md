---
id: [r942-hartley-schwarz-tlt-last3, r943-hartley-schwarz-ief-last3]
batch: 1
date_frozen: 2026-12-25（04:52 PT，跑之前）
gate_version: v2026-12-23
family: treasury-month-end
relatives: [r448-quant100-069-tlt-month-end-window, r501-quant100-069b-tlt-month-end-extended, r3-bond-monthend-extension, r125-month-boundary-stock-bond-overlay, r924-photontest-classic-etf]
market: 美国ETF
frequency: 月频
fixed_names: false
published: 2019-08-31
published_source: CXO Advisory 写明论文是 2019 年 8 月放上 SSRN（abstract 3440417），没写日子，取月底；沃顿 2019-11-22 稿读过全文摘要
ours: false
window_start: 2006-01-01
window_end: 2026-12-23
cost_bps: ib_cost_bps(窗口内未复权中位收盘价, spreads.csv 价差 2)，短线口径
min_trades: 100
---
# 批1：美债月末效应（Hartley & Schwarz 2019, Predictable End-of-Month Treasury Returns）

- **来源说的**：美债超额收益集中在每月最后 3 到 5 个交易日，10 年期持有最后 3 天夏普最高（表 3，t=3，0.88），30 年期同样有（表 7）。样本 1990 到 2018。
- **规则**：在每月倒数第 4 个交易日收盘买入、当月最后一个交易日收盘卖出（吃最后 3 个交易日的收益），其余时间拿现金（国库券利率）。r942 用 TLT（20 年以上，对应论文 30 年期），r943 用 IEF（7 到 10 年，对应论文 10 年期）。满仓，不加杠杆。
- **成交**：日历提前就知道，所以权重提前一天写：`judge()` 的次日收盘成交正好是论文的收盘买卖；次日开盘成交等于早半天进出，两种取差的。
- **天数为什么选 3**：论文 10 年期夏普最高的就是 3 天。没有别的天数会跑。论文给了 1 到 5 天、2/5/10/30 年期，算作者试过约 20 种。
- **亲戚**：r448 是 TLT 最后 5 天，旧门、单边 5bps，全段 t 2.98，2022-09 以后 t 0.67，死在旧成本和留出段；r501 加了下月头 3 天；r3-bond-monthend-extension 只拿 IEF 最后 1 到 2 天。动手前已看过这些结果。重做的理由：来源是 2019 年公开的论文，有 7 年发表后数据可看；TLT、IEF 真实收费约 1.6 个基点，不是 5 个。
- **数据**：Johnbrick123/sp500-data 发布的 Yahoo 日线（复权收盘、原始开收盘），国库券利率 = Ken French 到 2021-11-30，之后 FRED DTB3/252（GitHub 副本）。
- **抢救**：不设。
