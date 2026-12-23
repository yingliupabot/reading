```yaml
---
ids: [r881-spy-average-correlation-timing, r881b-spy-correlation-minus-variance-timing, r881c-spy-average-correlation-binary]
batch: 4
date_frozen: 2026-12-23
gate_version: v2026-12-09
family: [spy-average-correlation-timing]
relatives: [r773-sector-correlation-acceleration, r228-sector-dispersion-timing, r80-skew-dispersion-timing, r108-spy-volatility-managed]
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

冻结时间：2026-12-23 太平洋时间 04:55（写在本批任何回测之前，本批不引用 batch 1–3 结果）。

## 1. 来源
- Pollet & Wilson (2010, JFE 96(3):364–380) "Average correlation and stock market returns"（摘要经 IDEAS/RePEc 2026-12-23 读到）：股票两两日收益平均相关性正向预测下一季度市场超额收益；控制平均相关后，个股平均方差的变化与未来超额收益负相关。原文是回归预测，没有给交易规则，这里的仓位映射是跑前自定的。

## 2. 亲戚 / 家族与差别
- 家族 spy-average-correlation-timing（库里没有，average correlation / Pollet 检索 0 命中）。亲戚：r773 板块相关性加速（20/60 日相关比上升时空仓，方向相反，是风险规避逻辑）；r228 行业离散度择时；r80 偏度离散度择时；r108 波动率管理 SPY。差别：用个股层面的平均两两相关水平，高相关时加仓（风险溢价逻辑）。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分日收益（Johnbrick123/sp500-data，2026-12-23 下载），过去 63 个交易日收益齐全的当期成分；交易标的 SPY，现金按日 RF（make_rf.py 的 Ken French + DTB3 拼接）。

## 4. 信号定义（每月最后一个交易日收盘算，下一交易日起生效到下个月末）
- AC_t = 过去 63 个交易日当期成分日收益相关矩阵非对角元素的等权平均；AV_t = 同窗口个股日收益方差的等权平均。
- z(X)_t = (X_t − 过去 120 个月末 X 的均值)/标准差（不含当月；至少 60 个月，不够则 z=0）。
- r881：w = clip(1 + 0.5·z(AC), 0.5, 1.5)，SPY 仓位 w，其余 1−w 放现金（w>1 时按 RF 借入）。
- r881b（预注册变体，原文两个方向一起用）：w = clip(1 + 0.25·(z(AC) − z(AV)), 0.5, 1.5)。
- r881c（预注册变体，二元版）：AC_t ≥ 过去 120 个月 AC 中位数 → 100% SPY，否则 50% SPY + 50% 现金。若调仓有变化的次数 <100，按规则判 blocked，只报探索性数字。

## 5. 执行 / 成本 / 现金口径
- 占用本金的择时策略：策略侧扣 RF；成本单边 5bps × |Δw|，10bps 压力硬门。日内仓位漂移不再平衡（月内按月初 w 固定比例近似，每日按 w 计收益，等价于每日再平衡，换手只计月末调整，偏乐观一点、在 notes 写明）。

## 6–9. 频率、窗口、阈值、回归
- 月度 70/30，int；gate.py evaluate(n_eff=450)，win t≥3.69。

## 10. 试验账本
- 3 个版本跑前定下。缩放系数 0.5/0.25 和上下限 0.5/1.5 是跑前拍的，不调。救援规则：毛版 t ≥ 1.5 才救一次。

## 11. 先验风险
- 原文是 1963–2006 季度回归，样本外（2007 起）文献多报预测力减弱；平均相关在危机中飙升（2008、2020），高相关加仓等于危机中加仓，回撤可能很深。
