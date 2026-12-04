# PRE_REGISTER — r74 Crypto Fear & Greed 情绪择时（BTC）

日期：2026-12-04。动手前定死，事后不改。

## 来源
- 数据：alternative.me Crypto Fear & Greed Index API（免费、无需 key），
  https://api.alternative.me/fng/?limit=0&format=json
  （猎手 2026-12-04 已验证：3225 行，2018-02-01→2026-12-04；文件在 probes/fng.json）。
- BTC 日线：Binance 现货日 K 线（api.binance.com 公共接口，无需 key；与 F&G 同源）。

## 规则
- 每日评估 F&G 指数：<50 → 持有 BTC；≥50 → 持有现金（现金收益计 0；SHY 代理的票息忽略，
  与库里其他现金腿口径一致，偏保守）。
- 执行：信号日（F&G 值发布日）收盘后定仓，次日收盘执行（防前视；alternative.me 每日约 00:00 UTC 更新一次，
  次日收盘执行比实际可交易时点更保守）。
- 成本：每次切换单边 5bps。
- 窗口：2018-02-01 → 2026-12-04，全历史（含 2022 熊市，crypto 规则）。
- 80/20 分割：按日数切前 80% 筛选段 + 后 20% 留出段（计数定死，不手挑）。
- 交易数口径（定死）：交易 = round trip（一次 BTC→现金→BTC 循环），约 107 次（切换约 215 次）；
  与 r58/r72 口径一致。门：round trip ≥100。结果里并报切换次数。
- 基准：同期 SPY buy-and-hold（日收益同口径 rf=0 重算）；另报告 BTC buy-hold 作参照（不作过关依据）。
- 熊市段：SPY 收盘低于自 2006 年起前高 −20% 的交易日，合并计算，日收益 √252（lib.bear_mask；
  SPY 日线用 r69 已下载的 Yahoo 数据）。

## 过关判定
- 筛选段与留出段策略 Sharpe 均 ≥ max(0.6, 同期 SPY Sharpe + 0.5)；
- 熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe；
- round trip ≥100。三者全过才算合规，否则 killed。

## 已知风险（写进 notes）
- F&G 约一半输入是价格动量/波动率，本质上接近“跌后买、涨后卖”的均值回归，与已杀 r25-crypto-rev24h
  同族不同频段。
- 极端版（<20 买、>75 卖）实测全历史仅 8 个 round trips <100，已拒；被迫用 50 阈值——50 是中点、
  非拟合参数，但仍须做 ±10 阈值稳健性（40/60）并报告（稳健性只作诊断，不作过关依据）。
- F&G 的回填/修正历史：alternative.me 的历史值是当日发布值还是事后修正值未核实；本条按发布值处理，
  若事后修正存在则信号有轻微前视，结论偏乐观，须在 notes 里披露。

## 抢救预案（只在主规格死后、按死因选其一）
- 若死因是“阈值 50 太粗”：40/60 稳健性结果若显示某阈值明显更优，不得事后改阈值立项（那是拟合）；
  只记一笔。
- 若三段门全败且缺口 >0.3：放弃，不硬救。

## 亲戚
- r25-crypto-rev24h（killed）：24h 反转，日内频段；本条多周 regime 切换。
- r24-crypto-mom14（killed）：14 日截面动量；本条是情绪 regime。
- p11-btc-mvrv（published/inconclusive）：链上估值择时；本条是情绪指数。
