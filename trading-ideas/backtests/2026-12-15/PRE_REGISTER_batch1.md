# PRE_REGISTER batch1 — 2026-12-15 quant-100 未测行（第一批）+ AH-1/AH-2

门 v2026-12-09，gate.py evaluate(n_eff=450)，win t≥3.69，暂定 3.0–3.69，候选 2–3，t<2 killed；
留出段 alpha>0、t≥1.0、Sharpe>0 三项；10bps 硬门，20bps 只标注；基准同期 SPY；
月频切分前70/后30，日频80/20，int() 向下取整，分割点由窗口长度机械决定、跑前写死。
成本单边 5bps 基准（换手=Σ|Δw|，现金腿不计），空头借券 0.5%/年逐日扣。
窗口封顶 2006-01 起（信号需更长回望时用 2005 年数据算信号、收益从 2006 起或信号就绪起，取晚者）；
月频 ≥15 年、日频 ≥10 年、交易数（腿次变化计数）<100 判 blocked 探索性。
trials：quant-100 作者已试 100 行（SPEC.md 写死规则、自报 2008–2026），本批每条 trials 记 100；
AH-1/AH-2 为改编版 trials=1。只测写死默认设置，不挑网格。
数据：Yahoo chart API 日线 adjclose（OHLC 按 adj/close 同比缩放），VIX 用 ^VIX 收盘；
KF49 行业月度、KF 日度五因子、FOMC 预定日期 Fed 官网。RF Ken French，现金腿赚 RF。

规则（原文见 HUNT_catBD.md / _work/quant100_SPEC.md，universe 定义同 SPEC）：
- q050 VIX 防御/周期行业倾斜（周频）；q043 VIX 百分位三档（周频）；q045 vol regime SPY/TLT（周频）
- q087 QQQ 周区间突破（日频状态）；q069 TLT 月末 5 日窗；q061 SPY turn-of-month
- q040 行业长期反转 top3（月频）；q093 低波+行业动量（月频）；q099 GTAA Aggressive top3（月频）
- q030 ALL24 截面动量多空；q028 Sharpe 动量 top5；q024 EQ6 区域 top2；q029 债券轮动 top2；q046 低波行业 top3（均月频）
- q054 逆波动 MA9；q056 最小方差行业（月频连续权重，交易数按腿次变化计）
- q032 累计 RSI2 SPY；q035 三连跌 SPY；q038 VIX stretch SPY；q039 RSI2 多 ETF（日频状态）
- q063 skip-Monday SPY；q076 HYG 趋势/IEF；q081 SPY 52 周高邻近/IEF（日频）
- q004 SPY SMA200/TLT（周频）；q008 均线阶梯 SPY（周频）；q009 SMA200 多空 MA9（月频）；q010 TLT 趋势/SHY（月频）
- AH-1 Correlation Neglect 行业截面（KF49，M2 延续多空前/后10、下季 M1 反转、M3 空仓，月频）
- AH-2 FOMC 前 5 交易日持有 KF 五因子等权复合（日频，公告日不持有）
抢救：每条 killed 按死因抢救一次或写明放弃；抢救版另行预注册追加在本文件后。
