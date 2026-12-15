"""2026-12-15 加挖轮（claude，19:15 PT 起）批量初筛：31 个版本，规则见同目录 PRE_REGISTER_batch.md（跑前冻结）。
用法：python3 backtest_batch.py [键 ...]；不带参数全跑。键见 REG。"""
import sys, json
import numpy as np, pandas as pd
from scipy.optimize import minimize
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import squareform
import lib, batch_engine as E

MA10 = ["SPY", "EFA", "EEM", "IWM", "VNQ", "TLT", "IEF", "LQD", "TIP", "GLD"]
F5 = ["SPY", "EFA", "IEF", "VNQ", "GLD"]
RP3 = ["SPY", "TLT", "GLD"]
CTY = ["SPY", "EWA", "EWC", "EWG", "EWH", "EWJ", "EWS", "EWU", "EWY", "EWZ", "EWT"]
SEC = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


def ctx(univ):
    C = E.load(univ)
    rf_d, _ = lib.rf_daily_series(C.index)
    R = C[univ].pct_change(fill_method=None)
    return C, rf_d, R, E.rebalance_dates(C.index), E.month_ends(C.index)


def past(R, d, n):
    i = R.index.get_loc(d)
    return R.iloc[i - n + 1:i + 1]


# ---------- 风险配置（只做多） ----------
def w_gmv(S):
    n = len(S); x0 = np.ones(n) / n
    r = minimize(lambda w: w @ S @ w, x0, method="SLSQP", bounds=[(0, 1)] * n,
                 constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}], options={"ftol": 1e-12, "maxiter": 500})
    w = np.clip(r.x, 0, None); return w / w.sum()


def w_mdp(S):
    sd = np.sqrt(np.diag(S)); n = len(S); x0 = np.ones(n) / n
    f = lambda w: -(w @ sd) / np.sqrt(w @ S @ w)
    r = minimize(f, x0, method="SLSQP", bounds=[(0, 1)] * n,
                 constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}], options={"ftol": 1e-12, "maxiter": 500})
    w = np.clip(r.x, 0, None); return w / w.sum()


def w_erc(S):
    n = len(S); w = 1 / np.sqrt(np.diag(S)); w = w / w.sum()
    for _ in range(2000):
        rc = w * (S @ w)
        w_new = w * (rc.mean() / rc) ** 0.5
        w_new = w_new / w_new.sum()
        if np.max(np.abs(w_new - w)) < 1e-10:
            w = w_new; break
        w = w_new
    return w


def w_hrp(S):
    sd = np.sqrt(np.diag(S)); corr = S / np.outer(sd, sd)
    dist = np.sqrt(np.clip((1 - corr) / 2, 0, None)); np.fill_diagonal(dist, 0)
    order = list(leaves_list(linkage(squareform(dist, checks=False), "single")))
    w = np.ones(len(S)); clusters = [order]
    while clusters:
        new = []
        for c in clusters:
            if len(c) <= 1:
                continue
            h = len(c) // 2; a, b = c[:h], c[h:]
            def cvar(ix):
                sub = S[np.ix_(ix, ix)]; iv = 1 / np.diag(sub); iv = iv / iv.sum(); return iv @ sub @ iv
            va, vb = cvar(a), cvar(b); al = 1 - va / (va + vb)
            w[a] *= al; w[b] *= 1 - al; new += [a, b]
        clusters = new
    return w / w.sum()


def w_mincorr(S):
    sd = np.sqrt(np.diag(S)); corr = S / np.outer(sd, sd); n = len(S)
    rbar = (corr.sum(axis=1) - 1) / (n - 1)
    w = np.clip(1 - rbar, 0, None) / sd
    return w / w.sum()


def risk_alloc(fn, univ, lookback=252):
    def run():
        C, rf_d, R, me, _ = ctx(univ)
        rows = {}
        for d in me:
            X = past(R[univ], d, lookback).dropna()
            S = np.cov(X.values.T) * 252
            rows[d] = pd.Series(fn(S), index=univ)
        T = E.to_target(rows, C)
        avg = T[univ].loc[E.START:E.END].replace(0, np.nan).mean().round(3).to_dict()
        return E.simulate(T, C, rf_d, excess=False), C, {"avg_weight_when_rebalanced": avg}
    return run


