"""r189：行业领先大盘（Hong, Torous & Valkanov 2007）择时 SPY：9 只行业 ETF 各做扩张窗口预测回归、等权组合预测、
均值方差仓位 γ=3、[0, 1.5]；r189b：只用 XLY/XLF/XLE/XLB（PRE_REGISTER_r189.md §14）。用法：python3 backtest_r189.py [r189|r189b]"""
import sys
import numpy as np, pandas as pd
import lib

VAR = sys.argv[1] if len(sys.argv) > 1 else "r189"
NAME = {"r189": "r189-spy-industry-lead-timing", "r189b": "r189b-spy-industry-lead-timing-htv4"}[VAR]
SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"] if VAR == "r189" else ["XLY", "XLF", "XLE", "XLB"]
START, END = "2006-12-01", "2026-11-30"
GAMMA, WMIN, WMAX = 3.0, 0.0, 1.5

closes = lib.load_closes(["SPY"] + SECT, start="1998-12-01")
idx = closes.index
rf_d, _ = lib.rf_daily_series(idx)
me = lib.month_end_mask(idx)
mpos = np.where(np.asarray(me))[0]
mdates = idx[mpos]
M = closes.iloc[mpos]
mret = M.pct_change()
rf_m = (1 + rf_d).groupby(idx.to_period("M")).prod() - 1
rf_m = rf_m.reindex(mdates.to_period("M")).values
y = mret["SPY"].values - rf_m                     # 月超额收益
X = {s: mret[s].values for s in SECT}

target = pd.DataFrame(np.nan, index=idx, columns=["SPY"])
log = []
first = np.where(mdates >= pd.Timestamp("2006-11-01"))[0][0]
last = np.where(mdates <= pd.Timestamp(END))[0][-1]
for t in range(first, last + 1):
    # 回归样本：s = 2..t-1（s=1 是 1999-01，需要 y_s 和 r_s 都有值；s+1 ≤ t）
    fs = []
    for s_ in SECT:
        xs = X[s_]
        rows = [s for s in range(1, t) if not np.isnan(xs[s]) and not np.isnan(y[s]) and not np.isnan(y[s + 1])]
        A = np.column_stack([np.ones(len(rows)), xs[rows], y[rows]])
        b = np.linalg.lstsq(A, y[[s + 1 for s in rows]], rcond=None)[0]
        fs.append(b[0] + b[1] * xs[t] + b[2] * y[t])
    f = float(np.mean(fs))
    var = float(np.nanvar(y[t - 59:t + 1], ddof=1))
    w = float(np.clip(f / (GAMMA * var), WMIN, WMAX))
    target.iloc[mpos[t]] = w
    log.append((str(mdates[t].date()), f, var, w, len(rows)))

def build(cost_bps):
    port, turn, n = lib.run_daily(target, closes[["SPY"]], rf_d, cost=cost_bps / 1e4)
    return port, turn, n

spy_d = closes["SPY"].pct_change(fill_method=None).fillna(0.0)


def run(cost_bps, cs=None):
    port, turn, n = build(cost_bps)
    return lib.evaluate(port, spy_d, closes, START, END, "M", NAME, turnover=turn, n_trades=n, n_eff=450,
                        cost_bps=cost_bps, cost_sensitivity=cs)


cs = lib.run_cost_stress(lambda b: run(b))
g = run(0)                 # 毛版（0bps），会覆盖 returns csv，所以 5bps 正式版放在它之后跑
out = run(5, cs)
port, turn, n = build(5)
net = port.loc[START:END]
yr = (1 + net).groupby(lambda x: x.year).prod() - 1
L = pd.DataFrame(log, columns=["date", "f", "var", "w", "n_obs"])
L = L[L.date >= "2006-11-30"]
out.update({"variant": VAR, "sectors": SECT,
            "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                           "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                           "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
            "avg_weight": float(L.w.mean()), "months_w0": int((L.w <= 1e-9).sum()), "months_w_max": int((L.w >= WMAX - 1e-9).sum()),
            "yearly_net": {str(k): float(v) for k, v in yr.items()},
            "notes_impl": "只做多 SPY、仓位 [0,1.5]，余额按 RF 计息/借入；扩张窗口 OLS（1999-02 起）逐行业 y_{s+1}~r_{i,s}+y_s，"
                          "9 个预测等权组合；σ² = 过去 60 个月超额收益方差；γ=3；月末收盘调仓"})
lib.write(NAME, out)
print("gross:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out["gross_0bps"].items()})
print("avg w %.2f, w=0 months %d, w=max months %d" % (out["avg_weight"], out["months_w0"], out["months_w_max"]))
print("yearly net:", {k: round(v * 100, 1) for k, v in out["yearly_net"].items()})
