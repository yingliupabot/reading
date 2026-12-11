"""Daily batch 2: r201/r202 RISK-01 (SPY/GLD), r203 TREND-10 Ichimoku (SPY),
r205 AlphaPilot vol-target QQQ/BRK-B/SCHD. PRE_REGISTER_batch2.md.
Funded strategies: idle capital earns T-bill (rf added on cash portion).
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import common_bt as cb

ROUND = os.path.dirname(os.path.abspath(__file__))
adj, close, open_ = cb.load_panel()
extra3 = pd.read_csv(os.path.join(ROUND, "_work", "panel_adj_extra3.csv"), index_col=0, parse_dates=True)
for c in extra3.columns: adj[c] = extra3[c]
hl = pd.read_csv(os.path.join(ROUND, "_work", "spy_highlow.csv"), index_col=0, parse_dates=True)
spy = adj["SPY"].dropna()
rf_daily = cb.gate.load_rf_daily(cb.RF_CACHE)

def rf_array(dates):
    arr, filled = cb.gate.rf_for_periods([pd.Timestamp(d).date() for d in dates], rf_daily)
    return np.asarray(arr, float), int(filled)

def finish(name, strat_gross, turn, spy_rets, dates, has_short=False):
    n = len(dates)
    split = int(0.8 * n)
    bear = cb.bear_mask_from_spy(spy.reindex(dates))
    out, rf_p = cb.run_gate(strat_gross - turn * 0.0005, spy_rets, dates, split,
                            bear_mask=bear, periods_per_year=252,
                            turnover_per_year=float(turn.sum() / (n / 252.0)),
                            cost_bps=5, label="只当组合零件", ff_freq="D",
                            has_short_leg=has_short)
    stress = cb.stress_test(strat_gross, spy_rets, dates, split, turn,
                            bear_mask=bear, periods_per_year=252, ff_freq="D",
                            has_short_leg=has_short)
    out["stress"] = {str(k): {"tier": v["tier"], "reason": v["reason"],
                              "t_gate": v["full"]["t_gate"],
                              "holdout_t": v["holdout"]["t_gate"],
                              "holdout_sharpe": v["segments"]["holdout"]["sharpe"],
                              "holdout_alpha_ann": v["holdout"]["alpha_annual"]} for k, v in stress.items()}
    if stress[10]["tier"] == "killed" and out["tier"] != "killed":
        out["tier"] = "killed"
        out["reason"] = "10bps 压力测试不过：" + stress[10]["reason"]
        out["killed_by"] = "cost_stress_10bps"
    cb.write_results("results_%s_5bps.json" % name, out)
    print("n:", n, "split:", split, pd.Timestamp(dates[split]).date())
    return out

def risk01(ticker, name):
    s = adj[ticker].dropna()
    r = s.pct_change()
    roll_max = s.rolling(252).max()
    d = 1.0 - s / roll_max
    target = np.where(d <= 0.10, 1.0, np.maximum(0.10, 1.0 - (d - 0.10) * 0.5 / 0.10))
    target = pd.Series(target, index=s.index)
    # weight decided at close t earns return t+1
    w = target.shift(1).fillna(0.0)
    dts = w.index[w.notna() & (w.index >= pd.Timestamp("2006-01-01"))]
    w = w.reindex(dts)
    # first decision needs 252-day warmup; drop leading NaN target rows
    valid = target.notna()
    first = target[valid].index[0]
    dts = dts[dts > first]
    w = target.shift(1).reindex(dts).fillna(0.0)
    rf, _f = rf_array(dts)
    strat = w.values * r.reindex(dts).values + (1 - w.values) * rf
    turn = np.abs(np.diff(np.concatenate([[0.0], w.values])))
    sp = spy.pct_change().reindex(dts).values
    out = finish(name, strat, turn, sp, dts)
    out["trades"] = {"weight_change_days": int((turn > 1e-9).sum()),
                     "days_below_full": int((w.values < 0.999).sum())}
    json.dump(out, open(os.path.join(ROUND, "results_%s_5bps.json" % name), "w"), indent=1, ensure_ascii=False)
    print(name, "mean exposure %.3f min %.3f" % (w.mean(), w.min()))
    return out

risk01("SPY", "r201-risk01-drawdown-control-spy")
risk01("GLD", "r202-risk01-drawdown-control-gld")

# ---------------- r203 TREND-10 Ichimoku ----------------
h = hl["High"].reindex(spy.index); lo = hl["Low"].reindex(spy.index)
cl = close["SPY"].reindex(spy.index)
tenkan = (h.rolling(9).max() + lo.rolling(9).min()) / 2
kijun = (h.rolling(26).max() + lo.rolling(26).min()) / 2
senkou_a = ((tenkan + kijun) / 2).shift(26)
senkou_b = ((h.rolling(52).max() + lo.rolling(52).min()) / 2).shift(26)
cloud_top = pd.concat([senkou_a, senkou_b], axis=1).max(axis=1)
cloud_bot = pd.concat([senkou_a, senkou_b], axis=1).min(axis=1)
d = spy["2010-01-01":"2026-12-10"]
r = d.pct_change()
in_long = np.zeros(len(d), dtype=bool)
state = False
for i in range(len(d)):
    c, t, k = cl.reindex(d.index).iloc[i], tenkan.reindex(d.index).iloc[i], kijun.reindex(d.index).iloc[i]
    ct, cb_ = cloud_top.reindex(d.index).iloc[i], cloud_bot.reindex(d.index).iloc[i]
    if pd.isna(c) or pd.isna(t) or pd.isna(k) or pd.isna(ct):
        in_long[i] = state; continue
    if not state and c > ct and t > k:
        state = True
    elif state and (c < cb_ or t <= k):
        state = False
    in_long[i] = state
entries = int((np.diff(np.concatenate([[0], in_long.astype(int)])) > 0).sum())
print("TREND-10 entries:", entries, "in-days:", int(in_long.sum()))
w199 = pd.Series(np.concatenate([[False], in_long[:-1]]), index=d.index).astype(float)
dts = d.index[1:]
rf, _f = rf_array(dts)
strat = w199.values[1:] * r.values[1:] + (1 - w199.values[1:]) * rf
turn = np.abs(np.diff(np.concatenate([[0.0], w199.values[1:]])))
sp = spy.pct_change().reindex(dts).values
out199 = finish("r203-trend10-ichimoku-spy", strat, turn, sp, dts)
out199["trades"] = {"entries": entries}
json.dump(out199, open(os.path.join(ROUND, "results_r203-trend10-ichimoku-spy_5bps.json"), "w"), indent=1, ensure_ascii=False)

# ---------------- r205 AlphaPilot vol-target ----------------
qqq = adj["QQQ"]; brk = adj["BRK-B"]; schd = adj["SCHD"]
port_r = 0.5 * qqq.pct_change() + 0.3 * brk.pct_change() + 0.2 * schd.pct_change()
port_r = port_r["2016-01-01":"2026-12-10"].dropna()
vol20 = port_r.rolling(20).std() * np.sqrt(252)
k = np.floor((0.15 / vol20) / 0.1) * 0.1
k = k.clip(0, 1.0)
# only trade when the档位 changes; weight decided at close t earns return t+1
k_earn = k.shift(1)
dts = k_earn.dropna().index
k_earn = k_earn.reindex(dts).fillna(0.0)
rf, _f = rf_array(dts)
strat = k_earn.values * port_r.reindex(dts).values + (1 - k_earn.values) * rf
turn = np.abs(np.diff(np.concatenate([[0.0], k_earn.values])))
sp = spy.pct_change().reindex(dts).values
out201 = finish("r205-alphapilot-vol-target-qqq-brk-schd", strat, turn, sp, dts)
out201["trades"] = {"档位_changes": int((turn > 1e-9).sum()),
                    "mean_exposure": float(k_earn.mean())}
json.dump(out201, open(os.path.join(ROUND, "results_r205-alphapilot-vol-target-qqq-brk-schd_5bps.json"), "w"), indent=1, ensure_ascii=False)
print("r205 mean k %.3f" % k_earn.mean())
