# backtests/2026-12-08-0343

2026-12-08 凌晨轮次（新门第一轮：全窗口 alpha t≥3 算 win、2–3 候选 + 留出段 alpha>0，回归扣国库券；见仓库根目录 AGENT.md「合规门」）。

## 结论
- **r104 Adaptive Asset Allocation：win**（t=3.11，留出段 alpha 年化 +0.02%）。研读笔记页：`trading-ideas/portfolio/adaptive-asset-allocation/`。
- r103 DVOL Fear Gauge：killed（t=1.65，留出段 alpha −32.54%/年）。
- r103b Fear & Trend 组合版（r103 抢救）：killed（t=1.21，留出段 alpha −19.02%/年）。
- r107 AlgoCrowding crypto overlay：探索性探针，放弃（成本前即跑输 BTC、12,257 次切换成本拖累 −99%）。

## 文件
- `PRE_REGISTER_r103.md` / `PRE_REGISTER_r103b.md` / `PRE_REGISTER_r104.md`：跑前写死的规则、窗口、分割点、成本、门。
- `backtest_r103.py` / `backtest_r103b.py` / `backtest_r104.py`：主回测（共用 `common_backtest.py`；门用 `../common/gate.py`，不另写）。
- `common_backtest.py`：本轮共用骨架（Yahoo 面板、熊市段、gate.evaluate 封装、结果写盘）。
- `download_algocrowd.py`：r107 探索性探针（Binance 1 小时 K 线拉取 + AlgoCrowding overlay 计算）。
- `algocrowd_summary.json`：r107 探针 headline 数字（小时序列是数据文件，不进仓库）。
- `compute_r104_tables.py`：r104 分段累计/年化/回撤表与成本敏感性（从 `weights_r104.csv` 重建）。
- `weights_r104.csv`：r104 每月权重（226 次再平衡 × 10 只 ETF，供复核与分段表重算）。
- `results_r103.json` / `results_r103b.json` / `results_r104.json`：gate.py 的 evaluate 输出原样 + 累计/年化/回撤。
- `results_r104_segments.json`：r104 分段累计/年化/回撤与成本敏感性（0/5/10bps）。
- `recheck_r104.py` / `recheck_r104.json` / `recheck_r104.log`：独立复核（statsmodels OLS + HAC Newey-West，不 import gate.py；17 项数字全部精确对上，log 是逐项比对记录）。`recheck_r104_fresh_data.log` 是在模拟仓库布局里重新拉数据跑的同一份复核：17/17 通过，累计收益漂移 7.4e-5（Yahoo 复权价微调），在 1e-3 容差内。
- `make_chart.py`：笔记页的图（另存一份在笔记页文件夹）。

## 数据（不进仓库）
- Yahoo 日频复权价（面板 CSV）、Deribit DVOL 日度、Binance 日/1 小时 K 线、Ken French 日度 RF：脚本在 `_work/` 缺失时自动重拉；`_work/` 与 `venv/` 不上传。
- 复现顺序：先跑各 `backtest_*.py`（自动拉数据），再跑 `recheck_r104.py`，最后 `compute_r104_tables.py` + `make_chart.py`。
