# 交接核对 — r129-shortinterest（ShortInterest：做空比率截面多空）

- 交接日期：2026-12-10
- catalog：`trading-ideas/ideas/catalog.json`，条目 `r129-shortinterest`，`verdict: win`，`gate_version: v2026-12-09`，`deployment: research_win`
- 研读笔记页：`trading-ideas/factors/shortinterest/index.html`
- 回测代码：`trading-ideas/backtests/2026-12-10/`（PRE_REGISTER_osap_rescreen.md、screen_osap_v2026-12-09.py、recheck_shortinterest.py、recheck_shortinterest_5bps.json、recheck_shortinterest_10bps.json、recheck_shortinterest_ff6.json、osap_rescreen_v2026-12-09.csv）
- 交接状态：`blocked_no_data`（第 2 项过不了；第 5 项也过不了）

## 清单（每项：过 / 不过 / 不适用 + 依据）

1. **门结论：过。** catalog `verdict` 是 `win`，`gate_version` 是现行门 v2026-12-09。`gate.py` 的 `evaluate()` 输出原样在结果文件里：全窗口 alpha 年化 +14.22%、t_ols 5.25 / t_nw 4.59（门 3.69，N_eff=450）；留出段 alpha 年化 +18.01%、t=2.89、Sharpe 0.59；10bps 压力档 t=4.21（win），20bps 档 t=3.43（降级标注）；FF6 alpha 年化 +13.0%、t_nw 4.30（`factor_tilt=false`）。结果来源：`trading-ideas/backtests/2026-12-10/osap_rescreen_v2026-12-09.csv`（ShortInterest 行）与 `recheck_shortinterest_5bps.json` / `recheck_shortinterest_10bps.json`。
2. **数据新鲜度：不过。** 信号所需数据的最后一期是 2025-12（OSAP PredictorLSretWide.parquet，2026.10 版），距交接日 2026-12-10 已 11 个月，超过 3 个月上限。以后能否按同一口径继续拿到：取决于 OSAP 出新版（2026.10 版之后未出），且原始信号需 Compustat 做空数据（付费），无免费更新路径。**过不了就不交。**
3. **冻结代码：待补。** 策略代码与输入数据随本轮发布到 `trading-ideas/backtests/2026-12-10/`；git commit hash 待发布后填入此处。信号规则的人话版见研读笔记页「策略是什么」一节：每月末按 Compustat 做空比率（short interest / shares outstanding）把股票分五组，等权做多最低组、做空最高组，持有 1 个月。
4. **独立复现：过。** `recheck_shortinterest.py` 不 import `gate.py`，用 statsmodels OLS + HAC（Newey-West）独立算，独立重拉 Yahoo SPY 月线、独立复利 Ken French 日度 RF：5bps t_gate 4.60（OLS 5.26 / NW 4.60）、alpha 年化 +14.25%；留出段 alpha 年化 +18.07%、t=2.90。与主回测的差：t 差 0.01（≤0.1），alpha 年化差 0.03pp（≤0.2pp）。10bps t_gate 4.21、alpha 年化 +13.05%，与主回测一致。容差内对上。
5. **能不能下单：不过。** 每条腿：策略是全市场截面多空，每月需同时持有最低做空比率五分位的多头和最高五分位空头（数百只股票），散户没有工具原样执行；机构执行也需逐只借券。最小资金量：未测算，数百只腿 + 月频全仓轮动，小资金不现实。空头可借性与实际借券费：**未知**——模型只按 GC 下限 0.5%/年扣借券费；做空比率最高的股票恰恰是最难借、最贵的，实际费率可能 >5%/年（按清单 >5%/年或不可借 → 不交）。成本假设：单边 5bps，与 `common/spreads.csv` 的惯例一致；换手率 24/年、年化成本拖累 170bp/年（5bps 档，含借券费）。
6. **预定 kill 条件（写死数字，给下一步用）：**
   - K1：连续 3 个月 alpha（对 SPY，日收益回归月度口径）为负 → 停。
   - K2：自上线起最大回撤超过回测最大回撤 −27.72% → 停。
   - K3：单笔成交价偏离回测假设 > 20bps，或累计 3 笔偏离 > 10bps → 停。
   - K4：实际借券费 > 5%/年，或实际换手、成本持续超过假设 2 倍 → 停。
   - K5：信号数据连续 2 个月拿不到 → 暂停，超过 6 个月 → 停。
7. **风险说明：** 最大回撤 −27.72%（SPY −50.78%）；熊市段 Sharpe 0.46 对 SPY −0.46（熊市段跑赢）；FF6 因子暴露：Mkt-RF beta −0.477、SMB −0.599、HML +0.153、RMW +0.176、CMA +0.022、Mom −0.031，`factor_tilt=false`（FF6 alpha t=4.30）；标签「只当组合零件」（全窗口 Sharpe 0.58 < SPY 0.77+0.2）；已知警告：212 个异象里筛出的第 2 名（多重检验/选择偏差，显著性要打折）；数据止于 2025-12，2026 年信号是否还灵未知；信号未经独立重建（Compustat 做空数据付费）。
8. **交接记录：** 交接日期 2026-12-10；交给哪里：未交出——`handoff.status` 写 `blocked_no_data`（第 2 项数据新鲜度过不了，第 5 项下单能力过不了）。待 OSAP 出新版延长序列、并拿到实际借券费数据后重核第 2、5 项。
