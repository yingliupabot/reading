```yaml
---
id: r123-sp500-pretom-momentum-window
batch: 1
date_frozen: 2026-12-09
gate_version: v2026-12-09
family: xs-momentum-sp500
relatives: [r6-sector-xsmom-top3, r13-sector-intramonth, r85-sp500-trend-factor, r102-sp500-frog-in-the-pan]
frequency: daily
window_start: 2006-12-01
window_end: 2026-12-08
split_ratio: 0.8
split_index: int(0.8 * 交易日数)（2006-12-01→2026-12-08 的 SPY 交易日，代码里算出后写进 results）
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

冻结时间：2026-12-09 太平洋时间 04:55 前，跑任何回测之前（claude，第二轮）。

## 1. 来源
- Nathan, Suominen & Tasa (2026) "The Intramonth Momentum Cycle"，SSRN 6426026；Alpha Architect 摘要 https://alphaarchitect.com/momentum-cycle/ 。原文：美股 1980–2025，市值加权 WML 只在「月末前 4 个交易日之前的 6 个交易日」（PreTOM）持有，$1→$18.78；其余日子 $1→$2.37；收益主要来自输家在窗口内额外跑输约 7.2bp/天。原文没有给正式交易规则。
- 来源里从多少候选里挑：原文只研究这一个窗口（由机制推出，不是扫出来的），但窗口长度/位置可能经过检视，记「未知」。
- 亲戚：r13-sector-intramonth（Quantpedia 把同一篇论文搬到 9 只行业 ETF 的三段拼接，killed）——本条是个股截面、单一 PreTOM 窗口，资产和规则都不同；S&P 500 截面动量家族（r85 趋势因子、r102 frog-in-the-pan 等）全年持有，全 killed，本条只在 6 天窗口持有。

## 2. 亲戚 / 家族
- 家族 xs-momentum-sp500：S&P 500 时点成分上的截面动量类信号。已试变体：r85/r85b、r102、r84 等，全部 killed（全年持有）。本条算该家族第一个「日历窗口」版本。

## 3. Universe 与数据源版本
- Universe：每个形成日（D−10 收盘）当时的 S&P 500 成分（Johnbrick123/sp500-data release 的 membership_intervals.parquet，时点成分，含已剔除股票），且过去 252 个交易日都有价格。
- 价格：同一 release 的 prices.parquet（adj_close，1968→2026-12-08），2026-12-09 下载。
- 幸存者偏差：成分为时点成分、含后来剔除/退市的股票；持有期内价格中断（退市/并购）的股票，中断后收益记 0（退市收益未知，偏乐观或偏悲观都有可能，写进局限）。

## 4. 信号定义
- D = 每月最后一个交易日（按 SPY 交易日历）。形成日 F = D−10（D 往前数第 10 个交易日）。
- 形成期收益 = adj_close[F−21] / adj_close[F−252] − 1（12−1 月动量，跳过最近一个月）。
- 按形成期收益排序，前 10%（向下取整）多头等权、后 10% 空头等权（原文市值加权；本库数据没有市值，用等权，事先写死）。
- F 收盘建仓，持有吃 D−9…D−4 六个交易日的收益，D−4 收盘平仓；其余日子空仓、收益 0。
- 不 winsorise；十分位；等权；不删头两年。

## 5. 执行 / 成本 / 价差 / 借券假设
- 收盘定仓、收盘成交。成本单边 5bps × 每腿名义换手（每月建仓 2 单位 + 平仓 2 单位）。spreads.csv 对大盘个股的价差 ≤5bps，按 5bps 基准。
- 空头腿借券费：S&P 500 成分按 GC 下限 0.5%/年，只在持仓日计提（每日 0.5%/252 × 空头名义 1）。历史费率没有免费来源，记「假设值」。个股输家可能有部分难借，写进局限。
- 每条腿：个股现货，多头买入、空头融券卖出。

## 6. 频率
- 日度收益序列（ppy=252），月度调仓（每月一次进出）。

## 7. 窗口与分割点
- 2006-12-01→2026-12-08（20 年，含 2008、2020、2022 熊市）；80/20，split = int(0.8 × N)。

## 8. 阈值
- N_eff=450，win 门槛 3.69；3.0≤t<3.69 provisional；2≤t<3 候选；t<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 策略超额 = alpha + beta × SPY 超额，日度。零成本多空：self_financing=True（策略一侧不扣 RF）。RF = Ken French 日度 RF（GitHub 副本，至 2021-11-30）+ FRED DTB3/252（GitHub 副本）拼接。t = min(OLS, NW)，NW 滞后 floor(4(T/100)^(2/9))。

## 10. 试验账本
- 本批 1 个版本（r123）。救援最多 1 个版本（见 §14）。

## 11. Walk-forward / CSCV
- 只报告：按年份分 5 段（4 年一段）看 alpha 符号。PBO 未算。

## 12. 因子回归
- 若 tier 为 win/provisional，再找 FF5+Mom 日度因子副本做 FF 回归；否则不算（写「未算」）。

## 13. 成本压力测试
- 5/10/20bps 三档重跑，10bps 下 tier 写进 results。

## 14. 救援规则
- 若 killed：一次救援 r123b = 只做输家腿（原文称收益主要来自输家），同一窗口空后 10% 等权、同时多 SPY 等名义（零成本），其余设定全同。不另试其他参数。
- 若 blocked：不救。

## 15. 先验风险
- 最可能死在第一关：大盘股、2006 年后，动量本身很弱（库内 S&P 500 动量全 killed）；每月 6 天持仓，年成本拖累约 4×12×5bps = 2.4%/年，与毛收益同阶。
- 局限：等权代替市值加权；退市收益记 0；借券费只用 GC 下限。
