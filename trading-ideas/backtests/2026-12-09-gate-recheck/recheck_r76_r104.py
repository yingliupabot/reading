"""r76 / r104 按新门 v2026-12-09 重算（祖父条款执行，Phase 6）。

独立重算脚本，不 import、不改任何历史脚本（backtest_r76.py / backtest_r104.py
的旧 80/20 切分与成本逻辑原样冻结）。输入是已发布的月收益序列：
  r76 : trading-ideas/options/smileslope/equity_monthly.csv（205 个月，2006-01→2023-01）
        strat_post 列 = OSAP 多空月收益 − 10bp/月（单边 5bps × 双腿）；spy_ret 为 SPY 月收益。
  r104: trading-ideas/portfolio/adaptive-asset-allocation/equity_monthly.csv（226 个月）
        strategy_monthly 列 = 引擎月收益（单边 5bps 已按 |Δw| 计入）；spy_monthly 为 SPY 月收益。
        各档成本用 trading-ideas/backtests/2026-12-08-0343/weights_r104.csv 的逐月 |Δw|
        精确调整：r_c = r_5 − (c−5bps)×|Δw|（与引擎的成本模型完全一致）。
RF 与 FF5+Mom：common/factors.py 月度版，Dartmouth 官网直下（缓存 _work/，不进仓库）；
月度文件滞后约 1 个月，文件之后 last-value 补并报补值期数。
判定：common/gate.py evaluate()，n_eff=450（Bonferroni 门槛 3.69），月度 70/30 切分
（split = int(0.7*n) 向下取整）。DSR/SPA/PBO 未算（试验矩阵未攒够），记 null。

用法：python3 recheck_r76_r104.py
输出：results_r76_recheck.json、results_r104_recheck.json、returns_r76.csv、returns_r104.csv
"""
import csv, datetime, json, os, sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "trading-ideas", "backtests", "common"))
import gate
import factors

N_EFF = 450
CACHE_DIR = os.path.join(HERE, "_work")
GC_BORROW = 0.005  # 空头腿借券费 GC 下限 0.5%/年


def month_end(ym):
    y, m = int(ym[:4]), int(ym[5:7])
    if m == 12:
        return datetime.date(y + 1, 1, 1) - datetime.timedelta(days=1)
    return datetime.date(y, m + 1, 1) - datetime.timedelta(days=1)


def cost_verdict(tiers):
    """与 0343 轮 run_cost_tiers 同规则：10bps 不过判 killed；20bps 不过只降级标注。"""
    t10 = tiers.get("10bps", {}).get("tier")
    t20 = tiers.get("20bps", {}).get("tier")
    if t10 != "win":
        return "killed", "10bps 压力测试下 tier=%s，不算 win" % t10
    if t20 != "win":
        return "downgraded", "10bps 过、20bps 下 tier=%s，仅降级标注" % t20
    return "win", "5/10/20bps 三档均过"


def run_tiers(build, spy, dates, rf, ff, bear, self_financing, turnover, rf_filled=0,
              has_short_leg=False, borrow_fee_ann=None):
    """build(cost_bps) -> strat array。逐档调 gate.evaluate，返回 (tiers, cost_sensitivity)。"""
    tiers, sens = {}, {}
    for bps in (5, 10, 20):
        s = build(bps)
        n = len(s)
        split = int(0.7 * n)
        ev = gate.evaluate(s, spy, rf, split, periods_per_year=12, bear_mask=bear,
                           rf_filled=rf_filled,
                           self_financing=self_financing, n_eff=N_EFF, ff_factors=ff,
                           turnover_per_year=turnover, cost_bps=bps,
                           borrow_fee_ann=borrow_fee_ann, has_short_leg=has_short_leg,
                           short_available=True, rf_source=RF_SOURCE)
        tiers["%dbps" % bps] = ev
        sg = ev["segments"]
        sens["%dbps" % bps] = {
            "screen": sg["screen"]["sharpe"], "holdout": sg["holdout"]["sharpe"],
            "full": sg["full"]["sharpe"],
            "bear": sg.get("bear", {}).get("sharpe"), "non_bear": sg.get("non_bear", {}).get("sharpe"),
            "t_gate": ev["full"]["t_gate"], "t_ols": ev["full"]["t_ols"],
            "t_nw": ev["full"]["t_nw"],
            "holdout_alpha_ann_pct": ev["holdout"]["alpha_annual"] * 100,
            "holdout_t": ev["holdout"]["t_gate"],
            "holdout_sharpe": sg["holdout"]["sharpe"],
            "tier": ev["tier"], "label": ev["label"], "factor_tilt": ev["factor_tilt"],
            "ff_alpha_ann": (ev["ff"] or {}).get("ff_alpha_ann"),
            "ff_alpha_t": (ev["ff"] or {}).get("ff_alpha_t"),
        }
    verdict, note = cost_verdict(tiers)
    sens["cost_verdict"] = verdict
    sens["note"] = note
    return tiers, sens


