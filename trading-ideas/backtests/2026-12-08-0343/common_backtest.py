"""Common harness for daily-strategy backtests, 2026-12-08 round (new gate).

Usage per candidate:
  from common_backtest import *
  panel = load_panel(tickers, start, end)          # yfinance Adj Close
  strat_rets, spy_rets, dates, meta = ...          # candidate builds daily simple returns (costs in)
  out = run_gate(strat_rets, spy_rets, dates, split_date, label=...)
  write_results("results_<id>.json", out)

Conventions (per task body):
  - costs 5bps/side charged inside the candidate's return series (base tier).
  - split: first 80% of return days = screen, last 20% = holdout (daily/intraday);
    monthly strategies use 70/30 — split_index(n, freq) 钉死，取整一律 int() 向下取整；
    split date fixed in PRE_REGISTER before running.
  - bear mask: days where SPY is in a >=20% drawdown from trailing peak
    (computed on SPY closes; bear segment = union of those days).
  - Sharpe rf=0; gate via shared gate.py (t = min(OLS, NW); RF from Ken French).
  - v2026-12-09 收敛约定（与 2026-12-08-0450/lib.py 同一套）：见 run_gate() 与
    run_cost_tiers() / write_returns_csv() / apply_borrow_fee() 的 docstring；
    每轮写 returns_<id>.csv（date,strategy,spy）供 common/build_trial_matrix.py 拼矩阵。
"""
import json, os, sys
import numpy as np
import pandas as pd
import yfinance as yf

_HERE = os.path.dirname(os.path.abspath(__file__))
for _cand in (os.path.join(_HERE, "..", "common"),
              os.path.join(_HERE, "..", "_repo-staging", "backtests", "common")):
    if os.path.exists(os.path.join(_cand, "gate.py")):
        sys.path.insert(0, _cand)
        break
import gate

ROUND = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROUND, "_work")
os.makedirs(WORK, exist_ok=True)
RF_CACHE = os.path.join(WORK, "ff_rf_daily.csv")

SPLIT_RATIOS = {"M": 0.7, "W": 0.8, "D": 0.8}  # 月度 70/30，其余 80/20
COST_TIERS_BPS = (5, 10, 20)
GC_BORROW_FLOOR = 0.005   # 空头腿借券费 GC 下限 0.5%/年
BORROW_KILL = 0.05        # 借券费 > 5%/年或不可借 -> killed


def split_index(n, freq="D"):
    """切分下标：int(切分比例 * n)，一律向下取整。月度 0.7，其余 0.8。"""
    return int(SPLIT_RATIOS.get(freq, 0.8) * n)


def cost_drag_bps_per_year(turnover_per_year, cost_bps):
    """年化成本拖累（bps/年）= 年换手率 × 单边成本（bps）。"""
    if turnover_per_year is None or cost_bps is None:
        return None
    return float(turnover_per_year) * float(cost_bps)


def apply_borrow_fee(rets, short_notional, fee_ann, periods_per_year=252):
    """空头腿借券费计提：每期扣 short_notional * fee_ann / periods_per_year。
    fee_ann 须 >= GC 下限 0.5%/年（调用方用 max(实际费率, GC_BORROW_FLOOR) 传入；
    实际费率以 IBKR 快照为准，历史序列无免费来源）。"""
    fee_ann = max(float(fee_ann), GC_BORROW_FLOOR)
    return np.asarray(rets, float) - np.asarray(short_notional, float) * fee_ann / periods_per_year


def borrow_check(fee_ann, available=True):
    """借券费硬门：返回 (ok, note)。费率 > 5%/年或不可借 -> (False, 原因)。"""
    if not available:
        return False, "空头腿不可借（IBKR 无可借券）"
    if fee_ann is not None and float(fee_ann) > BORROW_KILL:
        return False, "空头腿借券费年化 %.1f%%，超过 5%% 上限" % (float(fee_ann) * 100)
    return True, "借券费年化 %s，在限内" % ("%.2f%%" % (float(fee_ann) * 100) if fee_ann is not None else "未知（按 GC 下限计提）")


