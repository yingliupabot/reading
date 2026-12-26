---
id: [r961-gqresearch-commodity-skew-carry, r962-sun-sp500-volatility-decile, r963-commodity-seasonal-dummy-top1]
batch: 3
date_frozen: 2026-12-26（跑之前写完；已看过批1、批2 的成绩，和昨天 r945 偏度 1.97、r19 carry −1.39）
gate_version: v2026-12-25
family: [commodity-skewness, null, commodity-seasonality]
relatives: [r945-commodity-skewness, r948-commodity-basis-momentum-plus-skewness, r19-commodity-carry, r63-sp500-return-seasonality, r227-country-sector-seasonality]
market: [期货, 美股, 期货]
frequency: 月频
fixed_names: false
window_start: 2006-01-01
window_end: [2024-03-28, 2026-12-24, 2024-03-28]
cost_bps: 期货每边 max(5, 真实收费)、换月另扣；个股 5
min_trades: 100
---
# 批3：新找的，发表都不满 4 个月
- **r961**（gqresearch.substack.com，2026-09-19，作者在 Vojtko & Padyšák 偏度策略上改的推荐版）：22 个商品：玉米、小麦、大豆、豆粕、豆油、燕麦、棉花、糖、咖啡、可可、橙汁、活牛、瘦猪、育肥牛、原油、取暖油、天然气、黄金、白银、铜、铂、钯（文章只写分组个数，名单照 Vojtko & Padyšák 原文）。月末分数 = 过去 252 天日收益偏度的百分位（低的好）和年化换期收益百分位（贴水的好）各一半；做多最高 4 个、做空最低 4 个，每边 50%，等权，月调。和 r948 不同：r948 是我们自己拼的 basis-momentum + 偏度，这条是作者发表的 carry + 偏度，一个分数排序。
- **r962**（Sun 2026，Advances in Economics, Management and Political Sciences 302，2026-09-22）：10 个版本里作者说最好的：月末按过去 12 个月月收益标准差排，做多最高 10%、做空最低 10%，每边 100%，等权，月调。作者用今天的 503 只，这里用当时的名单，先验是换了名单就没了。
- **r963**（Kosch & Forsberg，arXiv 2609.12227，2026-09）：15 个商品（可可、咖啡、原油、铜、棉花、黄金、瘦猪、取暖油、活牛、天然气、糖、白银、玉米、大豆、小麦）。月末用过去 120 个月的月收益（对数），对下个月是几月的虚拟变量回归，Newey-West 3 阶；系数为正且 p ≤ 0.10 的里系数最大的 1 个，满仓做多拿一个月，没有就拿现金。原文只测多头、空头两边，做多那边最好，但原文自己说和等权没有显著差别。窗口提前到 2006 年（要 1996 年起的数据，不足 120 个月的合约先不参加）。
- 期货收盘定仓、次日收盘成交，用 futures_lib.grade；期货数据停在 2024-03-28，及格也不能交卡。
## 不测、不收的
- Guida（CID 2026 夏季号，41 个期货的梯度提升树）：超参数没公开，看不到完整规则。Concretum 今年 5 篇（再平衡流量、VIX 短线、周反转、美股多空、ETF 趋势）：规则都在付费墙后面。Quantpedia「Peak of Everything」「Don't Mix…」：没有写全规则。
## 抢救
不设。
