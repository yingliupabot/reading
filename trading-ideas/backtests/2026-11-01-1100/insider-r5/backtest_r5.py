"""r5 backtest: adapted from r3 backtest.py (same accounting), plus
pre-registered segmentation: first 80% of equity trading days = selection,
last 20% = holdout; bear = days where SPY drawdown from window running peak
<= -20%, merged. Sharpe rf=0, cost 5bps one-way, cash 0.
Usage: python3 backtest_r5.py <main|naive> <hold_days> [tag]
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
R3 = Path.home() / "workspace/trading-ideas/sweeps/marathon/r3-insider-cluster"
DATA = R3 / "data"
RES = HERE / "results"
COST = 0.0005

def first_symbols(sym):
    if not isinstance(sym, str):
        return []
    return [p.strip().upper() for p in sym.replace(" ", "").split(",") if p.strip()]

def next_trading_day(cal, date, n=1):
    pos = cal.searchsorted(pd.Timestamp(date), side="right")
    if pos + n - 1 < len(cal):
        return cal[pos + n - 1]
    return None

def sharpe(r):
    r = np.asarray(r, dtype=float)
    s = r.std()
    return float(r.mean() / s * np.sqrt(252)) if s and s > 0 else 0.0

def run(variant, hold_days, tag):
    spec = f"r5_{variant}_h{hold_days}_{tag}"
    outdir = RES / spec
    outdir.mkdir(parents=True, exist_ok=True)
    coh = pd.read_csv(HERE / "cohorts_r5_14d.csv", dtype=str)
    coh["scan_date"] = pd.to_datetime(coh["scan_date"])
    coh["n_owners"] = coh["n_owners"].astype(int)
    coh["n_accessions"] = coh["n_accessions"].astype(int)
    coh["window_dollar"] = coh["window_dollar"].astype(float)
    if variant == "main":
        coh = coh[coh["n_accessions"] >= 2].reset_index(drop=True)
    # naive: owners>=2 already guaranteed by detection file
    coh["cid"] = np.arange(len(coh))
    total_cohorts = len(coh)

    prices = pd.read_csv(DATA / "prices_adjclose.csv.gz", compression="gzip",
                         index_col=0, parse_dates=True).sort_index()
    cal = prices.index
    price_cols = set(prices.columns)
    rows = []
    for r in coh.itertuples():
        entry = next_trading_day(cal, r.scan_date.date().isoformat(), 1)
        if entry is None:
            continue
        exitd = next_trading_day(cal, entry, hold_days)
        if exitd is None:
            continue
        col = next((s for s in first_symbols(r.symbol) if s in price_cols), None)
        if col is None:
            continue
        if pd.isna(prices[col].get(entry, np.nan)):
            continue
        rows.append({"cid": r.cid, "col": col, "entry": entry, "exit": exitd,
                     "window_dollar": r.window_dollar, "n_owners": r.n_owners,
                     "symbol": r.symbol, "issuer_name": r.issuer_name,
                     "scan_date": r.scan_date})
    C = pd.DataFrame(rows)
    print(f"[{spec}] cohorts: {total_cohorts} -> tradable: {len(C)} "
          f"({C.col.nunique() if len(C) else 0} tickers)", flush=True)
    if len(C) == 0:
        return None

    start, end = C.entry.min(), C.exit.max()
    sim_days = cal[(cal >= start) & (cal <= end)]
    dpos = {d: i for i, d in enumerate(sim_days)}
    cols = sorted(C.col.unique())
    cpos = {c: j for j, c in enumerate(cols)}
    P = prices.reindex(sim_days)[cols].to_numpy(dtype=np.float64)
    cids = C.cid.to_numpy()
    c_col = C.col.map(cpos).to_numpy()
    c_entry = C.entry.map(dpos).to_numpy()
    c_exit = C.exit.map(dpos).to_numpy()
    row_of = {cid: i for i, cid in enumerate(cids)}
    entries, exits = {}, {}
    for cid, e, x in zip(cids, c_entry, c_exit):
        entries.setdefault(e, []).append(cid)
        exits.setdefault(x, []).append(cid)

    shares, cash, last_px = {}, 1.0, {}
    cost_paid, n_trades = 0.0, 0
    equity = np.empty(len(sim_days))
    for ti in range(len(sim_days)):
        if ti in exits:
            for cid in exits[ti]:
                if cid not in shares:
                    continue
                j = int(c_col[row_of[cid]])
                p = P[ti, j]
                if np.isnan(p):
                    p = last_px.get(cid, np.nan)
                if np.isnan(p):
                    shares.pop(cid, None); continue
                val = shares[cid] * p
                cost_paid += val * COST; cash += val * (1 - COST)
                n_trades += 1; shares.pop(cid, None)
        for cid in list(shares.keys()):
            j = int(c_col[row_of[cid]])
            if np.isnan(P[ti, j]):
                p = last_px.get(cid, np.nan)
                if not np.isnan(p):
                    val = shares[cid] * p
                    cost_paid += val * COST; cash += val * (1 - COST); n_trades += 1
                shares.pop(cid, None)
        if ti in entries:
            new_cids = [c for c in entries[ti] if c not in shares]
            active = [c for c in shares] + new_cids
            port = cash
            for c in shares:
                j = int(c_col[row_of[c]])
                p = P[ti, j]
                port += shares[c] * (p if not np.isnan(p) else last_px.get(c, 0.0))
            if active:
                wts = np.ones(len(active)) / len(active)
                for c, w in zip(active, wts):
                    j = int(c_col[row_of[c]])
                    p = P[ti, j]
                    if np.isnan(p):
                        continue
                    target_val = port * w
                    cur_val = shares.get(c, 0) * p
                    dv = target_val - cur_val
                    if abs(dv) > 1e-12:
                        cost_paid += abs(dv) * COST
                        cash -= dv + abs(dv) * COST
                        shares[c] = shares.get(c, 0) + dv / p
                        n_trades += 1
                    last_px[c] = p
        tot = cash
        for cid in list(shares.keys()):
            j = int(c_col[row_of[cid]])
            p = P[ti, j]
            if np.isnan(p):
                p = last_px.get(cid, 0.0)
            else:
                last_px[cid] = p
            tot += shares[cid] * p
        equity[ti] = tot

    eq = pd.Series(equity, index=sim_days)
    ret = eq.pct_change().fillna(0).to_numpy()
    spy = pd.read_csv(R3.parent / "putwrite" / "SPY_full.csv", parse_dates=["Date"],
                      index_col="Date").sort_index()["Close"]
    spy = spy.reindex(sim_days).ffill()
    bh = (spy / spy.iloc[0]) * (1 - COST)
    bh_ret = bh.pct_change().fillna(0).to_numpy()
    spy_vals = spy.to_numpy(dtype=float)

    N = len(sim_days)
    split = int(0.8 * N)
    sel, hold = np.arange(N) < split, np.arange(N) >= split
    runmax = np.maximum.accumulate(spy_vals)
    dd = spy_vals / runmax - 1.0
    bear = dd <= -0.20

    def seg_metrics(mask, eq_s, bh_s, ret_s, spy_s):
        # cumret over the segment: equity segment endpoints (first value = start)
        # for holdout, start = equity[split-1] so the segment return is tradable
        return {
            "n_days": int(mask.sum()),
            "strat_cumret": float(eq_s.iloc[-1] / eq_s.iloc[0] - 1) if len(eq_s) > 1 else 0.0,
            "spy_cumret": float(bh_s.iloc[-1] / bh_s.iloc[0] - 1) if len(bh_s) > 1 else 0.0,
            "strat_sharpe": sharpe(ret_s),
            "spy_sharpe": sharpe(spy_s),
        }

    eq_sel, bh_sel = eq.iloc[:split], bh.iloc[:split]
    eq_hold = eq.iloc[split - 1:] if split > 0 else eq.iloc[split:]
    bh_hold = bh.iloc[split - 1:] if split > 0 else bh.iloc[split:]
    ret_hold = ret[split - 1:] if split > 0 else ret[split:]
    # holdout daily returns: first element is return from split-1 -> split (already in ret[split]); align:
    ret_hold = ret[split:]
    spy_hold = bh_ret[split:]
    m_sel = seg_metrics(sel, eq_sel, bh_sel, ret[:split], bh_ret[:split])
    # holdout cumret anchored at equity[split-1]
    m_hold = {
        "n_days": int(hold.sum()),
        "strat_cumret": float(eq.iloc[-1] / eq.iloc[split - 1] - 1),
        "spy_cumret": float(bh.iloc[-1] / bh.iloc[split - 1] - 1),
        "strat_sharpe": sharpe(ret_hold),
        "spy_sharpe": sharpe(spy_hold),
    }
    m_bear = {
        "n_days": int(bear.sum()),
        "strat_sharpe": sharpe(ret[bear]),
        "spy_sharpe": sharpe(bh_ret[bear]),
        "strat_mean_daily": float(ret[bear].mean()) if bear.sum() else 0.0,
        "spy_mean_daily": float(bh_ret[bear].mean()) if bear.sum() else 0.0,
    }
    m_bear_sel = {"n_days": int((bear & sel).sum()),
                  "strat_sharpe": sharpe(ret[bear & sel]), "spy_sharpe": sharpe(bh_ret[bear & sel])}
    m_bear_hold = {"n_days": int((bear & hold).sum()),
                   "strat_sharpe": sharpe(ret[bear & hold]), "spy_sharpe": sharpe(bh_ret[bear & hold])}
    roll = eq.cummax()
    metrics = {
        "spec": spec, "variant": variant, "hold_days": hold_days,
        "sample_start": str(sim_days[0].date()), "sample_end": str(sim_days[-1].date()),
        "n_trading_days": int(N),
        "split_index": int(split),
        "selection_end": str(sim_days[split - 1].date()),
        "holdout_start": str(sim_days[split].date()),
        "n_cohorts_total": int(total_cohorts),
        "n_cohorts_tradable": int(len(C)),
        "coverage": float(len(C) / total_cohorts) if total_cohorts else 0.0,
        "n_tickers": int(C.col.nunique()),
        "n_trades": int(n_trades), "cost_paid": float(cost_paid),
        "full": {"strat_cumret": float(eq.iloc[-1] / eq.iloc[0] - 1),
                 "spy_cumret": float(bh.iloc[-1] / bh.iloc[0] - 1),
                 "excess_pp": float((eq.iloc[-1] / eq.iloc[0] - 1) - (bh.iloc[-1] / bh.iloc[0] - 1)) * 100,
                 "strat_sharpe": sharpe(ret), "spy_sharpe": sharpe(bh_ret),
                 "strat_maxdd": float(((eq - roll) / roll).min())},
        "selection": m_sel, "holdout": m_hold, "bear": m_bear,
        "bear_selection": m_bear_sel, "bear_holdout": m_bear_hold,
    }
    # gates
    def gate(seg):
        return max(0.6, seg["spy_sharpe"] + 0.5)
    metrics["gates"] = {
        "selection_gate": gate(m_sel), "selection_pass": bool(m_sel["strat_sharpe"] >= gate(m_sel)),
        "holdout_gate": gate(m_hold), "holdout_pass": bool(m_hold["strat_sharpe"] >= gate(m_hold)),
        "bear_pass": bool(m_bear["strat_sharpe"] >= m_bear["spy_sharpe"]),
    }
    (outdir / "metrics.json").write_text(json.dumps(metrics, indent=1))
    eq.to_csv(outdir / "equity.csv", header=["equity"])
    C.to_csv(outdir / "cohorts_tradable.csv", index=False)
    print(json.dumps(metrics, indent=1), flush=True)
    return metrics

if __name__ == "__main__":
    variant = sys.argv[1] if len(sys.argv) > 1 else "main"
    hold = int(sys.argv[2]) if len(sys.argv) > 2 else 84
    tag = sys.argv[3] if len(sys.argv) > 3 else "main"
    run(variant, hold, tag)
