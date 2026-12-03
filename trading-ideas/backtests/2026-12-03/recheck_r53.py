"""Independent recheck of r53-congress-committee-aligned-buys (Claude 2026-12-02).

Written fresh from PRE_REGISTER.md (2026-12-02-2217). Does NOT import the
checked party's lib.py or backtest_r53.py. Same public data sources, same rules:
  - window 2016-01-04 -> 2026-11-25; entry = first trading day after filing date;
    hold 21 trading days; equal weight; cost 5bps one-way on weight changes;
    Sharpe rf=0, daily x sqrt(252); screen = first 80% of window trading days,
    holdout = last 20%; bear = days SPY close <= running peak -20% (peak tracked
    from 2006-01-03); gate = max(0.6, SPY Sharpe + 0.5) per segment.
Compares every number in results_r53-congress-committee-aligned-buys.json and
results_r53-control-nonaligned-buys.json at tol 1e-9 (report section) and the
meta counts exactly.
Usage: PYTHONPATH=<pyarrow path> python3 recheck_r53.py DATA_DIR
"""
import json
import os
import re
import sys
import unicodedata

import numpy as np
import pandas as pd

D = sys.argv[1]
START, END = "2016-01-04", "2026-11-25"
COST = 0.0005
HOLD = 21

# ---------- prices: wide adj_close panel ----------
px = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"),
                     columns=["date", "ticker", "adj_close"])
px = px[px["date"] >= "2005-06-01"]
panel = px.pivot(index="date", columns="ticker", values="adj_close").sort_index()
rets = panel.loc["2014-06-01":].pct_change(fill_method=None)
dates = rets.index
spy_ret = rets["SPY"]
spy_close = panel["SPY"].loc["2006-01-03":END].dropna()

# ---------- S&P 500 membership intervals + renames ----------
mem = pd.read_parquet(os.path.join(D, "sp", "membership_intervals.parquet"))
mem["base"] = mem["ticker"].str.replace(r"-\d{6}$", "", regex=True)
mem["end"] = mem["end"].fillna(pd.Timestamp("2100-01-01"))
ren = dict(zip(*[pd.read_csv(os.path.join(D, "sp", "renames.csv"))[c]
                 for c in ["old", "new"]]))
by_base = {k: g[["ticker", "start", "end"]].values
           for k, g in mem.groupby("base")}


def norm_ticker(t):
    return str(t).strip().upper().replace(".", "-").replace("/", "-")


def label(t, d):
    """Map a traded ticker to a panel column valid on date d."""
    t = norm_ticker(t)
    for cand in (t, ren.get(t)):
        if cand is None or cand not in by_base:
            continue
        for lab, s, e in by_base[cand]:
            if s <= d < e and lab in rets.columns:
                return lab
    return None


# ---------- committee -> sector map (PRE_REGISTER, fixed before the run) ----------
MAP = {
    "HSAG": ["Consumer Staples", "Materials"], "HSAS": ["Industrials"],
    "HSBA": ["Financials", "Real Estate"],
    "HSIF": ["Health Care", "Energy", "Utilities", "Communication Services"],
    "HSII": ["Energy", "Materials"], "HSPW": ["Industrials"],
    "HSSY": ["Information Technology"], "HSWM": ["Health Care"],
    "HSHM": ["Industrials", "Information Technology"],
    "SSAF": ["Consumer Staples", "Materials"], "SSAS": ["Industrials"],
    "SSBK": ["Financials", "Real Estate"],
    "SSCM": ["Communication Services", "Information Technology",
             "Industrials", "Consumer Discretionary"],
    "SSEG": ["Energy", "Utilities", "Materials"],
    "SSEV": ["Utilities", "Industrials", "Materials"],
    "SSFI": ["Health Care"], "SSHR": ["Health Care"],
    "SSHS": ["Industrials", "Information Technology"],
}
SEC_FIX = {"Telecommunications Services": "Communication Services",
           "Telecommunication Services": "Communication Services",
           "Alternative Carriers": "Communication Services",
           "Regional Banks": "Financials", "Airlines": "Industrials"}
sector = (pd.read_csv(os.path.join(D, "sector_hist_mine.csv"))
          .set_index("ticker")["sector"].replace(SEC_FIX).to_dict())

# ---------- filer name -> bioguide ----------
def tokens(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z\s-]", " ", s)
    out = [t for t in s.replace("-", " ").split()
           if t not in {"jr", "sr", "ii", "iii", "iv", "hon", "dr", "mr", "mrs", "ms"}]
    return out


leg = pd.read_csv(os.path.join(D, "legislators_mine.csv")).fillna("")
leg_rows = []
for b, f, l, nick, full, st in leg.itertuples(index=False):
    firsts = {x for x in [*tokens(f)[:1], *tokens(nick)[:1], *tokens(full)[:1]] if x}
    leg_rows.append((b, firsts, tokens(l), st))


