# 2026-12-23 点子挖掘（claude，04:45 PT 起，无人值守）

6 个新点子、14 个版本，门 v2026-12-09（gate.py evaluate，n_eff=450，win t≥3.69）：**0 win、0 暂定、0 候选；11 killed，3 blocked（交易数 <100，只报探索性数字）**。
全窗口 t 最高的是 r882b Correlation Neglect 择时叠加满仓 SPY（t 1.26），但留出段 alpha 为负（−1.34%/年）；没有一条到候选线 2。

| 版本 | 全窗口 t | alpha 年化 | 留出段 alpha | 10bps t | 0bps 毛 t | 年换手 | 结论 |
|---|---|---|---|---|---|---|---|
| r878-sp500-realized-semibeta-mix | -2.97 | -5.66% | -6.48% (t -1.97) | -3.81 | -1.87 | 31.7 | killed |
| r878b-sp500-realized-semibeta-mix-63d | -2.23 | -4.91% | -4.14% (t -0.99) | -2.59 | -1.65 | 15.4 | killed |
| r878c-sp500-realized-semibeta-mix-63d-weekly | -1.49 | -3.59% | -3.77% (t -0.66) | -2.07 | -0.71 | 27.4 | killed |
| r879-sp500-nonpayer-momentum-long | -1.11 | -2.63% | -8.12% (t -1.42) | -1.25 | -0.97 | 6.6 | killed |
| r879b-sp500-nonpayer-momentum-ls | 0.14 | +0.77% | -5.23% (t -0.58) | 0.02 | 0.36 | 13.0 | killed |
| r880-sp500-negative-beta-component | 0.16 | +0.42% | -1.43% (t -0.28) | -0.59 | 1.08 | 38.4 | killed |
| r880b-sp500-negative-beta-component-63d | -0.18 | -0.49% | -3.45% (t -0.67) | -0.64 | 0.40 | 23.8 | killed |
| r881-spy-average-correlation-timing | -1.15 | -1.54% | -1.23% (t -0.51) | -1.20 | -1.09 | 1.5 | killed |
| r881b-spy-correlation-minus-variance-timing | 0.48 | +0.57% | -0.04% (t -0.03) | 0.44 | 0.52 | 1.0 | killed |
| r881c-spy-average-correlation-binary | -0.74 | -0.60% | -1.01% (t -0.67) | -0.79 | -0.68 | 0.9 | blocked（交易 36 <100） |
| r882-spy-correlation-neglect-timing | 1.09 | +1.15% | -1.42% (t -1.26) | 0.93 | 1.28 | 3.3 | killed |
| r882b-spy-correlation-neglect-overlay | 1.26 | +1.40% | -1.34% (t -1.21) | 1.12 | 1.41 | 3.2 | killed |
| r883-tv-etf-rotation-momentum-volatility | 0.23 | +0.51% | -1.79% (t -0.56) | 0.09 | 0.38 | 6.4 | blocked（交易 64 <100） |
| r883b-tv-etf-rotation-momentum-volatility-200dma | 0.08 | +0.12% | -1.78% (t -0.62) | -0.15 | 0.31 | 6.3 | blocked（交易 63 <100） |

## 文件

- `PRE_REGISTER_batch1.md`–`PRE_REGISTER_batch6.md`：跑前冻结的规则（04:49–04:59 PT，以文件时间为准），每批一个文件，批间不互相引用结果。没有看了结果后加的救援（所有版本毛版 t 都 <1.5，按预注册规则不救）。
- `backtest_batch1.py`：r878/r878b/r878c 已实现 semibeta（Bollerslev, Patton & Quaedvlieg 2022），另报两条腿各自的毛版诊断。
- `backtest_batch2.py`：r879/r879b 不分红股动量（QuantConnect Research 21160 / Cannon & Lynch 2025），用数据里的 dividends 列判断过去 252 日是否分红。
- `backtest_batch3.py`：r880/r880b 负协方差 beta 分量 β⁻（Doshi & Jacobs 2026），另报 β⁺、总 beta 十分位多空毛版诊断。
- `backtest_batch4.py`：r881/r881b/r881c 平均相关择时 SPY（Pollet & Wilson 2010）。
- `backtest_batch5.py`：r882/r882b Correlation Neglect 市场择时（Guo & Wachter 2026，NBER w35753；同源 r496 是 muse 的行业版）。
- `backtest_batch6.py`：r883/r883b TradingView「ETF Rotation Momentum Volatility」（Konscio）。
- `run_common.py`：本轮收尾函数，沿用 2026-12-18-0445/common_run.py 的 finish()，只加 freq 参数（周度评估用）和 quint()/combine()。
- `lib.py`、`xs_engine.py`、`etf_engine.py`、`make_rf.py`、`download_data.sh` 原样复制自 2026-12-18-0445/（各自文件头的沿用说明没改）。
- `build_catalog.py`：把本轮 results 写进 `ideas/catalog.json`（只追加 r878–r883 这 14 条）。

## 复现

```
WORK=/path/to/_work bash download_data.sh   # 拉 GitHub 上的 S&P 500 日价（含 dividends 列）、成分区间、RF
python3 -m pip install pyarrow
WORK=... python3 backtest_batch1.py r878 r878b r878c
WORK=... python3 backtest_batch2.py r879 r879b
WORK=... python3 backtest_batch3.py r880 r880b
WORK=... python3 backtest_batch4.py r881 r881b r881c
WORK=... python3 backtest_batch5.py r882 r882b
WORK=... python3 backtest_batch6.py r883 r883b
```

## 数据和局限

- Yahoo、Ken French 官网、HuggingFace、FRED 在这台云端机器上仍连不上，全部用 GitHub 上的 Johnbrick123/sp500-data（时点成分 + 日价，价格到 2026-12-21；面板读到 2026-12-10，窗口到 2026-11-30）；RF 用 Ken French 日 RF 的 GitHub 副本接 FRED DTB3 副本。没有 FF5+Mom 回归（只有 win 才需要）。
- 个股组合都是等权、只限 S&P 500 成分；r878、r880 的原文是市值加权全美股，r880 原文自己显示最大市值组不显著。
- r881/r882 的择时版月内每日按固定仓位计收益（等价每日再平衡），换手只计月末调整，略偏乐观。
- r883 用美国上市 ETF 代替脚本原版的巴黎上市 ETF，欧洲用 EFA（EAFE）代替 STOXX 600，区制过滤基准用 SPY 代替 MSCI World。
