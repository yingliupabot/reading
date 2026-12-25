# 2026-12-25 点子挖掘（claude，04:45 PT 起，无人值守）

按分层门 v2026-12-23。**交 r943（IEF 月末最后 3 天，B）。**

| 条目 | 档 | 全段 t | 发表后 t | 说明 |
|---|---|---|---|---|
| r943 IEF 月末最后 3 天 | B | 2.76 | 1.43 | 今天交的 |
| r948 商品 basis-momentum + 偏度各一半 | 等数据 | 3.11 | 今天才拼的 | r944、r945 的抢救版；数据只到 2024-03，不能交 |
| r942 TLT 月末最后 3 天 | C | 2.38 | 0.88 | 卡在发表后 |
| r947 Carver 趋势 + carry，美国期货 | C | 2.05 | 自改标的 | 自改的要 3；2016 年以后只有 0.70 |
| r945 商品偏度 | C | 1.97 | 1.36 | 差 0.03 |
| r944 basis-momentum | C | 1.96 | 1.93 | 差 0.04 |
| r946 商品 carry × 动量双排序 | C | 0.12 | 0.08 | 换手太高 |
| r19-commodity-carry（旧 backlog 解封） | C | −1.39 | −1.50 | 毛收益就是负的 |

## 文件
- `PRE_REGISTER_batch1.md`（美债月末）、`batch2`（期货）、`rescue`（抢救）：跑前写的规则。
- `lib.py`：ETF 数据、`judge()` 包装、写结果。`futures_lib.py`：期货数据、成交和成本、`site_tier()`。
- `backtest_batch1.py`、`backtest_batch2.py`、`backtest_rescue.py`；`recheck_r943.py`、`recheck_r948.py`：独立复核；`diag_r943.py`：诊断，只报告；`build_catalog.py`：写 catalog。
- `download_data.sh`、`make_rf.py`：下载，沿用 2026-12-24-0445，加了期货仓库。

## 新数据：美国期货日线
`robcarver17/pysystemtrade` 公开仓库的 `data/futures`：约 250 个合约的在手价、近（远）一档价、下一档价、复权连续价、滑点和佣金，到 2024-03-28。以前卡在「没有连续期货、没有两档价格」的 backlog 可以用它测（r120、r211、r912、r937 等），但数据停在 2024-03，要交 OMS 得换新数据。

## 跑完才知道、没改的事
- r944 复核的 t 是 1.88，原脚本 1.96，差 0.08，来自几段缺价怎么补；两边都不到 2，不影响档。r948 复核 3.03，原脚本 3.11，也在 0.1 以内，但离 3 很近。

## 复现
```
WORK=/path/_work bash download_data.sh && python3 -m pip install pyarrow pandas statsmodels
export WORK=... PST=.../pysystemtrade; python3 backtest_batch1.py; python3 backtest_batch2.py; python3 backtest_rescue.py; python3 recheck_r943.py; python3 recheck_r948.py; python3 diag_r943.py
```
