# PRE_REGISTER batch1（2026-12-14 冻结，动手回测前）

gate_version v2026-12-09；n_eff=450（过渡期语义家族数近似）；win t≥3.69，3–3.69 暂定，2–3 候选，<2 killed；留出段 alpha>0 且 t≥1 且 Sharpe>0；10bps 硬门；FF alpha t<2 → factor_tilt。共用 common/gate.py evaluate(n_eff=450)，RF=Ken French，Sharpe rf=0，熊市段=SPY 回撤≥20% 合并。

## r339-stambaugh-yuan-mgmt / r340-stambaugh-yuan-perf（backlog 排队条目，本轮实测）
- 来源：Stambaugh & Yuan RFS 2017 误定价因子官方日频序列 M4d.csv（Wharton，1963-01-02→2016-12-30，2026-12-14 实拉 899,023 字节，首末行已核）。从 2 个复合因子里整批测 2 个，不挑。
- 亲戚：彼此互为亲戚；family=mispricing-factors。库内无其他 SY 条目。
- Universe/信号：官方 MGMT（管理类异象复合多空）/ PERF（绩效类）日收益序列本身，零成本多空，self_financing=True。非自建信号，缺陷先声明：数据停更 2016-12，留出段无 2020/2022 压力段；官方序列不可直接下单，真实借券/冲击未计。
- 频率/窗口：daily，2006-01-03→2016-12-30（约 11 年 ≥10 年下限，含 2008 熊市）；split int(0.8*n)。
- 成本：假设月度重构、双腿各 5bps → 10bp/月，日摊 0.0010/21；借券 0.5%/年日扣。10bps 档 20bp/月，20bps 档 40bp/月（仅标注）。turnover_per_year=24。交易腿数按月度重构 132 月×2 腿=264 ≥100。
- 回归：策略超额（零成本组合不扣 RF）= alpha + beta×(SPY−RF)，日频，OLS/NW 取小。FF5+Mom 日频二次验证。
- 救援规则：killed 后只许针对死因救一次；换因子定义即同批另一条（已整批），不单独救援则写明放弃理由。

## r344-epu-timing-spy（backlog，探索性探针，不计测试量）
- 来源：Baker-Bloom-Davis EPU 月度新闻指数（policyuncertainty.com，2026-12-14 实拉 xlsx，1900-01→2026-11）。
- 规则（方向预先定死，取风险溢价方向 Brogaard & Detzel/Helseth：高 EPU 预测高收益）：月末用滞后 1 个月的 EPU 与其过去 60 个月滚动中位数比较，高于中位数下月持 SPY，否则持现金（RF）。月频，2006-01→2026-11，split int(0.7*n)，单边 5bps、10bps 压力。
- 交易数预检：切换约 46 次 <100 → 按规则判 blocked，以下只跑探索性数字，不算合规、不计 8 条。
- 亲戚：r4-nfci-financial-conditions、r25-ism-pmi-rotation（宏观择时家族，信号源不同）。
