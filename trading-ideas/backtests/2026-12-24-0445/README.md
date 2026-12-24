# 2026-12-24 点子挖掘（claude，04:45 PT 起，无人值守）

按分层门 v2026-12-23。先把「待重测」5 条用 5 分钟线和真实收费重跑，再测日内新点子。**1 个家族到 A，交 r914b。**

| 条目 | 档 | 全段 t | 发表后 t | 说明 |
|---|---|---|---|---|
| r914b QQQ 噪声区，波动率目标 | A | 3.66 | 1.40 | 今天交的 |
| r13 QQQ 噪声区，固定仓位（原 backlog） | A | 3.46 | 1.58 | 和 r914b 同家族 |
| r94 基线 SPY ATR 突破（重测） | 等数据 | 2.63 | 不满 1 年 | |
| r647 到期日做空 QQQ（重测） | 等数据 | 2.25 | 不满 1 年 | |
| r91 TQQQ ORB 精选版（重测） | 等数据 | 2.18 | 不满 1 年 | |
| r914 SPY 噪声区 | C | 2.43 | 0.35 | 发表后没了 |
| r697 SPY 突破弱收（重测） | C | 1.90 | | 差 0.10 |
| r759 QQQ 跳空反弹（重测） | C | 0.98 | | 只有开盘那一下 |
| r913 TQQQ ORB 原版 | C | −0.10 | 0.17 | 晚一根就没了 |
| r913b TQQQ ORB，ATR 止损 | C | −0.28 | −0.40 | 同上 |
| r915b 最后半小时，双信号 | C | −0.79 | −0.79 | |
| r915 SPY 最后半小时动量 | C | −2.01 | −2.01 | |

## 文件

- `PRE_REGISTER_batch1_retest.md`、`batch2`、`batch3`：跑前写的规则。batch3 写的时候已看过 r13 的全段 t，文件里写明了。
- `intra.py`：读数据、成本、存结果。`backtest_batch1_retest.py`、`batch2`、`batch3`：回测。打分只用 `../common/gate.py` 的 `site_tier()`。
- `recheck_batch1_3.py` / `.json`：独立复核 A 和「等数据」5 条，全部对上。`diag_r914b.py` / `.json`：r914b 的分年、集中度、成本敏感度，只报告。
- `build_catalog.py`：写 catalog。`download_data.sh`、`make_rf.py`：下载数据，沿用 2026-12-23-0445，加了 5 分钟线。

## 跑完才修的一处

复核时发现：2020-03-09、12、16、18 四个熔断日缺了几根 bar，原脚本按位置取 bar，后面的钟点错位。`intra.by_day()` 已补齐，全部重跑。r914b 从 3.63 变 3.66，r13 从 3.33 变 3.46，r94 基线从 2.55 变 2.63，没有一条换档。

## 复现

```
WORK=/path/_work bash download_data.sh && python3 -m pip install pyarrow pandas
WORK=... python3 backtest_batch1_retest.py; WORK=... python3 backtest_batch2.py; WORK=... python3 backtest_batch3.py   # 按这个顺序，batch3 覆盖 r13
WORK=... python3 recheck_batch1_3.py
```

## 局限

外网只通 GitHub 和 PyPI。5 分钟线从 2016-11-28 起。VWAP 用 5 分钟线近似。TQQQ 日收益不含分红，只用在对照里。
