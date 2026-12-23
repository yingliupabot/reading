```yaml
---
ids: [r879-sp500-nonpayer-momentum-long, r879b-sp500-nonpayer-momentum-ls]
batch: 2
date_frozen: 2026-12-23
gate_version: v2026-12-09
family: [dividend-conditioned-momentum]
relatives: [r584-sp500-consistent-momentum, r181-sp500-residual-momentum, r102-sp500-frog-in-the-pan, r440-sp500-momentum-plus-52-week-low]
frequency: monthly（月末调仓，月度评估）
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: {monthly: 0.7}
split_rule: int
alpha_t_win: 3.69
n_eff: 450
holdout_t_min: 1.0
holdout_sharpe_min: 0
cost_base_bps: 5
cost_stress_bps: 10
borrow_fee_floor_ann: 0.005
min_trades: 100
---
```

冻结时间：2026-12-23 太平洋时间 04:50（与 batch 1 同时写，均在任何回测之前；两批不互相引用结果）。

## 1. 来源
- QuantConnect Research 21160 "Momentum in Capital Gain Stocks"（2026，2026-12-23 读到），自称受 Cannon & Lynch (2025) "Return Extrapolation and Dividends"（SSRN 3816782）启发：外推型投资者在不分红股票上更强，所以动量集中在不分红（capital-gain）股票。帖子规则：流动性前 1000 只美股，过去 12 个月不分红的股票里，11 个月动量 P(t−2)/P(t−13)−1 超过 NYSE 第 95 百分位的等权做多，月调；2016-07→2026-07 Sharpe 0.602 对 SPY 0.552；25 个参数格子 23 个胜 SPY（这是作者自己扫过的参数，按试验算）。

## 2. 亲戚 / 家族与差别
- 家族 dividend-conditioned-momentum（库里没有，capital gain / dividend payer 检索 0 命中）。亲戚：r584 一致性动量、r181 残差动量、r102 Frog in the Pan、r440 动量+52 周低点。差别：按过去 12 个月有没有分红把动量限定在不分红股票。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（Johnbrick123/sp500-data，2026-12-23 下载），用 dividends 列判断过去 252 个交易日有没有现金分红（>0 即分红股）。只限大盘股（帖子是前 1000 只），没有剔除公用事业和金融（数据里没有行业代码）。

## 4. 信号定义（每月最后一个交易日收盘）
- 动量 M = 复权价 P(第 t−1 个月末)/P(第 t−12 个月末) − 1（跳过最近一个月，11 个月形成期，与帖子一致）。
- r879：阈值 = 当期全部成分 M 的第 80 百分位（大盘股里把帖子的 95 放宽到 80，保证篮子有 5 只以上；这是跑前定的，不调）。不分红股里 M ≥ 阈值的等权做多，满仓；当月合格股 <3 只则持 SPY。
- r879b（预注册变体，检验机制）：只在不分红股里按 M 分五分位，最高 1/5 多、最低 1/5 空，等权零成本；不分红股 <20 只的月份空仓（收益 0）。

## 5. 执行 / 成本 / 现金口径
- r879 满仓、策略侧扣 RF；持 SPY 的月份按 SPY 收益计（篮子只有 SPY 一只）。r879b 零成本多空 self_financing，GC 0.5%/年借券费，做空回款不计息。成本单边 5bps × 换手，10bps 压力硬门。

## 6–9. 频率、窗口、阈值、回归
- 同 batch 1：月度 70/30，int；gate.py evaluate(n_eff=450)。

## 10. 试验账本
- 2 个版本跑前定下。帖子作者自己扫了 25 格（按 notes 记）。救援规则同 batch 1：毛版 t ≥ 1.5 才救一次。

## 11. 先验风险
- S&P 500 里不分红股多是科技/成长股，r879 很可能就是一个高 beta 成长篮子，alpha 被 beta 吃掉；帖子样本只有 10 年。
