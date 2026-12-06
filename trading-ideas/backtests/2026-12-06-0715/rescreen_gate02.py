"""2026-12-06 claude：把 catalog 里所有已有「筛选段 / 留出段」数字的条目按新门重判。
新门（2026-12-05 用户定）= max(0.6, 同期 SPY Sharpe + 0.2)，筛选段、留出段各算各的；熊市段规则不变。
数字一律取自各条 notes 里当时写下的「筛选段 Sharpe X vs/对 门 Y（SPY Z+0.5）」「留出段 …」，
notes 没写 SPY 的，用旧门 − 0.5 还原（本表内没有旧门落在 0.6 下限上的条目，还原无歧义）。
这是机械重判：不重跑回测，只换门。机械过两段门的条目另行复核（见 README）。
用法：python3 rescreen_gate02.py path/to/catalog.json
"""
import json, re, sys, os
cat = json.load(open(sys.argv[1]))["ideas"]
NUM = r"([−\-]?\d+\.\d+)"
f = lambda x: float(x.replace("−", "-"))
def pat(seg):
    return re.compile(seg + r"(?:\s*[（(][^）)]{0,60}[）)])?\s*(?:Sharpe\s*)?" + NUM +
                      r"\s*(?:vs\.?|对)\s*(?:有效)?门\s*" + NUM + r"(?:\s*[（(]SPY\s*" + NUM + ")?")
PS, PH = pat("筛选段"), pat("留出段")
BEAR = re.compile(r"熊市段[^。；]{0,40}?(不过|过)")
# notes 写法不合上面格式、手工读出的 5 条（原文见各条 notes）
MANUAL = {
    "sweep-rsi2-connors": dict(s=0.659, spy=0.603, h=1.028, hspy=0.799, bear="过", note="10-31 长窗口版（1993 起）；2006 起窗口另行重算"),
    "r4-hash-ribbons-regime": dict(s=1.700, spy=0.784, h=0.840, hspy=1.251, bear="不过"),
    "r5-mortgage-homebuilder-rotation": dict(s=0.297, spy=0.569, h=0.592, hspy=1.225, bear="不过"),
    "r20-dual-thrust": dict(s=None, note="有偏版数字已作废，无有效分段数字"),
    "r77-anchored-regime-hmm-proxy": dict(s=None, note="未回测，只有论文数字（blocked）"),
}
# notes 只写到三位小数、换门后正好压线的，用当时 results json 的全精度数字
PRECISE = {
    "r21-acquirer-multiple": dict(h=1.8421921023624548, hspy=1.6423925745673909,
                                  note="全精度：留出段 1.84219 对新门 1.84239，差 0.0002；按同日对齐的 SPY（2026-11-30 复核附注：1.5400）则门 1.740、过"),
}
gate = lambda spy: None if spy is None else max(0.6, spy + 0.2)
rows = []
for i in cat:
    t = i.get("notes") or ""
    m = MANUAL.get(i["id"])
    if m is None:
        ms = PS.search(t)
        if not ms:
            continue
        mh = PH.search(t)
        s, og = f(ms.group(1)), f(ms.group(2))
        spy = f(ms.group(3)) if ms.group(3) else og - 0.5
        h = hspy = None
        if mh:
            h, hog = f(mh.group(1)), f(mh.group(2))
            hspy = f(mh.group(3)) if mh.group(3) else hog - 0.5
        mb = BEAR.search(t)
        m = dict(s=s, spy=spy, h=h, hspy=hspy, bear=mb.group(1) if mb else None)
    m = {**m, **PRECISE.get(i["id"], {})}
    r = {"id": i["id"], "status": i.get("status"), "verdict": i.get("verdict"), **m}
    if r.get("s") is not None:
        r["screen_gate_new"] = round(gate(r["spy"]), 4)
        r["screen_pass_new"] = r["s"] >= gate(r["spy"])
        r["screen_pass_old"] = r["s"] >= max(0.6, r["spy"] + 0.5)
        if r.get("h") is not None:
            r["holdout_gate_new"] = round(gate(r["hspy"]), 4)
            r["holdout_pass_new"] = r["h"] >= gate(r["hspy"])
        r["bear_pass"] = None if r.get("bear") is None else r["bear"] == "过"
        r["both_pass_new"] = bool(r["screen_pass_new"] and r.get("holdout_pass_new") and r["bear_pass"] is not False)
    rows.append(r)
scored = [r for r in rows if r.get("s") is not None]
summary = {
    "entries_with_split_numbers": len(scored),
    "screen_pass_new": sum(r["screen_pass_new"] for r in scored),
    "screen_newly_pass": [r["id"] for r in scored if r["screen_pass_new"] and not r["screen_pass_old"]],
    "both_segments_and_bear_pass_new": [r["id"] for r in scored if r["both_pass_new"]],
}
out = {"generated": "2026-12-06", "rule": "gate = max(0.6, SPY+0.2) on screen and holdout; bear >= SPY bear", "summary": summary, "rows": rows}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_rescreen_gate02.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1, ensure_ascii=False))
