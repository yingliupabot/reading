# PRE_REGISTER 模板（预分析计划 PAP）

> 填表即承诺：这份文件必须在**动手回测之前**写完、冻结。门只在看结果之前改；
> 写完之后发现设计有问题，把那类策略判 `inconclusive`、写清"要什么检验才判得了"，
> 不许现场改表救候选。**缺项视为未完成**（与"不分段的报告视为未完成"同级）。
> 每批独立成文件（`PRE_REGISTER_<id>.md`，一批一个文件），批间不互相引用结果——
> 看到上一批的结果之后追加的新规则，必须另起文件、另写日期，不得在原文件里续写。
> 现行合规门全文见仓库根目录 `AGENT.md`（版本 v2026-12-09，生效日 2026-12-09），
> 这里只写本条的取值，不抄门全文。

```yaml
---
# YAML front matter：机器可读字段（下面正文仍要逐项写清，不许只填表头）
id: rXXX-slug                # catalog id，与 scripts/check-dupes.js 取号一致
batch: 1                     # 第几批；每批独立成文件
date_frozen: 2026-12-09      # 冻结日期（动手回测之前）
gate_version: v2026-12-09    # 判这批用的门版本
family: null                 # 语义家族 ID（如 gtaa-allocation）；无家族填 null，不许空着不写
relatives: []                # 同家族其他条目 id 列表
frequency: daily             # monthly / daily / intraday
window_start: 2006-01-01     # 回测窗口起
window_end: 2026-11-30       # 回测窗口止
split_ratio: 0.8             # 筛选段比例；月度策略 0.7，日度/日内 0.8
split_index: null            # 分割点（行号或日期）；动手前定死，二者至少填一个
split_rule: int              # 取整规则：一律 int() 向下取整（r82 用过的 ceil 不再用）
alpha_t_win: 3.69            # win 的 t 门槛 = max(3.0, Bonferroni 单侧 5% N_eff)，这里写算出的数
n_eff: 450                   # 有效试验数；过渡期用语义家族数近似，并注明是近似值
bonferroni_threshold: 3.69   # 与 alpha_t_win 相同，单列是为了机器可读
holdout_t_min: 1.0           # 留出段 alpha t 硬门
holdout_sharpe_min: 0        # 留出段 Sharpe 硬门（> 0）
ff_alpha_t_min: 2.0          # FF alpha t < 2.0 → factor_tilt=true，强制「只当组合零件」
cost_base_bps: 5             # 基准单边成本 bps
cost_stress_bps: 10          # 压力测试单边 bps（硬门）；日度/低流动腿另测 20bps（仅降级标注）
borrow_fee_floor_ann: 0.005  # 空头腿借券费下限，0.5%/年；实际费率能拿到时用实际的
borrow_fee_kill_ann: 0.05    # 借券费 > 5%/年 → killed；IBKR 显示不可借 → killed
min_trades: 100              # 交易数 < 100 直接判 blocked
---
```

## 1. 来源

- 点子来源（论文/博客/自研 + 链接）：写清出处与原文链接。
- 来源里是从多少个候选里挑的：写数字；不知道就写"未知"，不许编。
- 同家族已有哪些条目（亲戚 id + 差在哪）：对方 agent 当天加的也算；已测过的变体不重跑，
  确实要重跑先写明为什么。

## 2. 亲戚 / 家族

- 家族 ID（与 front matter 的 `family` 一致）、家族定义（一句话：同来源/同数据/同一类信号）。
- 同家族已试变体清单 + 各自的结论（被 kill 的兄弟版本也要列，这是试验账本的一部分）。

## 3. Universe 与数据源版本

- Universe：逐个列出标的（ticker 清单），含纳入/剔除规则。
- 数据源与版本：Yahoo / Ken French / FRED / CEFConnect 等，写清下载日期、文件版本或哈希；
  数据缺失（如 DBC 缺失）时的替换规则**事先**写死，不许事后挑替补。
- 幸存者偏差披露：早期样本的 universe 是否含已退市标的，不知道就写"未知"。

## 4. 信号定义

- 信号规则逐条写死（阈值、窗口、再平衡频率、权重公式），精确到能照抄成代码。
- 设计选择清单（forking paths）：winsorise 百分位、分位档数（五分位/十分位）、
  等权/市值加权、头两年删不删——每一项都写定一个值，不许留"到时再看"。
- 阈值来源：阈值是哪年、看着哪些数据定的；定阈值时已经看过的那段行情不算样本外。

## 5. 执行 / 成本 / 价差 / 借券假设

- 执行假设：收盘 t 定仓、吃 t→t+1 收益；滑点假设。
- 成本：基准单边 5bps；压力测试 10bps（硬门）、20bps（日度/低流动腿，仅降级标注）。
- 每腿价差：逐腿列出价差假设，来源 `trading-ideas/backtests/common/spreads.csv`
  （注明来源与日期；过期未更新默认保守 20bps）；SPY/QQQ 维持 5bps 假设。
- 借券费：空头腿逐日计提，费率 = max（实际费率（能拿到时）、0.5%/年 GC 下限）；
  费率 > 5%/年或 IBKR 显示不可借 → killed。费率来源写清（IBKR 快照/假设值）。
