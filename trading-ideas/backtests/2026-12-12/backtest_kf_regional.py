"""KF regional factor batch, PRE_REGISTER_kf_regional.md. 33 entries r239-r271."""
import io, json, urllib.request, zipfile
import numpy as np, pandas as pd
from common_bt import *

BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
REGIONS = [("Developed","developed"),("Developed_ex_US","developed-ex-us"),
           ("Europe","europe"),("Japan","japan"),
           ("Asia_Pacific_ex_Japan","asiapac-ex-japan"),("North_America","north-america")]
FACTORS = ["SMB","HML","RMW","CMA","WML"]

def fetch(fname):
    path = os.path.join(WORK, fname)
    if not os.path.exists(path):
        req = urllib.request.Request(BASE+fname, headers={"User-Agent":"Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=60).read()
        open(path,"wb").write(data)
    z = zipfile.ZipFile(path)
    return z.read(z.namelist()[0]).decode("latin-1")

def parse_monthly(raw):
    rows, header = [], None
    for line in raw.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if header is None:
            if parts and parts[0] == "" and len(parts) > 2 and "Mkt" in parts[1] or \
               (len(parts) > 1 and parts[1] in ("Mkt-RF","WML","Mom")):
                header = parts[1:]
            continue
        if len(parts) == len(header)+1 and parts[0].isdigit() and len(parts[0]) == 6:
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
    results = {}
    n = 239
    plan = []
    for reg, slug in REGIONS:
        five = parse_monthly(fetch(f"{reg}_5_Factors_CSV.zip"))
        mom = parse_monthly(fetch(f"{reg}_Mom_Factor_CSV.zip") if reg != "Asia_Pacific_ex_Japan"
                            else fetch("Asia_Pacific_ex_Japan_MOM_Factor_CSV.zip"))
        print(reg, "5F", five.shape, five.index[0], five.index[-1], list(five.columns),
              "| MOM", mom.shape, list(mom.columns))
        for f in FACTORS:
            plan.append((n, reg, slug, f, five, mom)); n += 1
    five = parse_monthly(fetch("Emerging_5_Factors_CSV.zip"))
    print("Emerging 5F", five.shape, five.index[0], five.index[-1], list(five.columns))
    for f in ["SMB","RMW","CMA"]:
        plan.append((n, "Emerging", "emerging", f, five, None)); n += 1
    for num, reg, slug, f, five, mom in plan:
        col = f
        src = five
        if f == "WML":
            src = mom; col = [c for c in mom.columns if c.upper() in ("WML","MOM")][0]
        s = src[col].loc["2006-01":"2026-10"].copy()
        s.index = s.index.asfreq("M")
        spy = spy_m_all.reindex(s.index)
        assert len(s) == 250 and spy.notna().all(), (reg, f, len(s))
        bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in s.index])
        outs = {}
        for bps_month in (0.0010, 0.0020, 0.0040):  # 5/10/20bps both legs
            outs[bps_month] = s - bps_month - 0.005/12
        out = run_gate(outs[0.0010], spy, freq="M", self_financing=True,
                       turnover_per_year=24.0,  # both legs monthly
                       strat_by_cost={10: outs[0.0020], 20: outs[0.0040]},
                       has_short=True, bear=bear)
        eid = f"r{num}-kf-{slug}-{f.lower()}"
        meta = {"id": eid, "region": reg, "factor": f, "n_months": len(s),
                "trades_legs": 500, "source_file": f"{reg}_5_Factors/Mom CSV"}
        print(eid, out["tier"], "t=%.2f" % out["full"]["t_gate"],
              "ho_alpha=%.2f%% ho_t=%.2f" % (out["holdout"]["alpha_annual"]*100, out["holdout"]["t_gate"]))
        write_results(f"results_r{num}.json", out, meta)
        results[eid] = {"tier": out["tier"], "t": out["full"]["t_gate"]}
    json.dump(results, open("kf_batch_summary.json","w"), indent=1)
    from collections import Counter
    print(Counter(v["tier"] for v in results.values()))

if __name__ == "__main__":
    main()
