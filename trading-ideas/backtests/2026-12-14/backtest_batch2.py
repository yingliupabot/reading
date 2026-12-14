"""Batch2 2026-12-14: r352-r356 Ken French US single factors SMB/HML/RMW/CMA/Mom
monthly official series, whole batch. PRE_REGISTER_batch2.md."""
import io, os, re, urllib.request, zipfile
import numpy as np, pandas as pd
from common_bt import *

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"

def fetch(fname):
    path = os.path.join(WORK, fname)
    if not os.path.exists(path):
        req = urllib.request.Request(BASE + fname, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    z = zipfile.ZipFile(path)
    return z.read(z.namelist()[0]).decode("latin-1")

def parse_monthly(raw):
    rows, header = [], None
    for line in raw.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if header is None:
            if len(parts) > 1 and parts[1] in ("Mkt-RF", "Mom", "WML"):
                header = parts[1:]
            continue
        if len(parts) == len(header) + 1 and parts[0].isdigit() and len(parts[0]) == 6:
            try: vals = [float(x) for x in parts[1:]]
            except ValueError: continue
            rows.append((parts[0], vals))
        elif rows and parts and not parts[0].isdigit():
            break
    df = pd.DataFrame([v for _, v in rows], columns=header,
                      index=pd.PeriodIndex([r[0] for r in rows], freq="M"))
    return df / 100.0

def main():
    panel = load_panel(["SPY"])
    spy_m_all = to_monthly(panel["SPY"].pct_change())
    five = parse_monthly(fetch("F-F_Research_Data_5_Factors_2x3_CSV.zip"))
    mom = parse_monthly(fetch("F-F_Momentum_Factor_CSV.zip"))
    print("US 5F", five.shape, five.index[0], five.index[-1], list(five.columns))
    print("US Mom", mom.shape, mom.index[0], mom.index[-1], list(mom.columns))
    plan = [(352, "SMB", five), (353, "HML", five), (354, "RMW", five),
            (355, "CMA", five), (356, "Mom", mom)]
    for num, col, src in plan:
        s = src[col].loc["2006-01":"2026-10"].copy()
        spy = spy_m_all.reindex(s.index)
        assert len(s) == 250 and spy.notna().all(), (col, len(s))
        bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in s.index])
        outs = {bps: s - drag - 0.005 / 12
                for bps, drag in ((5, 0.0010), (10, 0.0020), (20, 0.0040))}
        out = run_gate(outs[5], spy, freq="M", self_financing=True,
                       turnover_per_year=24.0,
                       strat_by_cost={10: outs[10], 20: outs[20]},
                       has_short=True, bear=bear)
        out = add_bear(out, outs[5], spy, bear)
        print(f"r{num} US {col}"); summarize(out)
        write_results(f"results_r{num}.json", out,
                      {"id": f"r{num}", "factor": col, "n_months": int(len(s)),
                       "trades_legs": 500,
                       "source_file": "KF F-F_Research_Data_5_Factors_2x3 / F-F_Momentum_Factor CSV"})

if __name__ == "__main__":
    main()
