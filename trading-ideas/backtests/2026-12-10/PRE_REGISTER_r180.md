```yaml
---
id: r180-sp500-asymmetric-residual-reversal
batch: 1
date_frozen: 2026-12-10
gate_version: v2026-12-09
family: xs-reversal-sp500
relatives: [r17-jegadeesh-monthly-reversal, r15-week-reversal, r5-pca-residual-reversal, r18-crash-loser]
frequency: monthly
window_start: 2006-12-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 * 月数)（240 个月 -> 168，留出段从 2020-12 起；代码算出后写进 results）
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

冻结时间：2026-12-10 太平洋时间 05:20 前，跑任何回测之前（claude，2026-12-10 每日挖掘）。

## 1. 来源
- Baldi-Lanfranchi, Collin-Dufresne & Daniel (2026) "Asymmetric Reversals"，NBER Working Paper 35840（2026-10），https://www.nber.org/papers/w35840 （摘要经 econpapers 读到；正文 NBER 站当时打不开，只读到摘要）。摘要：把个股收益拆成系统性部分（SYS）和与之正交的残差（RES）；残差反转、系统性部分延续；残差反转不对称——负残差冲击反转得比正残差快得多；用「非对称特质反转」构造的因子涵盖特质波动率因子和一批短期异象。
- 同一作者组的前作 Collin-Dufresne & Daniel (2014) "Liquidity and Return Reversals"（https://business.columbia.edu/sites/default/files-efs/pubfiles/11568/str1.pdf ）：残差 = 收益 − 收缩 beta × 市场超额，冲击约 10% 是暂时的、半衰期约 2.4 天。
- 来源里从多少候选里挑：摘要只给一个核心结论（负残差反转更快），本条只取这一个读法；原文的具体因子构造没读到，记「未知」。

## 2. 亲戚 / 家族
- 家族 xs-reversal-sp500（S&P 500 截面短期反转）。已试：r17（一月总收益反转，跳一天，killed，毛收益≈0）、r15（一周总收益反转，killed，方向反了）、r5-pca（PCA 残差日频反转，45 只股，killed）、r18-crash-loser（暴跌日输家反转）。
- 本条差别：(1) 按对市场的残差排序，不按总收益（原文说系统性部分延续、会抵消总收益反转）；(2) 只做负残差那一侧（原文说负冲击反转快）；(3) 月度、只做多。

## 3. Universe 与数据源版本
- 每个形成日当时的 S&P 500 成分（Johnbrick123/sp500-data release 的 membership_intervals.parquet，时点成分，含后来剔除的股票），且形成日前 273 个交易日都有收盘价。
- 价格：同一 release 的 prices.parquet（adj_close，至 2026-12-09），2026-12-10 下载。
- 持有期内价格中断（退市/并购）的股票，中断后收益记 0，到下次调仓按最后价值卖出。

## 4. 信号定义
- D = 每月最后一个交易日（SPY 交易日历）。形成日 F = D−1（跳一天：用 D−1 收盘前的数据，D 收盘成交）。
- beta：股票日收益对 SPY 日收益的 OLS 斜率，估计窗口为 F−272…F−21（252 个交易日，在残差窗口之前，不重叠）。不收缩。
- 残差收益 RES = Σ_{s=F−20}^{F} (r_i,s − beta_i × r_SPY,s)（21 个交易日的日残差之和）。
- 按 RES 升序，取最低 10%（int 向下取整）等权做多；D 收盘建仓，持有到下月 D 收盘再调仓；月内不再平衡（买入持有漂移）。
- 不 winsorise；等权（无市值数据）；不删头两年。

## 5. 执行 / 成本 / 价差 / 借券假设
- 收盘定仓、收盘成交。成本单边 5bps × 名义换手（调仓时 Σ|新权重 − 漂移后旧权重|，首月建仓算 1）。spreads.csv 大盘个股价差 ≤5bps。
- 只做多，无空头腿，无借券费。资金全额投入（占用本金，策略一侧扣 RF）。

## 6. 频率
- 月度调仓；收益按日计算后聚合成月度收益进 gate（ppy=12）。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月，含 2008、2020、2022 熊市）；月度 70/30，split = int(0.7 × 240) = 168，留出段 2020-12→2026-11。

## 8. 阈值
- N_eff=450（全库语义家族数近似），win 门槛 3.69；3.0≤t<3.69 provisional；2≤t<3 候选；t<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0。

## 9. 回归设定
- 策略月收益 − RF = alpha + beta × (SPY 月收益 − RF)。RF = Ken French 日度 RF（GitHub 副本 fernando-duarte/ERP，至 2021-11-30）+ FRED DTB3/252（GitHub 副本），按月复利。t = min(OLS, NW)，NW 滞后 floor(4(T/100)^(2/9))。调 gate.evaluate(n_eff=450)。

## 10. 试验账本
- 本批 1 个版本（r180）。救援最多 1 个（见 §14）。

## 11. Walk-forward / CSCV
- 只报告：按年给净收益和 alpha 符号。PBO 未算。

## 12. 因子回归
- 若 tier 为 win/provisional，再找 FF5+Mom 因子副本做 FF 回归；否则写「未算」。

## 13. 成本压力测试
- 5/10/20bps 三档重跑（lib.run_cost_stress），10bps 下不过判 killed。

## 14. 救援规则
- 若死在第一关或第二关（不是只死在成本档）：一次救援 r180b = 周度版。每周最后一个交易日 W 调仓，F = W−1，RES 用 F−4…F 五个交易日的日残差之和，beta 窗口 F−256…F−5，其余全同（最低 10% 等权做多、周内不再平衡）。理由：前作给的残差冲击半衰期约 2.4 天，月度持有可能把反转稀释掉。周度版按日度/周度规则 80/20 切分、窗口同上。
- 若只死在 10bps 成本档：不救（周度换手更大）。若 blocked：不救。

## 15. 先验风险
- 库内 S&P 500 月度反转（r17）跳一天后毛收益≈0，大盘股反转在 2006 年后很弱；只做多的输家篮子 beta 可能 >1，alpha 被吸走。
- 只做多版本年换手约 2×12 = 24 倍，5bps 下年拖累约 1.2%/年。
- 局限：等权代替市值加权；退市收益记 0；beta 不收缩；原文因子构造未读到，「只做负残差」是本库按摘要的读法。
