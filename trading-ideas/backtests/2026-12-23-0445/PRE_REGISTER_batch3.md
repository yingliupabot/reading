```yaml
---
ids: [r880-sp500-negative-beta-component, r880b-sp500-negative-beta-component-63d]
batch: 3
date_frozen: 2026-12-23
gate_version: v2026-12-09
family: [sp500-beta-decomposition-negative-covariance]
relatives: [r878-sp500-realized-semibeta-mix, r101-sp500-downside-beta, r183-sp500-betting-against-beta, r438-sp500-leverage-effect-upside-corr]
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

冻结时间：2026-12-23 太平洋时间 04:52（写在本批任何回测之前）。本批只引用来源，不引用 batch 1/2 结果来定参数（family 里写 r878 只是点名亲戚）。

## 1. 来源
- Doshi & Jacobs, "A Cross-Sectional Decomposition of Firms' Market Betas"（工作稿 2026-03-04，bauer.uh.edu/hdoshi/docs/ssrn-5279556.pdf，2026-12-23 读到）。β_i 按与每只其他股票的协方差符号拆：β⁻_i = Σ_j min(cov(R_i, w_j R_j), 0)/σ²_m，β⁺ 同理取 max，β = β⁻ + β⁺。月末用当月日超额收益估计，β⁻ 十分位，高 β⁻（最不负）多、低 β⁻ 空，持有一个月。CRSP 1962–2023 价 >$5：市值加权 43bp/月（t 2.51）、等权 68bp/月（t 4.45）；按市值分组时最大市值组只有 9bp（t 0.80，不显著）。β 和 β⁺ 都不定价。

## 2. 亲戚 / 家族与差别
- 家族 sp500-beta-decomposition-negative-covariance（库里没有，negative beta / beta decomposition 检索 0 命中）。亲戚 r878 semibeta（按与市场同号/异号拆，不是按个股两两协方差拆）、r101 下行 beta、r183 BAB、r438 同一作者组的杠杆效应因子（不同信号）。

## 3. Universe 与数据源版本
- 时点 S&P 500 成分（Johnbrick123/sp500-data，2026-12-23 下载）。没有市值，所以 w_j = 1/N（市场 = 当期成分等权组合，σ²_m 用同一窗口内这个等权组合的日收益方差）。日收益不减 RF（窗口内 RF 近似常数，对协方差无影响）。

## 4. 信号定义（每月最后一个交易日收盘）
- r880：当月日收益（上月末之后到本月末，有效日 ≥15，只用窗口内收益齐全的成分，缺日的股票剔除）算样本协方差矩阵 Σ（N×N），w = 1/N，σ²_m = wᵀΣw，β⁻_i = Σ_j min(Σ_ij w_j, 0)/σ²_m（j 含 i 自身，自身项恒为正，不进 β⁻）。β⁻ 最高 1/10 多、最低 1/10 空，等权，持有到下个月末。
- r880b（预注册变体，降噪）：窗口改为过去 63 个交易日（缺日 >5 的股票剔除、其余缺失按 0 填），其余同 r880。

## 5. 执行 / 成本 / 现金口径
- 零成本多空 self_financing，GC 0.5%/年借券费，做空回款不计息；成本单边 5bps × 换手，10bps 压力硬门，20bps 只标注。持有期买入持有漂移，退市收益记 0（xs_engine）。

## 6–9. 频率、窗口、阈值、回归
- 月度 70/30，int；gate.py evaluate(n_eff=450)，win t≥3.69。另报 β⁺ 和 β 本身的十分位多空毛版作诊断（不算试验）。

## 10. 试验账本
- 2 个版本跑前定下。救援规则：毛版 t ≥ 1.5 才按死因救一次。

## 11. 先验风险
- 原文自己显示最大市值组不显著（t 0.80），S&P 500 全是大盘股，很可能不过。
