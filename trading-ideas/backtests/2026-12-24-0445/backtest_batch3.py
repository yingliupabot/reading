"""batch3：规则见 PRE_REGISTER_batch3.md。"""
import sys
import backtest_batch1_retest as b1, backtest_batch2 as b2
from backtest_batch1_retest import *

if __name__ == "__main__":
    B = {"QQQ": bars("QQQ")}; D = {"QQQ": by_day(B["QQQ"])}
    b1.B, b1.D, b2.B, b2.D = B, D, B, D
    for rid, vt in (("r914b-qqq-noise-area-vwap-voltarget", True), ("r13-noise-area-nq", False)):
        alt = finish(rid, "QQQ", b2.noise("QQQ", vt), ["QQQ"], "2024-05-10", start="2016-12-19")["tier"]
        finish(rid, "QQQ", b2.noise("QQQ", vt), ["QQQ"], "2024-08-31", start="2016-12-19",
               extra={"if_published_2024_05_10": {k: alt[k] for k in ("grade", "post_t", "post_years", "post_alpha_ann")}})