def match_filer(filer, st):
    t = tokens(filer)
    if not t:
        return None
    cands = []
    for b, firsts, last, lst in leg_rows:
        if last and len(t) >= len(last) and t[-len(last):] == last:
            cands.append((b, t[0] in firsts, lst))
    strong = [c for c in cands if c[1]]
    for pool in (strong, cands):
        if len(pool) == 1:
            return pool[0][0]
        if st and len(pool) > 1:
            p2 = [c for c in pool if c[2] == st]
            if len(p2) == 1:
                return p2[0][0]
    return None


# ---------- committee monthly snapshots -> (month_end, bioguide) -> sectors ----------
cm = pd.read_csv(os.path.join(D, "committee_monthly_mine.csv"),
                 parse_dates=["month_end"])
cm = cm[cm["committee"].isin(MAP)]
secs_by = {}
for (me, b), g in cm.groupby(["month_end", "bioguide"]):
    s = set()
    for c in g["committee"]:
        s.update(MAP[c])
    secs_by[(me, b)] = s
months = pd.DatetimeIndex(sorted(cm["month_end"].unique()))

# ---------- events: both chambers, buys, disclosure-date entry ----------
evs = []
for ch, fname in [("house", "house_ptr_transactions.csv"),
                  ("senate", "senate_ptr_transactions.csv")]:
    d = pd.read_csv(os.path.join(D, "cta", "data", fname), low_memory=False)
    d = d[(d["transaction_type"] == "P") & (~d["option"].astype(bool))
          & d["ticker"].notna()]
    d = d[d["asset_type"].isna() | d["asset_type"].isin(["ST", "CS"])].copy()
    d["filing_date"] = pd.to_datetime(d["filing_date"], errors="coerce")
    d["transaction_date"] = pd.to_datetime(d["transaction_date"], errors="coerce")
    d["lag"] = (d["filing_date"] - d["transaction_date"]).dt.days
    d = d[(d["lag"] >= 0) & (d["lag"] <= 365)]
    d["chamber"] = ch
    evs.append(d)
ev = pd.concat(evs, ignore_index=True)
n_buys = len(ev)
fil = ev[["filer_name", "state_dst"]].drop_duplicates("filer_name")
bmap = {r.filer_name: match_filer(
    r.filer_name,
    str(r.state_dst)[:2] if isinstance(r.state_dst, str) else "")
    for r in fil.itertuples()}
ev["bioguide"] = ev["filer_name"].map(bmap)
pos = dates.searchsorted(ev["filing_date"].values, side="right")
ev = ev[pos < len(dates)].copy()
ev["entry_i"] = pos[pos < len(dates)]
ev["entry"] = dates[ev["entry_i"]]
ev = ev[(ev["entry"] >= pd.Timestamp(START) - pd.Timedelta(days=40))
        & (ev["entry"] <= pd.Timestamp(END))]
n_win = len(ev)
ev["label"] = [label(t, d) for t, d in zip(ev["ticker"], ev["entry"])]
ev = ev[ev["label"].notna()].copy()
n_sp = len(ev)
ev["sector"] = (ev["label"].str.replace(r"-\d{6}$", "", regex=True)
                .map(sector))
n_nosec = int(ev["sector"].isna().sum())
ev = ev[ev["sector"].notna()].copy()
mi = months.searchsorted(ev["filing_date"], side="left") - 1
ev["me"] = [months[i] if i >= 0 else pd.NaT for i in mi]
ev["csecs"] = [secs_by.get((pd.Timestamp(m), b), set())
               if isinstance(b, str) and pd.notna(m) else set()
               for m, b in zip(ev["me"], ev["bioguide"])]
ev["aligned"] = [s in cs for s, cs in zip(ev["sector"], ev["csecs"])]
ev["has_comm"] = ev["csecs"].map(bool)
u = ev.drop_duplicates(["filer_name"])
meta = {"all_buys": int(n_buys), "in_window": int(n_win),
        "in_window_sp500": int(n_sp), "dropped_no_sector": n_nosec,
        "with_sector": int(len(ev)), "filers": int(u.shape[0]),
        "filers_matched": int(u["bioguide"].notna().sum()),
        "events_matched_pct": round(float(ev["bioguide"].notna().mean() * 100), 1),
        "events_with_mapped_committee_pct": round(float(ev["has_comm"].mean() * 100), 1),
        "aligned_events": int(ev["aligned"].sum()),
        "nonaligned_events": int((~ev["aligned"]).sum()),
        "aligned_by_sector": ev[ev["aligned"]]["sector"].value_counts().to_dict()}
print("META", json.dumps(meta, ensure_ascii=False))

