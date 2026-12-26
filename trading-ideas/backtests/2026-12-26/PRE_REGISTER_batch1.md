---
id: r20-breakeven-tip
batch: 1
date_frozen: 2026-12-26
gate_version: v2026-12-25
family: breakeven-inflation-rotation
relatives: [r4-inflation-hedge-rotation]
market: 美国ETF
frequency: 月频
fixed_names: false
published: 2026-11-16
published_source: "本站收录日（自研组合，catalog date_added 2026-11-16）"
ours: true
todays_list: null
window_start: 2006-01-01
window_end: 2026-12-24
cost_bps: 5
borrow_ann: 0.005
min_trades: 100
---

# PRE_REGISTER batch1（2026-12-26，库里先测）

## r20-breakeven-tip
- 来源：自研（2026-11-16 入库，wait.first=true，本轮按 RULES 先测库里的拿它）。信号 FRED T10YIE。
- 规则写死：每月最后一个交易日收盘，取 T10YIE 当日值与 63 个交易日前值之差；>0 下月持 TIP 100%，≤0 持 IEF 100%。judge() 次日开/收各成交取差。
- 数据：Yahoo 复权 OHLC（TIP/IEF/QQQ/SPY）；FRED fredgraph.csv T10YIE（2026-12-26 实测可达，2003-01-02→2026-12-24）；RF Ken French 日度（gate.load_rf_daily_with_source），末尾缺口 ffill 并记录天数。
- 成本：单边 max(5, spreads.csv) bps；无空头；现金腿 1−多头（恒满仓，现金 0）。
- 窗口 2006-01-01→2026-12-24（月频 20 年，含 2008/2020/2022 熊市）。ours=true：全段 t≥3 才及格，最高及格。
- 亲戚：r4-inflation-hedge-rotation（通胀冲击事件切换 TLT/GLD，死因不同机制）；本条是盈亏平衡通胀率 63 日动量轮动 TIP/IEF。
- 先验：最可能死在「拿着不动」对照（TIP/IEF 等权）或 t<3（ours 线）。
- 抢救：不及格且诊断明确时另起 batch 改一次（如换信号窗口），发表日算改日；一看无信号则放弃写明。

## r21-qqq-qyld-switch（同批第二条，库里「能测」第二顺位）
- 来源：FinLab（2026-11-17 入库）。规则：每日收盘 QQQ>200 日均线持 QQQ 100%，否则持 QYLD 100%（QYLD 2013-12 上市，上市前信号为防守时持现金计 RF——原文未写，补细节不算改规则，写明在此；窗口自 2014-01 起算以免现金段充数，judge 自首笔成交起算）。
- published 查不到原文日期，填本站收录日 2026-11-17；ours=false。
- 频率日频，窗口 2014-01-01→2026-12-24（12 年，含 2022 熊市）。成本 max(5, spreads)。
- 亲戚：r6-spy-tlt-relmom、r12-tqqq-qqq-band（防守腿不同：备兑 ETF）。
- 先验：死在 QQQ 对照（防守腿拖累牛市）或交易笔数。
