"""r185（探索性）：平滑隔夜收益择时 SPY（Lou, Polk & Skouras 2026，z 分数版）。规则见 PRE_REGISTER_r185.md。
季度调仓，交易数 < 100，按规则判 blocked；本脚本只给探索性数字。"""
import os
import numpy as np, pandas as pd
import lib

NAME = "r185-spy-smoothed-overnight-timing"
START, END = "2006-12-01", "2026-09-30"
LAM = 1 / 121
BURN = 48

p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "open", "close", "adj_close"])
s = p[p.ticker == "SPY"].set_index("date").sort_index()
s = s[s.index >= "1993-01-29"]
adj_open = s.open * s.adj_close / s.close
o = np.log(adj_open / s.adj_close.shift(1)).dropna()
om = o.groupby(o.index.to_period("M")).sum()
S = om.copy() * np.nan
prev = None
for i, (k, v) in enumerate(om.items()):
    prev = v if prev is None else LAM * v + (1 - LAM) * prev   # 首月以当月值起算
    S.iloc[i] = prev
S = S.iloc[1:] if om.index[0] == pd.Period("1993-01", "M") else S

idx = s.index
spy_close = s.adj_close
rf_d, rf_filled = lib.rf_daily_series(idx)
spy_d = spy_close.pct_change(fill_method=None).fillna(0.0)
me = lib.month_end_mask(idx)
q_end = [d for d in idx[np.asarray(me)] if d.month in (3, 6, 9, 12)]
q_end = pd.DatetimeIndex(q_end)


def q_excess_next(q0, q1):
    r = spy_close.loc[q1] / spy_close.loc[q0] - 1
    rf = float(np.prod(1 + rf_d.loc[q0:q1].iloc[1:]) - 1)
    return r - rf


Sq = pd.Series({d: S.loc[d.to_period("M")] for d in q_end if d.to_period("M") in S.index})
burn_end = S.index[BURN - 1].to_timestamp(how="end")
weights = {}
log = []
for i, q in enumerate(q_end):
    if q < burn_end or q not in Sq.index:
        continue
    hist = Sq[(Sq.index >= burn_end) & (Sq.index <= q)]
    if len(hist) < 8:
        continue
    z = (Sq[q] - hist.median()) / hist.std(ddof=1)
    # 扩展窗口预测回归：下季度超额 ~ S（只用 q 之前已经实现的季度对）
    pairs = [(Sq[a], q_excess_next(a, b)) for a, b in zip(q_end[:-1], q_end[1:])
             if a in hist.index and b <= q]
    if len(pairs) < 8:
        continue
    x = np.array([a for a, _ in pairs]); y = np.array([b for _, b in pairs])
    bcoef = np.polyfit(x, y, 1)[0]
    w = float(np.sign(bcoef) * z)
    weights[q] = w
    log.append({"q": str(q.date()), "z": float(z), "b_sign": int(np.sign(bcoef)), "w": w})

target = pd.Series(np.nan, index=idx)
for q, w in weights.items():
    target.loc[q] = w
w = target.ffill().fillna(0.0)
held = w.shift(1).fillna(0.0)
turn = (w - w.shift(1, fill_value=0.0)).abs()
BORROW = lib.GC_BORROW_FLOOR


def build(cost_bps):
    return held * spy_d + (1 - held) * rf_d.shift(1).fillna(0.0) - cost_bps / 1e4 * turn \
        - held.clip(upper=0).abs() * BORROW / 252


closes = pd.DataFrame({"SPY": spy_close})


def run(cost_bps, cs=None):
    return lib.evaluate(build(cost_bps), spy_d, closes, START, END, "M", NAME, turnover=turn,
                        n_trades=int((turn.loc[START:END] > 1e-9).sum()), n_eff=450, cost_bps=cost_bps,
                        cost_sensitivity=cs, borrow_fee_ann=BORROW, has_short_leg=bool((held < 0).any()))


cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
ws = pd.Series(weights)
win = ws[(ws.index >= pd.Timestamp(START) - pd.Timedelta(days=95)) & (ws.index <= pd.Timestamp(END))]
out.update({"exploratory": True, "blocked_reason": "季度调仓，窗口内调仓 %d 次 < 100" % int((turn.loc[START:END] > 1e-9).sum()),
            "weights_in_window": {"min": float(win.min()), "max": float(win.max()), "mean_abs": float(win.abs().mean()),
                                  "share_short": float((win < 0).mean()), "n": int(len(win))},
            "quarterly_log": [l for l in log if l["q"] >= "2006-09-01"]})
lib.write(NAME, out)
print(out["blocked_reason"], out["weights_in_window"])
