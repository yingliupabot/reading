# 点子挖掘日报 — 预注册 2026-11-06 03:43 PST 轮次

## 0. 通用口径（动手前定死，不许事后改）
- 成本：单边 5bps，按交易名义。
- Sharpe：rf=0，平均收益/标准差 × √年化频率。
- 比较基准一律同期 SPY buy-and-hold（同频率、同窗口、同分段重算）。
- 有效门 = max(0.6, 同期 SPY Sharpe + 0.5)；相对门与绝对门同时算。
- 分段：窗口先切前 80%（筛选段）+ 后 20%（留出段），分割点按观测数定死（见各条）；两段都过两门才算合规。全窗口数字只报告、不作过关依据。
- 熊市段：窗口内 SPY 自高点回撤 ≥20% 的交易日合并计算，策略日收益 vs SPY 日收益 Sharpe（频率 252）；熊市段 Sharpe 不低于同期 SPY 熊市段 Sharpe。
- 腿数口径（沿用 r8-tom / r9 惯例）：每笔买/卖交易 = 1 腿；两资产满仓切换 = 2 腿；初始建仓按实际开仓腿数计。腿数 <100 → blocked，不硬测。
- 筛选段/留出段 Sharpe 按策略原生频率算（月频=12，周频=52，日频=252）；熊市段一律日收益（252）。
- 数据：Yahoo 复权价（Adj Close；分红再投）；FRED 公开序列见各条。
- 窗口封顶（2026-11-06 用户定）：最早从 2006 年开始，不再拉到 1993；daily bar 10–20 年；monthly 15–20 年；crypto 全历史不变（本轮无 crypto 条目）。

## 1. Pull-check 与 Backlog 复探（本轮）
- Live catalog（raw 直读 2026-11-06 11:43 UTC）：133 条，killed 115 / published 12 / backlog 6；尾部即 r10 七条（2026-11-05），无第三方新提交，无覆盖风险。lyra-killed.json 21 条（之前日志记 19 条，现为 21 条，含 supertrend-3d 等）。
- Backlog 6 条全部仍 blocked，不硬测：
  - p8-credit-spread：本轮实测 FRED BAMLH0A0HYM2 仍只回 2023-11-06→2026-11-04 共 795 行（3 年滚动窗口），仍需用户 FRED key。
  - r3-attention-reversal：本机仍无 pytrends 环境（ModuleNotFoundError），仍 blocked。
  - r5-short-interest-crosssection / r5-mortgage-homebuilder-rotation / r5-pead-microcap / r6-spy-tlt-relmom：结构性/历史定数，1 天内不可能改变，仍 blocked。
- 抢救清单（11-02 用户定分法）：11-03 轮次已全部有结论，11-04/11-05 各线经主测+一次抢救后关闭；抢救清单已穷尽，本轮不再重复抢救已关闭的线；新 killed 按失败原因各抢救一次（见 §4）。
- 待用户定夺仍不动：Supertrend 3D 参数曲面 vs PutWrite 事件窗口二选一；lyra 19→21 条是否纳入重筛。注：catalog 中 supertrend-3d 与 putwrite-event-windows 均已有 killed 条目，二选一指的是新变体的测试方向，未经用户点头本轮不测。

## 2. 主测 5 条（全部新点子，查重：catalog 全文 + lyra 21 条均无对应条目）

### 01 r11-fx-mom-12m — G10 外汇动量，12-1m 形成期（long top3 / short bottom3，月调）
- 来源：Asness, Moskowitz & Pedersen (2013), "Value and Momentum Everywhere", J. Finance 68(3)（FX 动量用 12-1m 形成期，Sharpe 约 0.5–0.8）；Menkhoff et al. (2012) 货币动量。
- 规则：每月末，按过去 12-1 个月总收益（即期变动 + 利差计提，跳过最近 1 个月）排序 9 个 G10 货币（EUR/JPY/GBP/CHF/CAD/AUD/NZD/SEK/NOK）；做多最高 3 只、做空最低 3 只，等权，持 1 个月。月收益 = 即期变动（USD 计价）+ (r_f − r_us)/12 计提。排序用上月末已知数据，无 lookahead（利率为上月末 3M 同业拆息，与 r10-carry 同口径）。
- 数据：FRED DEX* 即期（日度，取月末）+ IR3TIB01* 3M 利率（月度，forward-fill 上限 2 个月，沿用 11-05 做法）。
- 窗口：2006-01→2026-10（250 个月，月频 ≥15 年；封顶 2006）。含 2008/2020/2022 熊市。
- 频率：月收益（12）。分割点：按月数切，前 80% = 200 个月（筛选段 2006-01→2022-08），后 20% = 50 个月（留出段 2022-09→2026-10）。
- 腿数：月调实际开平仓腿数（与 r10-carry 同口径），预期 >1000。
- 与已杀亲戚的区别：r2-fx-momentum 测的是 1 个月形成期（Sharpe -0.196，死因"G10 1 个月尺度无截面 continuation，赢家腿反跑输输家腿"）；本条是 12-1m 形成期（Asness et al. 的标准口径），形成期不同、信号不同。r10-fx-carry 是按利差排序（与动量收益相关 -0.082，正交）。
- 预期死因候选：r2 已证 1m 形成期无信号；12m 形成期在 G10 也可能同样无 continuation；2020-03 动量崩盘拖累熊市段。

