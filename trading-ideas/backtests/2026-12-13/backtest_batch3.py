"""Batch3: JKP 13 themes + LIQ/FIN/PEAD/Century/TSMOM/KF49. PRE_REGISTER_batch3.md."""
import io, json, os, re, urllib.request, zipfile
import numpy as np, pandas as pd
from common_bt import *

def fetch(name, url):
    path = os.path.join(WORK, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=60).read())
    return path

def run_monthly(eid, s, spy_m, panel, meta, cost_series=None, turnover=24.0):
    spy = spy_m.reindex(s.index)
    assert spy.notna().all() and s.notna().all(), (eid, len(s), s.isna().sum())
    bear = bear_mask_monthly(panel["SPY"], [p.end_time for p in s.index])
    if cost_series is None:  # published factor: flat bp/month + borrow
        outs = {10: s - 0.0020 - 0.005/12, 20: s - 0.0040 - 0.005/12}
        base = s - 0.0010 - 0.005/12
    else:
        base, outs = cost_series[5], {10: cost_series[10], 20: cost_series[20]}
    out = run_gate(base, spy, freq="M", self_financing=True,
                   turnover_per_year=turnover, strat_by_cost=outs,
                   has_short=True, bear=bear)
    meta.update({"n_months": len(s), "trades_legs": int(meta.get("trades_legs", 2*len(s)))})
    print(eid, out["tier"], "t=%.2f" % out["full"]["t_gate"],
          "ho_t=%.2f" % out["holdout"]["t_gate"])
    write_results("results_%s.json" % eid.split("-")[0], out, meta)
    return out

