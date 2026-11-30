import requests, json, time, pandas as pd
H={'User-Agent':'Muse research contact@example.com','Accept-Encoding':'gzip, deflate','Host':'data.sec.gov'}
tick2cik=json.load(open('tick2cik.json'))
tickers=['MMM','AA','AXP','T','BAC','BA','CAT','CVX','CSCO','KO','XOM','GE','HPQ','HD','IBM','INTC','JNJ','JPM','MCD','MRK','MSFT','PFE','PG','TRV','VZ','WMT','DIS']
rows=[]
for t in tickers:
    cik=str(tick2cik[t]).zfill(10)
    r=requests.get(f'https://data.sec.gov/submissions/CIK{cik}.json', headers=H, timeout=30)
    assert r.status_code==200, (t, r.status_code)
    d=r.json()
    def collect(f):
        for form, acc, doc, date in zip(f['form'], f['accessionNumber'], f['primaryDocument'], f['filingDate']):
            if form=='10-K':
                rows.append({'ticker':t,'filingDate':date,'accession':acc,'primaryDocument':doc})
    collect(d['filings']['recent'])
    for f in d['filings'].get('files',[]):
        time.sleep(0.15)
        rr=requests.get('https://data.sec.gov/submissions/'+f['name'], headers=H, timeout=30)
        assert rr.status_code==200, (t, f['name'], rr.status_code)
        collect(rr.json())
    print(t, 'ok', sum(1 for x in rows if x['ticker']==t))
    time.sleep(0.2)
df=pd.DataFrame(rows)
df.to_csv('filings_10k.csv', index=False)
print('total 10-K', len(df), df.filingDate.min(), df.filingDate.max())
# rebalance mapping: for each year Y 2011..2026, latest 10-K filed <= June 30 Y
out=[]
for t in tickers:
    sub=df[df.ticker==t].sort_values('filingDate')
    for Y in range(2011,2027):
        cand=sub[sub.filingDate<=f'{Y}-06-30']
        if len(cand)==0: 
            out.append({'ticker':t,'rebalance_year':Y,'filingDate':None,'accession':None,'primaryDocument':None}); continue
        last=cand.iloc[-1]
        out.append({'ticker':t,'rebalance_year':Y,'filingDate':last.filingDate,'accession':last.accession,'primaryDocument':last.primaryDocument})
odf=pd.DataFrame(out)
odf.to_csv('rebalance_filings.csv', index=False)
print('rebalance rows', len(odf), 'missing', odf.accession.isna().sum())
print(odf[odf.accession.isna()].to_string())