# ---------- holdings book ----------
R0 = rets.fillna(0.0)
RV = R0.values
cols = {c: i for i, c in enumerate(R0.columns)}


def book(sel):
    sel = sel.drop_duplicates(["label", "entry_i"])
    cnt = np.zeros_like(RV)
    for lab, ei in zip(sel["label"], sel["entry_i"]):
        cnt[ei + 1:min(ei + 1 + HOLD, len(dates)), cols[lab]] += 1
    held = (cnt > 0).astype(float)
    n = held.sum(1, keepdims=True)
    W = np.divide(held, n, out=np.zeros_like(held), where=n > 0)
    return W, len(sel)


# ---------- report (my own implementation of the PRE_REGISTER gates) ----------
def sharpe(r, freq=252):
    r = pd.Series(r).dropna()
    if len(r) < 2 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * np.sqrt(freq))


def cumret(r):
    r = pd.Series(r).dropna()
    return float((1 + r).prod() - 1)


def maxdd(r):
    r = pd.Series(r).dropna()
    if len(r) == 0:
        return None
    eq = (1 + r).cumprod()
    return float((eq / eq.cummax() - 1).min())


idx = rets.loc[START:END].index
dd = spy_close / spy_close.cummax() - 1
bear_days = dd[dd <= -0.20].index
nb = idx.difference(bear_days)


def run(sel, hedge=False):
    W, legs = book(sel)
    gross = (W * RV).sum(1)
    Wf = W
    if hedge:
        inv = W.sum(1)
        gross = gross - inv * RV[:, cols["SPY"]]
        Wf = np.concatenate([W, -inv[:, None]], 1)
    turn = np.abs(np.diff(Wf, axis=0, prepend=0)).sum(1)
    r = pd.Series(gross, index=dates) - COST * pd.Series(turn, index=dates)
    rr = r.loc[idx]
    spy_w = spy_ret.loc[idx]
    k = int(len(idx) * 0.8)
    s_scr, s_hold = rr.iloc[:k], rr.iloc[k:]
    b_scr, b_hold = spy_w.iloc[:k], spy_w.iloc[k:]
    rep = {
        "legs": int(legs), "n_native": int(len(rr)),
        "screen": {"n": int(len(s_scr)), "strat_sharpe": sharpe(s_scr),
                   "spy_sharpe": sharpe(b_scr)},
        "holdout": {"n": int(len(s_hold)), "strat_sharpe": sharpe(s_hold),
                    "spy_sharpe": sharpe(b_hold)},
        "bear": {"n_days": int(len(rr.loc[rr.index.intersection(bear_days)])),
                 "strat_sharpe": sharpe(rr.loc[rr.index.intersection(bear_days)]),
                 "spy_sharpe": sharpe(spy_close.pct_change().loc[
                     rr.index.intersection(bear_days)])},
        "full": {"strat_sharpe": sharpe(rr), "spy_sharpe": sharpe(spy_w),
                 "strat_cum": cumret(rr), "spy_cum": cumret(spy_w),
                 "strat_maxdd": maxdd(rr), "spy_maxdd": maxdd(spy_w)},
        "non_bear": {"n_days": int(len(nb)),
                     "strat_sharpe": sharpe(rr.loc[nb]),
                     "spy_sharpe": sharpe(spy_w.loc[nb])},
    }
    rep["screen"]["gate"] = max(0.6, (rep["screen"]["spy_sharpe"] or 0) + 0.5)
    rep["holdout"]["gate"] = max(0.6, (rep["holdout"]["spy_sharpe"] or 0) + 0.5)
    rep["screen"]["pass"] = (rep["screen"]["strat_sharpe"] is not None
                             and rep["screen"]["strat_sharpe"] >= rep["screen"]["gate"])
    rep["holdout"]["pass"] = (rep["holdout"]["strat_sharpe"] is not None
                              and rep["holdout"]["strat_sharpe"] >= rep["holdout"]["gate"])
    rep["bear"]["pass"] = (rep["bear"]["strat_sharpe"] is not None
                           and rep["bear"]["spy_sharpe"] is not None
                           and rep["bear"]["strat_sharpe"] >= rep["bear"]["spy_sharpe"])
    rep["compliant"] = bool(rep["screen"]["pass"] and rep["holdout"]["pass"]
                            and rep["bear"]["pass"] and legs >= 100)
    rep["blocked"] = bool(legs < 100)
    uu = sel.drop_duplicates(["label", "entry_i"])
    extra = {
        "gross_no_cost_sharpe": (round(sharpe(pd.Series((W * RV).sum(1),
                                 index=dates).loc[idx]), 3)
                                 if sharpe(pd.Series((W * RV).sum(1),
                                           index=dates).loc[idx]) is not None else None),
        "gross_no_cost_cum": round(cumret(pd.Series((W * RV).sum(1),
                                            index=dates).loc[idx]), 4),
        "invested_days_pct": round(float((W.sum(1) > 0)[dates.isin(idx)].mean() * 100), 1),
        "members": int(uu["filer_name"].nunique()),
        "top5_member_share": round(float(uu["filer_name"].value_counts(
            normalize=True).head(5).sum()), 3),
        "screen_dates": [str(idx[0].date()), str(idx[k - 1].date())],
        "holdout_dates": [str(idx[k].date()), str(idx[-1].date())],
    }
    return rep, extra


