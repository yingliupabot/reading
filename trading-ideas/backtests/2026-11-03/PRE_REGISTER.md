# PRE_REGISTER — 2026-11-03 点子挖掘日报，失败→抢救批（跑任何策略前锁定）

## 0. Pull-check（2026-11-03 03:43 PST 轮次）
- Live catalog：yingliupabot/reading，路径 trading-ideas/ideas/catalog.json（旧 ideas/ 路径已 404，
  以 repo 根目录 listings 定位为准）。文件尾部即 r7 四条（r7-gtaa-absolute-momentum、
  r7-invvol-unlevered、r7-permanent-portfolio、r7-goog-dualclass-pair），其后无新条目；
  无第三方新提交，无覆盖风险。11-02 晚 r7 发布 + AGENT.md 同步（7ca73b0）均已在位。
- Backlog 仍为 11-02 的 6 条，全部 blocked 且条件 1 天内不可能改变，本轮不重复硬测：
  p8（需 FRED key）、r3（pytrends 限流：11-02 单次探针 3.6 秒即 411，全样本需 69 次成功请求；
  本轮复探环境无 pytrends，结构性结论不变，不记为新证据）、r5-short（FINRA 交易所股仅约 5 年）、
  r5-mortgage（69 次切换 <100）、r5-pead（IBES/CRSP 付费数据）、r6-spy-tlt-relmom（61 腿 <100）。
- 本轮先跑 11-02 用户定的抢救清单（用户未改分法，按原分法跑；放弃清单本轮不动）：
  本批 5 条 = TOM 填 TLT、GTAA 分数暴露、SPY/TLT relmom 3 个月版、逆波动率 + equity 趋势 tilt、
  永久组合 + equity 趋势 tilt。filing-tone 语气 surprise 版与 insider 簇 + 价值过滤后评估（见 §6）。

## 通用规则（5 条共用）
- 数据：复用 11-02 轮次 Yahoo Adj Close（auto_adjust），daily 1993-01-29→2026-10-30，
  monthend 1993-01-31→2026-10-31。本轮 03:43 为盘前，上一完整月为 2026-10，与 11-02 窗口末端一致，
  不追 11-02 单日（月频测试不受影响，日频 TOM 若含 11-02 不完整月会破坏月边界定义）。
- 成本：单边 5bps。月频沿用 11-02 common/lib.py 的 monthly_weights_sim
  （drift 调整后换手计，首仓 0.0005×1）；日频 TOM：权重向量 {SPY, TLT}，换仓日成本
  = 0.0005 × Σ|Δw|（SPY↔TLT 全切换 = 10bps/次，首日 5bps），腿数 = Σ|Δw|>0 的资产数。
- Sharpe 口径：rf=0，月频 ×√12，日频 ×√252。比较基准一律同期 SPY buy-and-hold，同窗口、同分段重算。
- 分割（动手前定死）：持有期数 80% 切分，代码打印分割点后不再改动。
- 过关（缺一不可）：筛选段策略 Sharpe ≥ max(0.6, 同期 SPY 筛选段 Sharpe+0.5)
  且留出段策略 Sharpe ≥ max(0.6, 同期 SPY 留出段 Sharpe+0.5)
  且熊市段策略 Sharpe ≥ 同期 SPY 熊市段 Sharpe。全窗口数字只报告、不作为过关依据。
  交易数（腿数）<100 直接判 blocked（点估计照常报告）。
- 熊市段：日频 = 当日 SPY 相对历史最高收盘价回撤 ≥20% 的交易日；月频 = 当月内任一交易日
  回撤 ≥20% 的持有月（用日频 SPY 序列算峰值回撤再映射到月）。
- 执行口径：信号一律用信号期及之前的数据（均线、波动率窗口均不含持有期本身），无前视。
  月频：月末收盘定信号、次月持有。

## 1. r8-tom-fill-tlt — TOM 日持 SPY、非 TOM 日填 TLT（日频）
- 抢救针对：r6-tom-spy 死因“81% 时间现金拖累致死（+115.53% vs SPY +3041.83%）”。
  填 TLT 是唯一可能补缺口的填法（SHY ≈ 现金 + 微薄票息，2926pp 缺口面前可忽略，故不另立 SHY 版；
  若 TLT 版失败，SHY 版按构造更差，不补测）。
- TOM 日定义（与 r6-tom-spy 完全一致）：每月最后一个交易日 + 次月前 3 个交易日持 SPY，
  其余交易日持 TLT，始终满仓（SPY 与 TLT 二选一）。
- 窗口：1993-02-01→2026-10-30（剔除 1993-01 不完整月，避免首月 TOM 边界歧义），日频 ≥10 年下限，
  含 2000/2008/2020/2022 熊市。交易数 = 切换腿数（预计每月约 2 次切换 × 约 405 月 ≈ 1600 腿）。
- 与 r6 的区别：仅把非 TOM 日的现金腿换成 TLT，TOM 日规则、成本口径、分割方式均不变。

## 2. r8-gtaa-score — GTAA 分数暴露（月频）
- 抢救针对：r7-gtaa-absolute-momentum 死因“牛市反复下车 + 熊市段跑输”。
  二元进出（高于均线全仓 / 跌破全现金）改为按离均线距离缩放暴露，保留 Faber 宇宙与 10 月均线。
