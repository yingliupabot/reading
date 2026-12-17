```yaml
---
ids: [r642-sector-relative-breadth-rotation, r642b-sector-relative-breadth-rotation-monthly, r643-sp500-coskewness, r643b-sp500-coskewness-long]
batch: 3
date_frozen: 2026-12-17
gate_version: v2026-12-09
family: [sector-etf-rotation, sp500-higher-moment]
relatives: [r301-asset-class-ma-distance-rotation, r99-spy-breadth-200d-regime, r101-sp500-downside-beta, r582-sp500-realized-skewness-weekly, r226-cross-asset-etf-skewness]
frequency: {r642: daily（周度调仓，日频评估）, r642b: monthly, r643: monthly, r643b: monthly}
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {daily: 0.8, monthly: 0.7}
split_rule: int
alpha_t_win: 3.69
n_eff: 450
bonferroni_threshold: 3.69
holdout_t_min: 1.0
holdout_sharpe_min: 0
ff_alpha_t_min: 2.0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
borrow_fee_kill_ann: 0.05
min_trades: 100
---
```

冻结时间：2026-12-17 太平洋时间 04:54，写在第一、二批结果之后；规则照搬来源，不参考前批结果调参（claude，每日挖掘，无人值守轮）。

## 1. 来源
- r642：phuazz「Breadth-thrust ETF research」Strategy A（https://phuazz.github.io/breadth-thrust-etf/）。同一页面的 Strategy B 已是 r301/r301b（资产类均线距离轮动，killed）；本条是不同的 Strategy A：每只行业 ETF 的成分股中站上自身 200 日均线的比例 = 广度；相对广度 = 广度 − 各 ETF 平均；取相对广度前一半且高于平均的，按正相对广度占比加权；周五收盘算、周一收盘成交，周度。原文 14 只美国行业/宽基 ETF、2018 起模拟。
- r643：Harvey & Siddique (2000, JF) 条件协偏度：股票月超额收益对市场超额收益和市场超额收益平方回归，平方项系数（β_SKD）低的股票未来收益高。原文 1963–1993。
- 来源里挑：Strategy A 只有一个规则；协偏度原文用标准化 coskew 和回归系数两种，主版用回归系数（同号，排序几乎一样），救援只做多。

## 2. 亲戚 / 家族
- r642 家族 sector-etf-rotation：r301（同页 Strategy B，t 1.12 killed）、r99 SPY 广度择时（killed）。差别：用每个行业自己的广度排序行业，不择时大盘。
- r643 家族 sp500-higher-moment：r101 下行 beta（killed）、r582 已实现偏度周度（t −4.67 killed）、r226 跨资产偏度（killed）。差别：协偏度是对市场平方项的系统性暴露，不是个股自身偏度。

## 3. Universe 与数据源版本
- 价格：Johnbrick123/sp500-data（时点 S&P 500 成分 + ETF 复权日价），2026-12-17 下载。
- r642：9 只 SPDR 行业 ETF（XLB XLE XLF XLI XLK XLP XLU XLV XLY；1998 起，2018 年后加的 XLRE/XLC 不用，保证全窗口一致）。数据里没有成分股表，成分用数据推断：每月末，把每只当期 S&P 500 成分股归到过去 252 日「个股−SPY」与「行业 ETF−SPY」日收益相关性最高的那只 ETF（有效日 ≥200）。这是与原文最大的差别。
- r643：时点 S&P 500 成分，过去 60 个月月收益完整（缺 ≤6 个月）的股票。

## 4. 信号定义
- r642：每周最后一个交易日收盘：每只 ETF 的广度 = 归属成分股中收盘价 > 自身 200 日均价的比例；rel = 广度 − 9 只平均；取 rel 排名前 4（9 只的一半向下取整）且 rel > 0 的，权重 = rel / Σrel；下一个交易日收盘按新权重成交（一天延迟，对应原文周一收盘成交）。满仓，未持部分（只在全部 rel ≤ 0 时出现）按 RF 计息。
- r642b（救援）：同 r642，但改月末算、下月第一个交易日收盘成交，月度评估。
- r643：每月末 m，过去 60 个月月超额收益（扣 RF）r_i 对 SPY 超额 r_m 和 (r_m − 均值)² 回归，取平方项系数 c；五分位，做多 c 最低 1/5、做空最高 1/5，等权，持有一个月。
- r643b（救援）：只做多 c 最低 1/5，满仓。

## 5. 执行 / 成本
- r642/r642b：只做多 ETF，成本单边 5bps × 换手；交易数 = ETF 开仓次数。
- r643：零成本多空（self_financing），GC 0.5%/年借券费；r643b 只做多。成本单边 5bps × 换手。

## 6–9. 频率、窗口、阈值、回归
- r642 日频评估、80/20；其余月度 70/30。窗口 2006-12-01→2026-11-30。现行门 gate.py evaluate(n_eff=450)；t = min(OLS, NW)。

## 10. 试验账本
- 4 个版本（2 主版 + 2 预注册救援）。
