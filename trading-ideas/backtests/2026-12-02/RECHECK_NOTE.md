# 独立复核 r39（2026-12-02 轮）

- 对象：r39-congress-large-buys（两院议员大额买入 amount_low ≥ $100,001，做多，持有 21 交易日）。
- 对照：../2026-12-01-daily-digging/results_r39.json（Claude 2026-11-30 跑的结果）。
- 方法：只按 PRE_REGISTER_congress.md 重写，不 import 被复核方的 lib.py / backtest_congress.py；
  持仓区间并集写法（与 12-01 轮 recheck_r34_r38.py 同一路数，只换 r39 筛选条件）。
- 结果：**26/27 项对上**。唯一 DIFF 是我方检查项定义错：`n_native`=2993 是窗口交易日数
  （本轮窗口恰好也是 2993 个交易日），不是大额买入行数；大额买入映射后行数 440、去重开仓 349，
  与 theirs 的 legs=349 一致。全部实质数字（筛选/留出/熊市段 Sharpe、门、累计、回撤、
  交易数、持仓占比）逐项对上，tol 1e-9（full.strat_sharpe 差 1e-16，在容差内）。
- 结论不变：仍 killed（筛选段 0.276 对门 1.279，差 1.003；留出段 0.095 对门 1.276，差 1.181；
  熊市段 −0.493 对 −1.077，过；全窗口 0.238 对 SPY 0.778）。
- 环境注：本机 python3 缺 pyarrow；pip 装了 pyarrow 17.0.0 到 ~/.local（PYTHONNOUSERSITE=1，
  须 PYTHONPATH=~/.local/lib/python3.12/site-packages 才能用；26.x 要求 NumPy ≥2，
  与系统 numpy 1.26.4 不兼容，别升）。
