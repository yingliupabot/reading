# 加挖轮第七批预登记（claude，2026-12-15 约 12:35 PT）

第六批（r580–r587）全灭，最接近 r585（纳入后做空，t 1.98，留出段过）。按"同家族不加版本"，r585 不再变体。
本批换方向：把两条只在 SPY 上测过的 FOMC 事件搬到比特币、标普剔除股的反弹、房屋开工择时。查重：r588 同源 r18-fomc-drift（SPY 版），r589 同源 r67（SPY 版），notes 会点名；r590、r591 没出现过。

披露：生成 r588 的事件收益表时脚本打印了描述统计（119 次事件，平均 +0.06%），这是在写本文件之前看到的；规则照 Lucca & Moench 原窗口定，没有因此改动。

| id | 来源 | 规则 |
|---|---|---|
| r588 | Lucca & Moench (2015) The Pre-FOMC Announcement Drift, JF 70（搬到 BTC） | 每个 FOMC 例会决议日（fomc_dates.txt，取自 r67 代码），持有 BTC 从声明时间 14:00 美东前 24 小时到前 5 分钟（Bitstamp 分钟线），其余现金；收益记到决议日所在 SPY 交易日；窗口 2014-01-02→2026-11-30，日度 80/20。 |
| r589 | Cieslak, Morse & Vissing-Jorgensen (2019) Stock Returns over the FOMC Cycle, JF 74（搬到 BTC） | 与 r67 同一周期定义（以 SPY 交易日计，决议日前 1 日为第 0 周起点，每 5 个交易日一周，第 0/2/4/6 周为偶数周）；偶数周的 SPY 交易日区间持有 BTC（Bitstamp 21:00 UTC 收盘，区间内日历日复利），其余现金。窗口同上。 |
| r590 | Chen, Noronha & Singal (2004) The Price Response to S&P 500 Index Additions and Deletions: Evidence of Asymmetry, JF 59 | 月末：做多过去 12 个月内被剔除出 S&P 500 的股票（剔除日在 (d−365 天, d−1]，调仓日前一日和当日都有价格的才算，可观测），等权，≥5 只；空头为等名义 SPY；退市后收益记 0；月调。窗口 2006-12→2026-11，月度 70/30。亲戚 r4（剔除后做空）、r585（纳入后做空）。 |
| r591 | Leamer (2007) Housing IS the Business Cycle（NBER w13428，Jackson Hole） | 月末：FRED HOUST 最新可用值（观测月 ≤ 当月−1）对 12 个月前的变化 > 0 则下月持 SPY，否则持 SHY；修订后数据（非实时）。窗口 2006-12→2026-11，月度 70/30。 |

规则不因结果修改；抢救规则同前。
