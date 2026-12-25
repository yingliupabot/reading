---
id: [r19-commodity-carry, r944-boons-prado-basis-momentum, r945-commodity-skewness, r946-commodity-carry-momentum-double-sort, r947-carver-trend-carry-us-futures]
batch: 2
date_frozen: 2026-12-25（04:54 PT，跑之前；只看过价格数据的缺口、波动率、最大单日涨跌，没看过任何信号的收益）
gate_version: v2026-12-23
family: [commodity-term-structure（r19、r944、r946）, commodity-skewness（r945）, futures-trend-carry（r947）]
relatives: [r120-basis-momentum-asymmetry, r119-pmom-dox-position-momentum, r18-commodity-tsmom, r752-aqr-century-commodities-carry, r226-cross-asset-etf-skewness, r433-carver-ewmac-basket, r674-carver-skew-etf]
market: 期货
frequency: r947 日频，其余月频
fixed_names: false
window_start: 2006-01-01
window_end: 2024-03-28（数据到这天为止）
cost_bps: 每边 max(5, 真实收费)；换月另算
borrow_ann: 期货做空不借券，0
min_trades: 100
---
# 批2：期货（以前卡在数据上的）

**新数据**：robcarver17/pysystemtrade 公开仓库 data/futures（提交 bbf5cf8，2026-11-02），约 250 个期货的在手合约价、近（或远）一档合约价、下一档合约价和复权连续价，日线，到 2024-03-28。这解开了 r19-commodity-carry 的卡点。
**缺点先写明**：停在 2024-03，最近 2 年 9 个月看不到，交接清单第 2 项过不了，所以这批不管什么档，今天都不交卡。

## 共同口径
- 只用美国交易所的合约，不用外汇和加密币期货（第零层）。
- 日收益 = 复权连续价的变化 ÷ 前一天在手合约价；保证金照拿国库券利息：组合日收益 = 国库券 + Σ 权重 × 日收益 − 成本。做空不收借券费。
- 收盘定仓、次日收盘成交（没有开盘价）。按 SPY 交易日对齐，缺的用前值。
- 成本：每边 max(5 个基点, 真实收费)，真实收费 = 仓库 spreadcosts.csv 的滑点 ÷ 价格 + instrumentconfig.csv 的佣金。每次换月另扣两边真实收费。另报只按真实收费的 t，不影响档。两倍成本 = 全部加倍。
- 对照「拿着不动」= 同样的合约每天等权做多加国库券；「拿得最多的」= 平均仓位绝对值最大的那个合约做多加国库券。
- 用 `site_tier()`。月频策略在每月最后一个 SPY 交易日收盘后定仓。
- 近、远两档：rollconfig 的 CarryOffset 为 −1 的，近 = CARRY、远 = PRICE；为 +1 的，近 = PRICE、远 = CARRY。换期收益 R = ln(近 ÷ 远) ÷ 两张合约到期月差（年）。

## r19-commodity-carry（Fuertes, Miffre & Rallis 2010 的 TS1）
- 26 个商品：玉米、小麦、堪萨斯小麦、大豆、豆粕、豆油、燕麦、稻米、棉花、白糖、咖啡、可可、橙汁、活牛、瘦猪、育肥牛、黄金、白银、铜、铂、钯、原油、取暖油、汽油、天然气、牛奶（木材只有 2022 年以后的数据，第一次读数据就报错，出任何结果之前去掉，下面各条同）。原文 37 个里伦敦金属、停掉的合约没有，照缺。玉米、小麦、大豆、原油、天然气用滚近月的那条序列（CORN_mini、WHEAT_mini、SOYBEAN_mini、CRUDE_W_micro、GAS_US_mini），收费按标准合约算。
- 月末按 R 排序，做多最高 20%、做空最低 20%，腿内等权，每腿名义 100%，拿一个月。发表 2010-10-31（JBF 34 卷 10 期）。
## r944 basis-momentum（Boons & Prado 2019）
- 21 个里有数据的：CL RB HO KC RR JO CC BO SM S C O W CT GC SI HG FC LC LH。信号 = 近档过去 252 天累计收益 − 远档过去 252 天累计收益（只用两档都有价的日子）。做多最高 4 个、做空最低 4 个，每腿 100%，月调。发表按 2015-12-31（致谢里最早是 2015 年奥斯陆的会，没有准日子）。
- 和原文不同：原文第一、第二近月；这里用仓库的两档，偏远一点。
## r945 商品偏度（Fernandez-Perez, Frijns, Fuertes & Miffre 2018）
- 上面 26 个去掉堪萨斯小麦、牛奶（原文没有；原文的电力、猪腩没数据）。月末算过去 252 个日对数收益的偏度，做多最低 20%、做空最高 20%，每腿 100%。发表按 2015-12-31（SSRN 2671165，准日子没查到，按编号约 2015 年秋）。
## r946 双排序（同 r19 来源的 TS1-Mom1-1，原文最好的一条，挑自 6 种组合）
- r19 的 26 个，月末按 R 分三组；高组里再按过去 1 个月（21 天）收益对半，做多赢家；低组里做空输家。每腿 100%。发表 2010-10-31。
## r947 Carver 趋势 + carry（Systematic Trading 2015，仓库 futures_chapter15 的参数）
- 预测值：EWMAC 16/64、32/128、64/256（系数 3.75、2.65、1.87）和 carry（90 天平滑，系数 30），权重 0.21/0.08/0.21/0.50，乘 1.31，封顶 ±20。波动率 = 35 天指数加权日价差标准差。
- 仓位 = 组内权重 × 分散乘数 2.5 × 预测/10 × 20% ÷ 年化波动率；偏离不到平均仓位的 10% 不动。
- 标的是我们定的：美国交易所、非外汇、非加密币、年波动 2% 以上（书里说别碰波动太低的）、有 carry。5 组各 20%，组内等权：股指波动（SP500、NASDAQ、DOW、VIX），国债（US5、US10、US20），金属（GOLD、SILVER、COPPER、PLAT、PALLAD），能源（CRUDE_W、HEATOIL、GASOILINE、GAS_US），农产品（CORN、WHEAT、REDWHEAT、SOYBEAN、SOYMEAL、SOYOIL、COTTON2、SUGAR11、COFFEE、COCOA、LIVECOW、LEANHOG、FEEDCOW）。
- 书里的例子是 6 个合约，含欧洲和外汇的，不在范围里，所以换了标的：**ours=True，发表日 2026-12-25**，全段 t 要 3，最高「等数据」。2015-12-31 以后的 t 另报，不影响档。
## 抢救
- 不设。C 直接写死因。
- 数据缺口（跑出结果之前补的）：燕麦、棉花、活牛、玉米各有一段 2 到 11 天的缺价，用前值补，缺口后第一天吃下整段涨跌。