# ---------- compare ----------
def cmp_num(name, mine, theirs, tol=1e-9):
    if mine is None and theirs is None:
        return (name, True, mine, theirs)
    ok = (mine is not None and theirs is not None
          and abs(mine - theirs) <= tol)
    return (name, bool(ok), mine, theirs)


results = {}
for key, sel, hedge in [("r53", ev[ev["aligned"]], False),
                        ("r53-control", ev[~ev["aligned"]], False)]:
    rep, extra = run(sel, hedge)
    results[key] = {"report": rep, "extra": extra}

theirs = {}
for key, fname in [("r53", "results_r53-congress-committee-aligned-buys.json"),
                   ("r53-control", "results_r53-control-nonaligned-buys.json")]:
    theirs[key] = json.load(open(fname))

checks = []
for key in ["r53", "r53-control"]:
    mine, th = results[key]["report"], theirs[key]["report"]
    for sec in ["screen", "holdout"]:
        for f in ["strat_sharpe", "spy_sharpe", "gate"]:
            checks.append(cmp_num(f"{key}.{sec}.{f}", mine[sec][f], th[sec][f]))
        checks.append((f"{key}.{sec}.n", mine[sec]["n"] == th[sec]["n"],
                       mine[sec]["n"], th[sec]["n"]))
        checks.append((f"{key}.{sec}.pass", mine[sec]["pass"] == th[sec]["pass"],
                       mine[sec]["pass"], th[sec]["pass"]))
    for f in ["n_days", "strat_sharpe", "spy_sharpe"]:
        checks.append(cmp_num(f"{key}.bear.{f}", mine["bear"][f], th["bear"][f]))
    checks.append((f"{key}.bear.pass", mine["bear"]["pass"] == th["bear"]["pass"],
                   mine["bear"]["pass"], th["bear"]["pass"]))
    for f in ["strat_sharpe", "spy_sharpe", "strat_cum", "spy_cum",
              "strat_maxdd", "spy_maxdd"]:
        checks.append(cmp_num(f"{key}.full.{f}", mine["full"][f], th["full"][f]))
    for f in ["n_days", "strat_sharpe", "spy_sharpe"]:
        checks.append(cmp_num(f"{key}.non_bear.{f}", mine["non_bear"][f],
                              th["non_bear"][f]))
    checks.append((f"{key}.legs", mine["legs"] == th["legs"], mine["legs"], th["legs"]))
    checks.append((f"{key}.n_native", mine["n_native"] == th["n_native"],
                   mine["n_native"], th["n_native"]))
    checks.append((f"{key}.compliant", mine["compliant"] == th["compliant"],
                   mine["compliant"], th["compliant"]))
    for f in ["gross_no_cost_sharpe", "gross_no_cost_cum", "invested_days_pct",
              "members", "top5_member_share"]:
        checks.append(cmp_num(f"{key}.extra.{f}", results[key]["extra"][f],
                              theirs[key]["extra"][f], tol=1e-3
                              if f in ("gross_no_cost_sharpe", "gross_no_cost_cum")
                              else 1e-9))
    for f in ["screen_dates", "holdout_dates"]:
        checks.append((f"{key}.extra.{f}",
                       results[key]["extra"][f] == theirs[key]["extra"][f],
                       results[key]["extra"][f], theirs[key]["extra"][f]))

# meta (shared, from r53 file)
for f, v in theirs["r53"]["meta"].items():
    if f == "window":
        continue
    checks.append((f"meta.{f}", meta.get(f) == v, meta.get(f), v))

n_ok = sum(1 for _, ok, _, _ in checks if ok)
print(f"CHECKS {n_ok}/{len(checks)}")
for name, ok, mine, th in checks:
    if not ok:
        print("DIFF", name, "mine=", mine, "theirs=", th)
json.dump({"meta": meta, "results": results,
           "checks": [{"name": n, "ok": bool(o), "mine": str(m), "theirs": str(t)}
                      for n, o, m, t in checks],
           "n_ok": n_ok, "n_total": len(checks)},
          open("recheck_r53.json", "w"), ensure_ascii=False, indent=1)
print("wrote recheck_r53.json")