# ---------- 动量轮动（只做多） ----------
def faber_rs(ntop, sma_filter):
    def run():
        C, rf_d, R, me, allme = ctx(F5)
        Cm = C.loc[allme, F5]
        rows = {}
        for d in me:
            i = Cm.index.get_loc(d)
            sc = sum(Cm.iloc[i] / Cm.iloc[i - k] - 1 for k in (1, 3, 6, 12)) / 4
            top = sc.sort_values(ascending=False).index[:ntop]
            w = pd.Series(0.0, index=F5)
            for t in top:
                if (not sma_filter) or Cm[t].iloc[i] > Cm[t].iloc[i - 9:i + 1].mean():
                    w[t] = 1.0 / ntop
            rows[d] = w
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=False), C, {}
    return run


def sharpe_mom():
    def run():
        C, rf_d, R, me, _ = ctx(MA10)
        rows = {}
        for d in me:
            X = past(R[MA10], d, 126)
            sc = X.mean() / X.std()
            top = sc.sort_values(ascending=False).index[:3]
            w = pd.Series(0.0, index=MA10); w[top] = 1 / 3; rows[d] = w
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=False), C, {}
    return run


def uis(univ):
    grid = []
    step = np.arange(0, 11)
    if len(univ) == 2:
        grid = [np.array([a, 10 - a]) / 10 for a in step]
    else:
        grid = [np.array([a, b, 10 - a - b]) / 10 for a in step for b in step if a + b <= 10]

    def run():
        C, rf_d, R, me, _ = ctx(univ)
        rows = {}
        for d in me:
            X = past(R[univ], d, 72).values
            best, bw = -np.inf, None
            for g in grid:
                p = X @ g
                mu = p.mean() * 252; vol = p.std(ddof=1) * np.sqrt(252)
                s = mu / vol ** 2.5 if vol > 0 else -np.inf
                if s > best:
                    best, bw = s, g
            rows[d] = pd.Series(bw, index=univ)
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=False), C, {}
    return run


# ---------- 多空截面 / 时序（超额收益记账） ----------
def ls_rank(univ, score_fn, n=3, long_high=True):
    """score_fn(ctxd, d) -> Series（同 univ）；多分数最高 n 只、空最低 n 只（long_high=False 时相反），各 ±1/n。"""
    def run():
        C, rf_d, R, me, allme = ctx(univ)
        Cm = C.loc[allme, univ]
        cx = dict(C=C, R=R[univ], Cm=Cm, rf_d=rf_d)
        rows = {}
        for d in me:
            sc = score_fn(cx, d).dropna().sort_values(ascending=not long_high)
            w = pd.Series(0.0, index=univ)
            w[sc.index[:n]] = 1.0 / n; w[sc.index[-n:]] = -1.0 / n
            rows[d] = w
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=True), C, {}
    return run


def mret(k, skip=0):
    def f(cx, d):
        Cm = cx["Cm"]; i = Cm.index.get_loc(d)
        return Cm.iloc[i - skip] / Cm.iloc[i - k] - 1
    return f


def maxret(cx, d):
    return past(cx["R"], d, 21).max()


def ivol(cx, d):
    X = past(cx["R"], d, 63); mkt = X.mean(axis=1)
    out = {}
    for c in X.columns:
        y = X[c].values; xm = mkt.values
        b = np.cov(y, xm)[0, 1] / np.var(xm, ddof=1)
        out[c] = np.std(y - b * xm, ddof=1)
    return pd.Series(out)


def prox52(cx, d):
    i = cx["C"].index.get_loc(d)
    W = cx["C"][cx["R"].columns].iloc[i - 251:i + 1]
    return W.iloc[-1] / W.max()


def resid_mom(cx, d):
    Cm = cx["Cm"]; i = Cm.index.get_loc(d)
    rm = Cm.iloc[i - 36:i + 1].pct_change(fill_method=None).iloc[1:]
    mkt = rm.mean(axis=1)
    out = {}
    for c in rm.columns:
        y = rm[c].values; X = np.column_stack([np.ones(36), mkt.values])
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        e = y - X @ beta
        e12 = e[-12:-1]
        out[c] = e12.sum() / e12.std(ddof=1)
    return pd.Series(out)


