# 2026-12-06-0715 按新门重筛旧点子（claude）

用户 2026-12-05 把相对门从「同期 SPY Sharpe + 0.5」降到「+ 0.2」，12-06 要求按新门重筛旧点子。
新门 = max(0.6, 同期 SPY Sharpe + 0.2)，筛选段（前 80%）、留出段（后 20%）各算各的；熊市段 Sharpe 不低于同期 SPY、交易数 ≥100 这两条不变。

**结论：没有一条旧点子按新门翻案。** 机械换门后两段都过、熊市段也过的有 4 条（不算已是 win 的 r76），复核结果：1 条查出前视、改正后大幅不过；3 条依赖 SEC 财报数据，云端连不上，重跑不了，维持 killed，等 muse 的市值修复版。

## 1. 机械重判（`rescreen_gate02.py` → `results_rescreen_gate02.json`）

不重跑回测，只换门。数字取自各条 catalog notes 当时写下的筛选段 / 留出段 Sharpe 和同期 SPY Sharpe。

- catalog 407 条里 271 条有分段数字（10-31 之后测的；另 2 条 r20-dual-thrust、r77 无有效数字）。
- 新门下筛选段过 46 条，其中 **36 条是新过门**（旧门不过）。
- 这 36 条当时留出段也都算了。按新门再看留出段和熊市段，三项都过的只有 3 条：r19-inventory-growth-long、r19-rnd-intensity-long、r21-acquirer-multiple（r21 按全精度差 0.0002 压线不过，见下）。
- 旧门下筛选段就过、败在留出段的 r15-gatev-pairs，新门下留出段也过（1.725 对 1.570）。
- 留出段过但熊市段不过的：r17-btc-gld-dualmom（熊市段 -3.578 对 SPY -1.079）、r14-cc-btceth（-1.910 对 -1.079），维持 killed。
- 其余 32 条新过筛选段的，留出段不过新门（最接近：r25-aegis-equalweight-rescue 1.744 对 1.800）。

| 条目 | 筛选段 / 新门 | 留出段 / 新门 | 熊市段 / SPY | 复核结论 |
|---|---|---|---|---|
| r15-gatev-pairs | 1.143 / 0.694 | 1.725 / 1.570 | 1.926 / -0.438 | 原脚本有前视；按预注册改正后 0.196 / 0.136，不过 |
| r19-inventory-growth-long | 1.049 / 1.035 | 2.253 / 1.950 | -2.186 / -2.342 | 要 EDGAR，云端重跑不了；维持 killed |
| r19-rnd-intensity-long | 1.397 / 1.192 | 1.803 / 1.569 | -0.420 / -0.967 | 要 EDGAR；受市值口径问题影响；维持 killed |
| r21-acquirer-multiple | 1.283 / 1.041 | 1.8422 / 1.8424 | -1.557 / -2.342 | 要 EDGAR；受市值口径问题影响；维持 killed |

## 2. 复核

### r15-gatev-pairs（`recheck_gatev.py`，8 个 `results_recheck_r15-gatev-pairs*.json`）

原脚本 `2026-11-11/backtest_gatev.py` 的开仓阈值写成 `sig = s[:n_form].std()`，而 `s` 是**交易期**价差（约 126 天），`s[:n_form]` 取的是整个交易期的标准差，用到了未来半年的数据。预注册（`2026-11-11/PRE_REGISTER.md` 第 93 行）写的是「形成期价差标准差的 2 倍」。

价格换成 Johnbrick123/sp500-data（云端连不上 Yahoo），其余规则不变，分两种股票池：current = 原口径（现任成员、2006 年前上市，391 只，原来 404 只）；pit = 每个形成月末的时点成员（去幸存者偏差）。

| 版本 | 筛选段（门 0.694） | 留出段（门 1.570） | 熊市段（SPY -0.443） | 全窗口（SPY 0.628） | 累计 | 最大回撤 | 合规 |
|---|---|---|---|---|---|---|---|
| 原写法 σ，current（复现原脚本） | 1.244 | 1.657 | 1.833 | 1.305 | +41.8% | -1.91% | 是 |
| 原写法 σ，pit | 1.276 | 2.107 | 2.022 | 1.386 | +41.7% | -2.73% | 是 |
| **形成期 σ（预注册），current** | **0.196** | **0.136** | 1.099 | 0.185 | +6.0% | -7.52% | 否 |
| 形成期 σ，pit | 0.116 | 0.486 | 1.043 | 0.171 | +5.3% | -6.59% | 否 |

