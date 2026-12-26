"""r122 独立复核：不引用 backtest_batch2.py / intra.py / lib.py / gate.py，从 5 分钟线逐根走一遍，自己写回归。
全段 t 和原脚本差 0.1 以内才算对上。用法：WORK=_work python3 recheck_r122.py"""
import csv, json, math, os, datetime as dt
import numpy as np, pandas as pd
W = os.environ["WORK"]
days = {}
for r in csv.reader(open(W + "/intra/qqq-5m.tsv"), delimiter="\t"):
    if r[0] == "Date":
        continue
    t = dt.datetime.strptime(r[0], "%m/%d/%Y %H:%M:%S"); k = (t.hour * 60 + t.minute - 570) // 5
    days.setdefault(t.date(), {}).setdefault(k, tuple(map(float, r[1:5])))
full = []
for d in sorted(days):
    b = days[d]
    if max(b) != 77:                                   # 半日市不要
        continue
    row = []; nxt = None
    for k in range(77, -1, -1):                        # 熔断日缺的 bar：开盘用后一根的开盘，高低收用前一根的收盘
        row.append([d, k, b.get(k)])
    row = row[::-1]; out = []
    for i, (_, k, x) in enumerate(row):
        if x is None:
            c = out[-1][3] if out else next(y[2][0] for y in row[i:] if y[2]); o = next(y[2][0] for y in row[i:] if y[2]); x = (o, c, c, c)
        out.append(x)
    full.append((d, out))
closes = []; trs = []; highs = []; lows = []; ema = None; emas = []; hist = {k: [] for k in range(78)}; pday = None
raw_mid = float(np.median([b[77][3] for d, b in full])); spread = max(0.01, raw_mid * 0.3 / 1e4)
COST = 1e4 * (0.005 + spread / 2 + 0.000003 + 0.0000975) / raw_mid + 0.103
A = 2 / 17.0


def run(delay, cost):
    global closes, trs, highs, lows
    closes, trs, highs, lows, emas = [], [], [], [], []; hist = {k: [] for k in range(78)}; pclose = None; e = None; res = {}; n = 0
    for d, bars in full:
        o0 = bars[0][0]; ready = len(hist[0]) >= 14; eq = 1.0; pos = None; pend = None; armed = True; xpend = False
        for k, (o, h, l, c) in enumerate(bars):
            # ---- 这根开盘：先处理挂着的单
            if pos and xpend:
                eq += eq * pos["sz"] * (pos["s"] * (o / pos["px"] - 1) - cost * (1 + o / pos["px"])); pos = None; xpend = False; n += 1; closed_now = True
            else:
                closed_now = False
            if pend and pend["k"] == k:
                s, a = pend["s"], pend["atr"]; D = 2 * a; pos = {"s": s, "px": o, "st": o - s * D, "sz": min(0.01 * o / D, 4.0), "best": o}; pend = None
            if pos and not closed_now and k == 77 and delay == 1:
                eq += eq * pos["sz"] * (pos["s"] * (o / pos["px"] - 1) - cost * (1 + o / pos["px"])); pos = None; n += 1
            hit = None
            if pos and k < 77:
                s, st = pos["s"], pos["st"]
                if (o - st) * s <= 0:
                    hit = o
                elif (l <= st if s > 0 else h >= st):
                    hit = st
                if hit is not None:
                    if delay == 1:
                        eq += eq * pos["sz"] * (s * (hit / pos["px"] - 1) - cost * (1 + hit / pos["px"])); pos = None; n += 1; closed_now = True
                    else:
                        xpend = True; closed_now = True
            if pos and k == 77 and delay == 2 and not xpend:
                eq += eq * pos["sz"] * (pos["s"] * (c / pos["px"] - 1) - cost * (1 + c / pos["px"])); pos = None; n += 1
            # ---- 这根收盘：更新指标
            p = closes[-1] if closes else c; trs.append(max(h, p) - min(l, p)); e = c if e is None else e + A * (c - e); emas.append(e)
            closes.append(c); highs.append(h); lows.append(l); m = len(closes); atr = sum(trs[-14:]) / 14
            if pos and not xpend:
                pos["best"] = max(pos["best"], h) if pos["s"] > 0 else min(pos["best"], l)
                new = pos["best"] - pos["s"] * 3.5 * atr; pos["st"] = max(pos["st"], new) if pos["s"] > 0 else min(pos["st"], new)
            if not ready or m < 25:
                continue
            band = sum(hist[k][-14:]) / 14; up, dn = max(o0, pclose) * (1 + band), min(o0, pclose) * (1 - band)
            if closed_now:
                armed = False
            if (pos and not xpend) or pend:
                continue
            if not armed:
                armed = dn <= c <= up
                continue
            if not (1 <= k <= 64) or k + delay >= 77:
                continue
            mv = sum(abs(closes[-i] - closes[-i - 1]) for i in range(1, 21)); er = abs(c - closes[-21]) / mv if mv else 0
            if er <= 0.40:
                continue
            if c > e and e > emas[-4] and c > max(highs[-9:-1]) and c > up:
                pend = {"s": 1, "k": k + delay, "atr": atr}
            elif c < e and e < emas[-4] and c < min(lows[-9:-1]) and c < dn:
                pend = {"s": -1, "k": k + delay, "atr": atr}
        for k in range(78):
            hist[k].append(abs(bars[k][3] / o0 - 1))
        pclose = bars[77][3]
        if ready:
            res[pd.Timestamp(d)] = eq - 1
    return pd.Series(res), n


