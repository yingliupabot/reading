"""2026-12-16（claude，0445 PT）原样沿用 2026-12-15-0445 版（本行为唯一改动）。"""
"""2026-12-15（claude，0445 PT）原样沿用 2026-12-13-0445 版。
2026-12-13（claude，0445 PT）原样沿用 2026-12-12-1245/lib.py。
2026-12-12（claude，1245 PT）原样沿用 2026-12-11-1020/lib.py。
2026-12-11 第二轮（claude，1020 PT）原样沿用 2026-12-11/lib.py。
2026-12-11（claude）原样沿用 2026-12-10/lib.py，只把价格读到 2026-12-10。
此前 2026-12-10（claude）原样沿用 2026-12-09-0445/lib.py，只把价格读到 2026-12-09。
此前：2026-12-09 第二轮（claude）沿用 2026-12-08-0450/lib.py，只加 self_financing 透传与读到 2026-12-08 的数据。
原说明：2026-12-08 第二轮（claude）共用骨架：数据、quant-100 式日频引擎、月频聚合、调 gate.py。

门一律用 ../common/gate.py（不另写）。用法见 backtest_*.py。
数据（不进仓库）：
  _work/data/sp/prices.parquet          Johnbrick123/sp500-data release（download_data.sh）
  _work/rf_daily_hybrid.csv             Ken French 日度 RF（到 2021-11-30）+ FRED DTB3/252（之后），make_rf.py 生成

v2026-12-09 收敛约定（与 2026-12-08-0343/common_backtest.py 同一套）：
  切分比例按频率：月度 0.7、日度/周度/日内 0.8，取整一律 int() 向下取整（split_index_for）。
  成本：COST 是默认 5bps，run_daily 接受 cost 参数；run_cost_stress 跑 5/10/20bps 三档，
    10bps 下不过判 killed、20bps 下不过只降级标注（见 run_cost_stress docstring）。
  每轮 evaluate() 写 returns_<name>.csv（date,strategy,spy），供 common/build_trial_matrix.py 拼矩阵。
  FF 回归：ff_factors_for() 按频率加载 FF5+Mom 并对齐，evaluate() 传给 gate.evaluate。
  借券费：apply_borrow_fee() 按空头名义逐期计提（GC 下限 0.5%/年）；费率 >5%/年或不可借
    时 gate.evaluate 直接判 killed（borrow_check / evaluate 的 borrow_* 参数）。
"""
import json, os, sys, math
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
import gate  # noqa: E402

WORK = os.environ.get("WORK", os.path.join(HERE, "_work"))
PRICES = os.path.join(WORK, "data", "sp", "prices.parquet")
RF_CSV = os.path.join(WORK, "rf_daily_hybrid.csv")
COST = 0.0005
COST_TIERS_BPS = (5, 10, 20)
SPLIT_RATIOS = {"M": 0.7, "W": 0.8, "D": 0.8}  # 月度 70/30，其余 80/20
BEAR_ANCHOR = "2006-01-03"
GC_BORROW_FLOOR = 0.005   # 空头腿借券费 GC 下限 0.5%/年
BORROW_KILL = 0.05        # 借券费 > 5%/年或不可借 -> killed


def split_index_for(n, freq):
    """切分下标：int(切分比例 * n)，一律向下取整。月度 0.7，其余 0.8。"""
    return int(SPLIT_RATIOS.get(freq, 0.8) * n)


def cost_drag_bps_per_year(turnover_per_year, cost_bps):
    """年化成本拖累（bps/年）= 年换手率 × 单边成本（bps）。"""
    if turnover_per_year is None or cost_bps is None:
        return None
    return float(turnover_per_year) * float(cost_bps)


def apply_borrow_fee(rets, short_notional, fee_ann, periods_per_year=252):
    """空头腿借券费计提：每期扣 short_notional * fee_ann / periods_per_year。
    rets：策略逐期收益（小数）；short_notional：每期空头名义占组合比例（0~1 的数组/标量）。
    fee_ann 须 >= GC 下限 0.5%/年（调用方用 max(实际费率, GC_BORROW_FLOOR) 传入；
    实际费率以 IBKR 快照为准，历史序列无免费来源，见 gate 改版报告）。"""
    fee_ann = max(float(fee_ann), GC_BORROW_FLOOR)
    return np.asarray(rets, float) - np.asarray(short_notional, float) * fee_ann / periods_per_year


