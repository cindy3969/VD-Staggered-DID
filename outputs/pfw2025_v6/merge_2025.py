"""Reconcile local screened PatentsView links with the public PFW mirror.
Run after scan_pfw.py. Only the minimal replication tables are meant for GitHub.
"""
from pathlib import Path
import pandas as pd,numpy as np, re,hashlib,json
o=Path(__file__).resolve().parent
p=o.parent
def read(f):return pd.read_csv(f,dtype=str,keep_default_na=False,encoding='utf-8-sig')
def norm(s):
 w=re.findall('[a-z0-9]+',s.lower().replace('&',' and '))
 while w and w[-1] in 'inc incorporated corp corporation co company llc ltd limited lp llp plc holdings holding'.split():w.pop()
 return ' '.join(w)
src=p/'claude_replication_reference/data'
hist=src/'application_level_list_through2024_used.csv'
assert hashlib.sha256(hist.read_bytes()).hexdigest()=='908d64a4b4018564c41341a94e7f0dad9579f7c02180e3593c555c11a6ebe529'
original=read(hist)
ro=read(src/'through2025_roster.csv').set_index('full_firm_id')
d=p/'patent_owner_review_44190'
dec=read(d/'review_all_44190.csv')
a=read(d/'application_level_through2025_owner_screened.csv')
u=read(o/'pfw_hits.csv')
assert len(u)==30381 and u.application_id.is_unique and a.application_id.is_unique
assert u.pd.le('2025-12-31').all() and u.gd.le('2025-12-31').all()
assert set(a.application_id)==set(dec.loc[dec.decision.ne('exclude_distinct_owner'),'application_id'])
a=a[a.filing_year.le('2024')].copy()
assert len(a)==39512
for col in ['full_firm_id','filing_date','ultimately_granted']:
 assert a.application_id.map(original.set_index('application_id')[col]).eq(a[col]).all()
blocked={(r.full_firm_id,norm(n)) for r in dec[dec.decision.eq('exclude_distinct_owner')].itertuples() for n in r.label.split('|')}
vetted={(r.full_firm_id,norm(n)) for r in dec[dec.decision.eq('retain_name_supported')&dec.period.eq('historical')].itertuples() for n in r.label.split('|')}
archive=set()
for r in read(src/'through2025_name_links.csv').itertuples():
 archive.add((r.full_firm_id,norm(r.label)))
 if r.basis=='verified legal alias':vetted.add((r.full_firm_id,norm(r.label)))
def classify(r):
 if not r.owners or '|' in r.owners:return 'ambiguous'
 if r.fd[:4]<ro.loc[r.owners,'founding_year']:return 'before_founding'
 labels={norm(n) for n in r.labels.split('|')}
 if any((r.owners,n) in blocked for n in labels):return 'prior_rejection'
 if any((r.owners,n) in vetted for n in labels):return 'supported'
 k=norm(ro.loc[r.owners,'organization_name'])
 if k in labels and len(k.replace(' ',''))>=8:return 'unique_long_name'
 if any((r.owners,n) in archive for n in labels):return 'archived_alias'
 return 'unverified_short_or_alias'
