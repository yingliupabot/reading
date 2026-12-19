# PRE_REGISTER batch2（2026-12-19 冻结）

gate v2026-12-09，n_eff=450，win t≥3.69；月频 70/30、日频 80/20，int() 向下取整；
5bps 基准/10bps 硬门/20bps 标注；现金 CASH=max(0,1-多头和)，rebate=0，借券下限 0.5%/年；
腿次<100 判 blocked 探索性。窗口最早 2006。

## r614 Morgan Stanley MAP Trend（backlog 解锁，Annex A 全规格已抠）
- 来源：MS 424B2 Annex A（ProspectusRed61773Q5X3.pdf）。20 ETF + risk budget + cap 表原文：
  核心股 SPY/QQQ/IWM cap25 rb11，EFA/EEM cap5 rb2；其他股 USMV/IBB cap5 rb2、DVY cap3 rb1；
  核心债 TLT/IEF/HYG cap25 rb11，LQD/AGG cap5 rb2；其他债 TIP/EMB cap5 rb2、PFF cap3 rb1；
  另类 GLD/USO/VNQ/UUP cap10 rb4。未用敞口→2 年美债指数（代理 SHY）。
- 趋势信号：EMA 短/长 vs spot 价。股：短1/长200/spot=5 日前价；债：短5/长20/spot=1 日前价；
  另类：短5/长200/spot=5 日前价。spot>两均线=1，之间=0.5，之下=0。
  平滑：其他股 2 日、核心债 2 日、其他债 3 日信号均值（原文 smoothing period）。
- base 权重 ∝ risk_budget / 1 年波动率，归一化 100%（原文相关性调整公式未公开，此为近似、披露）；
  乘信号、截 cap；组合波动用 max(30,60 日) 估计缩放至 5% 目标，杠杆上限 125%，
  缩放后再截 cap，余量入 SHY；日调仓量上限 = cap/3（原文 trading limit）。
- 动态宇宙：ETF 满 260 交易日才入池（USMV 2011/EMB 2007/PFF 2007/UUP 2007），窗口 2007-03→2026-12 日频。
  指数本身 2017 建立、整窗对参数选择偏样本内，披露。服务费 0.85%/年不扣（测策略本体，披露）。

## r615 JPMorgan ETF Efficiente 5（改编版，明标非复现）
- 原版：12 ETF（SPY IWM EFA TLT LQD HYG EEM EMB GSG GLD IYR TIP）+现金，月调，
  过去 6 月收益最大化、波动≤5%、集中度限制（具体上限未公开）。
- 改编冻结：连续优化 max 6 月收益，约束：6 月日收益年化波动≤5%，每 ETF 0≤w≤25%，
  现金=1-Σw≥0。月末决策次月持有。EMB 2007-12/GSG 2006-07，窗口 2008-07→2026-11 月频约 18 年。
- 亲戚 r427/r428 CAA、r504 GS Momentum Builder（同为优化器配置，差在目标函数=纯收益最大化+硬波动约束）。

## r673 QuantConnect 效率比分组轮动（backlog 解锁）
- 来源 QC shared backtest 038ff1db 摘要原文：每日按 120 日收益/Σ|日收益| 排名（效率比），
  须 120 日收益>0；组1 {RSP,XLI,XLE,SMH} 至多 2、组2 {GLD,DBC,IEF} 至多 2、组3 {XLP,XLV} 1，
  每选中 +10% 目标；底仓 GLD10/SHY16/XLP8/XLV8/IEF10；总和>98% 等比缩至 98%（余现金）；
  每 21 交易日或目标集合变化时再平衡。次日执行（摘要 each morning，保守化披露）。
- DBC 2006-02 上市，窗口 2006-08→2026-12 日频。权重日内漂移以目标权重近似，披露。

## r436 格雷厄姆指数沪深300/国债ETF（backlog 解锁，数据口子已探通）
- 来源 Hans《金融》2026 吴紫璇：G=(1/PE-TTM)/10 年国债收益率，股票目标仓位 clip(G-1,0,1)，
  |目标-当前|>3% 才调仓（原文公式只印单边 >δ，按双边缓冲本意取绝对值，披露）。
- 数据：PE 乐咕月频（akshare stock_index_pe_lg 滚动市盈率，月末值次月生效、防前视）；
  10 年国债收益率东财日频（bond_zh_us_yield_em）；资产 Yahoo 复权 510300.SS/511010.SS。
  511010 2013-03 上市，窗口 2013-04→2026-12 日频约 13.7 年（日频≥10 过，含 2015/2018/2022 熊市；
  月频口径不够 15 年故按日频信号/日频评估，80/20）。
- SPY 基准按日历日对齐（美股收盘价 ffill 到 A 股交易日，披露时区错位）。
  腿次=调仓触发次数×2，<100 则 blocked 探索性。
- 亲戚 r15-fed-model（美股版股债利差）。