def borrow_check(fee_ann, available=True):
    """借券费硬门：返回 (ok, note)。费率 > 5%/年或不可借 -> (False, 原因)。
    fee_ann=None 表示无空头腿/未查到费率——未查到时不直接杀，由 PRE_REGISTER 写明假设；
    有空头腿且费率未知时，调用方须先按 GC 下限计提并在 note 里写明。"""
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


def write_returns_csv(name, dates, strat, spy):
    """写 returns_<name>.csv（date,strategy,spy），供 common/build_trial_matrix.py 拼矩阵。"""
    path = os.path.join(HERE, "returns_%s.csv" % name)
    pd.DataFrame({"date": [str(d) for d in dates],
                  "strategy": np.asarray(strat, float),
                  "spy": np.asarray(spy, float)}).to_csv(path, index=False)
    return path


def load_closes(tickers, start="2005-01-01", end="2026-12-10"):
    p = pd.read_parquet(PRICES, columns=["date", "ticker", "adj_close"])
    p = p[p.ticker.isin(tickers)]
    c = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
    c = c.loc[start:end, tickers]
    spy_days = c["SPY"].dropna().index if "SPY" in c else c.dropna(how="all").index
    return c.loc[spy_days]


def rf_daily_series(idx):
    rf = gate.load_rf_daily(RF_CSV)
    keys = sorted(rf)
    last = rf[keys[-1]]
    s = pd.Series({pd.Timestamp(k): v for k, v in rf.items()}).sort_index()
    out = s.reindex(idx).ffill().fillna(last)
    filled = int((idx > pd.Timestamp(keys[-1])).sum())
    return out, filled


def run_daily(target, closes, rf_d, cost=COST):
    """target: DataFrame（日期 × 标的）在调仓日给目标权重、其余日 NaN；前向填充持有。
    收盘 t 定仓，吃 t→t+1 收益；未投资部分按 rf 计息；成本 cost × Σ|Δw|，在定仓当日扣。
    cost 默认 5bps（COST），压力测试时传 0.0010/0.0020。返回 (日收益, 换手, 调仓次数)。"""
    w = target.reindex(closes.index).ffill().fillna(0.0)
    ret = closes.pct_change(fill_method=None).fillna(0.0)
    held = w.shift(1).fillna(0.0)
    turnover = (w - w.shift(1, fill_value=0.0)).abs().sum(axis=1)
    cash = 1.0 - held.sum(axis=1)
    port = (held * ret).sum(axis=1) + cash * rf_d.shift(1).fillna(0.0) - cost * turnover
    n_trades = int((turnover > 1e-9).sum())
    return port, turnover, n_trades


def run_cost_stress(build_fn, tiers_bps=COST_TIERS_BPS):
    """成本压力测试：build_fn(cost_bps) -> gate.evaluate 能直接用的 out dict
    （含 tier / full.t_gate / holdout.alpha_annual / segments 各段 Sharpe），
    对 5/10/20bps 各跑一次。返回 cost_sensitivity 对象，键形如 results_r104_segments.json
    的 cost_sensitivity（"5bps"/"10bps"/"20bps"，每档含 screen/holdout/full/bear/non_bear
    Sharpe、t_gate、holdout_alpha_ann_pct、tier），外加：
      cost_verdict: "win"（三档都过）/"killed"（10bps 下 tier 不是 win）/
                    "downgraded"（10bps 过、20bps 下 tier 不是 win，仅降级标注）；
      note: 判定依据。10bps 不过判 killed、20bps 不过只降级标注（规划 §5.2 建议口径）。"""
    out = {}
    for bps in tiers_bps:
        r = build_fn(bps)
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


def week_end_mask(idx):
    s = pd.Series(idx, index=idx)
    nxt = s.shift(-1)
    return (nxt.dt.to_period("W") != s.dt.to_period("W")) | nxt.isna()


