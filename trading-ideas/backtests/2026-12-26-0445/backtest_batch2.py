"""批2：库里其余能测的。规则见 PRE_REGISTER_batch2.md。用法 python3 backtest_batch2.py <r930|r929|r872|r840|r692|r93|r122>"""
import sys
import numpy as np, pandas as pd


def _x():
    import xs
    return xs


def ew(names, side=1.0):
    return pd.Series(side / len(names), index=list(names))


def ls(long, short, gross=1.0):
    return pd.concat([ew(long, gross), ew(short, -gross)])


def stock_costs(xs):
    import gate
    out = {}
    for t in xs.C.columns:
        m = xs.MEMBER[t] & (xs.days >= "2005-12-01"); v = xs.RAW.loc[m, t].median() if m.any() else np.nan
        out[t] = gate.ib_cost_bps(float(v), 20.0) if np.isfinite(v) and v > 0 else 20.0
    return out


def r930():
    xs = _x(); C = xs.C; dv = xs.P["close"] * xs.P["volume"]; ma = C.rolling(100).mean(); vol = xs.R.rolling(20).std() * 252 ** .5
    sc = (0.5 * (C / C.shift(90) - 1) + 0.5 * (C / C.shift(20) - 1)) / (vol + 1e-6); rows = {}
    for d in xs.month_ends():
        n = dv.loc[d, xs.names_at(d)].nlargest(100).index
        n = [t for t in n if C.at[d, t] > ma.at[d, t] and np.isfinite(sc.at[d, t])]
        if n:
            rows[d] = ew(sc.loc[d, n].nlargest(15).index)
    xs.judge("r930-qc-momentum-rotation-v2", rows, "2026-12-25", "月频")


