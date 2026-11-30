"""r16-paa: Pragmatic Asset Allocation (Quantpedia tranching original).
Pre-registered in PRE_REGISTER.md. 4 tranches x 25%. Each tranche: signal at its
quarter-end (Dec/Mar/Jun/Sep), execution 1 month later, 12m hold. At signal:
top-2 of QQQ/ACWI/EEM by 12m momentum, trend filter (price > 12M MA, trailing
12 month-end prices incl. signal month); each passing asset = half the tranche;
failing half -> hedge. YC gate (3M > 10Y at signal, FRED month-end) -> whole
tranche to hedge. Hedge: GLD/IEF/cash top-2 by 12m momentum + trend filter
(cash momentum 0, always passes), hedge share split equally. Stop-loss: only
at quarter-end checks; a held non-cash asset whose price fell below its 12M MA
is sold at the next month-end into the tranche's current hedge composition
(if the tranche holds no hedge part, proceeds go to cash). Unallocated tranche
capital (before its first signal) sits in BIL.
Execution timing (per the paper's explicit 1-month wait): a composition decided
at signal month m is executed at month-end m+1 and earns monthly returns from
m+2. Costs: 5bps one-way on traded notional at each execution.
"""
import pandas as pd, numpy as np, json, sys
sys.path.insert(0, ".")
from lib import report, monthly_returns

FUNDS = ["QQQ", "ACWI", "EEM", "IEF", "GLD", "BIL"]
RISK = ["QQQ", "ACWI", "EEM"]
HEDGE = ["GLD", "IEF", "BIL"]