def load_vix(idx, path=None):
    path = path or os.path.join(WORK, "rf", "VIXCLS.csv")
    v = pd.read_csv(path); v.columns = ["date", "vix"]
    v["date"] = pd.to_datetime(v.date); v["vix"] = pd.to_numeric(v.vix, errors="coerce")
    v = v.dropna().set_index("date").vix
    last = v.index[-1]
    out = v.reindex(idx).ffill()
    return out, int((idx > last).sum()), str(last.date())


def month_end_mask(idx):
    s = pd.Series(idx, index=idx)
    nxt = s.shift(-1)
    return (nxt.dt.month != s.dt.month) | nxt.isna()


def bear_daily(spy_close):
    c = spy_close.loc[BEAR_ANCHOR:]
    return (c / c.cummax() <= 0.80).reindex(spy_close.index).fillna(False)


def to_monthly(daily):
    return (1 + daily).groupby(daily.index.to_period("M")).prod() - 1


def max_dd(r):
    w = np.cumprod(1 + np.asarray(r))
    return float((w / np.maximum.accumulate(w) - 1).min())


def evaluate(port_d, spy_d, closes, start, end, freq, name, turnover=None, n_trades=None, extra=None,
             split_ratio=None, n_eff=None, ff_factors=None, cost_bps=5, cost_sensitivity=None,
             borrow_fee_ann=None, has_short_leg=False, short_available=True, self_financing=False):
    """freq: 'M'（月频收益）或 'D'（日频）。窗口 [start, end]。
    split_ratio：切分比例，不传时按频率默认（月度 0.7，其余 0.8），取整 int() 向下取整。
    n_eff：试验家族数，传给 gate.evaluate（不传时 win 门槛退回 3.0）。
    ff_factors：FF5+Mom 对齐后的 dict（ff_factors_for() 的返回），不传时不算 FF 回归。
    cost_bps：本轮基准成本（bps，默认 5）；cost_sensitivity：run_cost_stress() 的返回，原样写进结果。
    borrow_*：空头腿借券费钩子（见 borrow_check；费率 >5%/年或不可借时 gate 判 killed）。
    本函数同时写 returns_<name>.csv（date,strategy,spy）到当轮目录。"""
    spy_close = closes["SPY"]
    bear_d = bear_daily(spy_close)
    pdx = port_d.loc[start:end]; sdx = spy_d.loc[start:end]
    if freq == "M":
        s = to_monthly(pdx); b = to_monthly(sdx)
        me = month_end_mask(spy_close.index)
        bear = bear_d[me].loc[start:end]
        bear.index = bear.index.to_period("M")
        bear = bear.reindex(s.index).fillna(False).values
        dates = [p.to_timestamp(how="end").normalize().date() for p in s.index]
        # 用该月最后一个交易日做期末日期
        last_td = spy_close.loc[start:end].groupby(spy_close.loc[start:end].index.to_period("M")).apply(lambda x: x.index[-1])
        dates = [d.date() for d in last_td.reindex(s.index)]
        ppy = 12
    elif freq == "W":
        idx = pdx.index
        wk = idx.to_period("W")
        s = (1 + pdx).groupby(wk).prod() - 1; b = (1 + sdx).groupby(wk).prod() - 1
        last_td = pd.Series(idx, index=idx).groupby(wk).last()
        bear = bear_d.reindex(last_td.values).values
        dates = [pd.Timestamp(d).date() for d in last_td.values]
        ppy = 52
    else:
        s = pdx; b = sdx; bear = bear_d.loc[start:end].values
        dates = [d.date() for d in s.index]; ppy = 252
    n = len(s); split = int((split_ratio if split_ratio is not None else SPLIT_RATIOS.get(freq, 0.8)) * n)
    rf = gate.load_rf_daily(RF_CSV)
    rf_p, filled = gate.rf_for_periods(dates, rf)
    # 本轮 RF 是 make_rf.py 生成的本机 hybrid 文件（Ken French 到 2021-11-30 + FRED DTB3/252），
    # 不是 gate.load_rf_daily 的官网直下；来源如实写 hybrid-cache，不冒充 dartmouth。
    rf_source = "hybrid-cache (Ken French to 2021-11-30 + FRED DTB3/252, make_rf.py)"
    out = gate.evaluate(s.values, b.values, rf_p, split, periods_per_year=ppy, bear_mask=bear, rf_filled=filled,
                        n_eff=n_eff, ff_factors=ff_factors,
                        cost_sensitivity=cost_sensitivity,
                        turnover_per_year=float(turnover.loc[start:end].sum() / (n / ppy)) if turnover is not None else None,
                        cost_bps=cost_bps, borrow_fee_ann=borrow_fee_ann,
                        has_short_leg=has_short_leg, short_available=short_available,
                        rf_source=rf_source, self_financing=self_financing)
    write_returns_csv(name, dates, s.values, b.values)
    yrs = n / ppy
    def ann(x): return float(np.prod(1 + np.asarray(x)) ** (1 / yrs) - 1)
    hs = s.values[split:]; hb = b.values[split:]
    out.update({
        "strategy": name, "frequency": {"M": "monthly", "W": "weekly", "D": "daily"}[freq],
        "window": {"start": str(dates[0]), "end": str(dates[-1]), "n_periods": n, "split_index": split,
                   "split_date": str(dates[split])},
        "cumulative": {"strategy_total": float(np.prod(1 + s.values) - 1), "spy_total": float(np.prod(1 + b.values) - 1),
                       "holdout_strategy": float(np.prod(1 + hs) - 1), "holdout_spy": float(np.prod(1 + hb) - 1)},
        "annualized": {"strategy": ann(s.values), "spy": ann(b.values)},
        "max_drawdown": {"strategy": max_dd(s.values), "spy": max_dd(b.values)},
        "cost": "5bps one-way per unit turnover (base); stress tiers in cost_sensitivity when present",
        "cost_bps": cost_bps,
        "rf_source": "Ken French daily RF to 2021-11-30 (GitHub copy fernando-duarte/ERP) + FRED DTB3/252 after (GitHub copy eitank123/InverterModel)",
        "trades": {"rebalances_with_change": n_trades,
                   "turnover_per_year": float(turnover.loc[start:end].sum() / yrs) if turnover is not None else None},
    })
    if extra:
        out.update(extra)
    return out


