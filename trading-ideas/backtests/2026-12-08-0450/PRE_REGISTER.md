# PRE_REGISTER — 2026-12-08 第二轮（claude，太平洋时间 04:50 起）

本文件在跑任何回测之前写定。门按仓库根目录 AGENT.md「合规门」（2026-12-08 版）：共用 `../common/gate.py`，
全窗口扣成本收益与同期 SPY 都减国库券利率后回归，t = min(OLS, Newey-West)；t ≥ 3 且留出段 alpha > 0 = win；
2 ≤ t < 3 且留出段 alpha > 0 = 候选；t < 2 或留出段 alpha ≤ 0 = killed。标签按 gate.py。

## 共同设定（四条都一样）
- 来源：GitHub Essa-Shakeel/quant-100（SPEC.md 规则，2026-12-08 实读；muse 今天的 r104 也出自这个仓库的 059 行，库内亲戚）。
  每条另写原始出处。quant-100 自己的 RESULTS 只作对照，不作判定依据。
- 数据：Johnbrick123/sp500-data release 的 prices.parquet，`adj_close`（复权收盘价）。只用 SPY、IEF、EFA、TLT。
- 国库券利率：Ken French 官网云端连不上。用 GitHub 上的副本拼接：2021-11-30 及以前 = Ken French 日度 RF
  （fernando-duarte/ERP 仓库的 F-F_Research_Data_Factors_daily.CSV，Git LFS），之后 = FRED DTB3 年化贴现率 / 252
  （eitank123/InverterModel 仓库的 DTB3.csv；另三个副本逐日一致）。2006–2021 年逐年对比，DTB3/252 与 Ken French RF
  年度差在 0.2 个百分点以内。写成 Ken French 文件格式后交给 gate.load_rf_daily / rf_for_periods。
- 执行：收盘 t 定仓，吃 t→t+1 收盘收益；仓位在两次调仓之间保持目标权重不变（同 quant-100 引擎，不计漂移再平衡成本）。
  未投资的部分按当日国库券利率计息（占用本金，gate 里 self_financing=False）。
- 成本：单边 5bps × Σ|Δ目标权重|，在调仓当日扣。
- Sharpe 口径 rf=0。基准：同期 SPY buy-and-hold（SPY 复权收盘价日收益）。
- 熊市段：SPY 复权收盘价低于自 2006-01-03 起的历史最高点 80% 的日子（月频条目：月末那天处于这种状态的月份）。
- 交易数：调仓日中目标权重确有变化的次数；< 100 判 blocked。

## r108 — 波动率管理 SPY（Moreira & Muir 2017）
- 原始出处：Moreira & Muir 2017, "Volatility-Managed Portfolios", Journal of Finance, https://doi.org/10.1111/jofi.12513 ；quant-100 041 行。
- 规则（quant-100 041）：每月最后一个交易日收盘，SPY 权重 = min(1, 0.12 / vol21)，vol21 = 过去 21 个交易日 SPY 日收益标准差 × √252；其余持现金（国库券）。
- 与原文差别：原文按上月方差倒数缩放、允许加杠杆；这里按波动率倒数、封顶 1 倍（quant-100 版本），写进 notes。
- 频率：月频收益（periods_per_year = 12）。窗口：收益月 2007-01 → 2026-11（239 个月，19 年 11 个月；含 2008、2020、2022 熊市）。
  分割：split_index = int(0.8 × 239) = 191（留出段从第 192 个月 2022-12 开始）。

## r109 — 下行波动率管理 SPY（Qiao, Yan & Deng 2020）
- 原始出处：Qiao, Yan & Deng 2020, "Downside Volatility-Managed Portfolios", Journal of Portfolio Management 46(7)；quant-100 044 行。
- 规则：每月最后一个交易日收盘，dv = sqrt(mean(min(r,0)²，过去 21 个交易日) × 252)，r 为 SPY 日收益；SPY 权重 = min(1, 0.08 / dv)；其余持现金。
- 频率、窗口、分割同 r108。亲戚：r108（同家族，只换波动率口径）。

