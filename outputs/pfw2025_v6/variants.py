from pathlib import Path
import pandas as pd,numpy as np
o=Path(__file__).resolve().parent
x=pd.read_stata(o.parent/'psm_final_2820_package/V7_results/V7_matched_analysis.dta',convert_categoricals=False)
x[['firm_id','control_no']].rename(columns={'firm_id':'no'}).to_stata(o/'old_pairs.dta',version=118,write_index=False)
q=pd.read_csv(o/'patents_2025.csv',low_memory=False)
y=q.copy()
y['filing_year']=y.pfw_filing_year
assert (y.grant_year.isna()|y.grant_year.ge(y.filing_year)).all()
w=pd.read_csv(o/'weights.csv').set_index('filing_year')
for k in ['weight','weight_mature']:y[k]=y.filing_year.map(w[k])
y.to_csv(o/'dates_2025.csv',index=False)
ev=pd.read_csv(o/'merged_evidence.csv',usecols=['application_id','decision'])
q[~q.application_id.isin(ev.loc[ev.decision.eq('archived_alias'),'application_id'])].to_csv(o/'strict_2025.csv',index=False)
print('eligible',len(q),'granted',q.granted.sum(),'granted in 2025',q.grant_year.eq(2025).sum(),'year disagreements',(q.filing_year!=q.pfw_filing_year).sum())