# ---------- 因子与 RF（两条共用一份月度因子） ----------
loaded = factors.load_factors("M", cache_dir=CACHE_DIR)
RF_SOURCE = "dartmouth" if loaded["sources"]["ff5"] == "dartmouth" else "cache"
print("FF 月度因子：last_date=%s sources=%s" % (loaded["last_date"], loaded["sources"]))

# ---------- r76 ----------
df76 = pd.read_csv(os.path.join(REPO, "trading-ideas", "options", "smileslope",
                                "equity_monthly.csv"))
assert len(df76) == 205
dates76 = [month_end(ym) for ym in df76["ym"]]
strat_post76 = df76["strat_post"].values.astype(float)   # 5bps/腿（10bp/月）成本后
strat_pre76 = strat_post76 + 0.0010                     # 成本前（引擎 flat 模型）
SPY = df76["spy_ret"].values.astype(float)
bear76 = df76["bear"].values.astype(bool)
rf76, rf_filled76 = factors.rf_monthly_for_periods(dates76, loaded)
ff76, ff_filled76 = factors.factors_for_periods(dates76, loaded)
print("r76: n=%d split=%d 留出段=%d个月 %s→%s RF补值=%d 因子补值=%d"
      % (len(dates76), int(0.7 * len(dates76)), len(dates76) - int(0.7 * len(dates76)),
         dates76[int(0.7 * len(dates76))], dates76[-1], rf_filled76, ff_filled76))

# 交叉核对 1：rf=0 复现 test_gate.py 的 r76 锚定 t_ols=7.07
chk76 = gate.alpha_test(strat_post76, SPY, None, 12)
print("r76 交叉核对 rf=0: t_ols=%.2f t_nw=%.2f（锚定 7.07/6.66）"
      % (chk76["t_ols"], chk76["t_nw"]))
assert abs(chk76["t_ols"] - 7.07) < 0.02, chk76

BORROW_MO = GC_BORROW / 12.0  # 空头名义 1.0，GC 下限 0.5%/年 ≈ 4.17bp/月


def build76(bps):
    # 引擎 flat 成本模型：每月扣 bps/腿 × 双腿；另扣 GC 借券费（各档相同）
    return strat_pre76 - (bps / 10000.0) * 2.0 - BORROW_MO


tiers76, sens76 = run_tiers(build76, SPY, dates76, rf76, ff76, bear76, True,
                            turnover=24.0, rf_filled=int(rf_filled76),
                            has_short_leg=True, borrow_fee_ann=GC_BORROW)
base76 = tiers76["5bps"]
print("r76 基准 5bps: tier=%s t_ols=%.2f t_nw=%.2f 门槛=%.2f 留出段 alpha=%.2f%% t=%.2f Sharpe=%.2f "
      "FF alpha=%.2f%% t=%.2f tilt=%s 成本三档=%s"
      % (base76["tier"], base76["full"]["t_ols"], base76["full"]["t_nw"],
         base76["win_threshold"], base76["holdout"]["alpha_annual"] * 100,
         base76["holdout"]["t_gate"], base76["segments"]["holdout"]["sharpe"],
         base76["ff"]["ff_alpha_ann"] * 100, base76["ff"]["ff_alpha_t"],
         base76["factor_tilt"], sens76["cost_verdict"]))

