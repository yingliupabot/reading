"""2026-12-07-0445 claude：r97 SPY 新月窗口持有（Yuan, Zheng & Zhu 2006）。规则见 PRE_REGISTER.md。
用法：python3 backtest_r97.py DATA [--tilt]   （--tilt = 预注册抢救 r97b：新月 1.5x / 满月 0.5x）
"""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "_work", "data")
os.environ["DATA"] = D; sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib

TILT = "--tilt" in sys.argv
K = "r97b-spy-lunar-new-moon-tilt" if TILT else "r97-spy-lunar-new-moon"
START, END = "2006-12-04", "2026-12-03"


def new_moon_jde(k):
    """Meeus ch.49：第 k 个新月的 JDE（TT），含主要周期修正项（误差约数分钟级）。"""
    T = k / 1236.85
    jde = 2451550.09766 + 29.530588861 * k + 0.00015437 * T**2 - 0.000000150 * T**3 + 0.00000000073 * T**4
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    M = math.radians((2.5534 + 29.10535670 * k - 0.0000014 * T**2 - 0.00000011 * T**3) % 360)
    Mp = math.radians((201.5643 + 385.81693528 * k + 0.0107582 * T**2 + 0.00001238 * T**3 - 0.000000058 * T**4) % 360)
    F = math.radians((160.7108 + 390.67050284 * k - 0.0016118 * T**2 - 0.00000227 * T**3 + 0.000000011 * T**4) % 360)
    Om = math.radians((124.7746 - 1.56375588 * k + 0.0020672 * T**2 + 0.00000215 * T**3) % 360)
    corr = (-0.40720 * math.sin(Mp) + 0.17241 * E * math.sin(M) + 0.01608 * math.sin(2 * Mp) + 0.01039 * math.sin(2 * F)
            + 0.00739 * E * math.sin(Mp - M) - 0.00514 * E * math.sin(Mp + M) + 0.00208 * E * E * math.sin(2 * M)
            - 0.00111 * math.sin(Mp - 2 * F) - 0.00057 * math.sin(Mp + 2 * F) + 0.00056 * E * math.sin(2 * Mp + M)
            - 0.00042 * math.sin(3 * Mp) + 0.00042 * E * math.sin(M + 2 * F) + 0.00038 * E * math.sin(M - 2 * F)
            - 0.00024 * E * math.sin(2 * Mp - M) - 0.00017 * math.sin(Om))
    return jde + corr


def jd_to_date(jd):
    return (pd.Timestamp("2000-01-01 12:00") + pd.Timedelta(days=jd - 2451545.0)).normalize()

nm = pd.DatetimeIndex(sorted(jd_to_date(new_moon_jde(k)) for k in range(70, 350)))  # 约 2005–2027
px = pd.read_parquet(os.path.join(D, "sp", "prices.parquet"), columns=["date", "ticker", "adj_close"])
spy = px[px.ticker == "SPY"].set_index("date").adj_close.sort_index().loc["2005-01-01":END]
sr = spy.pct_change()
days = spy.loc[START:END].index
pos_i = np.searchsorted(nm.values, days.values)
dprev = (days - nm[np.clip(pos_i - 1, 0, len(nm) - 1)]).days
dnext = (nm[np.clip(pos_i, 0, len(nm) - 1)] - days).days
delta = np.minimum(np.abs(dprev), np.abs(dnext))
newwin = pd.Series(delta <= 7, index=days)
w = newwin.map({True: 1.5, False: 0.5}) if TILT else newwin.astype(float)
r = (w * sr.loc[days]).fillna(0.0)
turn = w.diff().abs().fillna(w.iloc[0])
r = r - turn * lib.COST
trades = int(((w.diff() > 0) | ((w.shift(1).isna()) & (w > 0))).sum())
spy_close = spy.loc[START:END]
spy_d = sr.loc[days]
rep = lib.report(K, r, r, 252, spy_close, spy_d, trades, f"{START}->{END}")
nb = days.difference(lib.bear_mask(spy_close)[lambda s: s].index)
rep["non_bear"] = {"n_days": int(len(nb)), "strat_sharpe": lib.sharpe(r.loc[nb], 252), "spy_sharpe": lib.sharpe(spy_d.loc[nb], 252)}
scr_idx, _ = lib.split80(pd.Series(1, index=days))
sd = spy_d.loc[scr_idx.index]; nw = newwin.loc[scr_idx.index]
hd = spy_d.loc[days.difference(scr_idx.index)]; hw = newwin.loc[hd.index]
rep["diag"] = {"frac_days_newwin": float(newwin.mean()),
               "screen_spy_mean_newwin_minus_fullwin_bp": float((sd[nw].mean() - sd[~nw].mean()) * 1e4),
               "holdout_spy_mean_newwin_minus_fullwin_bp": float((hd[hw].mean() - hd[~hw].mean()) * 1e4),
               "new_moon_check_2024": [str(x.date()) for x in nm[(nm >= "2024-01-01") & (nm < "2024-04-01")]]}
f = rep["full"]
rep["catalog"] = {"sample": f"{START}->{END}", "sharpe": lib.fmt(f["strat_sharpe"]), "baseline_sharpe": lib.fmt(f["spy_sharpe"]),
                  "strategy": f"{f['strat_cum']*100:+.2f}%", "baseline": f"{f['spy_cum']*100:+.2f}%",
                  "excess_pp": round((f["strat_cum"] - f["spy_cum"]) * 100, 2), "max_dd": f"{f['strat_maxdd']*100:.2f}%", "trades": trades}
json.dump(rep, open(os.path.join(HERE, f"results_{K}.json"), "w"), ensure_ascii=False, indent=1, default=float)
s, h, b = rep["screen"], rep["holdout"], rep["bear"]
print(K, "trades", trades, "| screen", lib.fmt(s["strat_sharpe"]), "gate", lib.fmt(s["gate"]), s["pass"],
      "| hold", lib.fmt(h["strat_sharpe"]), "gate", lib.fmt(h["gate"]), h["pass"],
      "| bear", lib.fmt(b["strat_sharpe"]), "vs", lib.fmt(b["spy_sharpe"]), b["pass"],
      "| full", lib.fmt(f["strat_sharpe"]), "vs", lib.fmt(f["spy_sharpe"]), "| compliant", rep["compliant"])
print(json.dumps(rep["diag"])); print(rep["catalog"])
