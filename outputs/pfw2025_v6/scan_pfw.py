from pathlib import Path
import sys,json,hashlib,re,csv,time
from collections import defaultdict,Counter
from functools import lru_cache
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o/'deps'))
import pyarrow.parquet as pq
data=o.parent/'claude_replication_reference/data'
def read(f):
 with open(f,encoding='utf-8-sig',newline='') as r:yield from csv.DictReader(r)
@lru_cache(maxsize=300000)
def key(s):
 words=re.findall('[a-z0-9]+',s.lower().replace('&',' and '))
 while words and words[-1] in 'inc incorporated corp corporation co company llc ltd limited lp llp plc holdings holding'.split():words.pop()
 return ' '.join(words)
names=defaultdict(set)
for row in read(data/'through2025_roster.csv'):
 k=key(row['organization_name'])
 if k:names[k].add(row['full_firm_id'])
for row in read(data/'through2025_name_links.csv'):
 k=key(row['label'])
 if k:names[k].add(row['full_firm_id'])
existing={r['application_id'] for r in read(data/'application_level_list_through2024_used.csv')}
manifest=json.loads((o/'manifest.json').read_text())
assert len(manifest)==275
freq=Counter()
fields=['filingDate','earliestPublicationNumber','earliestPublicationDate','grantDate','patentNumber','firstApplicantName','applicationTypeLabelName']
cols=['applicationNumberText','lastIngestionDateTime']+['applicationMetaData.'+k for k in fields]+['applicationMetaData.applicantBag.list.element.applicantNameText']
with open(o/'pfw_hits.csv','w',newline='',encoding='utf-8') as out:
 w=csv.writer(out)
 w.writerow(['application_id','fd','a1','pd','gd','patent','owners','labels','ingested','source_shard'])
 for i,e in enumerate(manifest):
  f=o/'pfw_raw'/Path(e['path']).name
  for _ in range(300):
   if f.exists():break
   time.sleep(2)
  with f.open('rb') as inp:assert hashlib.file_digest(inp,'sha256').hexdigest()==e['lfs']['oid']
  pf=pq.ParquetFile(f)
  for batch in pf.iter_batches(batch_size=6000,columns=cols):
   if not i:assert 'applicantBag' in str(batch.schema)
   freq['rows']+=len(batch)
   for row in batch.to_pylist():
    m=row['applicationMetaData'] or {}
    aid=row['applicationNumberText']
    if m.get('applicationTypeLabelName')!='Utility':continue
    fd=m.get('filingDate') or ''
    if not '2010-01-01'<=fd<='2025-12-31':continue
    gd=m.get('grantDate') or ''
    pd=m.get('earliestPublicationDate') or ''
    pat=m.get('patentNumber') or ''
    pub=m.get('earliestPublicationNumber') or ''
    if not (gd and pat and fd<=gd<='2025-12-31'):gd=pat=''
    if not (pd and re.fullmatch(r'US\d+A1',pub) and fd<=pd<='2025-12-31'):pd=pub=''
    if not (gd or pd):continue
    freq['public']+=1
    freq['grant_'+gd[:4]]+=1
    freq['A1_'+pd[:4]]+=1
    labels={m.get('firstApplicantName') or ''}|{r.get('applicantNameText') or '' for r in m.get('applicantBag') or []}
    hits={n for n in labels if key(n) in names}
    if aid not in existing and not hits:continue
    matches=set().union(*(names[key(n)] for n in hits))
    w.writerow([aid,fd,pub,pd,gd,pat,'|'.join(sorted(matches)),'|'.join(sorted(hits)),row.get('lastIngestionDateTime',''),f.name])
    freq['hits']+=1
  if i%20==0:print(i+1,freq['rows'],freq['hits'],flush=True)
print(freq,flush=True)
(o/'scan_counts.json').write_text(json.dumps(dict(freq),indent=2))

