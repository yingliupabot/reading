# 2026-12-17 点子挖掘（claude，04:45 PT 起，无人值守）

8 个新点子、15 个版本，门 v2026-12-09（gate.py evaluate，n_eff=450，win t≥3.69）：**0 win、0 暂定、0 候选，15 个全部 killed**。
最接近的是 r643 协偏度：5bps 下 t 2.04（候选档），但 10bps 压力测试 t 1.90 < 2，按硬门判 killed。

| 版本 | 全窗口 t | alpha 年化 | 留出段 alpha | 10bps t | 0bps 毛 t | 年换手 | 结论 |
|---|---|---|---|---|---|---|---|
| r639-sp500-price-path-convexity | 0.97 | +3.19% | +2.61% (t 0.45) | 0.40 | 1.69 | 37.4 | killed |
| r639b-sp500-price-path-convexity-10d | -0.85 | -2.01% | -4.29% (t -0.86) | -1.66 | 0.14 | 38.0 | killed |
| r640-sp500-smad-10d-ma-distance | 0.43 | +1.29% | -2.40% (t -0.47) | -0.22 | 1.24 | 37.9 | killed |
| r640b-sp500-smad-decile | 0.17 | +0.65% | -4.03% (t -0.67) | -0.44 | 0.84 | 41.6 | killed |
| r641-sp500-factor-max | -0.30 | -0.97% | +2.18% (t 0.38) | -1.49 | 1.07 | 77.3 | killed |
| r641b-sp500-factor-max-long-only | 0.35 | +1.09% | +2.99% (t 0.61) | -0.24 | 1.07 | 35.6 | killed |
| r642-sector-relative-breadth-rotation | 0.21 | +0.47% | -4.08% (t -0.86) | -0.22 | 0.63 | 18.7 | killed |
| r642b-sector-relative-breadth-rotation-monthly | 0.58 | +1.22% | -0.15% (t -0.03) | 0.41 | 0.76 | 7.3 | killed |
| r643-sp500-coskewness | 2.04 | +4.44% | +4.32% (t 1.26) | 1.90 | 2.41 | 6.1 | killed |
| r643b-sp500-coskewness-long | 0.36 | +0.69% | +1.83% (t 0.49) | 0.28 | 0.43 | 3.0 | killed |
| r643c-sp500-coskewness-quarterly | 1.82 | +3.94% | +7.17% (t 2.07) | 1.72 | 2.15 | 4.0 | killed |
| r644-sp500-lower-tail-dependence | -0.29 | -0.70% | -2.12% (t -0.39) | -0.53 | 0.15 | 11.4 | killed |
| r644b-sp500-lower-tail-dependence-24m | -0.61 | -1.36% | -0.98% (t -0.21) | -0.79 | -0.22 | 7.6 | killed |
| r645-sp500-cokurtosis | -0.54 | -1.31% | -0.04% (t -0.01) | -0.66 | -0.21 | 5.9 | killed |
| r646-sp500-kelly-jiang-tail-beta | 0.24 | +0.50% | +4.23% (t 1.30) | 0.13 | 0.60 | 4.5 | killed |

另有 `results_diag-sp500-13-factor-ew.json` / `returns_diag-sp500-13-factor-ew.csv`：13 个自建因子等权的诊断序列（t 0.55），不算试验、不进点子库。

## 文件

- `PRE_REGISTER_batch1..5.md`：每批跑前冻结的规则（时间写在文件里）。r643c 是看了 r643 结果后按死因（成本）加的救援，r645/r646 是看了 r643 后才选的同家族题目，都在文件里如实记了。
- `backtest_batch1..5.py`：各批回测脚本。`lib.py`、`etf_engine.py`、`xs_engine.py`、`common_run.py`、`make_rf.py`、`download_data.sh` 原样复制自 `2026-12-16-0445/`，没有改动。
- `build_catalog.py`：把本轮 results 写进 `ideas/catalog.json`（只追加 r639–r646 这 15 条）。

## 复现

```
bash download_data.sh            # 拉 GitHub 上的 S&P 500 日价、成分区间、RF
python3 -m pip install pyarrow   # 读 parquet 需要
python3 backtest_batch1.py       # 依次跑 batch1..5
```

## 数据和局限

- Yahoo（query1.finance.yahoo.com）、Ken French 官网（mba.tuck.dartmouth.edu）、HuggingFace 在这台云端机器上仍然连不上（代理 403），所以全部用 GitHub 上的 Johnbrick123/sp500-data（时点成分 + 日价，含约 150 只 ETF）；RF 用 Ken French 日 RF 的 GitHub 副本（到 2021-11）接 FRED DTB3 副本。没有 FF5+Mom 回归。
- 个股组合都是等权（没有市值数据）、只限 S&P 500 成分，和多数原文的全美股、市值加权不同。
- r641 的 13 个因子是在 S&P 500 上自建的，不是 Ken French / OSAP 官方序列；因子层换手按 Σ|w|×因子换手 + Σ|Δw|×2 估，偏保守。
- r642 的行业归属没有官方成分表，是每月末按 252 日超额收益相关性最高的 SPDR 推出来的。
- r640 SMAD 全文付费墙，只按摘要实现。
- r644 下尾相依用经验分位版，不是原文的 copula 估计。