def tmin(y, x):
    X = np.column_stack([np.ones(len(x)), x]); G = np.linalg.inv(X.T @ X); b = G @ X.T @ y; u = y - X @ b; n = len(y)
    t1 = b[0] / math.sqrt(u @ u / (n - 2) * G[0, 0]); L = int(4 * (n / 100) ** (2 / 9)); Z = X * u[:, None]; S = Z.T @ Z
    for l in range(1, L + 1):
        g = Z[l:].T @ Z[:-l]; S += (1 - l / (L + 1)) * (g + g.T)
    return float(min(t1, b[0] / math.sqrt((G @ S @ G)[0, 0])))


p = pd.read_parquet(W + "/data/sp/prices.parquet", columns=["date", "ticker", "adj_close"], filters=[("ticker", "in", ["QQQ", "SPY"])]).pivot(index="date", columns="ticker", values="adj_close").sort_index()
r = p.pct_change(); idx = pd.DatetimeIndex([pd.Timestamp(d) for d in sorted(days)]); idx = idx[idx.isin(p.index)]
rf = {}
for x in csv.reader(open(W + "/rf_daily_hybrid.csv")):
    if len(x) >= 5 and x[0].strip().isdigit():
        rf[pd.Timestamp(x[0].strip())] = float(x[4]) / 100
rf = pd.Series(rf).sort_index(); out = {}; keep = {}
for key, delay, c in (("t", 1, COST / 1e4), ("t_late", 2, COST / 1e4), ("t_2x", 1, 2 * COST / 1e4), ("t_gross", 1, 0.0), ("t_cost_plus_1bp", 1, (COST + 1) / 1e4), ("t_cost_plus_2bp", 1, (COST + 2) / 1e4)):
    x, n = run(delay, c); i = idx[idx >= x.index[0]]; f = rf.reindex(i, method="ffill").values; y = x.reindex(i).fillna(0.0).values
    out[key] = round(min(tmin(y, r[b].reindex(i).values - f) for b in ("QQQ", "SPY")), 3); keep[key] = pd.Series(y, i); out.setdefault("trades", 2 * n)
y = keep["t"]; f = rf.reindex(y.index, method="ffill").values; q = r["QQQ"].reindex(y.index).values - f
out["cost_bps"] = round(COST, 3); out["window"] = [str(y.index[0].date()), str(y.index[-1].date())]
seg = lambda a, b: (lambda m: {"t_qqq": round(tmin(y.values[m], q[m]), 2), "ann_excess_pct": round(100 * 252 * float(y.values[m].mean()), 2)})((y.index >= a) & (y.index < b))
out["by_period"] = {"2016-12 到 2019（作者没用过）": seg("2016-01-01", "2020-01-01"), "2020 到 2023（作者挑参数用的）": seg("2020-01-01", "2024-01-01"), "2024 到 2025": seg("2024-01-01", "2026-01-01"), "2026": seg("2026-01-01", "2027-01-01")}
s = y.sort_values(ascending=False); z = y.copy(); z[s.index[:20]] = 0.0; out["t_without_best_20_days"] = round(tmin(z.values, q), 2)
g = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-12-24-0445", "returns_r914b-qqq-noise-area-vwap-voltarget.csv"), index_col=0, parse_dates=True)
out["corr_with_r914b"] = {c: round(float(g[c].reindex(y.index).corr(y)), 3) for c in g.columns}
o = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_r122-nas100-5min-trend.json")))["tier"]
out["original"] = {"t": o["t"], "t_late": o["t_late"], "trades": o["trades"]}; out["match"] = abs(o["t"] - min(out["t"], out["t_late"])) <= 0.1
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "recheck_r122.json"), "w"), ensure_ascii=False, indent=1); print(json.dumps(out, ensure_ascii=False, indent=1))