### 02 r11-fx-carry-mom — G10 carry + 12m 动量 50/50 组合（月调）
- 来源：Lustig et al. (2011) carry + Asness et al. (2013) momentum；两者月收益近似正交（r2 notes 相关 -0.082），组合是分散化检验，不是单信号复测。
- 规则：每月收益 = 0.5 × r10-carry 月收益 + 0.5 × r11-fx-mom-12m 月收益（两腿均按各自预注册规则独立算，成本各按一半名义计）；腿数 = 两腿腿数之和。
- 窗口/频率/分割点：与 01 相同（2006-01→2026-10；筛选 2006-01→2022-08，留出 2022-09→2026-10）。
- 与已杀亲戚的区别：不是 carry 或 momentum 任一单腿的复测；组合收益由两腿 50/50 合成，须同时跑赢两门才算合规。
- 预期死因候选：两腿全窗口 Sharpe 均约 0.4–0.5 档，50/50 组合 Sharpe 难超 0.7，离门（约 1.0）仍远；分散化抬 Sharpe 有限。

### 03 r11-commod-mom — 大宗商品 ETF 动量 top2（12-1m，月调）
- 来源：Erb & Harvey (2006), "The Strategic and Tactical Value of Commodity Futures", Financial Analysts Journal；Miffre & Rallis (2007), "Momentum Strategies in Commodity Futures Markets", J. Banking & Finance 31（商品期货截面动量 12-1m 有效）。
- 规则：universe = 4 只商品 ETF（GLD 黄金、USO 原油、DBA 农产品、DBB 工业金属）；每月末按过去 12-1 个月复权总收益排序，持有最高 2 只等权，月调。无做空腿（long-only top2，散户可执行）。
- 数据：Yahoo Adj Close（分红再投）。
- 窗口：2008-02→2026-10（225 个月；DBA/DBB 2007-01-05 上市 + 12m 形成期，首个持有月 2008-02；月频 ≥15 年）。含 2008/2020/2022 熊市。
- 频率：月收益（12）。分割点：按月数切，前 80% = 180 个月（筛选段 2008-02→2023-01），后 20% = 45 个月（留出段 2023-02→2026-10）。
- 腿数：月调实际开平仓腿数，预期 >300。
- 与已杀亲戚的区别：与 r6-sector-xsmom-top3（股票行业动量 top3，放弃清单）不同资产类别（商品 vs 股票）；与 r10-sector-strev-1w（行业反转）符号相反且资产不同；与 p6-copper-gold（铜金比风险开关，单信号择时）机制不同；catalog/lyra 无商品动量条目。
- 局限声明：ETF 代理非期货原版（展期损益已含在 ETF 价格里）；USO 在 2020-04 负油价事件中结构变化（持仓改远月），事件影响计入实测、不剔除。
- 预期死因候选：商品动量在 ETF 层面被展期成本侵蚀；2022 后留出段商品轮动失效。

### 04 r11-cape-alloc — CAPE 估值动态配置 SPY/SHY（月调，线性 15–35 带）
- 来源：Shiller (2000), Irrational Exuberance（CAPE 预测长期股票收益）；Campbell & Shiller (1998, 2001) 估值比率预测力。规则本身为 practitioner 翻译（估值高减仓、估值低加仓），预注册于此，非某篇论文的字面复现。
- 规则：每月末取当月 Shiller CAPE（multpl.com 月度表，Shiller 原始数据），下月股票权重 w = clip((35 − CAPE)/20, 0, 1)（CAPE ≤15 → 100% SPY；CAPE ≥35 → 0% SPY；之间线性）；其余持 SHY；月末再平衡。CAPE(t) 在 t 月末才可知，用于 t+1 月，无 lookahead。
- 数据：CAPE 月度（multpl.com/shiller-pe/table/by-month，1871→2026-11 已拉取）；SPY/SHY Yahoo 日收益。
- 窗口：2006-01→2026-10（250 个月；CAPE 2006-01 = 26.47 → 初始 w=0.43）。含 2008/2020/2022 熊市。
- 频率：月收益（12）。分割点：与 01 相同（筛选 2006-01→2022-08，留出 2022-09→2026-10）。
- 腿数：月调 2 腿（SPY/SHY 各一腿，权重变化即交易），预期 ~500。
- 与已杀亲戚的区别：catalog 无 CAPE/Shiller 条目；与 52wh/金叉/TSMOM（价格趋势择时）信号不同（本条是估值水平择时）；与 r7-gtaa（多资产分数）机制不同。
- 预期死因候选：CAPE 在窗口内基本全程 >20（2009 年 3 月短暂 ~13），策略多数时间低配股票，牛市 beta 缺口补不上 +0.5 门；估值择时 famous 的"过早"问题（CAPE 2013 年后持续 >25，策略长期低仓）。

