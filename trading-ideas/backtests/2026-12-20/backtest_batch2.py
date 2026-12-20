"""Batch2 2026-12-20: AQR official series r701-r753. See PRE_REGISTER_batch2.md"""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common_bt as cb, yahoo_fetch, factors

W = cb.WORK
def read_xlsx(name, sheet, header_row):
    df = pd.read_excel(os.path.join(W, name), sheet_name=sheet, header=header_row)
    return df

def monthly_spy():
    spy = yahoo_fetch.fetch("SPY")["Close"]
    m = spy.resample("M").last().pct_change()
    m.index = m.index.to_period("M")
    return m

SPY_M = monthly_spy()
# RF monthly from factors cache
_loaded = factors.load_factors("M", cache_dir=W)

def rf_for(periods):
    dates = [p.end_time.date() for p in periods]
    fac, filled = factors.factors_for_periods(dates, _loaded)
    return fac["RF"]

def run_series(rid, name, s, kind):
    """s: monthly excess-return Series with PeriodIndex. kind: 'ls' or 'long'."""
    s = s[(s.index >= pd.Period("2006-01"))].dropna()
    spy = SPY_M.reindex(s.index)
    ok = spy.notna(); s, spy = s[ok], spy[ok]
    rf = rf_for(s.index)
    outs = {}
    for bps in (5, 10, 20):
        if kind == "ls":
            cost = 2*bps/10000 + 0.005/12
            strat = s.values - cost
            turnover = 24.0; legs = 2*len(s)
        else:
            cost = (4/12)*bps/10000
            strat = s.values + rf - cost
            turnover = 4.0; legs = len(s)
        outs[bps] = pd.Series(strat, index=s.index)
    strat = outs[5]
    by_cost = {str(b): outs[b] for b in (10, 20)}
    bear = cb.bear_mask_monthly(yahoo_fetch.fetch("SPY")["Close"], list(s.index))
    out = cb.run_gate(strat, spy, freq="M", self_financing=False,
                      turnover_per_year=turnover, cost_bps=5,
                      strat_by_cost=by_cost, has_short=(kind=="ls"), bear=bear)
    out = cb.add_bear(out, strat, spy, bear)
    out["cash_convention"] = ("official LS, rebate=0, self_financing=False" if kind=="ls"
                              else "long-only excess+RF restored, full invested")
    out["legs"] = int(legs)
    print(f"{rid} {name}: tier={out['tier']} t={out['full']['t_gate']:.2f} "
          f"hold_t={out['holdout']['t_gate']:.2f} 10bps_t={out['cost_sensitivity']['10']['t_gate']:.2f} "
          f"label={out.get('label')} n={len(s)}")
    cb.write_results(f"results_{rid}.json", out, {"id": rid, "name": name, "kind": kind, "legs": int(legs)})
    return out

def to_period_series(df, date_col, col):
    d = pd.to_datetime(df[date_col], errors="coerce")
    s = pd.Series(pd.to_numeric(df[col], errors="coerce").values, index=d)
    s = s[s.index.notna()]
    s.index = s.index.to_period("M")
    return s[~s.index.duplicated(keep="last")].sort_index()

if __name__ == "__main__":
    manifest = []
    rid = 701
    def add(name, s, kind, title, claim, url):
        global rid
        r = f"r{rid}"; rid += 1
        run_series(r, name, s, kind)
        manifest.append({"rid": r, "name": name, "kind": kind, "title": title, "claim": claim, "url": url})

    # TSMOM sub-asset LS
    df = read_xlsx("aqr_Time-Series-Momentum-Factors-Monthly.xlsx", "TSMOM Factors", 17)
    df.columns = ["DATE"] + list(df.columns[1:])
    for col, zh in [("TSMOM^CM","商品"),("TSMOM^EQ","股票指数"),("TSMOM^FI","发达国债"),("TSMOM^FX","货币")]:
        add(f"TSMOM {col}", to_period_series(df, "DATE", col), "ls",
            f"AQR TSMOM 分资产因子 {zh}（{col}）月频多空",
            f"{zh}时序动量多空因子（12月回望、波动缩放）官方序列",
            "https://www.aqr.com/insights/datasets/time-series-momentum-factors-monthly")
    # HML Devil aggregates
    df = read_xlsx("aqr_The-Devil-in-HMLs-Details-Factors-Monthly.xlsx", "HML Devil", 18)
    for col in ["Global","Global Ex USA","Europe","North America","Pacific"]:
        add(f"HML Devil {col}", to_period_series(df, "DATE", col), "ls",
            f"AQR HML Devil {col} 月频多空",
            "账面市值比价值多空因子（Devil 构造）官方序列",
            "https://www.aqr.com/insights/datasets/the-devil-in-hmls-details-factors-monthly")
    # QMJ P10 long
    df = read_xlsx("aqr_Quality-Minus-Junk-10-QualitySorted-Portfolios-Monthly.xlsx",
                   "10 Portfolios Formed on Quality", 18)
    cols = list(df.columns)
    add("QMJ P10 US", to_period_series(df, "DATE", cols[10]), "long",
        "AQR QMJ 最高质量十分位纯多头 US 月频",
        "最高质量十分位组合官方超额序列+RF 还原总收益",
        "https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-10-QualitySorted-Portfolios-Monthly")
    add("QMJ P10 Global", to_period_series(df, "DATE", cols[21]), "long",
        "AQR QMJ 最高质量十分位纯多头 Global 月频",
        "最高质量十分位组合官方超额序列+RF 还原总收益",
        "https://www.aqr.com/Insights/Datasets/Quality-Minus-Junk-10-QualitySorted-Portfolios-Monthly")
    # VME high tercile long 16
    df = read_xlsx("aqr_Value-and-Momentum-Everywhere-Portfolios-Monthly.xlsx", "VME Portfolios", 20)
    for col in ["VAL3US","MOM3US","VAL3UK","MOM3UK","VAL3EU","MOM3EU","VAL3JP","MOM3JP",
                "VAL3_VME_EQ","MOM3_VME_EQ","VAL3_VME_FX","MOM3_VME_FX",
                "VAL3_VME_FI","MOM3_VME_FI","VAL3_VME_COM","MOM3_VME_COM"]:
        add(f"VME {col}", to_period_series(df, "Date", col), "long",
            f"AQR VME 高三分位纯多头 {col} 月频",
            "价值/动量高三分位组合官方超额序列+RF 还原总收益",
            "https://www.aqr.com/Insights/Datasets/Value-and-Momentum-Everywhere-Portfolios-Monthly")
    # Century sub-asset LS 26
    df = read_xlsx("aqr_Century-of-Factor-Premia-Monthly.xlsx", "Century of Factor Premia", 18)
    sub = [c for c in df.columns[1:] if not c.startswith("All") and not c.endswith("Market")]
    assert len(sub) == 26, sub
    for col in sub:
        add(f"Century {col}", to_period_series(df, "Date", col), "ls",
            f"AQR Century 分资产因子 {col} 月频多空",
            "世纪因子溢价分资产类别官方多空序列",
            "https://www.aqr.com/Insights/Datasets/Century-of-Factor-Premia-Monthly")
    json.dump(manifest, open(os.path.join(HERE, "batch2_manifest.json"), "w"), ensure_ascii=False, indent=1)
    print("total", len(manifest), "next rid", rid)
