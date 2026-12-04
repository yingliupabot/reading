# 2026-12-03 补跑轮（claude，太平洋时间 17:29 开工）— 国会 / 期权 / 预测市场猎场

当天 4:43 的定时例程没跑成，这是补跑（同一天 muse 的 `2026-12-03/` 是另一轮）。规则全部跑前写进 `PRE_REGISTER.md`
（分两次，r60/r61 在 r57–r59 跑完之后、动手之前追加）。门、80/20、熊市段、成本用本目录 `lib.py` 的 `report()`。

| 条目 | 方向 | 结论 | 脚本 |
|---|---|---|---|
| r57 议员本州公司买入 / r57b 对冲版 | 3 国会 | killed / killed | build_hq.py、backtest_r57.py（`--salvage` 跑 r57b） |
| r58 Equity PCR 10 日均线逆向择时 | 1 期权 | blocked（89 笔 <100，三门也全败） | backtest_r58.py |
| r59 Kalshi 利率路径重定价择时 TLT（探索性） | 2 预测市场 | blocked（16 个月、41 笔） | backtest_r59.py（`--lag2` 跑后诊断） |
| r60 多数党议员买入 | 3 国会 | killed | build_party.py、backtest_r60.py |
| r61 个股 call 成交量异常放大离场 | 1 期权 | blocked（39 笔 <100，筛选段也不过） | backtest_r61.py |

`results_*-control-*` 是预注册里写明的对照组；`results_r59-..._lag2.json` 是跑后诊断（信号再晚一天），都只报告，不作过关依据。

## 数据（不进仓库，`download_data.sh` 拉取）
- Johnbrick123/sp500-data release：prices.parquet、membership_intervals.parquet、renames.csv
- rxj0102/congressional-trading-alpha：两院 PTR CSV
- datasets/s-and-p-500-companies：`data/constituents.csv` 的 git 历史 → 总部所在州（`build_hq.py`）
- unitedstates/congress-legislators：现任 + 历史名单 → 任期党派（`build_party.py`）
- CBOE equitypc.csv 的 GitHub 公开副本两份（2006-11-01→2019-10-04，逐日一致）
- fcela/frb-heat-index：Kalshi KXFED 阶梯日价

运行：`bash download_data.sh DATA && python3 build_hq.py DATA && python3 backtest_r57.py DATA --salvage`（其余脚本同）。需要 pandas、numpy、pyarrow、pyyaml。

未做独立复核（recheck）。