### 05 r11-dogs-dow — Dogs of the Dow（道指最高股息率 10 只，等权，年调）
- 来源：O'Higgins & Downes (1991), Beating the Dow（Dogs of the Dow）；McQueen, Shields & Thorley (1997), "Does the 'Dow-10' Investment Strategy Outperform the Dow?"（Dogs 跑赢道指但经风险调整后不显著）。
- 规则：每年末（最后一个交易日收盘），按 indicated 股息率（最新季度股息 ×4 / 年末收盘价）取道指 30 只中最高 10 只，等权持有下一年；年末再平衡。股息再投（Adj Close 总收益）。
- 数据：道指成分（Wikipedia Historical components 快照表，按生效日切分年末成分）+ 官方清单 dogsofthedow.com（2014–2025 持有年已取，浏览器直读）；Yahoo Adj Close 日收益；收益率定义用 indicated（最新季度 ×4），已用官方 2014/2015 两年清单反推验证（CAT 2014：TTM 2.95% vs indicated 3.06%，官方 3.06% → indicated 为准）。
- 窗口：持有年 2006→2025（20 年；年调，等价月频 ≥15 年的窗口要求；含 2008/2020/2022 熊市）。注：年调频率不在窗口规则字面内（规则只写了 monthly/daily/日内），按规则精神执行：窗口 20 年 ≥15 年、腿数 ≥100、含熊市三项均满足，见 notes 声明。
- 频率：日收益（252，年度再平衡但每日定价；筛选/留出按日观测数 80/20 切，分割日由脚本按观测数定死后打印）。
- 腿数：每年末实际开平仓腿数（卖出离队 + 买入入队），预期 ~300。
- 选股数据缺口（已披露，处理中）：dogsofthedow.com 官方清单只回溯到 2014 年持有年（2006–2013 年页面 404，Wayback 无快照）；2005–2012 年末清单改为自算（Wikipedia 成分快照 + Yahoo 股息/价格），并以官方 2014/2015 两年清单做交叉验证（须 10/10 集合同且顺序一致才采信自算清单）。自算尚待解决的数据点：yfinance 的 DD（DuPont）2015 年前 Close/Dividends 被 Chemours/DowDuPont/Corteva 公司行动调整污染（YE2014 自算收益率 3.46% vs 真实 ~2.70%），须用独立源（macrotrends 年末收盘价） patch；GM/KFT/UTX（已退市/合并）Yahoo 无历史，正通过 stooq 补（浏览器任务进行中）。若上述缺口在回测前无法闭合，本条改判 blocked（数据门），不硬测，并在 notes 写清缺口。
- 与已杀亲戚的区别：catalog/lyra 无 Dogs/道指股息条目；与价值因子（r2-qmj/HML）不同（本条是单市场股息率选股、等权、年调）。
- 预期死因候选：McQueen et al. 的结论（风险调整后无超额）；2009 年持有 GM 破产腿（如 GM 入选）与金融股权重拖累。

## 3. 执行顺序
同一时间只 1 条 in_progress；按 01→05 顺序测；测到合规的就停下，更新 catalog，走 yingliupabot 发布（发布前再次 pull-check + 校验 JSON）。05 的数据缺口未闭合则先判 blocked、其余四条照常测。

## 4. 失败→抢救循环（本轮新 killed 各一次）
每条 killed 在 notes 写清失败原因（哪段门不过、门差、机制诊断），然后按原因抢救一次（改机制/参数，或把真实存在的成分与另一信号组合成新条目走完整流程）；一看就不可救（无信号、幅度 < 成本、改法收敛到已杀条目）的趁早放弃，放弃理由写进 notes。简报每条 killed 一行：失败原因 + 抢救尝试（新条目 id）或放弃理由。

## 5. 本轮独立复核（2026-11-06 用户定：每轮随机抽一条做独立重算）
- 抽签：本轮 5 条主测中抽 1 条，用全新独立脚本（不 import lib）重算筛选段/留出段/熊市段 Sharpe 与累计，核对小数点后三位。抽签结果在 RUN_LOG 末尾记录。