## r110 — 波动率目标 60/40（Harvey et al. 2018）
- 原始出处：Harvey, Hoyle, Korgaonkar, Rattray, Sargaison & Van Hemert 2018, "The Impact of Volatility Targeting", Journal of Portfolio Management, https://doi.org/10.3905/jpm.2018.45.1.014 ；quant-100 048 行。
- 规则：每日计算 base = 60% SPY + 40% IEF（固定权重日收益）；pv = base 过去 60 个交易日日收益标准差 × √252；scale = min(1, 0.08 / pv)；
  只有当 |scale − 当前持有 scale| > 0.10 时才调仓到 scale × base；其余持现金。首个交易日按当时 scale 建仓。
- 频率：日频收益（periods_per_year = 252）。窗口：2007-01-03 → 2026-11-30。分割：split_index = int(0.8 × N)。

## r111 — 加速双动量（EngineeredPortfolio 2018）
- 原始出处：EngineeredPortfolio.com 2018-05-02 "Accelerating Dual Momentum Investing", https://engineeredportfolio.com/2018/05/02/accelerating-dual-momentum-investing/ ；quant-100 025 行（国际小盘换成 EFA）。
- 规则：每月最后一个交易日收盘，score = ret21 + ret63 + ret126（SPY、EFA 各算）；持有 score 较高者 100%，前提是它的 score > 0；否则 100% TLT。
- 亲戚：p2-dual-momentum-gem（Antonacci GEM，12 个月回看、空仓持债），本条换成 1/3/6 月加总回看并用 TLT 做防守。
- 频率、窗口、分割同 r108。

## 抢救规则（预先写定）
- 每条 killed 按死因只抢救一次：死在 t 值不够（< 2）且留出段 alpha > 0 → 不抢救参数（避免调参凑数），只在 notes 写诊断；
  死在留出段 alpha ≤ 0 → 不抢救（结构性失效）。如有抢救另写新条目、另追加预注册。

---
## 第二批（第一批跑完后、跑这三条之前追加）
第一批结果：r108、r109 killed；r110 交易数 97 < 100 blocked；r111 调仓次数 63 < 100 blocked（按上面写死的口径，
不事后改口径；库里 r6/r8 按"腿"计数的旧口径下 r111 约 125 腿，只在 notes 里并列说明）。
共同设定同上；新增：VIX 用 FRED VIXCLS 的 GitHub 副本（Sir-Teo/explainer-videos 仓库 explainer/economics/data/fred_VIXCLS.csv，
1990-01-02 → 2026-11-18），缺值和文件末尾之后的日子用前一个值补，补了几天写进 results。
周频条目：每个日历周最后一个交易日收盘定仓，收益按周聚合（periods_per_year = 52）；周的期末日期取该周最后一个交易日。
窗口：2007-01-01 → 2026-11-30。分割 int(0.8 × N)。

## r112 — VIX 对已实现波动率择时 SPY（方差风险溢价，Bollerslev, Tauchen & Zhou 2009；quant-100 042）
- 原始出处：Bollerslev, Tauchen & Zhou 2009, "Expected Stock Returns and Variance Risk Premia", Review of Financial Studies, https://doi.org/10.1093/rfs/hhp008 （择时规则是实践者版本）。
- 规则：每日收盘，VIX > 100 × SPY vol21 时持 100% SPY，否则现金。日频收益。

## r113 — VIX 区制防御/周期行业切换（quant-100 050，实践者规则，无原始论文）
- 规则：每周最后一个交易日收盘，VIX > 过去 252 个交易日 VIX 中位数（含当日）→ XLP、XLU、XLV 各 1/3；否则 XLK、XLY、XLI 各 1/3。周频收益。
- 亲戚：r19-minvar、r96（低波），r8-vix-tier（VIX 分档降仓 SPY）——本条不降仓、始终满仓行业。

## r114 — 已实现波动率区制 SPY/TLT 切换（quant-100 045，实践者规则）
- 规则：每周最后一个交易日收盘，SPY vol20 < SPY vol120 → 100% SPY，否则 100% TLT。周频收益。
- 亲戚：r6/r8 股债相对动量（按动量切换 SPY/TLT），本条按波动率区制切换。

---
## 第三批（第二批跑完后、跑这三条之前追加）
第二批结果：r112、r113、r114 都 killed（全窗口 t 分别 1.46、1.63、1.76）。按上面抢救规则：r112 留出段 alpha 为负，不抢救；
r113、r114 t < 2 但留出段 alpha 为正，不调参抢救，只写诊断。
云端没有 DBC（商品 ETF）价格数据；本批两条原规则含 DBC，做如下事前替换，notes 明写是改编版，不算原文复现。
共同设定同上，月频，窗口 2007-01 → 2026-11（239 个月），split 191。