def main():
    panel = load_panel(["SPY"])
    spy_m = to_monthly(panel["SPY"].pct_change())
    summary = {}
    # JKP
    p = fetch("jkp_usa.zip", "https://data.jkpfactors.com/public/%5Busa%5D_%5Ball_themes%5D_%5Bmonthly%5D_%5Bvw_cap%5D.zip")
    z = zipfile.ZipFile(p)
    df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
    themes = sorted(df.name.unique())
    print("JKP themes", themes)
    ids = ["r290-jkp-theme-factors"] + ["r%d-jkp-%s" % (311+i, t.replace("_", "-"))
                                       for i, t in enumerate(themes[1:])]
    for eid, theme in zip(ids, themes):
        d = df[df.name == theme]
        s = pd.Series(d.ret.values, index=pd.PeriodIndex(pd.to_datetime(d.date), freq="M"))
        s = s.loc["2006-01":"2025-12"].astype(float)
        out = run_monthly(eid, s, spy_m, panel,
                          {"id": eid, "factor": theme, "source": "JKP USA themes vw_cap"})
        summary[eid] = out["tier"]
    # LIQ_V
    p = fetch("liq.txt", "https://faculty.wharton.upenn.edu/wp-content/uploads/2016/11/liq_data_1962_2025.txt")
    rows = []
    for line in open(p):
        parts = line.split()
        if len(parts) == 4 and parts[0].isdigit() and len(parts[0]) == 6:
            rows.append((parts[0], float(parts[3])))
    s = pd.Series([v for _, v in rows],
                  index=pd.PeriodIndex([r[0] for r in rows], freq="M")).loc["2006-01":"2025-12"]
    summary["r323"] = run_monthly("r323-pastor-stambaugh-liq-v", s, spy_m, panel,
        {"id": "r323-pastor-stambaugh-liq-v", "factor": "LIQ_V", "source": "Pastor-Stambaugh Wharton"})["tier"]
    # DHS FIN/PEAD (percent)
    p = fetch("dhs.xlsx", "https://docs.google.com/spreadsheets/d/1K78rVuWEW6doD7ZdMVQCRJ4z0azM50vP/export?format=xlsx")
    dhs = pd.read_excel(p, sheet_name="DHS factors")
    dhs.index = pd.PeriodIndex(dhs.Date.astype(str), freq="M")
    for eid, col in [("r324-dhs-fin", "FIN"), ("r325-dhs-pead", "PEAD")]:
        s = (dhs[col] / 100.0).loc["2006-01":"2024-12"].astype(float)
        summary[eid] = run_monthly(eid, s, spy_m, panel,
            {"id": eid, "factor": col, "source": "DHS author sheet"})["tier"]
    # Century
    p = fetch("century.xlsx", "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Century-of-Factor-Premia-Monthly.xlsx")
    import openpyxl
    ws = openpyxl.load_workbook(p, read_only=True, data_only=True)["Century of Factor Premia"]
    rows = list(ws.iter_rows(values_only=True))
    hdr = [r for r in rows if r[0] == "Date"][0]
    data = [r for r in rows if isinstance(r[0], str) and re.match(r"\d\d/\d\d/\d{4}", r[0])]
    cen = pd.DataFrame([r[1:] for r in data], columns=list(hdr[1:]),
                       index=pd.PeriodIndex(pd.to_datetime([r[0] for r in data]), freq="M"))
    cen = cen.apply(pd.to_numeric, errors="coerce")
    for eid, col in [("r326-century-carry", "All asset classes Carry"),
                     ("r327-century-defensive", "All asset classes Defensive"),
                     ("r328-century-multi-style", "All asset classes Multi-style")]:
        s = cen[col].loc["2006-01":"2026-02"].astype(float)
        summary[eid] = run_monthly(eid, s, spy_m, panel,
            {"id": eid, "factor": col, "source": "AQR Century of Factor Premia"})["tier"]
    # TSMOM
    p = fetch("tsmom.xlsx", "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Time-Series-Momentum-Factors-Monthly.xlsx")
    ws = openpyxl.load_workbook(p, read_only=True, data_only=True)["TSMOM Factors"]
    rows = [r for r in ws.iter_rows(values_only=True) if hasattr(r[0], "year")]
    s = pd.Series([float(r[1]) for r in rows],
                  index=pd.PeriodIndex([r[0] for r in rows], freq="M")).loc["2006-01":"2026-05"]
    summary["r329"] = run_monthly("r329-aqr-tsmom", s, spy_m, panel,
        {"id": "r329-aqr-tsmom", "factor": "TSMOM", "source": "AQR TSMOM factors"})["tier"]
    # KF49 industry momentum
    p = fetch("kf49.zip", "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/49_Industry_Portfolios_CSV.zip")
    z = zipfile.ZipFile(p); raw = z.read(z.namelist()[0]).decode("latin-1")
    lines = raw.splitlines(); hdr_i = None
    for i, line in enumerate(lines):
        if "Average Value Weighted Returns -- Monthly" in line:
            hdr_i = i + 1; break
    header = [x.strip() for x in lines[hdr_i].split(",")[1:]]
    rows = []
    for line in lines[hdr_i+1:]:
        parts = [x.strip() for x in line.split(",")]
        if len(parts) == len(header) + 1 and parts[0].isdigit() and len(parts[0]) == 6:
            rows.append((parts[0], [float(x) for x in parts[1:]]))
        elif rows:
            break
    ind = pd.DataFrame([v for _, v in rows], columns=header,
                       index=pd.PeriodIndex([r[0] for r in rows], freq="M")) / 100.0
    ind[ind <= -0.9999] = np.nan
    print("KF49", ind.shape, ind.index[0], ind.index[-1])
    mom6 = (1 + ind).rolling(6).apply(np.prod, raw=True) - 1
    gross, weights_hist = {}, {}
    prev = pd.Series(0.0, index=header); turn_total = 0.0; legs = 0
    cost = {5: {}, 10: {}, 20: {}}
    for t in ind.index:
        if t < pd.Period("2006-01", "M") or t > pd.Period("2026-10", "M"):
            continue
        sig = mom6.shift(1).loc[t].dropna()
        w = pd.Series(0.0, index=header)
        w[sig.nlargest(10).index] = 0.1; w[sig.nsmallest(10).index] = -0.1
        dw = (w - prev).abs(); turn_total += dw.sum(); legs += int((dw > 1e-9).sum())
        ret = float((w * ind.loc[t].fillna(0)).sum())
        for bps in (5, 10, 20):
            cost[bps][t] = ret - dw.sum() * bps / 10000.0 - 0.005/12
        prev = w
    cs = {bps: pd.Series(v) for bps, v in cost.items()}
    s = cs[5]
    summary["r330"] = run_monthly("r330-kf49-industry-momentum", s, spy_m, panel,
        {"id": "r330-kf49-industry-momentum", "factor": "49ind 6m top10/bottom10",
         "source": "Ken French 49 Industry VW", "trades_legs": legs},
        cost_series=cs, turnover=turn_total / (len(s)/12))["tier"]
    json.dump(summary, open("batch3_summary.json", "w"), indent=1)
    from collections import Counter
    print(Counter(summary.values()), len(summary))

if __name__ == "__main__":
    main()
