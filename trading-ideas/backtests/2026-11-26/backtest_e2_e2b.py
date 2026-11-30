#!/usr/bin/env python3
"""Exploratory backtests E2 (r31 Kalshi Fed-path regime) + E2b (r32 Polymarket
recession-2026). Stdlib only. Spec: PRE_REGISTER.md (2026-11-26 round).
E2 needs e2_legs.json (Kalshi pull); E2b needs hist_rec2026_yes.json.
Run: python3 backtest_e2_e2b.py [e2b|e2|all]"""
import json, math, os, statistics, sys
from datetime import datetime, timezone, date, timedelta

ROUND = "_work/2026-11-26-daily-digging"
PROBES = os.path.join(ROUND, "probes")

def load_yahoo(path):
    raw = json.load(open(path))
    res = raw["chart"]["result"][0]
    ts = res["timestamp"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    out = {}
    for t, p in zip(ts, adj):
        if p is None:
            continue
        d = datetime.fromtimestamp(t, tz=timezone.utc).date()
        out[d] = p
    return out

spy = load_yahoo(os.path.join(ROUND, "spy_5y.json"))
tlt = load_yahoo(os.path.join(ROUND, "tlt_5y.json"))

def daily_rets(px):
    days = sorted(px)
    return {days[i]: px[days[i]] / px[days[i - 1]] - 1 for i in range(1, len(days))}

r_spy = daily_rets(spy)
r_tlt = daily_rets(tlt)

def sharpe(rets, ann):
    return statistics.mean(rets) / statistics.stdev(rets) * math.sqrt(ann)

def maxdd(equity):
    peak = equity[0]
    worst = 0.0
    for v in equity:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return worst

def run_regime(wdays, pos_for, switch_days, label):
    """Generic monthly-regime backtest. pos_for: {day: 'SPY'|'TLT'} for each
    window day; switch_days: set of first days of new positions (cost 5bps).
    Returns metrics dict. pos_for must cover all wdays."""
    strat_rets = []
    for d in wdays:
        p = pos_for[d]
        r = r_tlt[d] if p == "TLT" else r_spy[d]
        if d in switch_days:
            r -= 0.0005
        strat_rets.append(r)
    spy_rets = [r_spy[d] for d in wdays]
    tlt_rets = [r_tlt[d] for d in wdays]

    def equity(rets):
        eq = [1.0]
        for r in rets:
            eq.append(eq[-1] * (1 + r))
        return eq
    eq_s, eq_spy, eq_tlt = equity(strat_rets), equity(spy_rets), equity(tlt_rets)

    def monthly_rets(eq):
        # month-end equity vs prior month-end; base 1.0 before window start
        months = sorted({(d.year, d.month) for d in wdays})
        vals = []
        for (y, m) in months:
            mdays = [i for i, d in enumerate(wdays) if d.year == y and d.month == m]
            vals.append(eq[mdays[-1] + 1])
        rets = [vals[0] - 1.0]
        for i in range(1, len(vals)):
            rets.append(vals[i] / vals[i - 1] - 1)
        return rets
    mr_s = monthly_rets(eq_s)
    mr_spy = monthly_rets(eq_spy)
    return {
        "strat_sharpe_daily": sharpe(strat_rets, 252),
        "spy_sharpe_daily": sharpe(spy_rets, 252),
        "tlt_sharpe_daily": sharpe(tlt_rets, 252),
        "strat_sharpe_monthly": sharpe(mr_s, 12),
        "spy_sharpe_monthly": sharpe(mr_spy, 12),
        "strat_cum": eq_s[-1] - 1,
        "spy_cum": eq_spy[-1] - 1,
        "tlt_cum": eq_tlt[-1] - 1,
        "strat_maxdd": maxdd(eq_s),
        "spy_maxdd": maxdd(eq_spy),
        "n_days": len(wdays),
        "months_in_TLT_trading_days": sum(1 for d in wdays if pos_for[d] == "TLT"),
    }

def month_maxdd(wdays, eq, year, month):
    idx = [i for i, d in enumerate(wdays) if d.year == year and d.month == month]
    if not idx:
        return None
    base = eq[idx[0]]
    peak = base
    worst = 0.0
    for i in idx:
        v = eq[i + 1]
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return worst

# ---------------------------------------------------------------- E2b
def run_e2b():
    hist = json.load(open(os.path.join(PROBES, "hist_rec2026_yes.json")))["history"]
    hist = sorted(hist, key=lambda x: x["t"])

    def p_daily(d):
        cutoff = datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=timezone.utc).timestamp()
        p = None
        for pt in hist:
            if pt["t"] <= cutoff:
                p = pt["p"]
            else:
                break
        return p

    start, end = date(2026, 1, 2), date(2026, 11, 25)
    wdays = [d for d in sorted(r_spy) if start <= d <= end]
    decisions = []
    for m in range(1, 11):
        decisions.append([d for d in wdays if d.month == m][-1])

    out = {}
    for thr in (0.30, 0.25, 0.50):
        decs = []
        cur = "SPY"
        pos_for = {}
        switch_days = set()
        switches = 0
        di = 0
        targets = {}
        for d in decisions:
            p = p_daily(d)
            tgt = "TLT" if p >= thr else "SPY"
            decs.append([d.isoformat(), p, tgt])
            targets[d] = tgt
            if tgt != cur:
                switches += 1
            cur = tgt
        cur = "SPY"
        prev = "SPY"
        for d in wdays:
            while di < len(decisions) and decisions[di] < d:
                cur = targets[decisions[di]]
                di += 1
            pos_for[d] = cur
            if cur != prev:
                switch_days.add(d)
            prev = cur
        res = run_regime(wdays, pos_for, switch_days, "e2b")
        res["threshold"] = thr
        res["decisions"] = decs
        res["switches"] = switches
        # April 2026 within-month maxDD for strategy vs SPY
        def equity_of(pos):
            eq = [1.0]
            for d in wdays:
                r = r_tlt[d] if pos[d] == "TLT" else r_spy[d]
                if d in switch_days:
                    r -= 0.0005
                eq.append(eq[-1] * (1 + r))
            return eq
        eq_s = equity_of(pos_for)
        eq_spy = [1.0]
        for d in wdays:
            eq_spy.append(eq_spy[-1] * (1 + r_spy[d]))
        res["april_maxdd_strat"] = month_maxdd(wdays, eq_s, 2026, 4)
        res["april_maxdd_spy"] = month_maxdd(wdays, eq_spy, 2026, 4)
        out[str(thr)] = res
        print(f"E2b thr={thr}: decisions={len(decs)} switches={switches} "
              f"TLTdays={res['months_in_TLT_trading_days']} "
              f"stratSharpe={res['strat_sharpe_daily']:.3f} spySharpe={res['spy_sharpe_daily']:.3f} "
              f"cum={res['strat_cum']:.3%} vs SPY {res['spy_cum']:.3%} "
              f"maxDD={res['strat_maxdd']:.3%} vs {res['spy_maxdd']:.3%}")
    json.dump(out, open(os.path.join(ROUND, "results_e2b.json"), "w"), indent=1)
    return out

