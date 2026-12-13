```yaml
---
id: r349-protective-asset-allocation
batch: 1
date_frozen: 2026-12-13
gate_version: v2026-12-09
family: keller-protective-momentum
relatives: [r16-gpm, r18-daa, r17-haa, r20-vaa-g12]
frequency: monthly（月末收盘定信号、下一交易日收盘成交；日收益聚合成月收益评估）
window_start: 2008-05-01
window_end: 2026-11-30
split_ratio: 0.7
split_index: int(0.7 × 月数)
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

冻结时间：2026-12-13 太平洋时间 05:20 前后，跑任何本轮回测之前（claude，每日挖掘，无人值守轮）。本轮四条（r347–r350）同批冻结，规则照搬来源，批内互不参考结果。

## 1. 来源
- Keller & Keuning (2016), "Protective Asset Allocation (PAA): A Simple Momentum-Based Alternative for Term Deposits", SSRN 2759734；作者博客 indexswingtrader.blogspot.com/2016/04/introducing-protective-asset-allocation.html（推荐版 PAA2、Top=6、SHY/IEF 安全对、N=12）。原文 1970-12→2015-12 合成数据。
- 候选数：原文 PAA0/1/2 × Top 1–12 × 多种安全资产；本条测作者推荐版 PAA2-Top6；救援用原文 PAA1（中保护）。

## 2. 亲戚 / 家族
- 新家族 keller-protective-momentum（库里有 r16-gpm 是同作者后续的 Generalized Protective Momentum，加了相关性项，fail；本条是原版 PAA，债券比例按“非正动量资产数”线性缩放）。其它同作者：r18-daa、r17-haa、r20-vaa-g12。

## 3. Universe 与数据源版本
- 原文 12 只：SPY、QQQ、IWM、VGK、EWJ、EEM、IYR、GSG、GLD、HYG、LQD、TLT。价格面板没有 VGK 和 GSG：VGK 用 EFA 代替（偏离：EFA 含日本，和 EWJ 有重叠）；GSG 无合适代替，去掉，N=11。安全资产：SHY、IEF。HYG 2007-04 上市，MOM(12) 要 13 个月末点，第一个完整信号 2008-04 末 → 窗口 2008-05 起（约 18.6 年，含 2008 熊市）。

## 4. 信号定义
- 月末 D：MOM = p0 / SMA13 − 1（SMA13 = 含当月共 13 个月末复权价均值，原文 “12+1 个点”）。n_bad = MOM ≤ 0 的风险资产数；BF = min(1, n_bad / (N − pf×N/4))，pf=2、N=11 → 分母 5.5。
- 风险部分 1−BF 等分给 MOM>0 的资产中 MOM 最高的前 6 只（不足 6 只时每只仍是 (1−BF)/6，多出来的份额并入安全资产）；安全部分给 SHY、IEF 中 MOM 较高者（不看符号）。

## 7. 窗口与分割点
- 2008-05-01→2026-11-30（223 个月），split=int(0.7×223)=156，留出段从 2021-05 起。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r349b）。

## 14. 救援规则
- 若 killed：一次救援 r349b = PAA1（pf=1，分母 N−N/4=8.25），其余不变。

## 15. 先验风险
- 保护太强会在 2009–2021 长牛里大量持 SHY/IEF，alpha 被 RF 和债券牛市吃掉；同作者家族已多条 fail。

## 6. 频率
- 月度调仓，评估用月收益（日收益按月复利聚合），切分 70/30（int 向下取整）。

## 8. 阈值
- N_eff=450（过渡期全库语义家族数近似），win 门槛 3.69；3.0–3.69 暂定；2–3 候选；<2 killed。留出段 alpha>0、t≥1.0、Sharpe>0 三项都要。交易次数按 ETF 层面开仓/翻向次数（etf_engine.simulate 的 entries）<100 判 blocked、按探索性报告、不救。

## 9. 回归设定
- 只做多、未投资部分按 RF 计息；策略收益 − RF = alpha + beta × (SPY − RF)，月频；t = min(OLS, NW)，NW 滞后 floor(4×(T/100)^(2/9))。一律 ../common/gate.py 的 evaluate(n_eff=450)，经 lib.evaluate 调用。RF：Ken French 日度到 2021-11-30 + FRED DTB3/252（GitHub 副本，make_rf.py）。

## 11. Walk-forward / CSCV
- 只报告逐年净收益与毛版（0bps）；PBO/DSR/SPA 未算（试验矩阵未攒够）。

## 12. 因子回归
- 只对 win/暂定做 FF5+Mom（Mkt-RF 作市场因子）；到不了这一档就不算。

## 13. 成本压力测试
- 5bps 基准计入净值；另跑 10bps（硬门，不过判 killed）、20bps（只降级标注）。全部是大流动性 ETF，spreads.csv 按 5bps 假设。

## 5. 执行 / 成本
- 月末最后一个交易日收盘算信号，下一交易日收盘按目标权重调仓（比同日收盘成交保守一天）；成本单边 5bps × |Δw|；无空头、无杠杆、无借券。
