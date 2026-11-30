"""Step 1: fetch 10-K index for new 26 tickers (submissions API). Step 2: download + v2 extract + tone.
Resumable: panel_new26_partial.csv is rewritten after every filing; rerun skips already-ok rows.
"""
import requests, time, sys, json, pandas as pd
sys.path.insert(0, '.')
from extract_mda_v2 import clean_text, extract_mda, tone

D = '_work/2026-11-01-daily-digging-1100/filing-tone-q'
H = {'User-Agent': 'Muse research contact@example.com', 'Accept-Encoding': 'gzip, deflate', 'Host': 'data.sec.gov'}
H2 = {'User-Agent': 'Muse research contact@example.com', 'Accept-Encoding': 'gzip, deflate', 'Host': 'www.sec.gov'}
tick2cik = json.load(open(f'{D}/tick2cik_new26.json'))
negset = set(w.strip() for w in open('_work/r5-loughran-mcdonald-filing-tone/lm_negative_words.txt'))
negset.discard(''); negset.discard('Word')

import os
idx_path = f'{D}/filings_new26.csv'
if not os.path.exists(idx_path):
    rows = []
    for t, cik in tick2cik.items():
        cik10 = str(cik).zfill(10)
        r = requests.get(f'https://data.sec.gov/submissions/CIK{cik10}.json', headers=H, timeout=30)
        assert r.status_code == 200, (t, r.status_code)
        d = r.json()
        def collect(f):
            for form, acc, doc, date in zip(f['form'], f['accessionNumber'], f['primaryDocument'], f['filingDate']):
                if form == '10-K' and '2010-11-01' <= date <= '2026-10-30':
                    rows.append({'ticker': t, 'filingDate': date, 'accession': acc, 'primaryDocument': doc})
        collect(d['filings']['recent'])
        for f in d['filings'].get('files', []):
            time.sleep(0.15)
            rr = requests.get('https://data.sec.gov/submissions/' + f['name'], headers=H, timeout=30)
            assert rr.status_code == 200, (t, f['name'], rr.status_code)
            collect(rr.json())
        print(t, 'index ok', sum(1 for x in rows if x['ticker'] == t), flush=True)
        time.sleep(0.2)
    pd.DataFrame(rows).sort_values(['ticker', 'filingDate']).to_csv(idx_path, index=False)
    print('INDEX DONE', len(rows))

odf = pd.read_csv(idx_path)
done = {}
partial = f'{D}/panel_new26_partial.csv'
if os.path.exists(partial):
    for _, r in pd.read_csv(partial).iterrows():
        done[(r.ticker, r.accession)] = r.to_dict()
out = []
for _, row in odf.iterrows():
    key = (row.ticker, row.accession)
    if key in done and done[key].get('status') in ('ok', 'short_mda'):
        out.append(done[key]); continue
    t = row.ticker; cik = str(tick2cik[t]); acc = row.accession; doc = row.primaryDocument
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{doc}"
    status = 'ok'; words = neg = share = None; mda_chars = 0
    for attempt in range(2):
        try:
            r = requests.get(url, headers=H2, timeout=90)
            if r.status_code != 200:
                status = f'http{r.status_code}'; time.sleep(2); continue
            seg = extract_mda(clean_text(r.text))
            if seg is None:
                status = 'no_mda'; break
            mda_chars = len(seg); w, n, s = tone(seg, negset)
            if w < 1000:
                status = 'short_mda'; words, neg, share = w, n, s; break
            words, neg, share = w, n, s; status = 'ok'; break
        except Exception as e:
            status = f'err:{type(e).__name__}'; time.sleep(5)
    out.append({'ticker': t, 'filingDate': row.filingDate, 'accession': acc,
                'words': words, 'neg': neg, 'neg_share': share, 'mda_chars': mda_chars, 'status': status})
    print(f"{t} {row.filingDate} {status} words={words} neg_share={share}", flush=True)
    pd.DataFrame(out).to_csv(partial, index=False)
    time.sleep(0.12)
pd.DataFrame(out).to_csv(f'{D}/panel_new26.csv', index=False)
print('DONE', len(out), 'ok', sum(1 for x in out if x['status'] == 'ok'),
      'short_mda', sum(1 for x in out if x['status'] == 'short_mda'),
      'fail', sum(1 for x in out if x['status'] not in ('ok', 'short_mda')))
