# backtests/2026-12-02 — 2026-12-02 daily-idea-digging round

0 合规。本轮无新回测（三个方向猎手 0 新候选）；唯一跑的代码是 r39 的独立复核。

## 文件

- `recheck_r39.py` — r39-congress-large-buys 的独立复核脚本。只按
  `trading-ideas/backtests/2026-11-30-1247/PRE_REGISTER_congress.md` 重写，
  不 import 被复核方的 lib.py / backtest_congress.py；持仓用区间并集显式构造。
- `recheck_r39.json` — 复核结果：27 项对照，26/27 对上（tol 1e-9）。
  唯一一项差异是我方检查项定义错（results 里的 n_native=2993 是窗口交易日数，
  不是大额买入行数）；实质数字全部对上，verdict 不变（仍 killed）。
- `RECHECK_NOTE.md` — 复核说明 + 环境注（pyarrow 17.0.0 需 PYTHONPATH）。

## 数据（不发，见 AGENT.md「回测代码」一节）

复核读 2026-12-01 轮的 `_work/data/`（rxj0102 国会 PTR + Johnbrick123 sp500-data，
本地路径 `hidden_files/2026-12-01-daily-digging/_work/data/`）；脚本里的数据路径
按 `_work/data/` 相对路径写，数据文件本身不进仓库。

## 猎手笔记（不发）

本轮三份猎手笔记在 `hidden_files/2026-12-02-daily-digging/`（HUNT_dir1_options.md、
HUNT_dir2_polymarket.md、HUNT_dir3_congress.md），按规矩不发仓库。
要点：方向 1 CBOE `?dt=` 取数桥断了（PCR 序列暂止于 2026-11-30）；
方向 2 r32 续接不跑（12-01 不是月末点，下一点 12-31）、Mar E 值 12.88bp 又回到阈值上方；
方向 3 证据 22→24、H.R. 11142 于 12-01 被撤下、全院未投票。