def fip(cx, d):
    Cm = cx["Cm"]; i = Cm.index.get_loc(d)
    pret = Cm.iloc[i - 1] / Cm.iloc[i - 12] - 1
    R = cx["R"]
    a, b = Cm.index[i - 12], Cm.index[i - 1]
    X = R.loc[a:b].iloc[1:]
    idisc = np.sign(pret) * ((X < 0).mean() - (X > 0).mean())
    return pret.rank() - idisc.rank()


def bab(univ):
    def run():
        C, rf_d, R, me, _ = ctx(univ)
        rows = {}
        for d in me:
            X = past(R[univ], d, 252); mkt = X.mean(axis=1)
            beta = X.apply(lambda y: np.cov(y, mkt)[0, 1] / np.var(mkt, ddof=1))
            beta = 0.6 * beta + 0.4
            z = beta.rank(); zc = z - z.mean()
            wl = (-zc).clip(lower=0); wl = wl / wl.sum()
            wh = zc.clip(lower=0); wh = wh / wh.sum()
            bl, bh = (wl * beta).sum(), (wh * beta).sum()
            rows[d] = wl / bl - wh / bh
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=True), C, {}
    return run


def tsmom(univ):
    def run():
        C, rf_d, R, me, allme = ctx(univ)
        Cm = C.loc[allme, univ]
        rfc = (1 + rf_d).cumprod()
        rows = {}
        for d in me:
            i = Cm.index.get_loc(d); a = Cm.index[i - 12]
            ex = Cm.iloc[i] / Cm.iloc[i - 12] - rfc.loc[d] / rfc.loc[a]
            vol = past(R[univ], d, 63).std() * np.sqrt(252)
            rows[d] = np.sign(ex) * (0.40 / vol) / len(univ)
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=True), C, {}
    return run


def volman_country_mom():
    base = ls_rank(CTY, mret(12, 1))

    def run():
        C, rf_d, R, me, allme = ctx(CTY)
        Cm = C.loc[allme, CTY]
        cx = dict(C=C, R=R[CTY], Cm=Cm, rf_d=rf_d)
        rows = {}
        for d in me:
            sc = mret(12, 1)(cx, d).sort_values(ascending=False)
            w = pd.Series(0.0, index=CTY); w[sc.index[:3]] = 1 / 3; w[sc.index[-3:]] = -1 / 3
            rows[d] = w
        T0 = E.to_target(rows, C)
        P0 = E.simulate(T0, C, rf_d, excess=True)
        g = P0["gross"]
        rows2 = {}
        for d, w in rows.items():
            i = g.index.get_loc(d)
            s = g.iloc[i - 125:i + 1].std() * np.sqrt(252)
            rows2[d] = w * min(2.0, 0.12 / s) if s > 0 else w
        T = E.to_target(rows2, C)
        return E.simulate(T, C, rf_d, excess=True), C, {}
    return run


def halloween():
    CYC = ["XLB", "XLI", "XLE", "XLY", "XLK"]; DEF = ["XLP", "XLU", "XLV"]

    def run():
        C, rf_d, R, me, _ = ctx(SEC)
        rows = {}
        for d in me:
            m_next = (d + pd.offsets.MonthBegin(1)).month
            winter = m_next in (11, 12, 1, 2, 3, 4)
            w = pd.Series(0.0, index=SEC)
            sgn = 1 if winter else -1
            w[CYC] = sgn / len(CYC); w[DEF] = -sgn / len(DEF)
            rows[d] = w
        T = E.to_target(rows, C)
        return E.simulate(T, C, rf_d, excess=True), C, {}
    return run


