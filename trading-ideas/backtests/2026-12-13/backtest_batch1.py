"""Batch1: q5 (4) + AQR VME composites (7), PRE_REGISTER_batch1.md."""
import json, os, re, urllib.request
import numpy as np, pandas as pd
from common_bt import *

def fetch(name, url):
    path = os.path.join(WORK, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return path

def main():
    panel = load_panel(["SPY"])
    spy_m = to_monthly(panel["SPY"].pct_change())
    # q5
    q5p = fetch("q5_monthly.csv",
        "https://global-q.org/uploads/1/2/2/6/122679606/q5_factors_monthly_2025.csv")
    q5 = pd.read_csv(q5p)
    q5.index = pd.PeriodIndex(year=q5.year, month=q5.month, freq="M")
    q5 = q5[["R_ME", "R_IA", "R_ROE", "R_EG"]] / 100.0
    # VME
    vmep = fetch("vme.xlsx",
        "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Value-and-Momentum-Everywhere-Factors-Monthly.xlsx")
    import openpyxl
    ws = openpyxl.load_workbook(vmep, read_only=True, data_only=True)["VME Factors"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [r for r in rows if r[0] == "DATE"][0]
    data = [r for r in rows if isinstance(r[0], str) and re.match(r"\d\d/\d\d/\d{4}", r[0])]
    vme = pd.DataFrame([r[1:7] for r in data], columns=list(hdr[1:7]),
                       index=pd.PeriodIndex(pd.to_datetime([r[0] for r in data]), freq="M"))
    vme=vme.apply(pd.to_numeric,errors="coerce")
    vme["VALMOM"] = (vme["VAL"] + vme["MOM"]) / 2
    print("q5", q5.shape, q5.index[0], q5.index[-1])
    print("vme", vme.shape, vme.index[0], vme.index[-1], list(vme.columns))

    plan = [("r289-q5-factors", q5, "R_ROE", "2025-12"),
            ("r302-q5-r-me", q5, "R_ME", "2025-12"),
            ("r303-q5-r-ia", q5, "R_IA", "2025-12"),
            ("r304-q5-r-eg", q5, "R_EG", "2025-12"),
            ("r291-aqr-vme-factors", vme, "VALMOM", "2026-10"),
            ("r305-vme-val", vme, "VAL", "2026-10"),
            ("r306-vme-mom", vme, "MOM", "2026-10"),
            ("r307-vme-val-ss", vme, "VAL^SS", "2026-10"),
            ("r308-vme-mom-ss", vme, "MOM^SS", "2026-10"),
            ("r309-vme-val-aa", vme, "VAL^AA", "2025-01"),
            ("r310-vme-mom-aa", vme, "MOM^AA", "2025-01")]
    summary = {}
    for eid, src, col, end in plan:
        s = src[col].loc["2006-01":end].astype(float)
        spy = spy_m.reindex(s.index)
        assert spy.notna().all() and s.notna().all(), (eid, len(s))
        bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in s.index])
        outs = {b: s - b - 0.005/12 for b in (0.0010, 0.0020, 0.0040)}
        out = run_gate(outs[0.0010], spy, freq="M", self_financing=True,
                       turnover_per_year=24.0,
                       strat_by_cost={10: outs[0.0020], 20: outs[0.0040]},
                       has_short=True, bear=bear)
        num = re.match(r"(r\d+)", eid).group(1)
        meta = {"id": eid, "factor": col, "n_months": len(s),
                "trades_legs": 2*len(s),
                "source": "global-q.org q5 monthly" if src is q5 else "AQR VME monthly"}
        print(eid, out["tier"], "t=%.2f" % out["full"]["t_gate"],
              "ho_alpha=%.2f%% ho_t=%.2f" % (out["holdout"]["alpha_annual"]*100,
                                              out["holdout"]["t_gate"]))
        write_results(f"results_{num}.json", out, meta)
        summary[eid] = {"tier": out["tier"], "t": out["full"]["t_gate"]}
    json.dump(summary, open("batch1_summary.json", "w"), indent=1)
    from collections import Counter
    print(Counter(v["tier"] for v in summary.values()))

if __name__ == "__main__":
    main()
