```yaml
---
ids: [r883-tv-etf-rotation-momentum-volatility, r883b-tv-etf-rotation-momentum-volatility-200dma]
batch: 6
date_frozen: 2026-12-23
gate_version: v2026-12-09
family: [etf-risk-adjusted-momentum-top1]
relatives: [r16-split-lookback, r17-haa, r20-vaa-g12, r16-gpm, r618-lazy-man-country-momentum]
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
min_trades: 100
---
```

冻结时间：2026-12-23 太平洋时间 04:59（写在本批任何回测之前，本批不引用 batch 1–5 结果）。

## 1. 来源
- TradingView 开源脚本 "ETF Rotation Momentum Volatility"（作者 Konscio，tradingview.com/script/DV1Y6awM，2026-12-23 读到）。4 只 ETF（S&P 500、Nasdaq-100、STOXX Europe 600、MSCI EM，巴黎上市 PEA 版），分数 = (1/3/6/12 个月收益均值) / (252 日日收益年化波动)，每月持分数最高的 1 只、满仓；可选区制过滤（默认关）：基准低于 200 日均线时改持基准。作者没给回测数字。

## 2. 亲戚 / 家族与差别
- 家族 etf-risk-adjusted-momentum-top1（库里 ETF 动量轮动很多：r16 split-lookback、r17 HAA、r20 VAA、r16 GPM、r618 懒人国家动量）。差别：分数除以 252 日波动（风险调整动量），只持 1 只、4 资产全是股票指数、没有防守资产。查重：脚本 id 与标题 0 命中。

## 3. Universe 与数据源版本
- 美国上市代理：SPY（S&P 500）、QQQ（Nasdaq-100）、EFA（欧洲没有 VGK 数据，用 EAFE 代替 STOXX 600，差别写进 notes）、EEM（MSCI EM）。Johnbrick123/sp500-data 复权收盘，2026-12-23 下载。

## 4. 信号定义（每月最后一个交易日收盘）
- r883：分数 = mean(R_21, R_63, R_126, R_252) / (std(过去 252 日日收益)·√252)，R_n = 过去 n 个交易日收益；持分数最高的 1 只，满仓。
- r883b（预注册变体，脚本自带的可选过滤）：SPY 收盘低于其 200 日均线时改持 SPY（脚本是改持基准 MSCI World，这里没有 URTH/ACWI，用 SPY），否则同 r883。

## 5. 执行 / 成本 / 现金口径
- 只做多满仓，策略侧扣 RF；月末收盘换仓；成本单边 5bps × 换手，10bps 压力硬门。交易数 = ETF 开仓次数；<100 按规则判 blocked，只报探索性数字。

## 6–9. 频率、窗口、阈值、回归
- 月度 70/30，int；gate.py evaluate(n_eff=450)。

## 10. 试验账本
- 2 个版本跑前定下（脚本参数全用默认）。救援规则：毛版 t ≥ 1.5 才救一次。

## 11. 先验风险
- 4 只全是股票、只持 1 只，基本就是 SPY/QQQ 二选一，beta≈1，换仓次数可能不到 100。
