"""2026-12-15 加挖轮第五批（claude）：Quantpedia（Padyšák & Vojtko 2022；Beluska 2024 复核）比特币 x 日新高/新低规则（r574–r579）。
BTC 价格：ff137/bitstamp-btcusd-minute-data（GitHub）分钟线，取每个日历日 20:59 UTC 前最后一笔收盘。规则见 PRE_REGISTER_batch5.md。"""
import sys, os
import numpy as np, pandas as pd
import lib, batch2_engine as E

START, END = "2014-01-02", "2026-11-30"
BTC_CSV = os.path.join(lib.WORK, "btc_daily_bitstamp_2059utc.csv")


def btc():
    b = pd.read_csv(BTC_CSV, parse_dates=["date"]).set_index("date").close
    return b.asfreq("D").ffill()


def run(NAME, sig_fn, note):
    b = btc()
    w = sig_fn(b).astype(float)          # 当天收盘信号 → 次日持有
    hold = w.shift(1).fillna(0.0)
    r = b.pct_change().fillna(0.0)
    C = E.load(["SPY"])
    rf_d, _ = lib.rf_daily_series(C.index)
    spy_days = C.index[(C.index >= pd.Timestamp("2013-06-01"))]
    # 日历日映射到所属 SPY 交易日区间（上一个 SPY 日收盘后 → 本 SPY 日收盘）
    cal = b.index
    pos = np.searchsorted(spy_days.values, cal.values, side="left")
    ok = pos < len(spy_days)
    grp = pd.Series(spy_days[pos[ok]], index=cal[ok])
    df = pd.DataFrame({"g": grp, "hold": hold.reindex(grp.index), "r": r.reindex(grp.index)})
    df["growth"] = 1 + df.hold * df.r
    df["dturn"] = hold.diff().abs().reindex(grp.index).fillna(0.0)
    agg = df.groupby("g").agg(growth=("growth", "prod"), hold=("hold", "mean"), turn=("dturn", "sum"))
    agg = agg.reindex(C.index).fillna({"growth": 1.0, "hold": 0.0, "turn": 0.0})
    gross = agg.growth - 1 + (1 - agg.hold) * rf_d
    win = (C.index >= pd.Timestamp(START)) & (C.index <= pd.Timestamp(END))
    chg = hold.diff().abs()
    legs = int((chg.loc[START:END] > 0.01).sum())
    P = dict(gross=gross, turn=agg.turn, short_on=pd.Series(0.0, C.index), legs=legs,
             entries=int((hold.diff().loc[START:END] > 0.01).sum()), rebalances=legs,
             avg_gross=float(agg.hold[win].mean()), avg_net=float(agg.hold[win].mean()),
             avg_w={"BTC": round(float(agg.hold[win].mean()), 3)})
    return E.finish(P, C, NAME, "BTC 按日历日交易（周末照常），收盘信号次日持有；收益按 SPY 交易日区间复利汇总后评估；现金按 RF 计息；" + note,
                    START, extra={"btc_source": "github ff137/bitstamp-btcusd-minute-data，20:59 UTC 收盘"}, freq="D")


def at_max(n):
    return lambda b: b >= b.rolling(n).max()


def at_min(n):
    return lambda b: b <= b.rolling(n).min()


def r574(): return run("r574-quantpedia-btc-10d-max", at_max(10), "收盘等于过去 10 日（含当日）最高时次日持有 BTC，否则现金")
def r575(): return run("r575-quantpedia-btc-20d-max", at_max(20), "同上，20 日")
def r576(): return run("r576-quantpedia-btc-30d-max", at_max(30), "同上，30 日")
def r577(): return run("r577-quantpedia-btc-40d-max", at_max(40), "同上，40 日")
def r578(): return run("r578-quantpedia-btc-50d-max", at_max(50), "同上，50 日")
def r579(): return run("r579-quantpedia-btc-10d-max-or-min", lambda b: at_max(10)(b) | at_min(10)(b),
                       "收盘处在过去 10 日最高或最低时次日持有 BTC，否则现金（Quantpedia 组合版）")


REG = {k: globals()[k] for k in ["r574", "r575", "r576", "r577", "r578", "r579"]}


# ---------- 抢救（PRE_REGISTER_rescue_btc.md）：持有期改为 x 日 ----------
def hold_x(sig, x):
    """信号日起持有 x 个日历日（含信号后第 1 日），期间再触发则顺延。返回"当天收盘后是否持有"。"""
    def f(b):
        s = sig(b).values
        out = np.zeros(len(s)); left = 0
        for i in range(len(s)):
            if s[i]:
                left = x
            out[i] = 1.0 if left > 0 else 0.0
            left = max(left - 1, 0)
        return pd.Series(out, index=b.index)
    return f


def r574b(): return run("r574b-btc-10d-max-hold10-rescue", hold_x(at_max(10), 10), "r574 抢救：10 日新高后持有 10 日（再触发顺延），其余同 r574")
def r575b(): return run("r575b-btc-20d-max-hold20-rescue", hold_x(at_max(20), 20), "r575 抢救：20 日新高后持有 20 日")
def r576b(): return run("r576b-btc-30d-max-hold30-rescue", hold_x(at_max(30), 30), "r576 抢救：30 日新高后持有 30 日")
def r577b(): return run("r577b-btc-40d-max-hold40-rescue", hold_x(at_max(40), 40), "r577 抢救：40 日新高后持有 40 日")
def r578b(): return run("r578b-btc-50d-max-hold50-rescue", hold_x(at_max(50), 50), "r578 抢救：50 日新高后持有 50 日")
def r579b(): return run("r579b-btc-10d-max-or-min-hold10-rescue", hold_x(lambda b: at_max(10)(b) | at_min(10)(b), 10),
                        "r579 抢救：10 日新高或新低后持有 10 日")


REG.update({k: globals()[k] for k in ["r574b", "r575b", "r576b", "r577b", "r578b", "r579b"]})

if __name__ == "__main__":
    rows = []
    for k in sys.argv[1:] or [k for k in REG if not k.endswith("b")]:
        o = REG[k](); f, h = o["full"], o["holdout"]
        rows.append(dict(key=k, tier=o["tier"], t=f["t_gate"], alpha=f["alpha_annual"], beta=f["beta"],
                         ho_alpha=h["alpha_annual"], ho_t=h["t_gate"], ho_sh=o["segments"]["holdout"]["sharpe"],
                         t10=o["cost_sensitivity"]["10bps"]["t_gate"], tier10=o["cost_sensitivity"]["10bps"]["tier"],
                         t20=o["cost_sensitivity"]["20bps"]["t_gate"], legs=o["leg_trades"], inv=o["avg_invested"]))
    df = pd.DataFrame(rows); df.to_csv("screen_summary_batch5%s.csv" % ("" if not sys.argv[1:] else "_" + "_".join(sys.argv[1:])) if len(sys.argv[1:]) < 7 else "screen_summary_batch5.csv", index=False); print(df.round(3).to_string())


