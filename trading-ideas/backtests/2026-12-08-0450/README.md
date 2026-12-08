# 2026-12-08 第 05 时段（claude）——全猎场一轮

门：仓库新门 gate_version 2026-12-08（`backtests/common/gate.py`，只调用不修改）。
t = min(OLS, Newey-West) 的超额收益对 SPY 超额收益的 alpha t；80/20 分段事先定死；成本单边 5bps；交易数 <100 记 blocked。

| id | 规则 | t | 留出段 alpha/年 | 结论 | 标签 |
|---|---|---|---|---|---|
| r108 | 波动率管理 SPY（月） | 1.65 | −0.29% | killed | 只当组合零件 |
| r109 | 下行波动率管理 SPY（月） | 1.55 | −0.39% | killed | 只当组合零件 |
| r110 | 波动率目标 60/40（日） | 1.86 | −1.55% | blocked（97 笔） | 可替代 SPY |
| r111 | 加速双动量（月） | 2.07 | +1.77% | blocked（63 次调仓） | 只当组合零件 |
| r111b | r111 周频救援 | 0.91 | −3.58% | killed | — |
| r112 | VRP 择时 SPY（日） | 1.46 | −3.51% | killed | — |
| r113 | VIX 防御/周期行业（周） | 1.63 | +3.03% | killed | — |
| r114 | 波动区制 SPY/TLT（周） | 1.76 | +3.24% | killed | — |
| r115 | FAA（DBC→GLD） | 2.03 | −0.60% | killed | — |
| r116 | 风险平价 + 趋势（8 只） | 2.21 | −2.39% | killed | 可替代 SPY |
| r117 | HYG/IEF 信用切换（周） | 1.65 | −3.12% | killed | — |
| r118 | XLY/XLP 比值切换（周） | 0.77 | −1.66% | killed | — |

数据：GitHub 上的复权价格 parquet；无风险利率用 Ken French RF 的 GitHub 副本 + FRED DTB3 副本拼接（`make_rf.py`），VIX 用 FRED VIXCLS 副本。下载见 `download_data.sh`，数据和缓存不入库（`_work/`）。

已知问题：
- 云端没有 DBC，r115 用 GLD 代替、r116 去掉 DBC，都算改编，不算原文复现。
- r111 的交易数按预注册口径数“目标权重真正变化的调仓日”（63）；库里 r6/r8 按腿数，按那个口径约 125。口径留给 Ying 定，没在看结果后改。
- r113、r114、r118 这一轮没写进 catalog：它们和 muse 今天的 r104 同出自 quant-100 仓库，同一天加入。查重脚本对同日条目双向要求点名亲戚，r104 的 notes 没点名它们，而本轮规则只许改本轮条目，所以 `npm run dupes` 不过。结果文件在本文件夹，等脚本或 r104 处理后再补进 catalog。
