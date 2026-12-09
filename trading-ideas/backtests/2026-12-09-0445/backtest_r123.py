"""r123：S&P 500 截面 12-1 动量只在 PreTOM 窗口（D-9…D-4）持有；r123b：只做输家腿 + 多 SPY 对冲（救援）。
规则见 PRE_REGISTER_r123.md（r123b 是其中 §14 写死的救援）。用法：python3 backtest_r123.py [r123|r123b]"""
import sys, os
import numpy as np, pandas as pd
import lib

VAR = sys.argv[1] if len(sys.argv) > 1 else "r123"
NAME = {"r123": "r123-sp500-pretom-momentum-window", "r123b": "r123b-sp500-pretom-losers-vs-spy"}[VAR]
START, END = "2006-12-01", "2026-12-08"
BORROW = lib.GC_BORROW_FLOOR

p = pd.read_parquet(lib.PRICES, columns=["date", "ticker", "adj_close"])
p = p[(p.date >= "2004-12-01") & (p.date <= END)]
C = p.pivot(index="date", columns="ticker", values="adj_close").sort_index()
spy_days = C["SPY"].dropna().index
C = C.loc[spy_days]
R = C.pct_change(fill_method=None)
mem = pd.read_parquet(os.path.join(lib.WORK, "data", "sp", "membership_intervals.parquet"))
idx = C.index
me = lib.month_end_mask(idx)
D_pos = np.where(me.values)[0]

gross = pd.Series(0.0, index=idx)          # 毛收益（未扣成本、未扣借券）
turn = pd.Series(0.0, index=idx)           # 名义换手（单位：组合本金）
short_on = pd.Series(0.0, index=idx)       # 当日空头名义（借券费计提用）
n_entries, months, sizes = 0, 0, []
for d in D_pos:
    F = d - 10
    if F - 252 < 0 or idx[F] < pd.Timestamp(START) - pd.Timedelta(days=20) or d - 4 >= len(idx):
        continue
    if idx[F] < pd.Timestamp(START):
        continue
    fd = idx[F]
    m = mem[(mem.start <= fd) & (mem.end.isna() | (mem.end > fd))].ticker
    m = [t for t in m if t in C.columns]
    c0, c21, c252 = C.iloc[F][m], C.iloc[F - 21][m], C.iloc[F - 252][m]
    mom = (c21 / c252 - 1).where(c0.notna()).dropna()
    k = int(0.1 * len(mom))
    if k < 5:
        continue
    srt = mom.sort_values()
    losers, winners = list(srt.index[:k]), list(srt.index[-k:])
    win_days = idx[F + 1:d - 3]               # D-9 … D-4，六个交易日
    assert len(win_days) == 6
    rr = R.loc[win_days]
    def leg_path(names):
        g = (1 + rr[names].fillna(0.0)).cumprod()          # 价格中断（退市/并购）后收益记 0
        return g.mean(axis=1)                               # 等权买入持有的腿净值（起点 1）
    S = leg_path(losers)
    if VAR == "r123":
        L = leg_path(winners); n_entries += 2 * k
    else:
        L = (1 + R.loc[win_days, "SPY"].fillna(0.0)).cumprod(); n_entries += k + 1
    Lp = pd.concat([pd.Series([1.0]), L.reset_index(drop=True)]).values
    Sp = pd.concat([pd.Series([1.0]), S.reset_index(drop=True)]).values
    pnl = np.diff(Lp) - np.diff(Sp)
    gross.loc[win_days] += pnl
    short_on.loc[win_days] += Sp[:-1]
    turn.iloc[F] += 2.0                       # 建仓：多 1 + 空 1
    turn.loc[win_days[-1]] += Lp[-1] + Sp[-1]  # 平仓
    months += 1; sizes.append(k)

spy_d = C["SPY"].pct_change(fill_method=None).fillna(0.0)
closes = C[["SPY"]]

def build(cost_bps):
    port = gross - cost_bps / 1e4 * turn - short_on * BORROW / 252
    return port

def run(cost_bps, cs=None):
    return lib.evaluate(build(cost_bps), spy_d, closes, START, END, "D", NAME, turnover=turn, n_trades=n_entries,
                        n_eff=450, cost_bps=cost_bps, cost_sensitivity=cs, borrow_fee_ann=BORROW,
                        has_short_leg=True, self_financing=True)

cs = lib.run_cost_stress(lambda b: run(b))
out = run(5, cs)
g = lib.evaluate(build(0) + short_on * BORROW / 252, spy_d, closes, START, END, "D", NAME + "_gross", turnover=turn,
                 n_trades=n_entries, n_eff=450, cost_bps=0, self_financing=True)
os.remove(os.path.join(lib.HERE, "returns_%s_gross.csv" % NAME))
win = out["window"]
yr = pd.Series(build(5).loc[START:END]).groupby(lambda x: x.year).sum()
out.update({"variant": VAR, "months_traded": months, "avg_decile_size": float(np.mean(sizes)),
            "stock_entries": n_entries, "invested_days_per_month": 6,
            "gross_0bps": {"t_gate": g["full"]["t_gate"], "alpha_annual": g["full"]["alpha_annual"],
                           "holdout_alpha_annual": g["holdout"]["alpha_annual"], "holdout_t": g["holdout"]["t_gate"],
                           "sharpe": g["segments"]["full"]["sharpe"], "tier": g["tier"]},
            "yearly_sum_net": {str(k): float(v) for k, v in yr.items()},
            "notes_impl": "等权（无市值数据）；退市/价格中断后收益记 0；借券费 GC 0.5%/年只在持仓日计提；"
                          "成本 = 单边成本 × (建仓 2 + 平仓时两腿净值)；非持仓日收益 0（零成本组合，self_financing）"})
lib.write(NAME, out)
print("gross:", out["gross_0bps"])
print("yearly:", {k: round(v * 100, 2) for k, v in out["yearly_sum_net"].items()})
