# backtests：点子库回测代码

点子库（`../ideas/catalog.json`）里 2026-10-31 以后测过的点子，回测代码都在这里。一轮一个文件夹，文件夹名是那一轮的日期。

## 每个文件夹里有什么

- `PRE_REGISTER*.md`：动手前写死的规则（信号、窗口、80/20 分割点、成本）。
- `lib.py`：那一轮用的共用函数：权重模拟、单边 5bps 成本、Sharpe（rf=0）、前 80% 筛选段 + 后 20% 留出段、熊市段（SPY 回撤 ≥20% 的时段，按日收益 √252）。它是当轮实际跑的那一版，各轮之间有改动，没有回头统一。
- `backtest_*.py`：每条点子自己的回测。文件名里的名字对应 catalog 里的 id。
- `results_*.json`：回测输出的数字，catalog 里的 Sharpe 就是从这里抄的。
- `recheck_*.py` / `recheck_*.json`：独立复核。不 import `lib.py`，从头重算一遍，对不上会写进 catalog 的 notes。
- `download_*.py` / `parse_*.py`：拉数据和解析的脚本。

## 过关门（2026-10-31 起）

策略 Sharpe ≥ 同期 SPY buy-and-hold Sharpe + 0.2（2026-12-05 起；此前各轮按 +0.5 判），且绝对值 > 0.6；筛选段和留出段都要过；熊市段 Sharpe 不低于同期 SPY。细则在仓库根目录 `AGENT.md`。

## 注意

- 这里只有代码、规则和结果，没有下载下来的数据（Yahoo 复权价、SEC EDGAR、FRED、CBOE）。脚本里 `_work/` 开头的路径是当时本机的缓存目录，要重跑得先用 `download_*.py` 把数据拉回来，再改路径。
- 已知问题都记在 catalog 对应条目的 notes 里，代码保持当时跑的样子，没有事后改：2026-11-06 之前月频策略的熊市段 Sharpe 用的是 √12；r16–r19 的 EDGAR 解析有 Q4I 前视问题；r21 之前按 frame 字段定年会丢非 12 月财年公司；r26 的 roll 扣费约漏 30% 月份。这些修正后判决都没变。
- 一次性的探针、抓网页的草稿、发布用的脚本不放这里。
- 2026 年 9 月那批有研读页的策略，代码在各自的文件夹里（如 `../cef/cef-discount-quintile/backtest.py`）。
