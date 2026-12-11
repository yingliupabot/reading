"""Daily batch: r194 HAR vol-timing (SPY), r196 IBS (033), r197 trio (098), r198 trend+rsi2 (089).
PRE_REGISTER_batch1.md. Daily decisions at close, earn next-day close-to-close return.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import common_bt as cb

ROUND = os.path.dirname(os.path.abspath(__file__))
adj, close, open_ = cb.load_panel()
hl = pd.read_csv(os.path.join(ROUND, "_work", "spy_highlow.csv"), index_col=0, parse_dates=True)
spy = adj["SPY"].dropna()
spy_c = close["SPY"].dropna()  # unadjusted close for IBS
ret = spy.pct_change()
dates_all = spy.index
rf_daily = cb.gate.load_rf_daily(cb.RF_CACHE)

def rf_array(dates):
    """Per-day RF aligned to dates (Ken French daily; last value filled after file end)."""
    arr, filled = cb.gate.rf_for_periods([pd.Timestamp(d).date() for d in dates], rf_daily)
    return np.asarray(arr, float), int(filled)

def finish(name, strat_gross, turn, spy_rets, dates, self_fin=False, has_short=False):
    """strat_gross: pre-cost returns; turn: per-day |dw|; returns evaluated at 5bps base."""
    n = len(dates)
    split = int(0.8 * n)
    bear = cb.bear_mask_from_spy(spy.reindex(dates))
    out, rf_p = cb.run_gate(strat_gross - turn * 0.0005, spy_rets, dates, split,
                            self_financing=self_fin, bear_mask=bear, periods_per_year=252,
                            turnover_per_year=float(turn.sum() / (n / 252.0)),
                            cost_bps=5, label="只当组合零件", ff_freq="D",
                            has_short_leg=has_short)
    stress = cb.stress_test(strat_gross, spy_rets, dates, split, turn,
                            self_financing=self_fin, bear_mask=bear, periods_per_year=252,
                            ff_freq="D", has_short_leg=has_short)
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

# ---------------- r194 HAR vol timing ----------------
# RV proxy: squared daily returns
r2 = ret ** 2
log_rv = np.log(r2.replace(0, np.nan))
# HAR features per day s: day=log RV_s, week=mean last 5, month=mean last 22
day_f = log_rv
week_f = log_rv.rolling(5).mean()
mon_f = log_rv.rolling(22).mean()
X = pd.DataFrame({"d": day_f, "w": week_f, "m": mon_f})
y = log_rv.shift(-1)  # next-day log RV
sma200 = spy.rolling(200).mean()
idx = spy.index
w190 = pd.Series(0.0, index=idx)
# first decision: need 400 training days + 200d SMA; training pairs end at t-1
start_i = None
for i in range(450, len(idx)):
    t = idx[i]
    tr = slice(i - 400, i)  # pairs s in [i-400, i-1]
    Xtr = X.iloc[tr].dropna()
    ytr = y.iloc[tr].reindex(Xtr.index)
    ok = ytr.notna() & Xtr.notna().all(axis=1)
    Xtr, ytr = Xtr[ok], ytr[ok]
    if len(Xtr) < 300:
        continue
    A = np.column_stack([np.ones(len(Xtr)), Xtr.values])
    beta, *_ = np.linalg.lstsq(A, ytr.values, rcond=None)
    if i % 20 == 0 or start_i is None:
        beta_keep = beta
    else:
        beta = beta_keep
    x_t = X.iloc[i].values
    if np.isnan(x_t).any():
        continue
    pred_log = beta[0] + beta[1:].dot(x_t)
    sig_ann = np.sqrt(np.exp(pred_log) * 252.0)
    w = (1.0 / 3.0) * (0.18 / sig_ann)
    w = float(np.clip(w, -3, 3))
    if spy.iloc[i] < sma200.iloc[i]:
        w = float(np.clip(w, 0, 1))
    w190.iloc[i] = w
    if start_i is None:
        start_i = i
w190 = w190.iloc[start_i:]
# position decided at close t earns return t+1: shift weight by 1 day
w_earn = w190.shift(1).fillna(0.0)
d190 = w_earn.index
rf190, _f = rf_array(d190)
# funded strategy: idle capital earns T-bill (SPEC + gate design); leverage pays RF via (1-w) term
strat190 = w_earn.values * ret.reindex(d190).values + (1 - w_earn.values) * rf190 \
    - np.abs(np.minimum(w_earn.values, 0)) * (0.005 / 252.0)
turn190 = np.abs(np.diff(np.concatenate([[0.0], w_earn.values])))
out190 = finish("r194-har-vol-timing-spy", strat190, turn190,
                ret.reindex(d190).values, d190, has_short=True)
out190["trades"] = {"days_in": int((w_earn.values != 0).sum()),
                    "weight_changes": int((turn190 > 1e-9).sum())}
json.dump(out190, open(os.path.join(ROUND, "results_r194-har-vol-timing-spy_5bps.json"), "w"),
          indent=1, ensure_ascii=False)
print("r194 weight stats: mean %.2f max %.2f min %.2f frac_short %.2f" % (
    w_earn.mean(), w_earn.max(), w_earn.min(), (w_earn < 0).mean()))

# ---------------- quant-100: 031 / 033 / 061 states ----------------
d = spy["2008-01-01":"2026-11-30"]
r = d.pct_change()
sma200 = d.rolling(200).mean()
sma5 = d.rolling(5).mean()
sma210 = d.rolling(210).mean()
delta = d.diff()
gain = delta.clip(lower=0); loss = -delta.clip(upper=0)
rs = gain.ewm(alpha=1/2, adjust=False).mean() / loss.ewm(alpha=1/2, adjust=False).mean()
rsi2 = 100 - 100/(1+rs)
# 031 state
in031 = np.zeros(len(d), dtype=bool)
state = False
for i in range(len(d)):
    if not state and d.iloc[i] > sma200.iloc[i] and rsi2.iloc[i] < 10:
        state = True
    elif state and d.iloc[i] > sma5.iloc[i]:
        state = False
    in031[i] = state
entries031 = int((np.diff(np.concatenate([[0], in031.astype(int)])) > 0).sum())
print("031 entries:", entries031)
# 033 IBS state (unadjusted OHLC)
hc = spy_c.reindex(d.index); hh = hl["High"].reindex(d.index); ll = hl["Low"].reindex(d.index)
ibs = (hc - ll) / (hh - ll)
ibs = ibs.where(hh != ll, 0.5)
in033 = np.zeros(len(d), dtype=bool)
state = False
for i in range(len(d)):
    if pd.isna(ibs.iloc[i]):
        in033[i] = state; continue
    if not state and ibs.iloc[i] < 0.2:
        state = True
    elif state and ibs.iloc[i] > 0.8:
        state = False
    in033[i] = state
entries033 = int((np.diff(np.concatenate([[0], in033.astype(int)])) > 0).sum())
print("033 entries:", entries033)
# 061 turn of month: return-days = last trading day of month + first 3 of next
cal = d.index
tom_day = np.zeros(len(d), dtype=bool)  # day t+1 is a TOM return-day
for j in range(len(cal)):
    # is cal[j] the last trading day of its month?
    is_last = (j+1 == len(cal)) or (cal[j+1].month != cal[j].month)
    # rank of cal[j] within its month (0-based)
    rank = 0
    k = j
    while k > 0 and cal[k-1].month == cal[j].month:
        rank += 1; k -= 1
    if is_last or rank < 3:
        tom_day[j] = True
# weight decided at close t earns return t+1: in061[t] = tom_day[t+1]
in061 = np.zeros(len(d), dtype=bool)
in061[:-1] = tom_day[1:]
entries061 = int((np.diff(np.concatenate([[0], in061.astype(int)])) > 0).sum())
print("061 entries:", entries061, "TOM days:", int(tom_day.sum()))
# 001 monthly: close > SMA210 at month-end -> 100% SPY next month
me = d.resample("ME").last()
sma210_me = me.rolling(210//21).mean()  # approx monthly SMA(210d) ~ 10 months
# exact: SMA210 on daily closes evaluated at month-end
sma210_d = d.rolling(210).mean()
in001 = np.zeros(len(d), dtype=bool)
for j in range(len(d)):
    # last month-end on/before day j
    pass
# build monthly decision then forward-fill daily
dec = {}
for dt in me.index:
    s = sma210_d.loc[:dt].iloc[-1]
    dec[dt] = (me.loc[dt] > s) if not pd.isna(s) else False
in001_d = pd.Series(index=d.index, dtype=float)
cur = 0.0
for j, dt in enumerate(d.index):
    # decision month-end strictly before dt
    prev_mes = [m for m in me.index if m < dt]
    if prev_mes:
        cur = 1.0 if dec[prev_mes[-1]] else 0.0
    in001_d.iloc[j] = cur
in001 = in001_d.values.astype(bool)
print("001 in-days:", int(in001.sum()))
# Align: all state series decided at close t earn return t+1 -> shift by 1
def shift1(a):
    return np.concatenate([[False], a[:-1]])
in031_e, in033_e, in061_e, in001_e = shift1(in031), shift1(in033), shift1(in061), shift1(in001)
spy_r = r.values
# drop the first row (pct_change NaN) from every aligned series
in031_e, in033_e, in061_e, in001_e = in031_e[1:], in033_e[1:], in061_e[1:], in001_e[1:]
d = d.iloc[1:]
spy_r = spy_r[1:]
rf_q, _fq = rf_array(d.index)
# funded: idle capital earns T-bill (quant-100 SPEC: "idle capital earns T-bill")
def funded(w):
    return w * spy_r + (1 - w) * rf_q
# r196 = 033
w192 = in033_e.astype(float)
out192 = finish("r196-quant100-033-ibs-spy", funded(w192), np.abs(np.diff(np.concatenate([[0.0], w192]))), spy_r, d.index)
out192["trades"] = {"entries": entries033}
json.dump(out192, open(os.path.join(ROUND, "results_r196-quant100-033-ibs-spy_5bps.json"), "w"), indent=1, ensure_ascii=False)
# r197 = 098 union
w193 = ((in031_e | in033_e | in061_e)).astype(float)
out193 = finish("r197-quant100-098-short-term-trio-spy", funded(w193), np.abs(np.diff(np.concatenate([[0.0], w193]))), spy_r, d.index)
out193["trades"] = {"entries": int((np.diff(np.concatenate([[0], w193.astype(int)])) > 0).sum())}
json.dump(out193, open(os.path.join(ROUND, "results_r197-quant100-098-short-term-trio-spy_5bps.json"), "w"), indent=1, ensure_ascii=False)
# r198 = 089: 0.5*001 + 0.5*031
w194 = 0.5 * in001_e.astype(float) + 0.5 * in031_e.astype(float)
out194 = finish("r198-quant100-089-trend-plus-rsi2-spy", funded(w194), np.abs(np.diff(np.concatenate([[0.0], w194]))), spy_r, d.index)
out194["trades"] = {"weight_changes": int((np.abs(np.diff(np.concatenate([[0.0], w194]))) > 1e-9).sum()),
                    "entries031": entries031}
json.dump(out194, open(os.path.join(ROUND, "results_r198-quant100-089-trend-plus-rsi2-spy_5bps.json"), "w"), indent=1, ensure_ascii=False)