out76 = {
    "id": "r76-smileslope", "gate_version": "v2026-12-09", "recheck_date": "2026-12-09",
    "n_eff": N_EFF, "n_eff_note": "库级语义家族数近似（全库约 450 条试验≈450 个家族）；"
                  "本地家族内计数仅作上下文：OSAP 全猎场筛 212 个组合（N=212→门槛 3.48），"
                  "不进 verdict；实测 t 远高于两者，结论不依赖 N_eff 在 100–450 间的取法。",
    "input": {"source": "trading-ideas/options/smileslope/equity_monthly.csv",
              "window": "%s→%s" % (dates76[0], dates76[-1]), "n_months": len(dates76),
              "split_index": int(0.7 * len(dates76)), "split_date": str(dates76[int(0.7 * len(dates76))]),
              "split_rule": "月度 70/30，int(0.7*n) 向下取整",
              "strategy_series": "strat_post（OSAP 多空月收益 − 10bp/月，单边 5bps×双腿）",
              "spy_series": "spy_ret（Yahoo SPY 月收益）",
              "bear_mask": "月末收盘回撤 ≥20% 的月份（CSV bear 列，25 个月）",
              "self_financing": True,
              "borrow_fee": "空头腿按 GC 下限 0.5%/年计提（0.5%/12/月，空头名义 1.0），"
                            "各成本档相同；实际费率无历史序列，以 IBKR 快照为准，"
                            "未查到不可借证据，short_available=True",
              "turnover_per_year": 24.0,
              "turnover_note": "按引擎 flat 成本模型推导：双腿每月全仓轮动，每月 Σ|Δw|=2，"
                              "年换手 24；cost_drag_bps_per_year = 24 × cost_bps",
              "rf_source": RF_SOURCE, "rf_periods_filled": int(rf_filled76),
              "ff_factors": "Ken French 月度 FF5+Mom（factors.py），last_date=%s，补值 %d 期"
                            % (loaded["last_date"], ff_filled76),
              "dsr_spa_pbo": None,
              "dsr_note": "DSR/SPA/PBO 未算：试验收益矩阵尚未攒够（历史 391 个 results JSON "
                          "无一含收益序列；本次只新存 r76/r104 两条 returns_*.csv），"
                          "新门下三项仅报告、不进判定。"},
    "cross_check_rf0": {"t_ols": chk76["t_ols"], "t_nw": chk76["t_nw"],
                        "anchor": "test_gate.py r76 锚定 t_ols=7.07，复现一致"},
    "base_5bps": base76,
    "cost_sensitivity": sens76,
    "cost_tiers_full": {k: {"tier": v["tier"], "reason": v["reason"],
                            "t_gate": v["full"]["t_gate"],
                            "holdout_alpha_ann_pct": v["holdout"]["alpha_annual"] * 100,
                            "holdout_t": v["holdout"]["t_gate"],
                            "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                            "ff_alpha_t": (v["ff"] or {}).get("ff_alpha_t"),
                            "factor_tilt": v["factor_tilt"]}
                        for k, v in tiers76.items()},
}
with open(os.path.join(HERE, "results_r76_recheck.json"), "w") as f:
    json.dump(out76, f, indent=1, ensure_ascii=False)
pd.DataFrame({"date": [str(d) for d in dates76], "strategy": build76(5), "spy": SPY}
             ).to_csv(os.path.join(HERE, "returns_r76.csv"), index=False)

# ---------- r104 ----------
df104 = pd.read_csv(os.path.join(REPO, "trading-ideas", "portfolio",
                                 "adaptive-asset-allocation", "equity_monthly.csv"))