# ---------------------------------------------------------------- E2
def run_e2():
    legs = json.load(open(os.path.join(ROUND, "e2_legs.json")))
    # meeting table: close date -> legs {suffix: ticker}
    meetings = []
    for ev, mt in legs["meetings"].items():
        meetings.append((date.fromisoformat(mt["close"]), ev))
    meetings.sort()
    # price lookup: ticker -> {date_str: price}
    prices = {t: v["prices"] for t, v in legs["legs"].items()}
    suffix_w = {"C26": -50, "C>25": -50, "C24": -50, "C25": -25, "H0": 0,
                "H25": 25, "H26": 50, "H>25": 50}

    def leg_price_at(ticker, d):
        # last price on or before trading day d
        s = prices.get(ticker, {})
        best = None
        for ds, p in s.items():
            dd = date.fromisoformat(ds)
            if dd <= d and (best is None or dd > best[0]):
                best = (dd, p)
        return best[1] if best else None

    def E_at(d):
        # nearest upcoming meeting: smallest close date > d
        nxt = None
        for cdate, ev in meetings:
            if cdate > d:
                nxt = (cdate, ev)
                break
        if nxt is None:
            return None, None
        cdate, ev = nxt
        mt = legs["meetings"][ev]
        tot = 0.0
        e = 0.0
        detail = {}
        for suffix, ticker in mt["legs"].items():
            w = suffix_w[suffix]
            p = leg_price_at(ticker, d)
            if p is None:
                p = 0.0
            detail[suffix] = p
            tot += p
            e += w * p
        # missing H26 (24JUN): P=0 contributes nothing; tot is sum of present legs
        if tot <= 0:
            return None, (ev, detail)
        return e / tot, (ev, detail)

    start, end = date(2023, 5, 1), date(2026, 11, 25)
    wdays = [d for d in sorted(r_spy) if start <= d <= end]
    # decisions: last trading day of each month May 2023..Oct 2026
    decisions = []
    y, m = 2023, 5
    while (y, m) <= (2026, 10):
        mdays = [d for d in wdays if d.year == y and d.month == m]
        if mdays:
            decisions.append(mdays[-1])
        m += 1
        if m == 13:
            y, m = y + 1, 1
    print(f"E2: window {wdays[0]}->{wdays[-1]} ({len(wdays)} days), decisions: {len(decisions)}")

    def run_threshold(thr_lo, thr_hi, tlt_weight=1.0):
        decs = []
        cur = "SPY"
        targets = {}
        switches = 0
        for d in decisions:
            e, info = E_at(d)
            if e is None:
                tgt = cur
            elif e >= thr_hi:
                tgt = "TLT"
            elif e <= thr_lo:
                tgt = "SPY"
            else:
                tgt = cur
            decs.append([d.isoformat(), e, info[0] if info else None, tgt])
            targets[d] = tgt
            if tgt != cur:
                switches += 1
            cur = tgt
        pos_for = {}
        switch_days = set()
        cur = "SPY"
        prev = "SPY"
        di = 0
        for d in wdays:
            while di < len(decisions) and decisions[di] < d:
                cur = targets[decisions[di]]
                di += 1
            pos_for[d] = cur
            if cur != prev:
                switch_days.add(d)
            prev = cur
        if tlt_weight == 1.0:
            res = run_regime(wdays, pos_for, switch_days, "e2")
        else:
            # 50/50 variant: TLT months hold 50% SPY + 50% TLT (blend returns)
            strat_rets = []
            for d in wdays:
                if pos_for[d] == "TLT":
                    r = tlt_weight * r_tlt[d] + (1 - tlt_weight) * r_spy[d]
                else:
                    r = r_spy[d]
                if d in switch_days:
                    r -= 0.0005
                strat_rets.append(r)
            spy_rets = [r_spy[d] for d in wdays]
            tlt_rets = [r_tlt[d] for d in wdays]
            def equity(rets):
                eq = [1.0]
                for r in rets:
                    eq.append(eq[-1] * (1 + r))
                return eq
            eq_s, eq_spy = equity(strat_rets), equity(spy_rets)
            res = {
                "strat_sharpe_daily": sharpe(strat_rets, 252),
                "spy_sharpe_daily": sharpe(spy_rets, 252),
                "strat_cum": eq_s[-1] - 1, "spy_cum": eq_spy[-1] - 1,
                "strat_maxdd": maxdd(eq_s), "spy_maxdd": maxdd(eq_spy),
                "n_days": len(wdays),
                "months_in_TLT_trading_days": sum(1 for d in wdays if pos_for[d] == "TLT"),
            }
        res["thresholds"] = [thr_lo, thr_hi]
        res["tlt_weight"] = tlt_weight
        res["decisions"] = decs
        res["switches"] = switches
        return res

    out = {}
    main = run_threshold(-12.5, 12.5, 1.0)
    out["main_pm12.5"] = main
    print(f"E2 main ±12.5: switches={main['switches']} TLTdays={main['months_in_TLT_trading_days']} "
          f"stratSharpe={main['strat_sharpe_daily']:.3f} spySharpe={main['spy_sharpe_daily']:.3f} "
          f"cum={main['strat_cum']:.3%} vs SPY {main['spy_cum']:.3%} "
          f"maxDD={main['strat_maxdd']:.3%} vs {main['spy_maxdd']:.3%}")
    s0 = run_threshold(0.0, 0.0, 1.0)
    out["sens_0bp"] = s0
    print(f"E2 sens 0bp: switches={s0['switches']} stratSharpe={s0['strat_sharpe_daily']:.3f} cum={s0['strat_cum']:.3%}")
    s25 = run_threshold(-25.0, 25.0, 1.0)
    out["sens_pm25"] = s25
    print(f"E2 sens ±25bp: switches={s25['switches']} stratSharpe={s25['strat_sharpe_daily']:.3f} cum={s25['strat_cum']:.3%}")
    v50 = run_threshold(-12.5, 12.5, 0.5)
    out["variant_50pct_tlt"] = v50
    print(f"E2 variant 50% TLT: switches={v50['switches']} stratSharpe={v50['strat_sharpe_daily']:.3f} cum={v50['strat_cum']:.3%}")
    # E values table for the log
    print("E by decision:")
    for d_iso, e, ev, tgt in main["decisions"]:
        print(f"  {d_iso} E={e if e is None else round(e, 2)} {ev} -> {tgt}")
    json.dump(out, open(os.path.join(ROUND, "results_e2.json"), "w"), indent=1)
    return out

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("e2b", "all"):
        print("=== E2b ===")
        run_e2b()
    if which in ("e2", "all"):
        if os.path.exists(os.path.join(ROUND, "e2_legs.json")):
            print("=== E2 ===")
            run_e2()
        else:
            print("E2 skipped: e2_legs.json not ready yet (Kalshi pull still running)")
