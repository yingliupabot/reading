"""MD&A extraction v3 (2026-11-01).
v2 flaw: within-group latest-start picked inner cross-ref tails (MCD/PG/KO 183-445 words).
v1 flaw: longest picked Part-I cross-ref supersets (HD 2025).
v3: filter out candidates whose 300 chars after the title contain a reference clause,
then prefer end-kind 7A > 8 > 9 > 10, longest within group. Section ends are title-aware
(7A->QUANTITATIVE, 8->FINANCIAL, 9->CHANGES, 10->DIRECTORS).
Tone validity: segment <1000 words is not an MD&A (caller marks short_mda).
"""
import re, html

def clean_text(raw: str) -> str:
    t = html.unescape(raw)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    t = re.sub(r'\s+', ' ', t)
    return t

ITEM7_STRICT = re.compile(r'ITEM\s+7\s*[\.\:]\s*MANAGEMENT', re.I)
ITEM7_LOOSE = re.compile(r'ITEM\s+7\s*[\.\:\-]?\s*MANAGEMENT', re.I)
NEXTITEM = re.compile(
    r'ITEM\s+7A\s*[\.\:]\s*QUANTITATIVE|'
    r'ITEM\s+8\s*[\.\:]\s*FINANCIAL|'
    r'ITEM\s+9\s*[\.\:]\s*CHANGES|'
    r'ITEM\s+10\s*[\.\:]\s*DIRECTORS', re.I)
NEXTITEM_GENERIC = re.compile(r'ITEM\s+(?:7A|8|9|10)\s*[\.\:]', re.I)
REF_CLAUSES = [
    'in this report', 'of our form 10-k', 'reference is made', 'should be read',
    'in conjunction with', 'beginning on page', 'presented on page',
    'for a discussion of', 'for further information', 'see item', 'refer to',
    'incorporated by reference',
]

def _kind(matched: str) -> str:
    u = matched.upper()
    if '7A' in u: return '7A'
    if re.search(r'\b8\b', u): return '8'
    if re.search(r'\b9\b', u): return '9'
    return '10'

def _extract(text, pat):
    cands = []
    for m in pat.finditer(text):
        start = m.start()
        window = text[m.end():m.end()+300].lower()
        if any(c in window for c in REF_CLAUSES):
            continue
        nm = NEXTITEM.search(text, m.end())
        if nm is None:
            nm = NEXTITEM_GENERIC.search(text, m.end())
        end = nm.start() if nm else min(len(text), start + 600000)
        kind = _kind(nm.group(0)) if nm else 'none'
        seg = text[start:end].strip()
        if len(seg) > 1000:
            cands.append((start, end, kind, seg))
    if not cands:
        return None
    for want in ('7A', '8', '9', '10'):
        grp = [c for c in cands if c[2] == want]
        if grp:
            return max(grp, key=lambda c: len(c[3]))[3]
    return max(cands, key=lambda c: len(c[3]))[3]

def extract_mda(text: str):
    seg = _extract(text, ITEM7_STRICT)
    if seg is not None:
        return seg
    return _extract(text, ITEM7_LOOSE)

def tone(seg: str, negset):
    toks = re.findall(r"[a-z]+", seg.lower())
    if not toks:
        return None
    neg = sum(1 for w in toks if w in negset)
    return len(toks), neg, neg / len(toks)
