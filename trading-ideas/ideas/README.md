# 点子挖掘机 · 操作手册

`catalog.json` 是所有点子的**唯一真相源**，`index.html` 只是它的渲染。
挖掘机的铁律只有一条：**动手前先查表**。

## 工作流：六步

### 1. 采集 — 看到点子先别动手
在 TradingView、论文、博客、Reddit、书里看到有意思的点子，
第一步不是写代码，是打开点子库页面（或直接搜 `catalog.json`），
按标题、来源 URL、alias 查一遍；再用同样的词搜一遍 `lyra-killed.json`
（lyra 已经测过并杀掉的点子，怎么读见第 2 步）。

### 2. 去重 — 表里有的，跳过
- 搜到了 → **直接跳过**，不重复扒。如果新来源有增量信息，
  把它加进该条目的 `aliases`，不新增条目。
- 在 `lyra-killed.json` 里搜到了 → **默认也跳过**：lyra 已经用自己的数据测过并杀掉了它。
  `cause` 是死因代码（含义见文件里的 `causes`），`why` 是一句证据，
  `trials` 是 lyra 试过的版本数，`upstream_ids` 指向本表里的同一个点子（空表示只有 lyra 有）。
  只有新点子能绕开这个死因时才新增条目，并在 `notes` 里写明绕开的是哪个死因、
  对应 lyra 的哪个 `id`。这个文件由 lyra 生成，不要手改。
  点子库页面把它并进了大表：「为什么」一列标 lyra 的就是它，只有 lyra 有的点子另起一行。
- 没搜到 → 先看在不在范围里（根目录 AGENT.md「第零层」）。不在的不进表，简报里数一条。
  在的新增一条 `backlog`，写上 `wait`（能测、缺东西还是不用测，理由是什么），字段按 schema 填：
  `claim` 必须写清楚——这个点子到底在 claim 什么，
  一句话，含糊的 claim 等于没法证伪，优先杀掉这种。

去重键优先级：`id/slug` > `source_url` > `aliases`。
同一个点子的 N 个实现（比如 Supertrend 的 50 个版本）算**一个点子**，
不要每个版本开一条；跑过几个版本，记进该条目的 `trials`。

### 3. 排队 — 库里先测哪个
先按 `wait` 拿：「能测」里标了 `first` 的，再其余「能测」的，
见 `../RULES-daily-hunt.md`「先测库里的，再去找新的」。新点子之间怎么排，看下面。
`priority`: high / medium / low，凭三条打分：
1. **可证伪性**：claim 越具体分越高，“感觉能赚钱”直接 low。
2. **与已杀点子的距离**：跟 32 个已杀 sweep 点子同类的，先看死因，
   死因能绕开的才值得扒。
3. **实现成本**：数据源现成、半天能跑完回测的优先。

### 4. 认领 — 一次只扒一个
开工时把状态从 `backlog` 改成 `in_progress`。
**`in_progress` 同时只允许存在一个**——并行扒三个等于三个都扒不深。

### 5. 回测 — 按仓库 AGENT.md 的规矩
- 必须跑 baseline 对照（默认 buy-hold，同标的可比基准）。
- 报告必须并列：策略收益 vs baseline 收益、超额收益、样本区间、交易次数。
- 只报策略收益不报 baseline 的，视为未完成。

### 6. 裁决 — 写进状态和初筛成绩
- **published**：写成笔记，填 `note_url`，`verdict` 照实填
  （fail/candidate；只是文章的填 null，另写 `wait`：「不打分」）。
  2026-12-23 起新点子不再写 `win`：初筛成绩写在 `tier.grade`，高分、及格、不及格怎么对应
  `status` 和 `verdict`，见根目录 AGENT.md「写进 catalog」。
- **killed**：不写笔记也必须留记录——`verdict` + `notes` 写清死因。
  死因是资产：下次看到同类点子，查表就知道不用再扒。
  仓库的 meta-edge 一半在“没亏出去的钱”上，点子库就是它的账本。
- 改了一条已有点子（状态、结论、回测数字、备注），把它的 `date_updated` 写成当天。
  页面的「最后更新」列读它。
- 页面上「测过」「还没测」两张表默认按 `date_added` 排，新的在前（用户 2026-12-25 定）；点表头可以按别的列排。

## 四种结论

网页「测过」那张表，一条点子只归一种：