## r111b — 加速双动量周频版（r111 的一次抢救）
- 死因：r111 调仓次数 63 < 100（按本轮口径 blocked），t 2.07、留出段 alpha 为正。
- 抢救：只把评估频率从月末改成每周最后一个交易日（score、选择、TLT 防守完全不变），针对交易次数不足这个死因；周频收益进 gate（periods_per_year = 52），窗口 2007-01-01 → 2026-11-30。
- 前例：r8-spy-tlt-relmom-3m 对 r6 的交易数不足做过同类抢救。

## r115 — 灵活资产配置 FAA（Keller & van Putten 2012；quant-100 060）商品腿换 GLD 版
- 原始出处：Keller & van Putten 2012, "Generalized Momentum and Flexible Asset Allocation (FAA): An Heuristic Approach", SSRN, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2193735 。
- 规则（quant-100 060，DBC → GLD）：月末，宇宙 SPY EFA EEM SHY IEF GLD VNQ。按 ret84 降序、vol84 升序、与其余六只的 84 日平均相关系数升序各排名（1 = 最好）；
  score = 1.0 × 动量名次 + 0.5 × 波动名次 + 0.5 × 相关名次；取 score 最小的 3 只各 1/3；其中 ret84 ≤ 0 的那一份改持现金。名次并列按平均名次。
- 亲戚：r104 AAA（同来源仓库、动量 + 风险加权），r20-vaa-g12、r18-daa、r16-paa（Keller 家族，规则不同）。

## r116 — 风险平价 + 趋势（Clare, Seaton, Smith & Thomas 2016；quant-100 095）去掉 DBC 的 8 资产版
- 原始出处：Clare, Seaton, Smith & Thomas 2016, "The Trend Is Our Friend: Risk Parity, Momentum and Trend Following in Global Asset Allocation", Journal of Behavioral and Experimental Finance, https://doi.org/10.1016/j.jbef.2016.01.002 。
- 规则（quant-100 095，MA9 去掉 DBC）：月末，宇宙 SPY EFA EEM TLT IEF LQD GLD VNQ；w_i = (1/vol60_i) / Σ(1/vol60)；只有收盘价 > SMA200 的资产保留 w_i，否则那一份持现金。
- 亲戚：r7-invvol-unlevered（无杠杆逆波动率，killed）、r8-invvol-tilt（逆波 + 股票趋势 tilt）——本条是逐资产 200 日趋势门。

---
## 第四批（第三批跑完后、跑这两条之前追加）
第三批结果：r111b killed（t 0.91，留出段 alpha −3.58%/年，周频来回切换更差）；r115 killed（t 2.03 但留出段 alpha −0.60%/年）；
r116 killed（t 2.21 但留出段 alpha −2.39%/年）。三条都死在留出段或 t，按规则不再抢救。
quant-100 的 093（低波行业动量）查重命中 r96 同一来源，不测。
共同设定同上，周频（每周最后一个交易日收盘定仓，periods_per_year = 52）。

## r117 — HYG/IEF 信用比值风险开关（quant-100 070，实践者规则；理据 Gilchrist & Zakrajšek 2012）
- 出处：Gilchrist & Zakrajšek 2012, "Credit Spreads and Business Cycle Fluctuations", American Economic Review, https://www.aeaweb.org/articles?id=10.1257/aer.102.4.1692 （规则本身是实践者版本）。
- 规则：q = HYG / IEF（复权收盘价）；q > q 的 120 日均线 → 100% SPY，否则 100% IEF。
- 窗口：HYG 2007-04-11 才有数据，SMA120 要 120 天，第一次定仓 2007-09 底；收益周从 2007-10-01 → 2026-11-30（约 19 年 2 个月，含 2008、2020、2022 熊市）。
- 亲戚：p8-credit-spread（HYG/LQD 轮动，blocked）、r2-credit-etf-momentum（信用债动量），本条用信用比值趋势切换股债。

## r118 — XLY/XLP 周期/防御比值开关（quant-100 074，实践者规则）
- 规则：q = XLY / XLP；q > q 的 120 日均线 → 100% SPY，否则 100% XLP。窗口 2007-01-01 → 2026-11-30。
- 亲戚：r5-gasoline-discretionary（按汽油价格轮动可选/必选消费），本条用两者比值趋势切换 SPY/XLP。