REG = {
    "r512": ("r512-multiasset-maximum-diversification", risk_alloc(w_mdp, MA10), "10 只跨资产 ETF 最大分散化（Choueifaty & Coignard 2008），252 日协方差，只做多、无杠杆，月调"),
    "r513": ("r513-multiasset-hrp", risk_alloc(w_hrp, MA10), "10 只跨资产 ETF 层次风险平价 HRP（López de Prado 2016，单链接聚类 + 递归二分），252 日协方差，月调"),
    "r514": ("r514-multiasset-erc", risk_alloc(w_erc, MA10), "10 只跨资产 ETF 等风险贡献 ERC（Maillard, Roncalli & Teïletche 2010），252 日协方差，无杠杆，月调"),
    "r515": ("r515-multiasset-gmv", risk_alloc(w_gmv, MA10), "10 只跨资产 ETF 全局最小方差（只做多，Clarke, de Silva & Thorley 2011 的跨资产移植），252 日协方差，月调"),
    "r516": ("r516-multiasset-min-correlation", risk_alloc(w_mincorr, MA10), "10 只跨资产 ETF 最小相关简化版（Varadi 2012 思路：权重 ∝ (1−平均相关)/波动），252 日，月调"),
    "r517": ("r517-spy-tlt-gld-erc", risk_alloc(w_erc, RP3), "SPY/TLT/GLD 三资产等风险贡献（Maillard et al. 2010 的三 ETF 版），252 日协方差，无杠杆，月调"),
    "r518": ("r518-faber-rs-top3", faber_rs(3, False), "Faber 2010 相对强度：5 大类（SPY/EFA/IEF/VNQ/GLD）按 1/3/6/12 月平均收益取前 3 等权，月调"),
    "r519": ("r519-faber-rs-top3-sma", faber_rs(3, True), "Faber 2010 相对强度前 3 + 10 月均线过滤（入选者低于 10 月均线则该份持现金）"),
    "r520": ("r520-faber-rs-top1", faber_rs(1, False), "Faber 2010 相对强度：5 大类按 1/3/6/12 月平均收益只持第 1 名，月调"),
    "r521": ("r521-multiasset-sharpe-momentum-top3", sharpe_mom(), "10 只跨资产 ETF 按 126 日 Sharpe（均值/标准差）取前 3 等权（Rachev et al. 2007 回报-风险动量的 ETF 移植），月调"),
    "r522": ("r522-uis-spy-tlt", uis(["SPY", "TLT"]), "Universal Investment Strategy（Logical Invest）：SPY/TLT 10% 一档，过去 72 日修正 Sharpe（年化收益/年化波动^2.5）最高的配比，月调"),
    "r523": ("r523-uis-spy-tlt-gld", uis(["SPY", "TLT", "GLD"]), "UIS 三资产扩展（本库自拟）：SPY/TLT/GLD 10% 一档网格，过去 72 日修正 Sharpe 最高，月调"),
    "r524": ("r524-country-1m-reversal-ls", ls_rank(CTY, mret(1), long_high=False), "11 只国家 ETF（含 SPY）上月收益最差 3 只多、最好 3 只空（Jegadeesh 1990 一月反转的国家移植），月调"),
    "r525": ("r525-country-bab", bab(CTY), "11 只国家 ETF Betting Against Beta（Frazzini & Pedersen 2014）：对等权国家篮子 252 日 beta、0.6/0.4 收缩、秩权重、两腿各杠杆到 beta=1"),
    "r526": ("r526-sector-bab", bab(SEC), "9 只 SPDR 行业 ETF Betting Against Beta（Frazzini & Pedersen 2014 的行业移植），同 r525 构造"),
    "r527": ("r527-country-tsmom", tsmom(CTY), "11 只国家 ETF 时序动量（Moskowitz, Ooi & Pedersen 2012）：12 月超额收益符号 × 40%/63 日波动 ÷ N，月调"),
    "r528": ("r528-sector-tsmom", tsmom(SEC), "9 只行业 ETF 时序动量（MOP 2012 行业移植），同 r527 构造"),
    "r529": ("r529-sector-6m-momentum-ls", ls_rank(SEC, mret(6)), "9 只行业 ETF 6 月动量多前 3 空后 3（Moskowitz & Grinblatt 1999），持 1 个月，月调"),
    "r530": ("r530-sector-1m-momentum-ls", ls_rank(SEC, mret(1)), "9 只行业 ETF 1 月动量多前 3 空后 3（Moskowitz & Grinblatt 1999 行业一月动量），月调"),
    "r531": ("r531-country-max-ls", ls_rank(CTY, maxret, long_high=False), "11 只国家 ETF 上月最大日收益 MAX 最低 3 只多、最高 3 只空（Bali, Cakici & Whitelaw 2011 移植），月调"),
    "r532": ("r532-country-ivol-ls", ls_rank(CTY, ivol, long_high=False), "11 只国家 ETF 63 日特质波动（对等权篮子）最低 3 多、最高 3 空（Ang et al. 2006 移植），月调"),
    "r533": ("r533-sector-52wh-ls", ls_rank(SEC, prox52), "9 只行业 ETF 收盘/252 日最高价最高 3 多、最低 3 空（George & Hwang 2004 行业移植），月调"),
    "r534": ("r534-sector-residual-momentum-ls", ls_rank(SEC, resid_mom), "9 只行业 ETF 残差动量（Blitz, Huij & Martens 2011）：36 月对等权篮子回归，12-1 残差和/残差标准差，多前 3 空后 3"),
    "r535": ("r535-country-residual-momentum-ls", ls_rank(CTY, resid_mom), "11 只国家 ETF 残差动量（Blitz et al. 2011 国家移植），同 r534 构造"),
    "r536": ("r536-country-frog-in-pan-ls", ls_rank(CTY, fip), "11 只国家 ETF「温水煮青蛙」动量（Da, Gurun & Warachka 2014）：12-1 收益秩减信息离散度秩，多前 3 空后 3"),
    "r537": ("r537-sector-frog-in-pan-ls", ls_rank(SEC, fip), "9 只行业 ETF「温水煮青蛙」动量（Da et al. 2014 行业移植），同 r536 构造"),
    "r538": ("r538-country-volmanaged-momentum-ls", volman_country_mom(), "11 只国家 ETF 12-1 动量多前 3 空后 3，按过去 126 日策略波动缩放到 12%/年、上限 2 倍（Barroso & Santa-Clara 2015）"),
    "r539": ("r539-multiasset-xs-momentum-ls", ls_rank(MA10, mret(12, 1)), "10 只跨资产 ETF 12-1 动量多前 3 空后 3（Asness, Moskowitz & Pedersen 2013 资产类别动量），月调"),
    "r540": ("r540-sector-ivol-ls", ls_rank(SEC, ivol, long_high=False), "9 只行业 ETF 63 日特质波动最低 3 多、最高 3 空（Ang et al. 2006 行业移植），月调"),
    "r541": ("r541-sector-max-ls", ls_rank(SEC, maxret, long_high=False), "9 只行业 ETF 上月 MAX 最低 3 多、最高 3 空（Bali et al. 2011 行业移植），月调"),
    "r542": ("r542-sector-halloween-rotation-ls", halloween(), "行业万圣节轮动（Jacobsen & Visaltanachoti 2009）：11–4 月多周期行业（XLB/XLI/XLE/XLY/XLK）空防御（XLP/XLU/XLV），5–10 月反过来"),
}
EXCESS = {k for k in REG if int(k[1:]) >= 524}


