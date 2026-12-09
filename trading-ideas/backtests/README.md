# backtests：点子库回测代码

点子库（`../ideas/catalog.json`）里 2026-10-31 以后测过的点子，回测代码都在这里。一轮一个文件夹，文件夹名是那一轮的日期。

## 每个文件夹里有什么

- `PRE_REGISTER*.md`：动手前写死的规则（信号、窗口、80/20 分割点、成本）。
- `lib.py`：那一轮用的共用函数：权重模拟、单边 5bps 成本、Sharpe（rf=0）、前 80% 筛选段 + 后 20% 留出段、熊市段（SPY 回撤 ≥20% 的时段，按日收益 √252）。它是当轮实际跑的那一版，各轮之间有改动，没有回头统一。
- `backtest_*.py`：每条点子自己的回测。文件名里的名字对应 catalog 里的 id。
- `results_*.json`：回测输出的数字，catalog 里的 Sharpe 就是从这里抄的。
- `recheck_*.py` / `recheck_*.json`：独立复核。不 import `lib.py`，从头重算一遍，对不上会写进 catalog 的 notes。
- `download_*.py` / `parse_*.py`：拉数据和解析的脚本。

## 过关门（v2026-12-09 起）

一道门加一个标签。门：策略扣成本收益对同期 SPY buy-and-hold 回归，策略和 SPY 都先减国库券利率，全窗口 alpha 的 t 值（OLS 与 Newey-West 取小）≥ max(3.0, Bonferroni 单侧 N_eff) 才算 win（N_eff 不传时阈值退回 3.0）；3.0 ≤ t < Bonferroni 门记 provisional（暂定 win，须补齐 DSR/SPA 后才能升 win）；2 到 3 记候选、不到 2 判 killed；且留出段（月度后 30%、其余后 20%，分割点事先定死）须同时满足 alpha > 0、alpha t ≥ 1.0、留出段 Sharpe > 0，任一不过判 killed。另加只报告、不进判定的三项：FF5+Mom 回归（全窗口 FF alpha t < 2.0 时记 factor_tilt）、NW 敏感性（Andrews 带宽/QS 核/预白化 t、block bootstrap p）、DSR/SPA/PBO（矩阵攒够之前为 None）。成本：基准单边 5bps，win 须过 10bps 压力测试（20bps 下不过只降级标注）；空头腿按 max(实际借券费率, GC 下限 0.5%/年）计提，费率 > 5%/年或不可借判 killed。算 t 值和判定一律用 `common/gate.py`（`common/test_gate.py` 是自检，`common/trials.py` 是 DSR/SPA/PBO/walk-forward，`common/factors.py` 是 FF5+Mom 加载器）。标签：全窗口 Sharpe ≥ SPY + 0.2 且熊市段不输 SPY 的标「可替代 SPY」，否则「只当组合零件」。细则在仓库根目录 `AGENT.md`。

此前各轮用的门：2026-10-31 起 Sharpe ≥ SPY + 0.5 且 > 0.6、筛选段和留出段都要过、熊市段不低于 SPY；2026-12-05 起 +0.5 降为 +0.2；2026-12-08 起 alpha-t 门（t ≥ 3、留出段 alpha > 0）。旧文件夹里的代码和结果按当时的门，不改。

## 注意

- 这里只有代码、规则和结果，没有下载下来的原始数据（Yahoo 复权价、SEC EDGAR、FRED、CBOE）。但从 v2026-12-09 起，每轮回测要把**衍生收益序列**写进当轮目录：`returns_<id>.csv`（date,strategy,spy 三列，策略与 SPY 收益对齐），供 `common/build_trial_matrix.py` 拼成 T×N 试验矩阵（DSR/SPA/PBO 用）。衍生收益序列不是下载的原始数据，可以入库；原始数据仍不入库。脚本里 `_work/` 开头的路径是当时本机的缓存目录，要重跑得先用 `download_*.py` 把数据拉回来，再改路径。
- RF 与因子下载/缓存约定：Ken French（RF、FF5、Mom）一律官网直下 zip、缓存优先（有缓存就不下载）；官网不可达时 RF 回退 FRED DTB3/252（整段，须在结果里写明 `rf_source="fred-dtb3"`，口径是 3 个月票据、不是 1 个月）；无缓存且下载失败时抛错，不静默用旧数据。因子文件通常滞后约 5 周（日度）/1 个月（月度），文件之后沿用最后一个值补，并在结果里报补值期数（`rf_periods_filled` / `factors_for_periods` 的 filled）。因子频率须与策略频率一致（月频用月度因子、日频用日度因子），FF 回归的市场因子用 Mkt-RF（不是 SPY 超额收益）。实现见 `common/gate.py`（`load_rf_daily`/`load_rf_daily_with_source`）与 `common/factors.py`。
- 两轮 lib 收敛约定（2026-12-08-0450 `lib.py` 与 2026-12-08-0343 `common_backtest.py` 同一套，别各写各的）：切分比例按频率（月度 0.7、其余 0.8），取整一律 `int()` 向下取整；成本参数化并跑 5/10/20bps 三档（`run_cost_stress` / `run_cost_tiers`，10bps 不过判 killed、20bps 不过只降级标注）；每轮写 `returns_<id>.csv`；FF 回归与借券费计提走同一钩子（GC 下限 0.5%/年，> 5%/年或不可借判 killed）。历史轮次的 lib 拷贝冻结，不 retrofit。
- 价差表：`common/spreads.csv`（ETF 中位价差，注明来源与日期）；超过 90 天未更新、或 ETF 不在表里，一律默认用保守 20bps。
- 已知问题都记在 catalog 对应条目的 notes 里，代码保持当时跑的样子，没有事后改：2026-11-06 之前月频策略的熊市段 Sharpe 用的是 √12；r16–r19 的 EDGAR 解析有 Q4I 前视问题；r21 之前按 frame 字段定年会丢非 12 月财年公司；r26 的 roll 扣费约漏 30% 月份。这些修正后判决都没变。
- 一次性的探针、抓网页的草稿、发布用的脚本不放这里。
- 2026 年 9 月那批有研读页的策略，代码在各自的文件夹里（如 `../cef/cef-discount-quintile/backtest.py`）。
