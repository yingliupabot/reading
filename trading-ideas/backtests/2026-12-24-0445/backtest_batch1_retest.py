"""待重测 5 条，规则见 PRE_REGISTER_batch1_retest.md。用法：WORK=... python3 backtest_batch1_retest.py"""
import sys
from intra import *


def finish(rid, sym, sim, own_syms, published, freq="日内", hold=None, start=None, extra=None):
    """sim(cost_bps, late) -> (日收益 Series（不含现金利息前的策略日收益，已处理好利息）, 笔数, 平均持有天数)"""
    d = B[sym]; idx, q, s, rf = grid(d)
    c = cost(sym, d)
    base, n, h = sim(c, 0); late, _, _ = sim(c, 1); two, _, _ = sim(2 * c, 0); zero, _, _ = sim(0.0, 0)
    a = idx.searchsorted(pd.Timestamp(start)) if start else 1
    cut = lambda x: np.asarray(x.reindex(idx) if isinstance(x, pd.Series) else x)[a:]
    oc = []
    for o in own_syms:
        oc.append(q if o == "QQQ" else s if o == "SPY" else TQ.reindex(idx).values)
    own = np.mean([x[a:] for x in oc], axis=0)
    t = gate.site_tier(cut(base), q[a:], s[a:], own, rf[a:], [x.date() for x in idx[a:]], published, market="美国ETF", frequency=freq,
                       hold_days=h, trades=n, fixed_names=False, strat_late=cut(late), strat_2x=cut(two), top=oc[0][a:], cost_bps=[c])
    b = cut(base)
    e = {"cost_bps_one_way": c, "total": total(b), "total_qqq": total(q[a:]), "total_spy": total(s[a:]),
         "t_gross_vs_qqq": gate.alpha_test(cut(zero), q[a:], rf[a:])["t_gate"], "t_2x_vs_qqq": gate.alpha_test(cut(two), q[a:], rf[a:])["t_gate"],
         "late_total": total(cut(late))}
    e.update(extra or {})
    return save(rid, t, e, pd.DataFrame({"strat": b, "late": cut(late), "qqq": q[a:], "spy": s[a:]}, index=idx[a:]))


def r647(cb, late):
    d = D["QQQ"]; idx, q, s, rf = grid(B["QQQ"]); r = pd.Series(rf, index=idx); n = 0
    for x in idx:
        if x.weekday() == 4 and 15 <= x.day <= 21:
            g = d[x]; e = g["Open"][1 if late else 0]
            r[x] += -(g["Close"][-1] / e - 1) - 2 * cb / 1e4 - BORROW; n += 2
    return r, n, 1.0


def r91(cb, late):
    d = D["TQQQ"]; idx, q, s, rf = grid(B["QQQ"]); r = pd.Series(q, index=idx); n = 0; held = []
    vol = pd.Series({k: v["Volume"][0] for k, v in d.items()}).sort_index(); avg = vol.shift(1).rolling(20).mean()
    for x in idx:
        g = d.get(x)
        if g is None or not avg[x] == avg[x]:
            continue
        O, H, L, C = g["Open"], g["High"], g["Low"], g["Close"]
        o1, h1, l1, c1 = O[0], H[0], L[0], C[0]
        if c1 == o1 or abs(c1 - o1) < 0.5 * (h1 - l1) or vol[x] <= avg[x]:
            continue
        k = 1 if c1 > o1 else -1; vw = (h1 + l1 + c1) / 3
        if (O[1] - vw) * k <= 0:
            continue
        i = 2 if late else 1; e = O[i]; stop = l1 if k > 0 else h1; R = (e - stop) * k
        n += 2
        if R <= 0:                                  # 开盘已穿过止损：照原代码，R 取绝对值算股数，按开盘价立刻平仓，只扣成本
            sh = min(0.01 / max(-R, 1e-9), 4 / e); r[x] -= 2 * cb / 1e4 * sh * e; continue
        sh = min(0.01 / R, 4 / e); tgt = e + k * 10 * R; px = None; last = len(O) - 1
        for j in range(i, last + 1):
            st = L[j] <= stop if k > 0 else H[j] >= stop; tg = H[j] >= tgt if k > 0 else L[j] <= tgt
            if st or tg:
                if late:
                    px = O[j + 1] if j < last else C[j]
                else:
                    lv = stop if st else tgt
                    gap = j > i and ((O[j] - lv) * k <= 0 if st else (O[j] - lv) * k >= 0)
                    px = O[j] if gap else lv
                break
        if px is None:
            px, j = C[last], last
        r[x] += k * sh * (px - e) - cb / 1e4 * sh * (e + px) - (BORROW * sh * e if k < 0 else 0); held.append((j - i + 1) / len(O))
    return r, n, float(np.mean(held))