def main(keys):
    summary = []
    for k in keys:
        name, fn, note = REG[k]
        P, C, extra = fn()
        out = E.finish(P, C, name, k in EXCESS, note, extra=extra)
        f, h, sg = out["full"], out["holdout"], out["segments"]
        summary.append(dict(key=k, name=name, tier=out["tier"], t=f["t_gate"], t_ols=f["t_ols"], t_nw=f["t_nw"],
                            alpha=f["alpha_annual"], beta=f["beta"], ho_alpha=h["alpha_annual"], ho_t=h["t_gate"],
                            ho_sharpe=sg["holdout"]["sharpe"], sharpe=sg["full"]["sharpe"], spy_sharpe=sg["full"]["spy_sharpe"],
                            t10=out["cost_sensitivity"]["10bps"]["t_gate"], tier10=out["cost_sensitivity"]["10bps"]["tier"],
                            legs=out["leg_trades"], gross_t=out["gross_0bps"]["t_gate"], reason=out["reason"]))
    pd.DataFrame(summary).to_csv("screen_summary_%s.csv" % ("all" if len(keys) == len(REG) else "_".join(keys)), index=False)
    print(pd.DataFrame(summary)[["key", "tier", "t", "alpha", "beta", "ho_alpha", "ho_t", "ho_sharpe", "t10", "legs"]].round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1:] or list(REG))