- 现金利息口径（2026-12-15 起）：自建权重的策略，闲置现金 = max(0, 1 − 多头敞口)，按国库券利率计息；
  做空回款不计息（rebate = 0），不许写成 1 − 净敞口。纯多头策略两者相同。results 里记 `cash_convention`。
- 每条腿用什么买：ETF/现货/期货，逐腿写清；学术因子收益序列不能直接当资产测——
  先问每条腿用什么买、要花多少钱（r2 的教训，见 LESSONS.md 第七节「补充」）。

## 6. 频率

- 策略频率（monthly / daily / intraday）与再平衡频率；`gate.py` 的 ppy 与此一致。

## 7. 窗口与分割点

- 回测窗口（起止日期）、窗口规则（最早从 2006 年开始；daily/monthly 至少包含一次熊市，
  日内至少覆盖 3 种波动率环境并包含至少一次压力事件；crypto 全历史且必须包含 2022 年熊市）。
- 切分比例：月度 70/30，日度/日内 80/20；分割点（行号或日期）动手前定死；
  取整一律 `int()` 向下取整。
- 80/20 切分保留为 walk-forward 的其中一折（见 §11）。

## 8. 阈值

- 全窗口 alpha t 门槛：`max(3.0, Bonferroni 单侧 5% N_eff)`，写清 N_eff 与算出的门槛数。
- 档位：t ≥ 门槛且两关都过 = win；3.0 ≤ t < 门槛 = provisional；2 ≤ t < 3 = 候选；t < 2 = killed。
- 留出段硬门：alpha t ≥ 1.0 **且** Sharpe > 0（只满足 alpha > 0 不够）。
- 标签门槛：全窗口 Sharpe ≥ SPY + 0.2 且熊市段 Sharpe ≥ SPY 熊市段 Sharpe →「可替代 SPY」，
  否则「只当组合零件」；FF alpha t < 2.0 时强制「只当组合零件」。

## 9. 回归设定（原文）

- 全窗口与留出段回归式：策略超额 = alpha + beta × SPY 超额（策略与 SPY 收益均先减 RF，
  用策略自己的收益频率）；基准一律同期 SPY buy-and-hold。
- RF 处理：Ken French 日度 RF，复利到每一期；官网直下优先，不可达时回退 GitHub 副本 +
  FRED DTB3/252 拼接；文件滞后用最后一个值补，补了几期写进 results。
- NW 滞后阶数 = floor(4×(T/100)^(2/9))；t 值取 OLS 与 NW 的较小者，两个都写进 results 和 notes。
- 零成本多空组合：策略一侧不扣 RF、只扣 SPY 一侧（`self_financing=True`）。
- NW 敏感性（仅报告、不进判定）：Andrews 自动带宽 NW t、QS 核/预白化 t、win 的 block bootstrap p；
  bootstrap p 与 NW t 严重冲突时只降级标注。

## 10. 试验账本

- 本轮共试几个版本（每组不同的规则或参数算一个；换窗口、换成本假设重跑不算新版本）。
- 同家族累计试过几个版本（从 catalog 的 `trials` / `family` / `relatives` 抄数）。
- DSR ≥ 0.95、Hansen SPA p < 0.05、PBO：试验矩阵攒够之前仅报告、不进判定；有则写数，无则写"未算"。

## 11. Walk-forward / CSCV 设计

- Walk-forward：≥ 4 个 OOS 折，每折的训练/测试窗口、是否重调参（写死，不许每折现定），
  判定：多数折 alpha > 0；80/20 切分是其中一折。
- CSCV / PBO：S 取值（8 或 16）、切分枚举方式；PBO 仅报告（阈值另定）。

## 12. 因子回归设定

- FF5+Mom 回归：市场因子用 Mkt-RF（不是 SPY 超额收益）；因子频率与策略频率一致
  （月频策略用月度因子，日频用日度因子）；因子滞后处理与 RF 同规则。
- 每个 win 加报 FF5+Mom alpha 及其 NW t；留出段 FF alpha 只报告、不判定。
- FF alpha t < 2.0 → `factor_tilt=true`，标签强制「只当组合零件」。

## 13. 成本压力测试计划

- 三档重跑：基准 5bps、压力 10bps（硬门）、20bps（日度/低流动腿，仅降级标注）；
  每档的 tier 与关键数字都写进 results JSON（至少写「10bps 下 tier」与「10bps 下 t 值」）。
- 报告换手率（turnover_per_year）与年化成本拖累（cost_drag_bps_per_year，bps/年）。

## 14. 救援规则

- 什么情况下允许抢救（rescue）、抢救改什么、改完算新版本还是同一版本——**事先**写死。
- 没有写进来的救援，执行中不许发明；需要救援时另起一批文件（新 batch），不改本文件。

## 15. 先验风险

- 这个点子最可能死在哪一关（写一句话先验判断：留出段？FF 降级？成本？借券？）。
- 已知局限：数据短、频率低、腿不可交易、借券费无历史序列等，先写下来。