def r94(cb, late):
    d = D["SPY"]; idx, q, s, rf = grid(B["SPY"]); r = pd.Series(rf, index=idx); n = 0; held = []
    days = sorted(d); dd = pd.DataFrame({"h": [d[k]["High"].max() for k in days], "l": [d[k]["Low"].min() for k in days],
                                         "c": [d[k]["Close"][-1] for k in days]}, index=days)
    pc = dd.c.shift(1); tr = pd.concat([dd.h - dd.l, (dd.h - pc).abs(), (dd.l - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean().shift(1); sig = dd.c.pct_change().rolling(14).std().shift(1)
    for x in idx:
        a, v = atr[x], sig[x]
        if not (a == a and v == v and v > 0):
            continue
        g = d[x]; O, C = g["Open"], g["Close"]; m = len(O); up, lo = O[0] + 0.5 * a, O[0] - 0.5 * a; sh = 0.02 / v / O[0]
        pos = 0; ent = 0; i0 = 0; pnl = 0.0; lag = 2 if late else 1; todo = {}
        def close(px, j):
            nonlocal pos, pnl, n
            pnl += pos * sh * (px - ent) - cb / 1e4 * sh * (ent + px) - (BORROW * sh * ent if pos < 0 else 0); n += 2; held.append((j - i0) / m); pos = 0
        want = 0                                    # 目标仓位（按信号）
        for j in range(m):
            if j in todo and j < m - 1 + 1:         # 本根开盘成交
                tg = todo.pop(j)
                if pos and tg != pos: close(O[j], j)
                if tg and not pos: pos, ent, i0 = tg, O[j], j
            if j == m - 1:
                break
            if j % 3 == 2:                          # 15 分钟节点收盘
                nw = want
                if want and (C[j] - O[0]) * want <= 0: nw = 0
                if nw == 0:                          # 原代码：平仓后同一节点可以立刻看新突破
                    nw = 1 if C[j] > up else -1 if C[j] < lo else 0
                if nw != want:
                    want = nw
                    if j + lag <= m - 1: todo[j + lag] = nw
        if pos: close(C[-1], m)
        r[x] += pnl
    return r, n, float(np.mean(held))


def r759(cb, late, at_open=False):
    d = D["QQQ"]; idx, q, s, rf = grid(B["QQQ"]); r = pd.Series(rf, index=idx); n = 0
    days = sorted(d); dd = pd.DataFrame({"o": [d[k]["Open"][0] for k in days], "h": [d[k]["High"].max() for k in days],
                                         "l": [d[k]["Low"].min() for k in days], "c": [d[k]["Close"][-1] for k in days]}, index=days)
    x = dd.c.diff(); up = x.clip(lower=0).ewm(alpha=1 / 5, adjust=False).mean(); dn = (-x).clip(lower=0).ewm(alpha=1 / 5, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan)); pc = dd.c.shift(1)
    tr = pd.concat([dd.h - dd.l, (dd.h - pc).abs(), (dd.l - pc).abs()], axis=1).max(axis=1); atr = tr.rolling(20).mean()
    sg = (rsi.shift(1) > 70) & (dd.o < pc - 0.2 * atr.shift(1))
    for t in idx:
        if sg[t]:
            O = d[t]["Open"]; a, b = (0, 12) if at_open else (2, 13) if late else (1, 12)
            r[t] += O[b] / O[a] - 1 - 2 * cb / 1e4; n += 2
    return r, n, 11 / 78


def r697(cb, late):
    d = D["SPY"]; idx, q, s, rf = grid(B["SPY"]); adj = daily()["SPY"].reindex(idx); r = pd.Series(rf, index=idx); n = 0; held = 0
    H = {k: v["High"].max() for k, v in d.items()}; pos = 0; hs = [H[k] for k in idx]
    for i, x in enumerate(idx):
        g = d[x]; m = len(g["Open"]) - 1; c = g["Close"][m - 1]; h = g["High"][:m].max(); l = g["Low"][:m].min()
        px = g["Close"][m] if late else g["Open"][m]; day = adj.iloc[i] / adj.iloc[i - 1] - 1 if i else 0.0; fin = g["Close"][m]
        if pos:
            held += 1
            if i and c > hs[i - 1]:
                r[x] = (1 + day) * (px / fin) - 1 - cb / 1e4; pos = 0; n += 1
            else:
                r[x] = day
        elif i >= 10 and h > max(hs[i - 10:i]) and h > l and (c - l) / (h - l) < 0.15:
            r[x] += fin / px - 1 - cb / 1e4; pos = 1; n += 1
    return r, n, held / max(1, (n + 1) // 2)


if __name__ == "__main__":
    B = {k: bars(k) for k in ("SPY", "QQQ", "TQQQ")}; D = {k: by_day(v) for k, v in B.items()}
    TQ = B["TQQQ"].groupby("day")["Close"].last().pct_change()
    print({k: (raw_median(k, v), cost(k, v), len(D[k])) for k, v in B.items()})
    finish("r647-qqq-opex-friday-short", "QQQ", r647, ["QQQ"], "2026-11-12")
    finish("r91-tqqq-5min-orb", "TQQQ", r91, ["QQQ", "TQQQ"], "2026-12-02", start="2016-12-27")
    finish("r94-concretum-atr-breakout-baseline", "SPY", r94, ["SPY"], "2026-02-28", start="2016-12-19")
    idx, q, s, rf = grid(B["QQQ"]); z = r759(cost("QQQ", B["QQQ"]), 0, True)[0].values[21:]
    finish("r759-qs-nq-gap-rebound-60m", "QQQ", r759, ["QQQ"], "2026-12-20", start="2016-12-27",
           extra={"diag_t_enter_at_0930_open": gate.alpha_test(z, q[21:], rf[21:])["t_gate"]})
    finish("r697-qs-breakout-ibs-spy", "SPY", r697, ["SPY"], "2026-02-19", freq="日频", start="2016-12-12")