def ff_factors_for(dates, freq, cache_dir=None):
    """按策略频率加载 FF5+Mom 并对齐到 dates（每期期末日期）。
    freq "M" 用月度因子、"D"/"W" 用日度因子。返回 (dict{因子名: np.array}, filled)，
    filled 是 last-value 补的期数（须写进结果）。下载失败时抛错，不静默用旧数据。"""
    import factors
    f = "M" if freq == "M" else "D"
    loaded = factors.load_factors(f, cache_dir=cache_dir)
    return factors.factors_for_periods(dates, loaded)


def write_returns_csv(name, strat, spy, dates):
    """写 returns_<id>.csv（date,strategy,spy）到当轮目录，供 common/build_trial_matrix.py 拼矩阵。
    name 如 "r104" 或 "results_r104.json"（后者会自动去后缀/前缀）。"""
    base = os.path.basename(name)
    if base.startswith("results_"):
        base = base[len("results_"):]
    if base.endswith(".json"):
        base = base[:-len(".json")]
    path = os.path.join(ROUND, "returns_%s.csv" % base)
    pd.DataFrame({"date": [str(d) for d in dates],
                  "strategy": np.asarray(strat, float),
                  "spy": np.asarray(spy, float)}).to_csv(path, index=False)
    return path


def run_cost_tiers(build_fn, freq="D", tiers_bps=COST_TIERS_BPS, **gate_kw):
    """成本压力测试：build_fn(cost_bps) -> dict{"strat","spy","dates",
    "bear_mask"(可选),"periods_per_year"(默认 252),"self_financing"(默认 False)}，
    对 5/10/20bps 各跑一次 run_gate。返回 cost_sensitivity 对象，结构同
    results_r104_segments.json 的 cost_sensitivity（每档含 screen/holdout/full/
    bear/non_bear Sharpe、t_gate、holdout_alpha_ann_pct、tier），外加：
      cost_verdict: "win"（三档都过）/"killed"（10bps 下 tier 不是 win）/
                    "downgraded"（10bps 过、20bps 下 tier 不是 win，仅降级标注）；
      note: 判定依据。10bps 不过判 killed、20bps 不过只降级标注。
    gate_kw 透传给 run_gate（如 n_eff、ff_factors——注意 ff_factors 须与各档序列等长，
    一般是同一因子对齐，可直接复用）。"""
    out = {}
    for bps in tiers_bps:
        d = build_fn(bps)
        ppy = d.get("periods_per_year", 252)
        split = split_index(len(d["strat"]), freq)
        r = run_gate(d["strat"], d["spy"], d["dates"], split,
                     bear_mask=d.get("bear_mask"), periods_per_year=ppy,
                     self_financing=d.get("self_financing", False), **gate_kw)
        sg = r["segments"]
        out["%dbps" % bps] = {
            "screen": sg["screen"]["sharpe"], "holdout": sg["holdout"]["sharpe"],
            "full": sg["full"]["sharpe"],
            "bear": sg.get("bear", {}).get("sharpe"), "non_bear": sg.get("non_bear", {}).get("sharpe"),
            "t_gate": r["full"]["t_gate"],
            "holdout_alpha_ann_pct": r["holdout"]["alpha_annual"] * 100,
            "tier": r["tier"]}
    t10 = out.get("10bps", {}).get("tier")
    t20 = out.get("20bps", {}).get("tier")
    if t10 != "win":
        verdict, note = "killed", "10bps 压力测试下 tier=%s，不算 win" % t10
    elif t20 != "win":
        verdict, note = "downgraded", "10bps 过、20bps 下 tier=%s，仅降级标注" % t20
    else:
        verdict, note = "win", "5/10/20bps 三档均过"
    out["cost_verdict"] = verdict
    out["note"] = note
    return out

def load_panel(tickers, start, end, cache_name):
    path = os.path.join(WORK, cache_name)
    if os.path.exists(path):
        p = pd.read_csv(path, index_col=0, parse_dates=True)
        print("panel cache:", path, p.shape, p.index[0].date(), "->", p.index[-1].date())
        return p
    df = yf.download(tickers, start=start, end=end, auto_adjust=False, progress=False)
    adj = df["Adj Close"].copy()
    if isinstance(adj.columns, pd.MultiIndex):
        adj.columns = [c[0] if isinstance(c, tuple) else c for c in adj.columns]
    adj.columns = [str(c).replace("^", "") for c in adj.columns]
    adj.to_csv(path)
    print("panel downloaded:", adj.shape, adj.index[0].date(), "->", adj.index[-1].date())
    return adj

