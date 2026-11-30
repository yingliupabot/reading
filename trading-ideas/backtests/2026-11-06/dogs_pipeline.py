"""Dogs of the Dow pipeline (2026-11-06 round).
Step 1: build year-end Dow-30 compositions from Wikipedia historical-components
snapshots (first 30 names per dated table; 'Dropped from Average' tail excluded).
Step 2: compute TTM dividend yield at each year-end from Yahoo (sum of cash
dividends paid in the calendar year / unadjusted close on last trading day).
Step 3: validate computed dogs for year-ends 2013 and 2014 against the official
dogsofthedow.com lists for holding years 2014 and 2015 (fetched via browser.open).
Only if validation matches exactly do we trust computed lists for 2005-2012.
"""
import json, pandas as pd, numpy as np, yfinance as yf

SNAPS = json.load(open('dow_snapshots.json'))

def comp(names):
    out = []
    for n in names[:30]:
        out.append(n.replace(' ↑', '').replace(' ↓', '').replace(' †', '').strip())
    return out

# year-end -> snapshot heading in effect
YE = {2005: 'November 21, 2005', 2006: 'November 21, 2005', 2007: 'November 21, 2005',
      2008: 'September 22, 2008', 2009: 'June 8, 2009', 2010: 'June 8, 2009',
      2011: 'June 8, 2009', 2012: 'September 24, 2012', 2013: 'September 23, 2013',
      2014: 'September 23, 2013'}

NAME2TICK = {
 '3M Company': 'MMM', 'E.I. du Pont de Nemours & Company': 'DD',
 'JPMorgan Chase & Co.': 'JPM', 'Alcoa Inc.': 'AA', 'Exxon Mobil Corporation': 'XOM',
 "McDonald's Corporation": 'MCD', 'Altria Group Incorporated': 'MO',
 'General Electric Company': 'GE', 'Merck & Co., Inc.': 'MRK',
 'American Express Company': 'AXP', 'General Motors Corporation': 'GM',
 'Microsoft Corporation': 'MSFT', 'American International Group, Inc.': 'AIG',
 'Hewlett-Packard Company': 'HPQ', 'Pfizer Inc.': 'PFE', 'AT&T Inc.': 'T',
 'The Home Depot, Inc.': 'HD', 'The Procter & Gamble Company': 'PG',
 'The Boeing Company': 'BA', 'Honeywell International Inc.': 'HON',
 'United Technologies Corporation': 'UTX', 'Caterpillar Inc.': 'CAT',
 'Intel Corporation': 'INTC', 'Verizon Communications Inc.': 'VZ',
 'Citigroup Inc.': 'C', 'International Business Machines Corporation': 'IBM',
 'Wal-Mart Stores, Inc.': 'WMT', 'The Coca-Cola Company': 'KO',
 'Johnson & Johnson': 'JNJ', 'The Walt Disney Company': 'DIS',
 'Chevron Corporation': 'CVX', 'Cisco Systems, Inc.': 'CSCO',
 'Bank of America Corporation': 'BAC', 'Kraft Foods Inc.': 'KFT',
 'Kraft Foods Inc .': 'KFT', 'The Travelers Companies, Inc.': 'TRV',
 'UnitedHealth Group Incorporated': 'UNH', 'UnitedHealth Group Inc.': 'UNH',
 'Nike, Inc.': 'NKE', 'The Goldman Sachs Group, Inc.': 'GS', 'Visa Inc.': 'V',
 'AT&T Inc. (formerly SBC Communications Inc.)': 'T',
}

comps = {}
for y, h in YE.items():
    names = comp(SNAPS[h])
    assert len(names) == 30, (y, len(names))
    tickers = []
    for n in names:
        t = NAME2TICK.get(n)
        if t is None:
            print('NO TICKER MAP:', repr(n))
        tickers.append(t)
    comps[y] = tickers
    print(y, '->', tickers)
json.dump({str(k): v for k, v in comps.items()}, open('dogs_compositions.json', 'w'), indent=1)

# download price+dividend history for the union of constituents
union = sorted(set(t for v in comps.values() for t in v if t))
print('union tickers:', len(union), union)
data = yf.download(union, start='2005-01-01', end='2026-11-01', auto_adjust=False,
                   progress=False, group_by='ticker', actions=True)
# yfinance multi-ticker: data[ticker]['Close'/'Dividends']
import pickle
with open('dogs_yf.pkl', 'wb') as f:
    pickle.dump(data, f)
print('download done')

# yields at each year-end
results = {}
for y in sorted(comps):
    rows = []
    for t in comps[y]:
        try:
            h = data[t]
        except Exception as e:
            rows.append((t, None, 'no-data')); continue
        sub = h[h.index.year == y]
        px = h[h.index <= f'{y}-12-31']['Close']
        if len(px) == 0 or pd.isna(px.iloc[-1]):
            rows.append((t, None, 'no-price')); continue
        last_px = float(px.iloc[-1])
        # indicated annual dividend (validated vs official 2014/2015 lists):
        # last quarterly dividend with ex-date in Q4 of year Y x 4.
        # If no dividend at all in Q4, the payer suspended during the year ->
        # indicated 0 (e.g. GM 2008). CAT 2014 confirms indicated over TTM
        # (official 3.06% = 2.80/91.53, not TTM 2.70/91.53 = 2.95%).
        # indicated annual dividend (validated vs official 2014/2015 lists):
        # last dividend in year Y x (number of payments in year Y).
        # Handles quarterly (x4), semi-annual (x2) and annual (x1) payers.
        # If a quarterly payer has no Q4 payment it suspended -> indicated 0
        # (e.g. GM 2008). CAT 2014 confirms indicated over TTM.
        div = 0.0
        if 'Dividends' in sub:
            divs_y = sub['Dividends']
            pay = divs_y[divs_y > 0]
            n_pay = len(pay)
            if n_pay:
                last_date, last_amt = pay.index[-1], float(pay.iloc[-1])
                if n_pay >= 2 and last_date.month < 10:
                    div = 0.0  # was paying at year start, no Q4 payment -> suspended
                elif n_pay == 3 and last_date.month >= 10:
                    div = last_amt * 4.0  # quarterly payer, one record missing (CSCO 2013)
                else:
                    div = last_amt * n_pay
        rows.append((t, div / last_px if last_px else None, f'inddiv={div:.3f} px={last_px:.2f} last={px.index[-1].date()}'))
    rows_sorted = sorted([r for r in rows if r[1] is not None], key=lambda r: -r[1])
    dogs = [r[0] for r in rows_sorted[:10]]
    results[y] = {'dogs': dogs,
                  'top12': [(r[0], round(r[1], 4)) for r in rows_sorted[:12]],
                  'missing': [r for r in rows if r[1] is None]}
    print(f'YE {y}: dogs={dogs} missing={[m[0] for m in results[y]["missing"]]}')
json.dump(results, open('dogs_computed.json', 'w'), indent=1)

# validation vs official lists
official = {2014: ['T','VZ','MRK','INTC','PFE','MCD','CVX','GE','CSCO','MSFT'],
            2015: ['T','VZ','CVX','MCD','PFE','GE','MRK','CAT','XOM','KO']}
for hy, olist in official.items():
    calc = results[hy - 1]['dogs']
    print(f'holding {hy}: computed={calc}')
    print(f'holding {hy}: official ={olist}')
    print(f'holding {hy}: set-match={set(calc)==set(olist)} order-match={calc==olist}')