- 宇宙（与 r7 完全一致）：SPY、EFA、IEF、VNQ、DBC + 现金腿 SHY。
- 规则：每月末 SMA10 = 过去 10 个月末收盘价均线（含当月末）；d_i = P/SMA10 − 1；
  暴露 e_i = clip(d_i / 0.10, 0, 1)（均线处 0、均线上方 10% 处满 1，线性缩放）；
  次月目标权重：资产 i 为 e_i/5，SHY 为 1 − Σe_i/5。5 只全在均线下则 100% SHY。
- 窗口：首个持有月由代码算出（5 只均有 10 个月末价的次月，预计 2006-12）→2026-10，
  月频 ≥15 年下限，含 2008/2020/2022 熊市。成本走 monthly_weights_sim。
- 与 r7 的区别：仅把 0/1 二元权重换成上述分数暴露；宇宙、均线窗口、现金腿均不变。
  10% 缩放分母事前定死，不做参数扫描。

## 3. r8-spy-tlt-relmom-3m — 股债相对动量 3 个月 lookback 版（月频）
- 抢救针对：r6-spy-tlt-relmom 被 blocked 的原因“12 个月版 23 年仅 30 次切换（61 腿）<100”。
  缩短 lookback 是直接针对切换数不足的改法，不是参数钓鱼（12 个月版点估计本身双段不过，
  本条若切换数达标仍须过两段门才算合规；若仍 <100 腿则继续判 blocked）。
- 规则：每月末按过去 3 个月收益（P_t / P_{t−3} − 1）在 SPY/TLT 间选胜者，次月 100% 持有胜者，
  始终满仓。成本走 monthly_weights_sim（切换一次 Σ|Δw| = 2 → 10bps）。
- 窗口：首个持有月由代码算出（两只均有 3 个月末价的次月，TLT 2002-07 上市，预计 2002-11）
  →2026-10，月频 ≥15 年下限，含 2008/2020/2022 熊市。

## 4. r8-invvol-tilt — 逆波动率组合 + equity 趋势 tilt（月频）
- 抢救针对：r7-invvol-unlevered 死因“熊市保护真实、牛市 beta 不足”。
  在逆波动率配权基础上加一层 equity 趋势 tilt，牛市多配 SPY、熊市少配 SPY。
- 基底（与 r7 完全一致）：SPY/TLT/GLD/EFA，每月末过去 63 个交易日波动率倒数配权。
- Tilt（事前定死）：趋势 t = +1（SPY 月末收盘价 > 其 10 月均线，含当月末）或 −1（否则）；
  w_SPY' = clip(w_SPY + 0.25×t, 0, 1)；其余三只按比例缩放至合计 1 − w_SPY'。
  0.25 事前定死，不做参数扫描。
- 窗口：与 r7 一致（首个持有月 2005-03 附近）→2026-10，月频 ≥15 年下限。
  成本走 monthly_weights_sim。

## 5. r8-perm-tilt — 永久组合 + equity 趋势 tilt（月频）
- 抢救针对：r7-permanent-portfolio 死因与第 4 条同构（“平时 75% 非股资产拖累复利”）。
  同一 tilt 规则施加于等权基底，检验 tilt 是否可移植（两条各判各的，不互相借结论）。
- 基底（与 r7 完全一致）：SPY/TLT/GLD/SHY 各 25%，每月末再平衡。
- Tilt：与第 4 条完全一致（t = SPY 相对 10 月均线方向；w_SPY' = clip(0.25 + 0.25×t, 0, 1)，
  上升市 0.50、下降市 0.00；其余三只等比例缩放至合计 1 − w_SPY'）。
- 窗口：2004-12→2026-10，月频 ≥15 年下限。成本走 monthly_weights_sim。

## 6. 本批之后（另写补充预注册，不先测）
- filing-tone 语气 surprise 版：用 11-01 午间批 panel_q.csv（52 只大盘截面季度语气），
  surprise 定义须在补充预注册中定死（公司自身历史去均值，窗口与分位规则），再跑；
  若面板历史长度不足以算 surprise（如多数公司历史 <8 季），则判数据 gate 未过、不硬测。
- insider 簇 + 价值过滤：仅试一次。价值过滤的免费数据源须先在补充预注册中定死
  （不得用现价排名冒充价值因子）；定不死则不测，记为“过滤口径未立、不硬救”。
- 放弃清单（本轮不动）：GOOG 双类股配对、汽油 lead-lag、PCA 残差反转、并购被动版、
  行业动量 top3、行业等权——改法收敛到已杀亲戚，见 11-02 分诊。

## 查重结论（跑策略前已做）
- Live catalog 全文：surprise 仅命中 r4-crude-inventory-surprise（原油库存，与语气无关）；
  tilt 仅命中 r4-tga-liquidity-tilt（TGA 流动性，与 equity tilt 无关）；TOM 填 TLT、
  GTAA 分数暴露、relmom 3 个月版、逆波动率/永久组合 tilt 均无对应条目。
- lyra-killed.json（19 条，2026-10-26 版）：无 TOM 填仓、无 GTAA、无 relmom、无逆波动率/永久组合 tilt。
- 与已杀亲戚的区别已在各条写明（r6-tom-spy 现金腿→TLT；r7-gtaa 二元→分数；r6-relmom 12m→3m；
  r7-invvol / r7-perm 基底不变 + tilt 层）。TOM 的 SHY 填法按 §1 理由不另立条目。
