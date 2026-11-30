import requests, time, sys, json, pandas as pd
sys.path.insert(0,'.')
from extract_mda import clean_text, extract_mda, tone
H={'User-Agent':'Muse research contact@example.com','Accept-Encoding':'gzip, deflate','Host':'www.sec.gov'}
tick2cik=json.load(open('tick2cik.json')); tick2cik['XOM']=34088
negset=set(w.strip() for w in open('_work/r5-loughran-mcdonald-filing-tone/lm_negative_words.txt'))
negset.discard(''); negset.discard('Word')
odf=pd.read_csv('rebalance_filings.csv').dropna(subset=['accession'])
out=[]
for i,row in odf.iterrows():
    t=row.ticker; cik=str(tick2cik[t]); acc=row.accession; doc=row.primaryDocument
    url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-','')}/{doc}"
    status='ok'; words=neg=share=None; mda_chars=0
    for attempt in range(2):
        try:
            r=requests.get(url, headers=H, timeout=90)
            if r.status_code!=200: status=f'http{r.status_code}'; time.sleep(2); continue
            seg=extract_mda(clean_text(r.text))
            if seg is None: status='no_mda'; break
            mda_chars=len(seg); w,n,s=tone(seg, negset); words,neg,share=w,n,s; status='ok'; break
        except Exception as e:
            status=f'err:{type(e).__name__}'; time.sleep(5)
    out.append({'ticker':t,'rebalance_year':int(row.rebalance_year),'filingDate':row.filingDate,'accession':acc,
                'words':words,'neg':neg,'neg_share':share,'mda_chars':mda_chars,'status':status})
    print(f"{t} {int(row.rebalance_year)} {status} words={words} neg_share={share}", flush=True)
    pd.DataFrame(out).to_csv('panel_v2_partial.csv', index=False)
    time.sleep(0.12)
pd.DataFrame(out).to_csv('panel.csv', index=False)
print('DONE', len(out), 'ok', sum(1 for x in out if x['status']=='ok'), 'fail', sum(1 for x in out if x['status']!='ok'))