n=u[~u.application_id.isin(original.application_id)].copy()
n['decision']=[classify(r) for r in n.itertuples()]
n.to_csv(o/'candidate_decisions.csv',index=False,encoding='utf-8-sig')
print(pd.crosstab(n.fd.str[:4],n.decision).to_string())
n=n[n.decision.isin(['supported','unique_long_name','archived_alias'])].copy()
h=read(p/'historical_35555_replication_20261109/historical_35555_recollected.csv').set_index('application_id')
h.index=h.index.str.lstrip('0')
assert h.index.is_unique
a['original_grant_flag']=a.ultimately_granted.astype(int)
a['original_filing_date']=a.filing_date
a['old_grant_date']=a.application_id.map(h.patent_date).fillna('')
a['old_grant_date']=[min([v for v in [r.old_grant_date,r.first_grant_date] if v] or ['']) for r in a.itertuples()]
assert a.loc[a.original_grant_flag.eq(1),'old_grant_date'].ne('').all()
print('flag repairs',sum(a.original_grant_flag.eq(0)&a.old_grant_date.ne('')))
a['decision']=a.application_id.map(dec.set_index('application_id').decision)
a=a.drop(columns='source_shard').merge(u,how='left',on='application_id',validate='1:1').fillna('')
a['source']=np.where(a.fd.eq(''),'prior_only','prior_plus_PFW')
a['old_publication_date']=a.first_A1_publication_date
a['old_patents']=a.grant_patent_ids
a['old_publications']=a.A1_publication_ids
n['full_firm_id']=n.owners
n['source']='PFW_added'
n['filing_date']=n.fd
cols=['application_id','full_firm_id','filing_date','source','decision','a1','pd','gd','patent','fd','owners','labels','source_shard','ingested','old_grant_date','old_publication_date','old_patents','old_publications','original_grant_flag','original_filing_date']
q=pd.concat([a[cols],n.reindex(columns=cols)],ignore_index=True).fillna('')
q['organization_name']=q.full_firm_id.map(ro.organization_name)
q['filing_year']=q.filing_date.str[:4].astype(int)
q['grant_date']=[min([v for v in [r.old_grant_date,r.gd] if v] or ['']) for r in q.itertuples()]
q['publication_date']=[min([v for v in [r.old_publication_date,r.pd] if v] or ['']) for r in q.itertuples()]
q['granted']=q.grant_date.ne('').astype(int)
q['grant_year']=pd.to_numeric(q.grant_date.str[:4],errors='coerce').astype('Int64')
q['date_diff']=(q.fd.ne('')&q.fd.ne(q.filing_date)).astype(int)
q['owner_diff']=(q.owners.ne('')&q.owners.ne(q.full_firm_id)).astype(int)
q['lag']=q.grant_year-q.filing_year
assert q.application_id.is_unique and q.organization_name.notna().all()
assert q.grant_date.max()<='2025-12-31' and q.publication_date.max()<='2025-12-31'
assert (q.granted.eq(1)|q.publication_date.ne('')).all()
assert q.lag.min()>=0
q['grant_new']=((q.source=='prior_plus_PFW')&q.old_grant_date.eq('')&q.granted.eq(1)).astype(int)
q['pfw_filing_year']=pd.to_numeric(q.fd.str[:4],errors='coerce').fillna(q.filing_year).astype(int)
q=q.sort_values(['full_firm_id','filing_date','application_id'])
print('all',q.shape,'old upgrades',q.grant_new.sum(),'new',n.shape,'date_diff',q.date_diff.sum(),'owner_diff',q.owner_diff.sum())
q.to_csv(o/'merged_evidence.csv',index=False,encoding='utf-8-sig')
q[q.date_diff.eq(1)|q.owner_diff.eq(1)].to_csv(o/'disagreements.csv',index=False,encoding='utf-8-sig')
q=q[q.filing_year.ge(2010)].copy()
# Only counted grants enter the lag distributions. Fang-style six-year historical block,
# ending six years before the end of observation, and a long-follow-up sensitivity.
base=q[q.granted.eq(1)]
block=base[base.filing_year.between(2014,2019)&base.grant_year.le(2019)]
mature=base[base.filing_year.between(2010,2017)]
print('lag populations',len(block),len(mature))
years=pd.DataFrame({'filing_year':np.arange(2010,2026)})
years['years_remaining']=2025-years.filing_year
for tag,df in [('',block),('_mature',mature)]:
 cdf=years.years_remaining.map(lambda j:df.lag.le(j).mean())
 years['cdf'+tag]=cdf
 years['weight'+tag]=1/cdf
pd.concat([s.lag.value_counts().sort_index().rename(t) for t,s in [('block',block),('mature',mature)]],axis=1).fillna(0).to_csv(o/'lag_distribution.csv')
years=years.merge(q.groupby('filing_year').agg(applications=('application_id','size'),grants=('granted','sum'),prior_upgrades=('grant_new','sum'),added=('source',lambda s:s.eq('PFW_added').sum()),new_grants=('grant_year',lambda s:s.eq(2025).sum())),on='filing_year')
years.to_csv(o/'weights.csv',index=False)
print(years.tail(7).to_string(index=False))
q=q.merge(years[['filing_year','weight','weight_mature']],on='filing_year',validate='m:1')
# 2025 applications remain in the inventory. They cannot enter t+1:t+3 for t<=2021.
q[['application_id','full_firm_id','filing_date','filing_year','publication_date','grant_date','grant_year','granted','source','weight','weight_mature','pfw_filing_year']].to_csv(o/'patents_2025.csv',index=False)
q[['application_id','full_firm_id','filing_date','publication_date','grant_date','source','pfw_filing_year']].to_csv(o/'public_patents.csv',index=False)
r=pd.read_stata(p/'table3_rematch_through2022/inputs.dta',convert_categoricals=False)
assert len(r)==7316 and r.no.is_unique and r.full_firm_id.is_unique
cc=r[['no','full_firm_id','late','funding','rounds','VD_Backing','VDYear','Founding_Year','Region2','Industry2','ln_Total_Funding_Amount_FirstVD','NumberOfFunding_Rounds_FirstVD','TimeToFirst_VC']].copy()
cc.columns=['no','full_firm_id','late','funding','rounds','checkvd','checkyear','checkfound','checkreg','checkind','checkln','checkrounds','checkvc']
cc.to_stata(o/'covariates.dta',write_index=False,version=118)
cc.to_csv(o/'covariates_local.csv',index=False)