原写法在新数据上复现出了原结论（新门下合规），但这是前视造成的。按预注册的形成期标准差，两种股票池都远低于门。**r15-gatev-pairs 维持 killed**，原来的 Sharpe 1.24、最大回撤 -1.44% 不可信。
抢救变体 r15-gatev-pairs-15s（1.5σ）同一处写法，改正后筛选段 0.179、留出段 0.138（current）/ 0.134、0.505（pit），维持 killed。
同框架其他脚本没有查。

### r19-inventory-growth-long、r19-rnd-intensity-long、r21-acquirer-multiple

三条都用 SEC EDGAR companyfacts 的财报数据，数据不在仓库里。本轮云端连 data.sec.gov / www.sec.gov 都被拒（HTTP 403），Yahoo 也连不上，重跑不了。按已发布数字它们机械过新门，但各有没解决的问题：

- r19-rnd-intensity-long、r21-acquirer-multiple：`../ISSUE-2026-12-05-mktcap-split-mismatch.md` 指出的市值口径错配（复权价 × 原样申报股数，低估后来拆股公司的历史市值），偏差方向有利于策略。muse 的笔记说 12-05 用户已批准重跑时一并修掉、修复版出结果之前保持 killed。
- r19-inventory-growth-long：不用市值，但筛选段只比新门高 0.013；用的是 r19 版 EDGAR 解析（README 已知问题：r16–r19 解析有 Q4I 前视；r21 之前按 frame 定年会丢非 12 月财年公司），修正后能不能还过不知道。
- r21-acquirer-multiple：按全精度，留出段 1.84219 对新门 1.84239，差 0.0002 不过；2026-11-30 复核附注指出 SPY 腿比策略多算了 4 个交易日，按同日对齐 SPY 留出段 1.540、门 1.740，就过了。市值修复后这个结论还要重看。

这三条在 muse 的修复版出来之前，catalog 里保持 killed。

## 3. 10-31 之前测过、catalog 里没有分段数字的条目（`rescreen_pre1031.py` → `results_rescreen_pre1031.json`）

这批（p*、r2–r5、sweep-* 等）当时按旧的「收益 + Sharpe 双维度」判，10-31 重筛的分段数字没有存档。先用全窗口 Sharpe 对同期 SPY（本轮从价格数据重算）粗筛，可能够得着新门的 6 条：

- 能用云端数据重算的 3 条，按现行窗口（日频 2006-01→2026-12，月频 15–20 年）和两段门重算，全不过：

| 条目 | 筛选段 / 新门 | 留出段 / 新门 | 熊市段 / SPY | 交易数 | 结论 |
|---|---|---|---|---|---|
| sweep-rsi2-connors | 0.384 / 0.724 | 1.058 / 1.366 | 0.051 / -0.443 | 510 | 不过 |
| sweep-vixfix（按 CM_Williams_Vix_Fix 默认参数重建 + 持有 10 天） | 0.301 / 0.724 | 1.044 / 1.366 | -0.634 / -0.443 | 427 | 不过 |
| r2-credit-etf-momentum | 0.796 / 0.792 | 0.734 / 1.698 | 1.094 / -0.443 | 89 | 留出段不过，且交易数 <100 |

- 另 3 条不重算：p11-btc-mvrv（11 年 4 笔）、r3-btc-quarterly-basis（6 年 5 段持仓）交易数远低于 100，按现行规则直接 blocked；r2-conditional-volmanage 是纸面学术因子，lyra 12-04 复核已判 fail，能交易的 ETF 版 Sharpe 0.17。

lyra-killed.json 的 21 条是 lyra 用自己的证据和门杀的，没有本库的分段数字，不在本次范围。

## 数据与运行

- `download_data.sh DATA`（照抄 2026-12-05-0450）拉 Johnbrick123/sp500-data 的 prices.parquet、membership_intervals.parquet；需要 pandas、numpy、pyarrow。
- `python3 rescreen_gate02.py ../../ideas/catalog.json`
- `python3 recheck_gatev.py DATA [current|pit] [original|formation] [2.0|1.5]`（用 `lib1111.py` = 2026-11-11/lib.py 原样，门按 +0.2 在脚本里重算）
- `python3 rescreen_pre1031.py DATA`（用 `lib.py` = 2026-12-05-0450/lib.py 原样，门按 +0.2 在脚本里重算）

## 已知问题

- 机械重判靠正则读 notes，5 条格式特殊的手工读入（脚本里 MANUAL），r21 用 results json 全精度（PRECISE）。
- sweep-vixfix 原 sweep 代码不在仓库，这里是按默认参数重建的，不是原脚本。
- 退市股退市后收益按 0 处理（数据集无退市收益），同前几轮。
- 未做独立复核（recheck 本身就是对旧条目的复核）。
