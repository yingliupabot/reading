# 2026-12-14 legacy_win 复核

三条 v2026-09 旧门 win（momentum-regime-overlay、r3-fallen-angels、r5-cef-discount-quintile）按现行门 v2026-12-09 的事后复核。规则沿用原版，不调参。

- `PRE_REGISTER_<id>.md`：动手前写死的窗口、分割点、成本口径。
- `bt_mro.py` / `bt_fa.py` / `bt_cef.py`：各条的回测，判定走 `../common/gate.py` 的 `evaluate()`（`n_eff=450`）；`lib_recheck.py` 是这一轮的对齐/落盘小库。
- `orig_cef_backtest.py`：r5 原始脚本（2026-09，原样，只改了数据路径），`bt_cef.py` 用它复现旧窗口发布数字。
- `recheck_all.py` / `recheck_all.json`：独立复核，不 import gate.py / lib，用 statsmodels 从原始数据重算；与主脚本全部对上。
- `results_<id>.json`：判定结果；`*_oldwindow.json` 是旧窗口对账，`*_sensitivity.json` 只报告、不进判定。
- `returns_<id>.csv`：衍生收益序列（date,strategy,spy）。
- `download.py`：拉 Yahoo 复权价到 `_work/`。数据不入库：`_work/px_etf.csv`、`_work/px_cef.csv`、`_work/ff5_daily.csv` 等（Ken French）、`_work/cef_orig/data/`（2026-09 下载的 CEFConnect 周频折价与当时的 Yahoo 价格；CEFConnect 2026-12-14 对本机返回 blocked，没有刷新）。

结果：momentum-regime-overlay killed（t 0.48）；r5-cef-discount-quintile killed（t 1.43）；r3-fallen-angels 机械判定 blocked（1 笔交易 <100），2026-12-14 用户交给 muse 定，muse 定买入持有类不适用交易数下限，catalog 记 killed（t 0.36）。
