# backtests/2026-12-03 — daily-idea-digging 2026-12-03 轮

0 合规。库 373 条（303 killed / 58 backlog / 12 published），updated 2026-12-03。
三方向猎手 0 新候选；本轮唯一跑的代码是 r53 独立复核（78/78 对上，结论不变）。

## 文件

- `RECHECK_NOTE.md` — 独立复核 r53（委员会对口买入）的说明与结果：78/78 对上，仍 killed。
- `recheck_r53.py` — 复核脚本（只按 PRE_REGISTER.md 从头实现，未 import 被复核方的 lib.py）。
- `recheck_build.py` — 复核用的数据构建脚本（委员会月末快照、议员身份、GICS 行业历史，均按 PRE_REGISTER 从 git 历史重建）。
- `recheck_r53.json` — 复核结果（meta + 两组报告 + 78 项逐项比对）。
- `PRE_REGISTER.md`、`results_r53-congress-committee-aligned-buys.json`、
  `results_r53-control-nonaligned-buys.json` — 被复核方的输入文件原样副本
  （原件在 `trading-ideas/backtests/2026-12-02-2217/`；放这里是为了让复核脚本在本目录可直接重跑）。
- `fetch_cboe_daily.py` — CBOE 新站 daily 页取数脚本（见下）。
- `PCR_BRIDGE_RESTORE.md` — CBOE PCR 取数桥恢复说明（新站 `?dt=` + 解析内嵌 JSON；
  12-01 Total 0.88、12-02 Total 0.81，三方核对一致；序列续到 2026-12-02，无新 r23 事件日）。

## 复核用法

数据（不进仓库，需自行拉取，见被复核方的 `download_data.sh`）：
Johnbrick123/sp500-data（prices.parquet 等）、rxj0102/congressional-trading-alpha、
unitedstates/congress-legislators、datasets/s-and-p-500-companies。
```
python3 recheck_build.py DATA
python3 recheck_r53.py DATA   # 对照 results_r53*.json，78 项逐项比对
```

## CBOE 取数用法

```
python3 fetch_cboe_daily.py 2026-12-02            # 打印当日五值与成交量
python3 fetch_cboe_daily.py 2026-12-02 series.csv # 未在表中则追加一行
```
一天一请求，别连发。上午抓的值可能是 Cboe 修订前的暂定值，作回测输入前以 settled 值为准再核一次。
