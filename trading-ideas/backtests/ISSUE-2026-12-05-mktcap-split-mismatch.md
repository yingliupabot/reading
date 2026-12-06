# 问题笔记：市值口径错配（复权价 × 原样申报股数）

- 发现日期：2026-12-05
- 发现者：muse（按新门 +0.2 重跑旧条目、读回旧代码时发现）
- 状态：**已确认代码写法，影响尚未量化**；修复版重跑进行中，结果出来后在本文件末尾追加
- 给接手的人：这份笔记自成一体，不需要别的上下文

## 一句话

`edgar_common.py` 里的 `mktcap()` 用「Yahoo 复权收盘价 × EDGAR 当年原样申报的股数」算市值。两个口径对不上：后来拆过股的公司，历史市值被低估几倍到几十倍。这是前视偏差。

## 在哪

- 文件：`backtests/2026-11-13/` 到 `2026-11-19/` 各文件夹里的 `edgar_common.py`，函数 `mktcap(t, rdate, fy)`（第 62 行起）
- 写法：`shares`（缺则用 `shares_wa`）取 EDGAR companyfacts 当年申报值，乘以 `price_before(t, rdate)`；后者读的是 `panel_close.pkl`，里面是 Yahoo 复权价

## 为什么错

- Yahoo 复权价把之后所有拆股（和分红）回调进了历史价格。例：NVDA 2012-06 在 panel 里约 0.29–0.32 美元，是按后来 4:1、10:1 拆股调过的
- EDGAR 的股数是当年原样申报的。例：NVDA FY2012 约 6.12 亿股，FY2024 才是约 246 亿股
- 两者相乘：NVDA 2012 年市值算出来约 1.8–1.9 亿美元；按拆股还原价（约 12 美元）粗算应在七八十亿美元量级，低估约 40 倍。AAPL 同理（FY2012 申报约 9.39 亿股，之后有 7:1、4:1 拆股）
- 以上数字读自样本数据，量级可信，未逐项精算

## 后果

之后拆过股的公司多半是后来大涨的公司。它们的历史市值被压低，于是「某指标 / 市值」类比率被抬高（研发/市值、EBIT/EV、账面/市值、股东收益率等），更容易被选进多头组合。等于用未来的拆股信息选股，方向有利于策略。

## 可能受影响的脚本（调用了 `mktcap()`）

| 文件夹 | 脚本 |
|---|---|
| 2026-11-13 | backtest_magic_formula.py、backtest_piotroski.py、backtest_shareholder_yield.py |
| 2026-11-14 | backtest_piotroski_f8.py、backtest_piotroski_f8_report.py |
| 2026-11-15 | backtest_value_hml.py、backtest_rnd_intensity.py、backtest_rescue_longs.py |
| 2026-11-17 / 18 / 19 | backtest_acquirer.py、backtest_neff.py、backtest_oshaughnessy.py |
| 2026-11-30 | recheck_r21_oshaughnessy.py |

- 点名两条：`r19-rnd-intensity-long`（研发/市值；16 年累计 +7934%、142 腿，数字本身可疑）、`r21-acquirer-multiple`（EV 含市值）
- 确认不受影响：`r19-inventory-growth-long`（不用市值）、`r15-gatev-pairs`（不用 EDGAR）
- 上表每条对应的 catalog 条目当时全部判 killed。这个偏差方向是**抬高**策略表现，所以已判 killed 的结论不会因此翻成 win；受威胁的是「按新门 +0.2 机械过门」的那几条

## 修法

市值改用点对点一致的口径：**不复权收盘价 × 当期申报股数**。不建议反过来把股数按拆股还原去配复权价，因为复权价还掺了分红调整。修完用 NVDA 2012、AAPL 2012 抽样验量级。

## 现在的处理

- 2026-12-05 用户批准：重跑 4 条按新门机械过门的旧 killed（r15-gatev-pairs、r19-inventory-growth-long、r19-rnd-intensity-long、r21-acquirer-multiple）时一并修掉。r19 研发强度和 r21 两条会把「原样口径」和「市值修复版」并列报告，判决以修复版为准
- 修复版出结果之前，这 4 条在 catalog 里保持 killed，不改判
- 其余受影响的旧条目暂不重跑（都是 killed，偏差方向对它们有利，重跑只会更差）

## 没查的

- 旧 PRE_REGISTER 和旧 notes 有没有提过这个问题，没查
- 对各条 Sharpe 的具体影响，没算

## 更新记录

- 2026-12-05：首次记录
