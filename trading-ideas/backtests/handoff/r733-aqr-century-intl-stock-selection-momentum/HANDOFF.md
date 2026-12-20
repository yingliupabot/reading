# Handoff r733-aqr-century-intl-stock-selection-momentum

交接日期：2026-12-20。状态：blocked_no_data（第 2、5 项不过）。

1. 门结论：过。verdict=win，gate v2026-12-09，evaluate(n_eff=450) 输出在
   trading-ideas/backtests/2026-12-20/results_r733.json：全窗口 t=4.19（门槛 3.69）、
   留出段 alpha 年化 +9.55% t=2.57 Sharpe 0.95、
   10bps 档 t=3.66（provisional）、FF6 alpha t=4.93。
2. 数据新鲜度：不过。AQR Century 序列止于 2026-02，距交接日约 10 个月 > 3 个月；
   来源 AQR 官网免费 xlsx，月更但滞后。补到最近 3 个月内才可交。
3. 冻结代码：backtests/2026-12-20/（PRE_REGISTER_batch2.md、backtest_batch2.py）；
   信号即官方序列列本身，无自建规则可人工复算——这是纸面因子交接的固有缺口。
4. 独立复现：过。recheck_r733_r735.py 手写 OLS/NW、不 import gate.py，
   alpha/t 与主回测精确一致（t 差 <0.01）。
5. 能不能下单：不过。国际股票选择多空须做空一篮子非美个股，散户无原样工具；
   空头借券费未知（回测只扣 0.5%/年下限）；换手假设 24/年、成本拖累约 120bps/年（5bps 档）。
6. 预定 kill 条件：K1 连续 3 个月 alpha（对 SPY）为负；K2 回撤超过回测最大回撤 -44.5%；
   K3 单笔成交偏离假设 >20bps 或累计 3 笔 >10bps；K4 实际借券 >5%/年或成本持续超假设 2 倍
   （20bps 档 t=2.61 为 candidate，成本翻倍结论即变）；K5 数据连续 2 个月拿不到暂停、6 个月停。
7. 风险说明：最大回撤 -44.5%（SPY -50.8%），
   熊市段 Sharpe -0.58 对 SPY -0.46，
   factor_tilt=false，标签「只当组合零件」；
   整批 53 列筛选的选择偏差、纸面序列不可直接交易。
8. 交接记录：2026-12-20 核对，未交出；catalog handoff.status=blocked_no_data。
