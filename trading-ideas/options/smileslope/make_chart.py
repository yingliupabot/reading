"""r76 SmileSlope — chart + monthly series for the note page (2026-12-05).

Reads the same two inputs as backtests/2026-12-05/backtest_r76.py:
  _work/PredictorLSretWide.parquet   (OSAP 2026.10, column SmileSlope, percent/month, pre-cost)
  _work/r76/spy_mo_r76.csv           (SPY monthly returns snapshot written by backtest_r76.py)
Applies the pre-registered window (2006-01..2023-01), 10bp/month cost, split 2019-08,
bear months = SPY month-end-close drawdown >= 20%. Writes equity_monthly.csv and
assets/equity.png, and asserts the end points equal results_r76.json.
No new numbers are produced here: it only re-draws what backtest_r76.py computed.
Step 1 (needs pandas + pyarrow):  python make_chart.py series
Step 2 (needs matplotlib):        python make_chart.py plot
"""
import csv, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PQ = "_work/PredictorLSretWide.parquet"
SPY = "_work/r76/spy_mo_r76.csv"
RES = "_work/r76/results_r76.json"
OUT_CSV = os.path.join(HERE, "equity_monthly.csv")
OUT_PNG = os.path.join(HERE, "assets", "equity.png")
BEAR = ["2008-09","2008-10","2008-11","2008-12","2009-01","2009-02","2009-03","2009-04",
        "2009-05","2009-06","2009-07","2009-08","2009-09","2009-10","2009-11","2009-12",
        "2010-01","2010-02","2010-05","2010-06","2010-07","2010-08","2010-09","2011-09",
        "2022-09"]  # from recheck_r76.json


def series():
    import pandas as pd
    df = pd.read_parquet(PQ, columns=["date", "SmileSlope"])
    df["ym"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m")
    df = df.dropna(subset=["SmileSlope"])
    df = df[(df["ym"] >= "2006-01") & (df["ym"] <= "2023-01")].sort_values("ym")
    spy = pd.read_csv(SPY)
    m = df.merge(spy, on="ym", how="inner")
    assert len(m) == 205, len(m)
    m["strat_post"] = m["SmileSlope"] / 100.0 - 0.0010
    m["strat_nav"] = (1 + m["strat_post"]).cumprod()
    m["spy_nav"] = (1 + m["spy_ret"]).cumprod()
    m["strat_dd"] = m["strat_nav"] / m["strat_nav"].cummax() - 1
    m["spy_dd"] = m["spy_nav"] / m["spy_nav"].cummax() - 1
    m["segment"] = ["screen" if y <= "2019-08" else "holdout" for y in m["ym"]]
    m["bear"] = m["ym"].isin(BEAR).astype(int)
    res = json.load(open(RES))
    assert abs(m["strat_nav"].iloc[-1] - 1 - res["full"]["strat_cum_post"]) < 1e-9
    assert abs(m["spy_nav"].iloc[-1] - 1 - res["full"]["spy_cum"]) < 1e-9
    assert abs(m["strat_dd"].min() - res["full"]["strat_maxdd_post"]) < 1e-9
    assert abs(m["spy_dd"].min() - res["full"]["spy_maxdd"]) < 1e-9
    assert int(m["bear"].sum()) == res["n_bear_months"] == 25
    cols = ["ym", "segment", "bear", "strat_post", "spy_ret", "strat_nav", "spy_nav", "strat_dd", "spy_dd"]
    m[cols].to_csv(OUT_CSV, index=False, float_format="%.6f")
    print("wrote", OUT_CSV, len(m), "rows; end nav", m["strat_nav"].iloc[-1], m["spy_nav"].iloc[-1])


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import datetime as dt
    rows = list(csv.DictReader(open(OUT_CSV)))
    x = [dt.datetime.strptime(r["ym"] + "-28", "%Y-%m-%d") for r in rows]
    f = lambda k: [float(r[k]) for r in rows]
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True,
                               gridspec_kw={"height_ratios": [3, 1.3]})
    for ax in (a, b):
        for r, d in zip(rows, x):
            if r["bear"] == "1":
                ax.axvspan(d - dt.timedelta(days=27), d + dt.timedelta(days=3), color="#c0392b", alpha=0.10, lw=0)
        ax.axvline(dt.datetime(2019, 9, 1), color="#555", ls="--", lw=1)
        ax.grid(alpha=0.25)
    a.plot(x, f("strat_nav"), color="#1f6feb", lw=1.8, label="SmileSlope long-short, after 10bp/month cost (cumulative +424.32%)")
    a.plot(x, f("spy_nav"), color="#e67e22", lw=1.5, label="SPY buy-and-hold (cumulative +354.60%)")
    a.set_yscale("log")
    a.set_yticks([0.5, 1, 2, 3, 5]); a.set_yticklabels(["0.5", "1", "2", "3", "5"])
    a.set_ylabel("Cumulative growth of $1 (log scale)")
    a.set_title("r76 SmileSlope vs SPY, 2006-01 to 2023-01 (205 months) - cumulative, not annualized")
    a.text(dt.datetime(2019, 10, 15), 0.52, "holdout (41 months)", fontsize=9, color="#333")
    a.text(dt.datetime(2014, 6, 1), 0.52, "screening (164 months)", fontsize=9, color="#333")
    a.legend(loc="upper left", fontsize=9)
    b.plot(x, [v * 100 for v in f("strat_dd")], color="#1f6feb", lw=1.4)
    b.plot(x, [v * 100 for v in f("spy_dd")], color="#e67e22", lw=1.2)
    b.set_ylabel("Drawdown %")
    b.xaxis.set_major_locator(mdates.YearLocator(2)); b.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    b.text(0.01, 0.06, "shaded = 25 bear months (SPY month-end drawdown >= 20%); dashed = split 2019-08 / 2019-09",
           transform=b.transAxes, fontsize=8, color="#333")
    fig.tight_layout()
    os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
    fig.savefig(OUT_PNG, dpi=130)
    print("wrote", OUT_PNG)


if __name__ == "__main__":
    {"series": series, "plot": plot}[sys.argv[1]]()