def bear_mask_from_spy(spy_close):
    """True on days where SPY close is >=20% below trailing peak."""
    peak = spy_close.cummax()
    dd = spy_close / peak - 1.0
    return (dd <= -0.20).values

def run_gate(strat_rets, spy_rets, dates, split_index, self_financing=False,
             bear_mask=None, periods_per_year=252, n_eff=None, ff_factors=None,
             cost_sensitivity=None, turnover_per_year=None, cost_bps=5,
             borrow_fee_ann=None, has_short_leg=False, short_available=True):
    """strat_rets/spy_rets: np arrays of daily simple returns (costs already in strat).
    dates: list of date objects (period-end dates, ascending).
    split_index：留出段第一期下标（动手前定死；新脚本用 split_index(n, freq) 算，
      月度 0.7、其余 0.8，int() 向下取整）。n_eff / ff_factors / cost_sensitivity /
    borrow_* 透传给 gate.evaluate（见 gate.py docstring）；cost_bps 为本轮基准成本。
    本函数不写 returns csv——各脚本在 write_results 前调 write_returns_csv()
    （run_cost_tiers 的 build_fn 里也可以调一次）。"""
    rf_daily, rf_source = gate.load_rf_daily_with_source(RF_CACHE)
    rf_p, filled = gate.rf_for_periods(dates, rf_daily)
    out = gate.evaluate(np.asarray(strat_rets, float), np.asarray(spy_rets, float),
                        rf_p, split_index, periods_per_year=periods_per_year,
                        bear_mask=bear_mask, rf_filled=filled,
                        self_financing=self_financing, n_eff=n_eff,
                        ff_factors=ff_factors, cost_sensitivity=cost_sensitivity,
                        turnover_per_year=turnover_per_year, cost_bps=cost_bps,
                        borrow_fee_ann=borrow_fee_ann, has_short_leg=has_short_leg,
                        short_available=short_available, rf_source=rf_source)
    out["window"] = {"start": str(dates[0]), "end": str(dates[-1]),
                     "n_periods": len(dates), "split_index": int(split_index),
                     "split_date": str(dates[split_index])}
    # cumulative returns (annualized where labelled)
    def cum(r):
        return float(np.prod(1.0 + np.asarray(r, float)) - 1.0)
    out["cumulative"] = {"strategy_total": cum(strat_rets), "spy_total": cum(spy_rets)}
    n_years = len(dates) / periods_per_year
    out["annualized"] = {
        "strategy": float((1 + cum(strat_rets)) ** (1 / n_years) - 1),
        "spy": float((1 + cum(spy_rets)) ** (1 / n_years) - 1)}
    out["max_drawdown"] = {
        "strategy": float(max_dd(strat_rets)), "spy": float(max_dd(spy_rets))}
    out["cost"] = "5bps one-way (base); stress tiers in cost_sensitivity when present"
    out["cost_bps"] = cost_bps
    return out

def max_dd(rets):
    w = np.cumprod(1.0 + np.asarray(rets, float))
    peak = np.maximum.accumulate(w)
    return float(np.min(w / peak - 1.0))

def write_results(name, out):
    path = os.path.join(ROUND, name)
    with open(path, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("wrote", path)
    print("tier:", out.get("tier"), "|", out.get("reason"), "| label:", out.get("label"))
    print("full t_gate: %.2f (ols %.2f, nw %.2f) alpha_ann %.2f%% beta %.2f" % (
        out["full"]["t_gate"], out["full"]["t_ols"], out["full"]["t_nw"],
        out["full"]["alpha_annual"] * 100, out["full"]["beta"]))
    print("holdout alpha_ann: %.2f%%" % (out["holdout"]["alpha_annual"] * 100))
    if out.get("cost_sensitivity"):
        cs = out["cost_sensitivity"]
        print("cost stress: %s | %s" % (cs.get("cost_verdict"), cs.get("note")))
    if out.get("ff"):
        print("FF6: alpha %.2f%%/yr t=%.2f factor_tilt=%s" % (
            out["ff"].get("ff_alpha_ann", float("nan")) * 100, out["ff"].get("ff_alpha_t", float("nan")),
            out.get("factor_tilt")))
    for k, v in out["segments"].items():
        print("  %-8s n=%4d sharpe %6.3f vs spy %6.3f" % (k, v["n"], v["sharpe"], v["spy_sharpe"]))
    return path
