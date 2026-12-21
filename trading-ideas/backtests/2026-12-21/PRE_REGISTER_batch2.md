# PRE_REGISTER batch2（2026-12-21，backlog r754/r758/r759/r760）

冻结 2026-12-21 回测前。门同 batch1（v2026-12-09, n_eff=450, t≥3.69 win, 10bps 硬门,
留出 80/20 日频/日内, 现金 CASH=max(0,1-多头), 借券 0.5%/年, RF Ken French, Sharpe rf=0）。
r755 清算级联（30 永续 5m OI 工程量）与 r756 funding 横截面（30 币 funding+K线归档
数千文件）本轮保留 backlog 并在 notes 写明工程原因；r767 申万行业待 akshare 探针结果。

## r754 BTC 账户多空比极端逆向
来源 godric.io（catalog）；亲戚 r74-fng-timing。信号=Binance BTCUSDT 永续 metrics
count_long_short_ratio 日均值，在此前 365 日分布中的百分位（不含当日）。百分位≤10%
→ 次日 100% BTC 现货（Binance spot 日 K），否则现金计息；≥90% 亦空仓（多/现金版，
不做空）。日历=crypto 日，SPY asof 对齐。窗口 2021-09-01（365 日暖机后）→2026-12-18，
含 2022 熊市。切换计腿次。

## r758 AlphaPilot BTC 量增+OI 确认趋势（小时）
来源 AlphaPilot playbook（catalog）；亲戚 r278/r70。BTCUSDT 永续 1h K 线+metrics OI
（5m 取小时末值）+funding 月文件，2020-09→2026-12-18。空仓时小时 t：量>此前 168h
均量 6 倍且 OI 3h 涨幅>0.1% → 按 EMA5/EMA25 方向入场，仓位 min(2,量比/6) 倍权益
（带符号）；EMA 反向交叉的小时收盘平仓。funding 在 00/08/16 UTC 按仓位×费率扣付
（多头付正费率）。成本 5/10/20bps×成交名义。日聚合（UTC 日）评估，SPY asof。

## r759 QS NQ 强势跳空反弹 60 分钟（QQQ 代理）
来源 QS 日内合集（catalog）；亲戚 r435/r87。QQQ 5m（bumbeishvili 仓，2016-11-28→
2026-12）。昨日 Wilder RSI(5)>70 且今日开盘 < 昨日收盘 −0.20×ATR20（日线 TR 20 日
简单均值）→ 开盘全仓买，10:30（60 分钟后）卖；否则现金计息。日内平仓无止损。
日聚合评估 80/20。原标的 NQ 期货，QQQ 代理披露。

## r760 QS SPY 尾盘极值次日上午反转
来源同上；亲戚 r633/r634/r580。SPY 5m 同源。昨日日内低点出现在 15:00–16:00
→ 今日开盘全仓做多 11:30 平；昨日高点在尾盘 → 做空；两极值同在尾盘跳过（自拟
消歧披露）。空头借券 0.5%/年按半日计。日聚合评估 80/20。

救援：每条 killed 至多 1 次抢救（后缀 b，另写文件）或写放弃理由。trials 主版本各 1。
