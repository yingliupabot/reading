---
id: r701-r753 batch2
batch: 2
date_frozen: 2026-12-20
gate_version: v2026-12-09
family: aqr-official-series
relatives: [r329-aqr-tsmom, r281-aqr-qmj-us, r282-aqr-qmj-global, r283-aqr-hml-devil-us, r291-aqr-vme-factors, r326-century-carry, r327-century-defensive, r328-century-multi-style, r592-aqr-momentum-index-large-cap]
frequency: monthly
window_start: 2006-01-01
split_ratio: 0.7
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

# PRE_REGISTER batch2 — AQR 官方序列分资产/长腿整批（2026-12-20 第十七轮，A 档深翻）

## 1. 来源
AQR 数据集页 xlsx 直链（2026-12-20 下载）：TSMOM Factors Monthly、HML Devil Factors Monthly、QMJ 10 Quality-Sorted Portfolios Monthly、Century of Factor Premia Monthly、VME Portfolios Monthly。A 档站点（测过 22 命中 4）按来源评分深翻数据集全表，只测库里没测过的分资产/分市场/长腿列，整批全测不挑列，trials=53 如实记。

## 2. 批次范围（53 条，r701 起顺序编号）
- TSMOM 分资产多空 4：CM/EQ/FI/FX（聚合 r329 已测 t2.10 死留出）。
- HML Devil 聚合多空 5：Global/Global Ex USA/Europe/North America/Pacific（USA r283 已测）。
- QMJ 最高质量十分位纯多头 2：US/Global（多空 r281/r282 死 10bps，长腿未测）。
- VME 高三分位纯多头 16：VAL3/MOM3 × US/UK/EU/JP/EQ/FX/FI/COM（多空因子 r291/r305-r310 全 killed，长腿未测；资产配置类数据止 2025-01）。
- Century 分资产多空 26：US/Intl 股票选择 value/momentum/defensive/multi-style 8 + 股票指数/固收/货币/商品 value/momentum/carry/defensive/multi-style（货币无 defensive）18（聚合 r326-r328 已测，数据止 2026-02）。

## 3. 数据与口径
官方月频序列。TSMOM/HML/Century 为零成本多空超额序列；QMJ P10/VME 三分位为纯多头超 T-bill 超额序列，总收益=超额+Ken French 月 RF。窗口 2006-01→各文件末行，月频 70/30 切分 int()。SPY 月收益 Yahoo adjclose 同期对齐。

## 4. 成本与现金口径
- 多空官方序列：rebate=0 统一口径（2026-12-15/16 用户批准），gate self_financing=False（策略侧扣 RF）；成本按每月双腿全换：月成本=2×单边bps + 借券 0.5%/12，换手 24/年（同 r281/r326/r329 先例）。
- 纯多头长腿：换手假设 4/年（同 r592 动量指数先例），月成本=(4/12)×单边bps；占用本金扣 RF，self_financing=False。现金口径 n/a（满仓长腿，序列已含 RF 还原）。
- 5bps 基准、10bps 硬门、20bps 标注。腿次：多空=2×月数，长腿=月数，均 >100。

## 5. 判定
gate.py evaluate(n_eff=450)，win t≥3.69，暂定 3.0–3.69，候选 2–3，killed <2/留出三项不过/10bps 档 killed。标签四条件，FF6 二次验证。缺陷预记：官方纸面序列非自建信号、真实换手/借券未知、长腿不可直接买（须 ETF/期货代理）、整批筛选 trials 大。
抢救：整批条目不单独抢救（换列即同批另一格，已整批全测），放弃理由统一记此。