def write(name, out):
    path = os.path.join(HERE, "results_%s.json" % name)
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    f = out["full"]; h = out["holdout"]; sg = out["segments"]
    print("%s: tier=%s | %s | label=%s" % (name, out["tier"], out["reason"], out["label"]))
    print("  full t_gate %.2f (ols %.2f nw %.2f) alpha %.2f%%/yr beta %.2f corr %.2f | holdout alpha %.2f%%/yr beta %.2f" % (
        f["t_gate"], f["t_ols"], f["t_nw"], f["alpha_annual"] * 100, f["beta"], f["corr"], h["alpha_annual"] * 100, h["beta"]))
    print("  sharpe full %.2f/%.2f screen %.2f/%.2f holdout %.2f/%.2f bear %.2f/%.2f nonbear %.2f/%.2f" % tuple(
        x for k in ["full", "screen", "holdout", "bear", "non_bear"] for x in (sg[k]["sharpe"], sg[k]["spy_sharpe"])))
    print("  ann %.2f%% vs %.2f%% | mdd %.1f%% vs %.1f%% | trades %s | window %s" % (
        out["annualized"]["strategy"] * 100, out["annualized"]["spy"] * 100, out["max_drawdown"]["strategy"] * 100,
        out["max_drawdown"]["spy"] * 100, out["trades"]["rebalances_with_change"], out["window"]))
    if out.get("cost_sensitivity"):
        cs = out["cost_sensitivity"]
        print("  cost stress: %s | %s" % (cs.get("cost_verdict"), cs.get("note")))
    if out.get("ff"):
        print("  FF6: alpha %.2f%%/yr t=%.2f factor_tilt=%s" % (
            out["ff"].get("ff_alpha_ann", float("nan")) * 100, out["ff"].get("ff_alpha_t", float("nan")),
            out.get("factor_tilt")))