def load(t):
    return pd.read_csv(f"{t}_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

px = {t: load(t) for t in FUNDS}
spy_px = px["QQQ"].index  # placeholder replaced below
spy_px = pd.read_csv("SPY_daily.csv", index_col=0, parse_dates=True)["Adj Close"]

me = {t: s.resample("M").last() for t, s in px.items()}
mret = {t: me[t].pct_change(fill_method=None) for t in FUNDS}
dret = {t: s.pct_change(fill_method=None).reindex(spy_px.index).fillna(0.0) for t, s in px.items()}

# FRED month-end yields
d3 = pd.read_csv("fred_DGS3MO.csv", index_col=0, parse_dates=True)["DGS3MO"]
d10 = pd.read_csv("fred_DGS10.csv", index_col=0, parse_dates=True)["DGS10"]
yc3 = d3.resample("M").last()
yc10 = d10.resample("M").last()

def mom12(t, m):
    return float(me[t].loc[m] / me[t].shift(12).loc[m] - 1)

def trend_up(t, m):
    ma = float(me[t].loc[:m].iloc[-12:].mean())
    return float(me[t].loc[m]) > ma

def hedge_comp(m):
    """Hedge sub-composition at month m: dict asset->share of the hedge part."""
    scored = {t: (mom12(t, m) if t != "BIL" else 0.0) for t in HEDGE}
    ranked = sorted(HEDGE, key=lambda t: scored[t], reverse=True)[:2]
    passing = [t for t in ranked if t == "BIL" or trend_up(t, m)]
    if not passing:
        passing = ["BIL"]
    return {t: 1.0 / len(passing) for t in passing}

def tranche_signal(m):
    """New tranche composition at signal month m. Returns (risky, hedge) dicts
    of within-tranche weights."""
    yc_gate = False
    if m in yc3.index and m in yc10.index:
        yc_gate = float(yc3.loc[m]) > float(yc10.loc[m])
    ranked = sorted(RISK, key=lambda t: mom12(t, m), reverse=True)[:2]
    passing = [t for t in ranked if trend_up(t, m)] if not yc_gate else []
    risky = {t: 0.5 for t in passing}
    hedge_share = 1.0 - 0.5 * len(passing)
    hc = hedge_comp(m)
    hedge = {t: hedge_share * s for t, s in hc.items()} if hedge_share > 0 else {}
    return risky, hedge

months = me["QQQ"].index
# signal months per tranche: 0=Dec, 1=Mar, 2=Jun, 3=Sep
sig_month = {0: 12, 1: 3, 2: 6, 3: 9}
# tranche state: (risky dict, hedge dict) of within-tranche weights
tranches = {k: ({}, {"BIL": 1.0}) for k in range(4)}
# pending executions: exec month-end -> list of actions ("signal", k, risky, hedge)
# or ("stop", k, asset)
pending_exec = {}
comp_history = {}   # exec month-end -> full portfolio weights dict
first_sig = pd.Timestamp("2009-03-31")
last_sig = pd.Timestamp("2026-09-30")
for m in months:
    if m < first_sig or m > pd.Timestamp("2026-10-31"):
        continue
    # 1. apply executions due at this month-end (close of m)
    if m in pending_exec:
        for act in pending_exec[m]:
            if act[0] == "signal":
                _, k, risky, hedge = act
                tranches[k] = (risky, hedge)
            else:
                _, k, t = act
                risky, hedge = tranches[k]
                if t in risky:
                    w = risky.pop(t)
                    tot = sum(hedge.values())
                    if hedge and tot > 0:
                        for ht in hedge:
                            hedge[ht] += w * hedge[ht] / tot
                    else:
                        hedge["BIL"] = hedge.get("BIL", 0.0) + w
                    tranches[k] = (risky, hedge)
        full = {}
        for k in range(4):
            risky, hedge = tranches[k]
            for t, w in {**risky, **hedge}.items():
                full[t] = full.get(t, 0.0) + 0.25 * w
        comp_history[m] = full
    # 2. tranche signals at this quarter-end
    if m <= last_sig:
        for k, sm in sig_month.items():
            if m.month == sm:
                risky, hedge = tranche_signal(m)
                exec_m = m + pd.offsets.MonthEnd(1)  # next calendar month-end
                pending_exec.setdefault(exec_m, []).append(("signal", k, risky, hedge))
        # 3. quarter-end stop checks (against current holdings)
        if m.month in (3, 6, 9, 12):
            exec_m = m + pd.offsets.MonthEnd(1)  # next calendar month-end
            for k in range(4):
                risky, _ = tranches[k]
                for t in list(risky.keys()):
                    if not trend_up(t, m):
                        pending_exec.setdefault(exec_m, []).append(("stop", k, t))

# count legs: weight changes at each execution vs previous snapshot
trades = 0
prev = {}
for exec_m in sorted(comp_history):
    full = comp_history[exec_m]
    keys = set(prev) | set(full)
    trades += sum(1 for k in keys if abs(full.get(k, 0.0) - prev.get(k, 0.0)) > 1e-9)
    prev = full
print("executions:", len(comp_history), "trades:", trades)

# daily strategy returns: composition effective from the day after each exec month-end
exec_months = sorted(comp_history)
strat_daily = pd.Series(index=spy_px.index, dtype=float)
cost_day = {}
prev = {}
for ei, exec_m in enumerate(exec_months):
    full = comp_history[exec_m]
    keys = set(prev) | set(full)
    turnover = sum(abs(full.get(k, 0.0) - prev.get(k, 0.0)) for k in keys)
    # cost charged on the execution day (month-end close)
    ex_idx = spy_px.index.searchsorted(exec_m, side="right") - 1
    ex_day = spy_px.index[ex_idx]
    cost_day[ex_day] = turnover * 0.0005
    nxt = exec_months[ei + 1] if ei + 1 < len(exec_months) else pd.Timestamp("2026-11-30")
    nxt_idx = spy_px.index.searchsorted(nxt, side="right") - 1
    nxt_day = spy_px.index[nxt_idx]
    days = spy_px.index[(spy_px.index > ex_day) & (spy_px.index <= nxt_day)]
    for d in days:
        strat_daily.loc[d] = sum(wi * dret[f].loc[d] for f, wi in full.items())
    prev = full
strat_daily = strat_daily.dropna()
print("strat daily n:", len(strat_daily), strat_daily.index.min().date(), "->", strat_daily.index.max().date())
for d, c in cost_day.items():
    if d in strat_daily.index:
        strat_daily.loc[d] -= c

strat_m = monthly_returns(strat_daily)
spy_m = monthly_returns(spy_px.pct_change(fill_method=None).loc[strat_daily.index])
common = strat_m.index.intersection(spy_m.index)
strat_m, spy_m = strat_m.loc[common], spy_m.loc[common]
print("months:", len(strat_m))

out = report("r16-paa", strat_daily, strat_m, 12, spy_px, spy_m, trades, "2009-05->2026-11")
print(json.dumps(out, indent=2, ensure_ascii=False))
json.dump(out, open("results_paa.json", "w"), indent=2, ensure_ascii=False)
