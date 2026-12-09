"""r125：月界股债三 sleeve 组合（Beyond Passive Version A）；r125b：只留两条多头 sleeve（救援）。
规则见 PRE_REGISTER_r125.md。用法：python3 backtest_r125.py [r125|r125b]"""
import sys, os
import numpy as np, pandas as pd
import lib

VAR = sys.argv[1] if len(sys.argv) > 1 else "r125"
NAME = {"r125": "r125-month-boundary-stock-bond-overlay", "r125b": "r125b-month-boundary-long-sleeves"}[VAR]
START, END = "2006-12-01", "2026-12-08"
SL = 0.20
c = lib.load_closes(["SPY", "TLT"], start="2005-06-01", end=END)
rf_d, _ = lib.rf_daily_series(c.index)
R = c.pct_change(fill_method=None).fillna(0.0)
idx = c.index
me = np.where(lib.month_end_mask(idx).values)[0]

def build_weights(sleeves):
    W = pd.DataFrame(0.0, index=idx, columns=["SPY", "TLT"])   # 收盘时定下、次日吃收益的仓位
    entries = {1: 0, 2: 0, 3: 0}
    sb = {}
    for j in range(1, len(me)):
        D = me[j]; first = me[j - 1] + 1; E = D - 5
        if E <= first:
            continue
        end = min(first + 14, E)
        s_ret = c["SPY"].iloc[end] / c["SPY"].iloc[first - 1] - 1
        b_ret = c["TLT"].iloc[end] / c["TLT"].iloc[first - 1] - 1
        s_lead = s_ret > b_ret
        sb[idx[D]] = bool(s_lead)
        if 1 in sleeves:
            W.iloc[E:D, W.columns.get_loc("TLT")] += SL; entries[1] += 1
        if 2 in sleeves and not s_lead:
            W.iloc[E:D, W.columns.get_loc("SPY")] += SL; entries[2] += 1
        if 3 in sleeves and s_lead and D + 5 < len(idx):
            W.iloc[D:D + 5, W.columns.get_loc("TLT")] -= SL; entries[3] += 1
    return W, entries, sb

def port_from(W, cost_bps):
    held = W.shift(1).fillna(0.0)
    turnover = (W - W.shift(1, fill_value=0.0)).abs().sum(axis=1)
    longs = held.clip(lower=0).sum(axis=1)
    shorts = (-held.clip(upper=0)).sum(axis=1)
    port = (held * R).sum(axis=1) + (1 - longs) * rf_d.shift(1).fillna(0.0) \
        - cost_bps / 1e4 * turnover - shorts * lib.GC_BORROW_FLOOR / 252
    return port, turnover

sleeves = [1, 2, 3] if VAR == "r125" else [1, 2]
W, entries, sb = build_weights(sleeves)
spy_d = R["SPY"]
ntr = int(sum(entries.values()))

def run(bps, cs=None, Wx=None, name=NAME, short=None):
    Wx = W if Wx is None else Wx
    port, to = port_from(Wx, bps)
    has_short = (3 in sleeves) if short is None else short
    return lib.evaluate(port, spy_d, c, START, END, "D", name, turnover=to, n_trades=ntr, n_eff=450,
                        cost_bps=bps, cost_sensitivity=cs,
                        borrow_fee_ann=lib.GC_BORROW_FLOOR if has_short else None, has_short_leg=has_short)

cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
# 诊断：各 sleeve 单独（只报告、不进判定）
diag = {}
for s in sleeves:
    Ws, _, _ = build_weights([s])
    r = run(5, Wx=Ws, name="_diag_%d" % s, short=(s == 3))
    os.remove(os.path.join(lib.HERE, "returns__diag_%d.csv" % s))
    diag["sleeve%d" % s] = {"t_gate": r["full"]["t_gate"], "alpha_annual": r["full"]["alpha_annual"],
                            "holdout_alpha_annual": r["holdout"]["alpha_annual"], "holdout_t": r["holdout"]["t_gate"]}
port5, _ = port_from(W, 5)
yr = port5.loc[START:END].groupby(port5.loc[START:END].index.year).apply(lambda x: float(np.prod(1 + x) - 1))
out.update({"variant": VAR, "sleeves": sleeves, "sleeve_entries": entries, "sleeve_weight": SL,
            "invested_day_frac": float((W.loc[START:END].abs().sum(axis=1) > 0).mean()),
            "s_lead_month_frac": float(np.mean([v for k, v in sb.items() if k >= pd.Timestamp(START)])),
            "per_sleeve_diag": diag, "yearly_return": {str(k): v for k, v in yr.items()},
            "notes_impl": "VTI 用 SPY 代替；卖空所得不计息；TLT 借券费 GC 0.5%/年假设值"})
lib.write(NAME, out)
print("diag:", {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in diag.items()})
print("yearly:", {k: round(v * 100, 2) for k, v in out["yearly_return"].items()})
