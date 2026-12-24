---
id: [r914b-qqq-noise-area-vwap-voltarget, r13-noise-area-nq（只改发表日）]
batch: 3
date_frozen: 2026-12-24
gate_version: v2026-12-23
family: intraday-noise-area
relatives: [r914, r13-noise-area-nq, lyra spy-intraday-breakout-continuation]
market: 美国ETF
frequency: 日内
fixed_names: false
ours: false
published: 2024-08-31
published_source: "作者 Barbon/Zarattini/Aziz 的演讲稿 bearbulltraders.com/wp-content/uploads/2024/08/Money_Show_Final.pdf，标题「Same Trading Rules, Similar Results!」列出 QQQ 的成绩（年化 28%、Sharpe 2.03）；文件没写日子，按网址里的 2024 年 8 月取月底"
window_start: 2016-12-19
window_end: 2026-12-22
---
# 噪声区规则用在 QQQ 上，作者 2024-08 就公开过

起因：batch2 里 r13 用 QQQ 代理、固定 100% 仓位，全段 t 3.33，发表日原写 2026-10-18（ripbacktest 那篇）。查发表日时找到作者自己 2024-08 就把同一套规则用在 QQQ 上，所以发表日应当更早，这一段要按发表后来判。

**写这份时已经看过的**：r13 全段 t（3.33）；r914 SPY 版发表后 t 只有 0.35；别人的发表后结果（curupira.dev：US100 发表后 Sharpe 0.87；GitHub NostroBenJ：NQ 发表后 t 1.35，不及发表前）。**没看过的**：本站 QQQ 数据上任何一段的分段结果，和波动率目标版的任何结果。

- **r914b**：规则、代码和 r914 完全一样（含波动率目标、4 倍上限），标的换成 QQQ，就是作者演讲稿里那个版本。演讲稿没逐字写 QQQ 用不用波动率目标，按「Same Trading Rules」理解为用。
- **r13**：规则不变（固定 100%），只把发表日从 2026-10-18 改成 2024-08-31，写回原条目。
- 两个日子都报：主判定 2024-08-31；另报从论文第一版 2024-05-10 起算的发表后 t。两个日子档位不一样的，按低的那个写。
- 判定 site_tier()，成本 ib_cost_bps。不设抢救。试验数：本家族累计 3（r914、r914b、r13）。
