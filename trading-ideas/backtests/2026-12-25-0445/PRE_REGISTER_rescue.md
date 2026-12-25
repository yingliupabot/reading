---
id: r948-commodity-basis-momentum-plus-skewness
batch: 抢救
date_frozen: 2026-12-25（04:56 PT，看过批2 的结果之后写，跑之前冻结）
gate_version: v2026-12-23
family: commodity-term-structure
relatives: [r944-boons-prado-basis-momentum, r945-commodity-skewness]
market: 期货
frequency: 月频
published: 2026-12-25
ours: true（自己拼的，全段 t 要到 3，最高「等数据」）
window: 2006-01-01 → 2024-03-28
---
# 抢救：basis-momentum 和偏度各一半

- 为什么：r944 全段 t 1.96、r945 1.97，都差一点点；两个信号来源不同，合起来波动应当更小。只改这一处。
- 规则：r944 的权重 × 0.5 + r945 的权重 × 0.5，其余口径和批2 完全一样。
- 不救的：r19（毛收益就是负的）、r946（毛 t 1.12，换手 32 倍）、r947（2016 年以后 t 只有 0.70，改参数救不回来）、r942（同一规则的 IEF 版已经过了）。
