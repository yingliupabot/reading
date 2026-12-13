```yaml
---
id: r348-vaa-g4
batch: 1
date_frozen: 2026-12-13
gate_version: v2026-12-09
family: keller-canary-momentum
relatives: [r20-vaa-g12, r20-baa-g12, r18-daa, r17-haa, p2-dual-momentum-gem]
frequency: monthly（月末收盘定信号、下一交易日收盘成交；日收益聚合成月收益评估）
window_start: 2006-12-01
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
- Keller & Keuning (2017), "Breadth Momentum and Vigilant Asset Allocation (VAA)", SSRN 3002624；作者博客 indexswingtrader.blogspot.com/2017/07/breadth-momentum-and-vigilant-asset.html（13612W 公式、G4 进攻/防守池、CF=b/B 规则原文）。原文 1970-12→2017-06 合成数据。
- 候选数：原文 G4 与 G12 两个池子，每池多组 T/B；本条测 G4 的原文主版本 T=1、B=1；救援用博客说风险调整后最好的 G4 T=2。

## 2. 亲戚 / 家族
- 家族 keller-canary-momentum。亲戚 r20-vaa-g12（同论文 G12 池，旧门 fail，按现行门没重算）、r20-baa-g12、r18-daa、r17-haa（同作者金丝雀类，fail）、p2-dual-momentum-gem（GEM，fail）。差别：G4 池只有 4 只进攻资产、任一动量≤0 即全仓防守，比 G12 更激进。r20-vaa-g12 的结论按祖父条款不动。

## 3. Universe 与数据源版本
- 进攻：SPY、EFA、EEM、AGG（原文 VOO/VEA/VWO/BND 用更早上市的 iShares/SPDR 同类代替，AGG 2003-09 起）；防守：LQD、IEF、SHY。价格同 r347。

## 4. 信号定义
- 月末 D：13612W = (12×r1 + 4×r3 + 2×r6 + 1×r12)/4，rt = p0/pt − 1，用月末复权价。b = 进攻池中 13612W ≤ 0 的个数。
- T=1、B=1：b ≥ 1 → 100% 持防守池 13612W 最高者（不看符号）；b = 0 → 100% 持进攻池 13612W 最高者。

## 7. 窗口与分割点
- 2006-12-01→2026-11-30（240 个月），split=168，留出段从 2020-12 起。

## 10. 试验账本
- 1 个版本，救援最多 1 个（r348b）。

## 14. 救援规则
- 若 killed：一次救援 r348b = G4、T=2、B=1：CF = (1/T)×floor(b×T/B)（b≥1 时 CF=100%），b=0 时进攻池前 2 名各 50%，其余不变。

## 15. 先验风险
- 全仓单资产切换，2018 年后频繁假信号（作者自己也承认）；beta 时高时低，alpha t 难到 3。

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