- **初筛高分、初筛及格**：`tier.grade` 写的就是它。
- **初筛不及格**：`tier.grade` 写的是它；或者没有 `tier`、`status` 是 `killed` 或 `verdict` 是 `fail`（2026-12-23 以前没过的）；或者只在 `lyra-killed.json` 里。
- **不打分**：`wait.group` 写的是「不打分」，原因在 `wait.why`。

`wait.group` 是能测、缺东西、不用测的，还有正在测的，都算「还没测」。

## schema 速查

| 字段 | 说明 |
|---|---|
| `id` | slug，全库唯一，去重主键 |
| `title` | 中文标题 |
| `kind` | strategy 策略 / paper 论文 / data 数据 / industry 行业 / blog 博客 |
| `source` | tradingview / reddit / paper / blog / self（自研） |
| `source_name` | 展示名，如 TradingView / r/algotrading / 自研 |
| `source_url` | 来源链接，去重用；自研可为空 |
| `aliases` | 同一点子的其他名字/实现，数组 |
| `date_added` | 必填。入库日期，写成 YYYY-MM-DD。网页默认按它排，没写或写错的，`npm run dupes` 会拦下 |
| `date_updated` | 可选。这一条最后一次改动的日期，YYYY-MM-DD，不早于 `date_added`；新增时不用填。页面的「最后更新」读它，没有就用 `date_added`。lyra 同步时也读它，格式不对会报错 |
| `status` | backlog 还没有成绩（分到哪一组看 `wait`）/ in_progress 正在测 / candidate 候选（初筛高分、初筛及格）/ killed 已杀（初筛不及格）/ published 已发布 |
| `verdict` | candidate（初筛高分、初筛及格）/ fail（初筛不及格）/ blocked 没有成绩（「不打分」和测不了的都记这个，为什么看 `wait`） / null 只是文章，没有回测。`win`、`provisional`、`inconclusive` 只有旧条目有，网页不显示 |
| `wait` | 没有成绩的必须写，有了成绩就删掉。`group` 只有四种，前三种在网页的「还没测」表，最后一种在「测过」表：`能测`（规则写全、数据现在就有；`why` 开头写「要重跑」的是以前测过、要按现行标准再跑一遍）/ `缺东西`（缺数据、缺规则）/ `不用测`（不在范围，或者测了也不打分）/ `不打分`（测过或者看过，但是交易太少、历史太短、不在范围，或者只是文章）。`why`：能测的写数据从哪来、要留意什么，缺东西的写缺什么，其余写为什么。`first`：可选，true 是排最前。只补分组、没动点子本身的，不用改 `date_updated` |
| `tier` | 2026-12-23 起。`gate.py` 的 `judge()` 输出原样存入，在条目级，不在 `result` 里：`grade`（初筛高分 / 初筛及格 / 初筛不及格 / 不打分）、`why`、`t`（全段，取最差的）、`t_by`（次日开盘成交，对四个对照各多少）、`t_late`（次日收盘成交）、`published`、`post_years`、`post_t`（发表后，不满 250 个交易日的是空的）、`hold_days`、`short_buys`（多大比例的买入平均拿不到 5 天）、`short_line`（是不是短线）、`cost_bps`（短线按真实收费算的单边成本，逐个标的）、`trades`（笔数）、`ours`（是不是自己改的）、`todays_list`（选股用的是不是今天的名单）、`use`（替代 QQQ / 组合零件）、`report_only`（年化、最大回撤、超额夏普，都带同期 QQQ 的；三年窗口胜率） |
| `market` | 美股 / 美国ETF / 期货 / 期权收租 / 长期限看涨 |
| `published_source` | 发表日怎么查到的：网址加一句话 |
| `checked_by` / `checked_on` | 谁在哪天独立复核过。没有的不交给 OMS |
| `handed_on` | 可选。交给 OMS 的日期 |
| `oms` | 可选。lyra 的 OMS 正式测完才写：`pass`（true / false）、`on`（哪天测完，YYYY-MM-DD）、`next`（可选，哪天再看一次）。页面在成绩旁边显示「OMS 过了」或「OMS 没过」；`tier` 是初筛的结果，不跟着改 |
| `gate_version` | 可选。判这一条用的门版本，如 `v2026-09` / `v2026-10-31` / `v2026-12-05` / `v2026-12-08` / `v2026-12-09` / `v2026-12-23` / `v2026-12-25`；旧条目只打标签、不自动重算 |
| `family` | 可选。语义家族 ID（同来源/同数据/同一类信号聚为一个家族，如 `gtaa-allocation`），过渡期用它近似 N_eff；日收益相关 0.85 以上也算同一家族 |
| `relatives` | 可选。同家族其他条目 id 数组，替代 notes 里自由文本的「亲戚：」点名 |
| `claim` | 一句话 claim，必须具体到可证伪 |
| `baseline` | 对照基准，如 SPY buy-hold |
| `result` | 回测数字：sample / strategy / baseline / excess_pp（累计，win 门槛用）/ excess_ann_pp（年化，pp/年）/ sharpe / baseline_sharpe（页面展示列：策略/基准并列）/ trades / max_dd；新门数字在 `tier` 里；下面 `result.*` 这些门字段是 v2026-12-09 那版的，旧条目才有，新条目不填 |
| `result.alpha_t` | 全窗口 alpha t（OLS 与 Newey-West 取较小者），页面「成绩」一列的第一行，算过就要写进这里，不能只写在 notes；win 门槛 t ≥ max(3.0, Bonferroni 单侧 5% N_eff) |
| `result.n_eff` | 有效试验数；过渡期用语义家族数近似 |
| `result.bonferroni_threshold` | Bonferroni 单侧 5% 门槛（家族 ≈450 → 3.69，≈50 → 3.09，≈20 → 3.0） |
| `result.gate_tier` | v2026-12-09 那版的档位：`win` / `provisional`（3.0 ≤ t < Bonferroni 门槛）/ `candidate` / `killed`；`verdict` 取值不动，档位走这个字段 |
| `result.dsr` | Deflated Sharpe Ratio；≥ 0.95 为目标硬门，试验矩阵攒够之前仅报告 |
| `result.spa_p` | Hansen SPA p 值；< 0.05 为目标硬门，试验矩阵攒够之前仅报告 |
| `result.pbo` | CSCV 的 Probability of Backtest Overfitting；试验矩阵攒够之前仅报告，阈值另定 |
| `result.holdout_t` | 留出段 alpha t；硬门 t ≥ 1.0 |
| `result.holdout_sharpe` | 留出段 Sharpe；硬门 > 0 |
| `result.ff_alpha_ann` | FF5+Mom alpha，年化 |
| `result.ff_alpha_t` | FF5+Mom alpha 的 NW t；< 2.0 → `factor_tilt=true` |
| `result.factor_tilt` | 布尔。true = 因子 tilt：标签强制「只当组合零件」，不能算「可替代 SPY」 |
| `result.cost_stress_tier` | 压力测试档位：10bps 单边下（硬门）与 20bps 下（日度/低流动腿，仅降级标注）的 tier |
| `result.borrow_fee_ann` | 空头腿借券费，年化；下限 0.5%/年，实际费率能拿到时用实际的；> 5%/年或 IBKR 显示不可借 → killed |
| `result.turnover_per_year` | 年化换手率 |
| `result.cost_drag_bps_per_year` | 年化成本拖累，bps/年 |
| `result.segments` | 分段 Sharpe：screen / holdout / full / bear / non_bear，各含 n / sharpe / spy_sharpe（`gate.py` 的 `evaluate()` 输出原样存入） |
| `deployment` | 旧字段（2026-12-09 那版），新条目不填 |
| `handoff` | 可选。交接清单对象：`status`（`ready` / `blocked_<原因>` / `handed_off`）、`checklist`（`trading-ideas/backtests/handoff/<id>/HANDOFF.md` 路径）、`reason`；清单见 `trading-ideas/backtests/handoff/README.md`。取代 2026-12-09 删掉的 `incubation`（考察期） |
| `trials` | 可选。这个点子跑出过结论的版本数：每一组不同的规则或参数算一个；同一组规则换时间窗口、换成本假设重跑不算新版本，对照基准也不算。整数 ≥ 0，没回测写 0。数不清就不填这个字段，不要写 null。lyra 读它来算多重检验的 N |
| `priority` | high / medium / low（只对 backlog/in_progress 有意义） |
| `tags` | 标签数组 |
| `note_url` | 已发布笔记的相对链接，无则 null |
| `notes` | 备注 / 死因 |

## 改完怎么验证

```bash
python3 -c "import json; d=json.load(open('trading-ideas/ideas/catalog.json')); print(len(d['ideas']))"
```

然后本地开个静态服务器看 `trading-ideas/ideas/` 页面渲染是否正常，
再按 `trading-ideas/RULES-daily-hunt.md`「每轮流程」第 11 步提交。