def r929():
    xs = _x(); import lib
    S, guessed = xs.sectors(); C, R = xs.C, xs.R
    E = {"XLB": "Materials", "XLE": "Energy", "XLF": "Financials", "XLI": "Industrials", "XLK": "Information Technology", "XLP": "Consumer Staples",
         "XLU": "Utilities", "XLV": "Health Care", "XLY": "Consumer Discretionary"}
    p = pd.read_parquet(lib.WORK + "/data/sp/prices.parquet", columns=["date", "ticker", "adj_close", "volume"], filters=[("ticker", "in", list(E))])
    v = p.pivot(index="date", columns="ticker", values="volume").reindex(xs.days); c = p.pivot(index="date", columns="ticker", values="adj_close").reindex(xs.days)
    z = (v - v.rolling(250).mean()) / v.rolling(250).std(); er = c.pct_change(fill_method=None); hit = (z >= 3) & (er < 0)
    book = {e: np.zeros(C.shape) for e in E}; ev = 0
    for e, sec in E.items():
        for i in np.where(hit[e].values)[0]:
            if i < 250:
                continue
            d = xs.days[i]; n = [t for t in xs.names_at(d) if t in S.columns and (S.at[d, t] == sec or (e == "XLK" and d < pd.Timestamp("2018-09-24") and S.at[d, t] == "Communication Services"))]
            r = R[n].iloc[i - 249:i + 1]; x = er[e].iloc[i - 249:i + 1]; r = r.loc[:, r.notna().sum() >= 125]
            b = r.apply(lambda s: s.cov(x) / x[s.notna()].var()).sort_values(kind="mergesort"); k = max(1, len(b) // 5)
            w = np.zeros(len(C.columns)); w[[C.columns.get_loc(t) for t in b.index[:k]]] = 1 / 9 / k
            book[e][i:i + 40] = w; book[e][i + 40:] = 0.0; ev += 1
    full = pd.DataFrame(sum(book.values()), xs.days, C.columns)
    xs.judge("r929-robot-lowbeta-volume-shock", None, "2020-03-30", "日频", daily=full, extra={"events": ev, "sector_guessed": guessed, "avg_invested": round(float(full.loc["2006":].sum(1).mean()), 3)})


def r872():
    xs = _x(); rows = {}
    for d in xs.days[(xs.days >= "2005-12-01")][:-1]:
        s = xs.R.loc[d, xs.names_at(d)].dropna().sort_values(kind="mergesort"); rows[d] = ls(s.index[:50], s.index[-50:])
    xs.judge("r872-chan-xs-reversal-50", rows, "2013-05-28", "日频", cost=stock_costs(xs))


def r840():
    xs = _x(); C = xs.C; h = C.rolling(252, min_periods=200).max(); idx = xs.days
    p = pd.Series(idx.to_period("M"), idx); left = p.groupby(p.values).cumcount(ascending=False)          # 0 = 当月最后一个交易日
    A = np.zeros(C.shape); me = xs.month_ends()
    for d in me:
        s = (C.loc[d] / h.loc[d])[xs.names_at(d)].dropna().sort_values(kind="mergesort"); k = len(s) // 10; w = ls(s.index[-k:], s.index[:k])
        m = idx.get_loc(d); nxt = np.where((p == p.iloc[m] + 1).values)[0]
        if not len(nxt) or idx[nxt[-1]] == idx[-1]:                                                       # 最后一个月没走完，不做
            continue
        on = [i - 2 for i in nxt if 4 <= left.iloc[i] <= 9]                                               # 收益日前两天的收盘定仓
        A[np.ix_(on, [C.columns.get_loc(t) for t in w.index])] = w.values
    full = pd.DataFrame(A, idx, C.columns)
    xs.judge("r840-pretom-dispensability-ls", None, "2026-06-10", "月频", daily=full)


def r692():
    xs = _x(); r2 = xs.R ** 2; up = r2.where(xs.R > 0, 0.0).where(xs.R.notna()); q = up.rolling(21).sum() / r2.rolling(21).sum(); rows = {}
    for d in xs.month_ends():
        s = q.loc[d, xs.names_at(d)].dropna().sort_values(kind="mergesort"); k = len(s) // 5; rows[d] = ls(s.index[:k], s.index[-k:])
    xs.judge("r692-semivariance-asymmetry-xs", rows, "2020-05-31", "月频")


def r93():
    xs = _x(); C = xs.C; r10 = C / C.shift(10) - 1; up = (xs.R > 0).where(xs.R.notna()).rolling(63).mean(); inv = 1 / xs.RAW; rows = {}; act = []
    for d in xs.days[xs.days >= "2005-12-01"][:-1]:
        n = [t for t in xs.names_at(d) if np.isfinite(r10.at[d, t]) and np.isfinite(up.at[d, t])]
        v = inv.loc[d, n].rank(pct=True); z = -r10.loc[d, n]; z = (z - z.mean()) / z.std(); b = 0.7 * v + 0.3 * z
        a = b[up.loc[d, n] > 0.60]; act.append(len(a) / len(n))
        if len(a) < 10:
            rows[d] = pd.Series({n[0]: 0.0}); continue
        x = (a - a.mean()) / a.std(); w = x.copy(); w[x > 0] = 0.5 * x[x > 0] / x[x > 0].sum(); w[x < 0] = -0.5 * x[x < 0] / x[x < 0].sum(); rows[d] = w
    xs.judge("r93-unicorn-edge-drift-regime", rows, "2025-11-16", "日频", cost=stock_costs(xs), extra={"avg_active_share": round(float(np.mean(act)), 3)})


def r122():
    import intra, gate
    d = intra.bars("QQQ"); D = intra.by_day(d); idx, q, s, f = intra.grid(d); cb = intra.cost("QQQ", d) / 1e4
    keys = [k for k in D if len(D[k]["Close"]) == 78]; pos = {k: i for i, k in enumerate(keys)}
    O, H, L, C = (np.array([D[k][c] for k in keys]) for c in ("Open", "High", "Low", "Close"))
    n = len(keys); o, h, l, c = (x.ravel() for x in (O, H, L, C)); sc = pd.Series(c)
    ema = sc.ewm(span=16, adjust=False).mean().values; er = (sc.diff(20).abs() / sc.diff().abs().rolling(20).sum()).values
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h, pc) - np.minimum(l, pc); atr = pd.Series(tr).rolling(14).mean().values
    hh = pd.Series(h).shift(1).rolling(8).max().values; ll = pd.Series(l).shift(1).rolling(8).min().values
    e3 = np.r_[[np.nan] * 3, ema[:-3]]; mv = np.abs(C / O[:, :1] - 1); m = np.vstack([np.full((14, 78), np.nan)] + [mv[i - 14:i].mean(axis=0) for i in range(14, n)])
    prevc = np.r_[np.nan, C[:-1, -1]]; up = (np.maximum(O[:, 0], prevc)[:, None] * (1 + m)).ravel(); dn = (np.minimum(O[:, 0], prevc)[:, None] * (1 - m)).ravel()
    lg = (c > ema) & (ema > e3) & (c > hh) & (er > 0.40) & (c > up); sh = (c < ema) & (ema < e3) & (c < ll) & (er > 0.40) & (c < dn); inside = (c <= up) & (c >= dn)

    def sim(lag):
        ret = np.zeros(n); tn = 0; hold = 0
        for i in range(14, n):
            b = i * 78; armed, j, eq = True, 1, 1.0                       # 第 j 根收完（09:30 + 5(j+1) 分）出信号，第 j+lag 根开盘进
            while j < 77:
                k = b + j
                if not armed:
                    armed = bool(inside[k])
                    if not armed:
                        j += 1; continue
                side = 1 if lg[k] else -1 if sh[k] else 0
                if not side or not (1 <= j <= 64) or j + lag >= 77:        # 收盘钟点 09:40 到 15:00（不含）
                    j += 1; continue
                e = j + lag; px = o[b + e]; dist = 2 * atr[k]; stop = px - side * dist; size = min(0.01 / (dist / px), 4.0); best = px; out = None
                for t in range(e, 77):                                     # 第 77 根 = 15:55 开盘平仓
                    kk = b + t
                    if side * (o[kk] - stop) <= 0:
                        out = o[kk]
                    elif (side == 1 and l[kk] <= stop) or (side == -1 and h[kk] >= stop):
                        out = stop
                    if out is not None:
                        if lag == 2:                                       # 晚一根：止损触发后下一根开盘才成交
                            out = o[b + min(t + 1, 77)]
                        break
                    best = max(best, h[kk]) if side == 1 else min(best, l[kk]); new = best - side * 3.5 * atr[kk]; stop = max(stop, new) if side == 1 else min(stop, new)
                else:
                    t = 77; out = o[b + 77] if lag == 1 else c[b + 77]
                yield_ = size * (side * (out / px - 1))
                fee[0] += size * (1 + out / px); eq *= 1 + yield_ - mult * cb * size * (1 + out / px); tn += 2; hold += (t - e + 1) / 78
                armed, j = False, max(t, e)
            ret[i] = eq - 1
        return ret, tn, hold
    res = {}
    for key, lag, mult in (("strat", 1, 1), ("late", 2, 1), ("x2", 1, 2), ("gross", 1, 0)):
        fee = [0.0]; res[key] = sim(lag)
    a = max(14, 0); dd = pd.DatetimeIndex(keys); sel = idx[idx >= keys[14]]; ii = idx.get_indexer(sel)
    def put(x):
        z = pd.Series(0.0, index=sel); z.loc[[k for k in dd if k in sel]] = pd.Series(x, index=dd).reindex([k for k in dd if k in sel]).values; return z.values + f[ii]
    st, tn, hold = res["strat"]
    kw = dict(market="美国ETF", frequency="日内", hold_days=hold / (tn / 2), trades=tn, fixed_names=False, cost_bps=cb * 1e4)
    T = gate.site_tier(put(st), q[ii], s[ii], q[ii], f[ii], [x.date() for x in sel], "2026-12-07", top=q[ii], strat_late=put(res["late"][0]), strat_2x=put(res["x2"][0]), **kw)
    g = put(res["gross"][0]); import lib
    lib.save("r122-nas100-5min-trend", T, sel, put(st), {"t_gross_qqq_spy": round(min(gate.alpha_test(g, b, f[ii], 252)["t_gate"] for b in (q[ii], s[ii])), 3)})
    print("     gross", round(min(gate.alpha_test(g, b, f[ii], 252)["t_gate"] for b in (q[ii], s[ii])), 3))


if __name__ == "__main__":
    for k in sys.argv[1:]:
        globals()[k]()
