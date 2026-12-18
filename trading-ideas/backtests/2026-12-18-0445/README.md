# 2026-12-18 点子挖掘（claude，04:45 PT 起，无人值守）

5 个新点子、12 个版本，门 v2026-12-09（gate.py evaluate，n_eff=450，win t≥3.69）：**0 win、0 暂定、0 候选，12 个全部 killed**。
全窗口 t 最高的是 r679c 低价股只做多（t 0.31），而且它的超额主要来自 1.31 的 beta；没有一条接近候选线。

| 版本 | 全窗口 t | alpha 年化 | 留出段 alpha | 10bps t | 0bps 毛 t | 年换手 | 结论 |
|---|---|---|---|---|---|---|---|
| r676-sp500-anomaly-driven-demand | -0.95 | -1.71% | -3.06% (t -1.16) | -2.18 | 0.53 | 43.8 | killed |
| r676b-sp500-anomaly-driven-demand-entries | -0.33 | -0.68% | -2.76% (t -0.82) | -1.28 | 0.84 | 38.1 | killed |
| r676c-sp500-anomaly-driven-demand-first6d（救援） | -1.63 | -1.75% | -3.24% (t -1.57) | -3.81 | 0.67 | 48.1 | killed |
| r677-sp500-range-vol-of-vol | -2.03 | -2.97% | -1.04% (t -0.38) | -3.33 | -0.39 | 38.0 | killed |
| r677b-sp500-range-vol-of-vol-63d | -1.28 | -2.12% | +3.23% (t 1.07) | -1.91 | -0.35 | 20.6 | killed |
| r678-sp500-idiosyncratic-skewness | -0.68 | -0.88% | -1.27% (t -0.58) | -1.00 | 0.02 | 8.3 | killed |
| r678b-sp500-idiosyncratic-skewness-long | -0.69 | -1.07% | -1.65% (t -0.50) | -0.83 | -0.56 | 4.1 | killed |
| r679-sp500-nominal-price | -2.11 | -5.74% | -10.38% (t -2.12) | -2.19 | -1.86 | 3.9 | killed |
| r679b-sp500-nominal-price-long | -3.76 | -4.15% | -6.56% (t -2.43) | -3.84 | -3.68 | 1.8 | killed |
| r679c-sp500-low-nominal-price-long（反号救援，事后） | 0.31 | +0.83% | +3.19% (t 0.62) | 0.27 | 0.35 | 2.0 | killed |
| r680-sp500-corwin-schultz-spread | -3.32 | -7.99% | -2.74% (t -0.67) | -3.91 | -2.53 | 28.1 | killed |
| r680b-sp500-corwin-schultz-spread-63d | -2.92 | -8.14% | -4.19% (t -0.80) | -3.16 | -2.50 | 13.2 | killed |

另有 `results_diag-sp500-equal-weight-all.json`：全部当期成分等权的诊断序列（t −0.75），给 r679c 当对照，不算试验、不进点子库。

## 文件

- `PRE_REGISTER_batch1.md`（04:49 冻结）、`PRE_REGISTER_batch2.md`（04:54 冻结）：跑前冻结的规则。`PRE_REGISTER_rescue.md`：看了结果后加的两个救援（r676c 04:52、r679c 04:54 冻结），试验数如实加 1。
- `backtest_batch1.py`：r676/r676b/r676c、r677/r677b、r678/r678b。13 个特征的算法原样抄自 `2026-12-17-0445/backtest_batch2.py`。
- `backtest_batch2.py`、`run_r679c.py`：r679/r679b/r679c、r680/r680b 和等权诊断。
- `lib.py`、`etf_engine.py`、`xs_engine.py`、`common_run.py`、`make_rf.py`、`download_data.sh` 原样复制自 `2026-12-17-0445/`，没有改动。
- `build_catalog.py`：把本轮 results 写进 `ideas/catalog.json`（只追加 r676–r680 这 12 条）。

## 复现

```
WORK=/path/to/_work bash download_data.sh   # 拉 GitHub 上的 S&P 500 日价、成分区间、RF
python3 -m pip install pyarrow              # 读 parquet 需要
python3 backtest_batch1.py r676 r676b r676c r677 r677b r678 r678b
python3 backtest_batch2.py r679 r679b r680 r680b
python3 run_r679c.py
```

## 数据和局限

- Yahoo（query1/query2.finance.yahoo.com）、Ken French 官网（mba.tuck.dartmouth.edu）、HuggingFace 今天在这台云端机器上仍然连不上（代理 403），所以全部用 GitHub 上的 Johnbrick123/sp500-data（时点成分 + 日价 OHLCV，数据到 2026-12-16）；RF 用 Ken French 日 RF 的 GitHub 副本接 FRED DTB3 副本。没有 FF5+Mom 回归。
- 个股组合都是等权、只限 S&P 500 成分，和多数原文的全美股、市值加权不同。
- r676 原文用 209 个 Chen-Zimmermann 异象，这里只有 13 个自建价格/成交量特征；全文没读到，按摘要实现。
- r677 原文用期权隐含波动率，这里用日高低价区间代替。
- r679/r680 用的是未复权的 close/high/low 列；r680 拆股当天那一对价格比剔除。