assert len(df104) == 226
dates104 = [pd.Timestamp(d).date() for d in df104["date"]]
strat5_104 = df104["strategy_monthly"].values.astype(float)  # 单边 5bps 已按 |Δw| 计入
SPY = df104["spy_monthly"].values.astype(float)
bear104 = df104["bear"].values.astype(bool)
rf104, rf_filled104 = factors.rf_monthly_for_periods(dates104, loaded)
ff104, ff_filled104 = factors.factors_for_periods(dates104, loaded)
print("r104: n=%d split=%d 留出段=%d个月 %s→%s RF补值=%d 因子补值=%d"
      % (len(dates104), int(0.7 * len(dates104)), len(dates104) - int(0.7 * len(dates104)),
         dates104[int(0.7 * len(dates104))], dates104[-1], rf_filled104, ff_filled104))

# 逐月 |Δw|（weights_r104.csv：2008-01-31→2026-10-31 共 226 行，首月 prev=0）
wdf = pd.read_csv(os.path.join(REPO, "trading-ideas", "backtests", "2026-12-08-0343",
                               "weights_r104.csv"), index_col=0)
assert len(wdf) == 226
W = wdf.values.astype(float)
dW = np.abs(np.diff(np.vstack([np.zeros((1, W.shape[1])), W]), axis=0)).sum(axis=1)
print("r104 逐月 |Δw| 均值 %.4f（results_r104.json 记 0.7779）" % dW.mean())
assert abs(dW.mean() - 0.7778838598816621) < 1e-9
turnover104 = float(dW.mean() * 12)

# 交叉核对 2：旧 80/20 切分 + 新 gate 重跑，对照 results_r104.json（t_ols 3.11、留出段 alpha +0.02%）
chk104 = gate.evaluate(strat5_104, SPY, rf104, 180, periods_per_year=12, bear_mask=bear104,
                       self_financing=False, n_eff=None, ff_factors=None, sensitivity=False)
print("r104 交叉核对旧切分 180: t_ols=%.2f t_nw=%.2f 留出段 alpha=%.2f%% t=%.3f"
      "（results_r104.json：3.11/3.11、+0.02%%、0.006）"
      % (chk104["full"]["t_ols"], chk104["full"]["t_nw"],
         chk104["holdout"]["alpha_annual"] * 100, chk104["holdout"]["t_gate"]))


def build104(bps):
    return strat5_104 - (bps / 10000.0 - 0.0005) * dW


tiers104, sens104 = run_tiers(build104, SPY, dates104, rf104, ff104, bear104, False,
                              turnover=turnover104, rf_filled=int(rf_filled104))
base104 = tiers104["5bps"]
print("r104 基准 5bps: tier=%s t_ols=%.2f t_nw=%.2f 门槛=%.2f 留出段 alpha=%.2f%% t=%.2f Sharpe=%.2f "
      "FF alpha=%.2f%% t=%.2f tilt=%s 成本三档=%s"
      % (base104["tier"], base104["full"]["t_ols"], base104["full"]["t_nw"],
         base104["win_threshold"], base104["holdout"]["alpha_annual"] * 100,
         base104["holdout"]["t_gate"], base104["segments"]["holdout"]["sharpe"],
         base104["ff"]["ff_alpha_ann"] * 100, base104["ff"]["ff_alpha_t"],
         base104["factor_tilt"], sens104["cost_verdict"]))

