# PRE_REGISTER batch6（2026-12-14 冻结，A 猎手宏观/Goyal-Welch 开关批，动手前）

gate v2026-12-09，n_eff=450。月频二值开关：信号滞后 1 个月，持 SPY 或现金（RF）/IEF 按各条；成本单边 5bps×切换（10/20bps 同式）。交易数=切换次数，<100 判 blocked 只报探索性数字（不计测试量）。窗口 2006-01 起至数据末（各条 results 写明），月频 ≥15 年。修订前视缺陷逐条明标（现版 vintage）。

- r402 EBP：上月 EBP≤0 持 SPY 否则现金（Fed ebp_csv）。
- r403 Cochrane-Piazzesi：CP 原文权重 + GSW SVENY01–05 构造远期，上月末 CP>0 持 IEF 否则现金。IEF 月收益 Yahoo 复权。
- r404 HKM 中介资本：ICR 3 月变化>0 持 SPY 否则现金，数据止 2025-05。
- r405 ADS：月末 ADS>0 持 SPY 否则现金（most-current vintage，明标修订前视）。
- r406–r418 Goyal-Welch 13 变量：expanding 中位数（1871 起预样本）门，方向按 HUNT_catA.md A6 预注册表整批全测，2006-01→2025-12，csp 缺失不测。
- ACM 期限溢价、GPR：xls BIFF 本机无 xlrd 未解析，记 backlog（r419/r420）不猜。CH-3 直连源未抽出记 backlog。A7 波动管理动量公式未核对记 backlog。
救援：开关类改阈值即调参，killed/blocked 不单独救援，写明理由。
