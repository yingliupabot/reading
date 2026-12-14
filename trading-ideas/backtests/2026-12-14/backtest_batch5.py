"""Batch5 2026-12-14: r370/r371 KF ST/LT reversal, r372-r375 AQR BAB,
r376-r401 JKP developed/emerging themes. PRE_REGISTER_batch5.md."""
import io, os, urllib.request, zipfile
import numpy as np, pandas as pd
from common_bt import *
from backtest_batch2 import fetch

def parse_monthly(raw):
    rows, header = [], None
    for line in raw.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if header is None:
            if len(parts) > 1 and parts[0] == "" and parts[1] not in ("",):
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
from monthly_panel import panel

THEMES = ["accruals","debt_issuance","investment","low_leverage","low_risk","momentum",
          "profit_growth","profitability","quality","seasonality","short_term_reversal",
          "size","value"]

def run_factor(num, s, spy_m, bear_panel, meta):
    s = s.dropna()
    spy = spy_m.reindex(s.index)
    assert spy.notna().all(), (num, len(s))
    bear = bear_mask_monthly(bear_panel, [p.end_time for p in s.index])
    outs = {bps: s - drag - 0.005 / 12 for bps, drag in ((5, 0.0010), (10, 0.0020), (20, 0.0040))}
    out = run_gate(outs[5], spy, freq="M", self_financing=True, turnover_per_year=24.0,
                   strat_by_cost={10: outs[10], 20: outs[20]}, has_short=True, bear=bear)
    out = add_bear(out, outs[5], spy, bear)
    print(f"r{num} {meta.get('factor')} tier={out['tier']} t={out['full']['t_gate']:.2f} "
          f"ho_alpha={out['holdout']['alpha_annual']*100:.2f}% ho_t={out['holdout']['t_gate']:.2f} n={len(s)}")
    meta.update({"id": f"r{num}", "n_months": int(len(s)), "trades_legs": int(2 * len(s))})
    write_results(f"results_r{num}.json", out, meta)

def main():
    p = panel(["SPY"])
    spy_m = p["SPY"].pct_change()
    bear_panel = load_panel(["SPY"])["SPY"]
    # KF reversal
    for num, fname, col in ((370, "F-F_ST_Reversal_Factor_CSV.zip", "ST_Rev"),
                            (371, "F-F_LT_Reversal_Factor_CSV.zip", "LT_Rev")):
        df = parse_monthly(fetch(fname))
        print(fname, df.shape, list(df.columns), df.index[0], df.index[-1])
        c = [x for x in df.columns if "Rev" in x][0]
        run_factor(num, df[c].loc["2006-01":"2026-10"], spy_m, bear_panel,
                   {"factor": col, "source_file": fname})
    # AQR BAB
    path = os.path.join(WORK, "bab_monthly.xlsx")
    if not os.path.exists(path):
        url = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Betting-Against-Beta-Equity-Factors-Monthly.xlsx"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        open(path, "wb").write(urllib.request.urlopen(req, timeout=90).read())
    xl = pd.ExcelFile(path)
    print("BAB sheets", xl.sheet_names)
    df = None
    for sh in xl.sheet_names:
        d = xl.parse(sh, header=None)
        # find header row containing USA
        for i in range(min(20, len(d))):
            if d.iloc[i].astype(str).str.contains("USA").any():
                d.columns = d.iloc[i].astype(str).str.strip()
                df = d.iloc[i + 1:]
                print("BAB sheet", sh, "header row", i, list(df.columns)[:8])
                break
        if df is not None: break
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col]).set_index(df[date_col].dt.to_period("M"))
    print("BAB", df.shape, df.index[0], df.index[-1], [c for c in df.columns if c in ("USA","Global","Europe","Japan")])
    for num, col in ((372, "USA"), (373, "Global"), (374, "Europe"), (375, "JPN")):
        s = pd.to_numeric(df[col], errors="coerce").loc["2006-01":"2026-10"]
        run_factor(num, s, spy_m, bear_panel, {"factor": f"BAB {col}", "source_file": "AQR BAB monthly xlsx"})
    # JKP developed / emerging
    for base, region in ((376, "developed"), (389, "emerging")):
        fname = f"jkp_{region}.zip"
        path = os.path.join(WORK, fname)
        if not os.path.exists(path):
            url = f"https://data.jkpfactors.com/public/%5B{region}%5D_%5Ball_themes%5D_%5Bmonthly%5D_%5Bvw_cap%5D.zip"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            open(path, "wb").write(urllib.request.urlopen(req, timeout=90).read())
        z = zipfile.ZipFile(path)
        print(region, z.namelist())
        d = pd.read_csv(z.open(z.namelist()[0]))
        print(region, d.shape, list(d.columns), d.head(2).to_string())
        date_c = [c for c in d.columns if "date" in c.lower()][0]
        theme_c = [c for c in d.columns if "theme" in c.lower() or c.lower() in ("name", "factor")][0]
        ret_c = [c for c in d.columns if c.lower() in ("ret", "return", "rets")][0]
        d["period"] = pd.to_datetime(d[date_c]).dt.to_period("M")
        for i, theme in enumerate(THEMES):
            sub = d[d[theme_c] == theme].set_index("period")[ret_c].sort_index()
            s = pd.to_numeric(sub, errors="coerce").loc["2006-01":"2025-12"]
            run_factor(base + i, s, spy_m, bear_panel,
                       {"factor": f"JKP {region} {theme}", "source_file": fname})

if __name__ == "__main__":
    main()