out104 = {
    "id": "r104-adaptive-asset-allocation", "gate_version": "v2026-12-09",
    "recheck_date": "2026-12-09",
    "n_eff": N_EFF, "n_eff_note": "库级语义家族数近似（全库约 450 条试验≈450 个家族）；"
                  "本地家族内计数仅作上下文：来源 quant-100 仓库共 100 条规则"
                  "（N=100→门槛 3.29），不进 verdict；实测 t=3.11 低于 3.29 与 3.69 两者，"
                  "结论不依赖 N_eff 在 100–450 间的取法。",
    "input": {"source": "trading-ideas/portfolio/adaptive-asset-allocation/equity_monthly.csv",
              "window": "%s→%s" % (dates104[0], dates104[-1]), "n_months": len(dates104),
              "split_index": int(0.7 * len(dates104)), "split_date": str(dates104[int(0.7 * len(dates104))]),
              "split_rule": "月度 70/30，int(0.7*n) 向下取整（旧 80/20 切分 split=180 已作废，"
                            "仅作交叉核对；backtest_r104.py:77 的历史脚本不动）",
              "strategy_series": "strategy_monthly（引擎月收益，单边 5bps 已按 |Δw| 计入）",
              "spy_series": "spy_monthly",
              "bear_mask": "月末 SPY 收盘回撤 ≥20% 的月份（CSV bear 列，28 个月）",
              "self_financing": False,
              "cost_tiers_method": "逐月 |Δw| 精确调整：r_c = r_5 − (c−5bps)×|Δw|，"
                                   "|Δw| 取自 weights_r104.csv（226 行，首月 prev=0）；"
                                   "与引擎按 |Δw| 收费的模型完全一致，不是估算。"
                                   "0343 轮 _work/ 面板缓存不在仓库里，价格重跑不可行。",
              "turnover_per_year": turnover104,
              "turnover_note": "mean|Δw|×12 = %.4f×12；cost_drag_bps_per_year = turnover × cost_bps"
                              % dW.mean(),
              "rf_source": RF_SOURCE, "rf_periods_filled": int(rf_filled104),
              "rf_filled_note": "factors.py 口径计补值 2 期（2026-10 与 2026-11）：其中 2026-10 "
                                "用的是该月已公布的因子/RF 值，真正 last-value 补的只有 2026-11 "
                                "一期（月度文件止于 2026-10，行日期为 2026-10-01，期尾 2026-10-31 "
                                "> 该日期故被计为补值——计数口径的 artefact，值本身不是补的）。",
              "ff_factors": "Ken French 月度 FF5+Mom（factors.py），last_date=%s，补值 %d 期"
                            % (loaded["last_date"], ff_filled104),
              "dsr_spa_pbo": None,
              "dsr_note": "DSR/SPA/PBO 未算：试验收益矩阵尚未攒够（见 r76 同款说明），"
                          "新门下三项仅报告、不进判定。来源方自算 DSR（100 次试验）0.90 "
                          "未过 0.95，仅作旁证、不进 verdict。",
              "old_gate_numbers": "results_r104.json（v2026-12-08，80/20 切分）："
                                  "t_ols 3.11、t_nw 3.11、留出段 alpha 年化 +0.02%、"
                                  "留出段 t=0.006、DSR（来源方）0.90。"},
    "cross_check_old_split_180": {"t_ols": chk104["full"]["t_ols"],
                                  "t_nw": chk104["full"]["t_nw"],
                                  "holdout_alpha_ann_pct": chk104["holdout"]["alpha_annual"] * 100,
                                  "holdout_t": chk104["holdout"]["t_gate"],
                                  "note": "旧切分重跑对照 results_r104.json；RF 口径由日度复利改为"
                                          "月度 RF 列，微小差异属口径差"},
    "base_5bps": base104,
    "cost_sensitivity": sens104,
    "cost_tiers_full": {k: {"tier": v["tier"], "reason": v["reason"],
                            "t_gate": v["full"]["t_gate"],
                            "holdout_alpha_ann_pct": v["holdout"]["alpha_annual"] * 100,
                            "holdout_t": v["holdout"]["t_gate"],
                            "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                            "ff_alpha_t": (v["ff"] or {}).get("ff_alpha_t"),
                            "factor_tilt": v["factor_tilt"]}
                        for k, v in tiers104.items()},
}
with open(os.path.join(HERE, "results_r104_recheck.json"), "w") as f:
    json.dump(out104, f, indent=1, ensure_ascii=False)
pd.DataFrame({"date": [str(d) for d in dates104], "strategy": build104(5), "spy": SPY}
             ).to_csv(os.path.join(HERE, "returns_r104.csv"), index=False)
print("DONE. 写出 results_r76_recheck.json / results_r104_recheck.json / returns_*.csv")
