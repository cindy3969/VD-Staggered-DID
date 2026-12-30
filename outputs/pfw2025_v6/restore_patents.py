"""Rebuild the analysis patent inputs from the branch's firm-ID extract."""
from pathlib import Path
import pandas as pd,numpy as np
o=Path(__file__).resolve().parent
q=pd.read_csv(o/'patent_links_2025.csv.gz',dtype={'application_id':str},keep_default_na=False)
assert q.application_id.is_unique and len(q)==56839
for col in ['filing_date','grant_date','publication_date']:
 assert q[col].max()<='2025-12-31'
q['filing_year']=q.filing_date.str[:4].astype(int)
q['grant_year']=pd.to_numeric(q.grant_date.str[:4],errors='coerce').astype('Int64')
q['granted']=q.grant_year.notna().astype(int)
assert q.granted.sum()==40939 and (q.granted.eq(1)|q.publication_date.ne('')).all()
def build(q,path):
 q=q.copy()
 lags=q.grant_year-q.filing_year
 assert lags.min()>=0
 for name,mask in [('weight',q.filing_year.between(2014,2019)&q.grant_year.le(2019)),('weight_mature',q.filing_year.between(2010,2017))]:
  lag=lags[mask].dropna()
  cdf={y:float(lag.le(2025-y).mean()) for y in range(2010,2026)}
  q[name]=1/q.filing_year.map(cdf)
 q[['application_id','full_firm_id','filing_date','filing_year','publication_date','grant_date','grant_year','granted','source','weight','weight_mature','pfw_filing_year']].to_csv(o/path,index=False)
build(q,'patents_2025.csv')
build(q.assign(filing_year=q.pfw_filing_year),'dates_2025.csv')
build(q[q.archived_alias.eq(0)],'strict_2025.csv')

