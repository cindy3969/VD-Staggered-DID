"""Download public PFW mirror files by release hash. No firm data is sent."""
from pathlib import Path
import hashlib,json,urllib.request,time,concurrent.futures as cf
o=Path(__file__).resolve().parent
cache=o/'pfw_raw'
cache.mkdir(exist_ok=True)
rev='08e7fdf7ec5fe0f21a022f3d83434f0f4a91092c'
base='https://huggingface.co'
repo='/datasets/trentmkelly/uspto-patent-data'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
if not (o/'manifest.json').exists():
 d=json.load(urllib.request.urlopen(base+'/api'+repo+'/tree/'+rev+'/data?limit=1000',timeout=50))
 assert len(d)==275
 (o/'manifest.json').write_text(json.dumps(d,indent=1))
files=json.loads((o/'manifest.json').read_text())
assert len(files)==275 and len(set(Path(f['path']).name for f in files))==275
def get(e):
 p=cache/Path(e['path']).name
 if p.exists() and sha(p)==e['lfs']['oid']:return True
 for attempt in range(5):
  try:
   with urllib.request.urlopen(base+repo+'/resolve/'+rev+'/'+e['path']+'?download=true',timeout=90) as f, p.with_suffix('.part').open('wb') as out:
    while buf:=f.read(1024*512):out.write(buf)
   assert sha(p.with_suffix('.part'))==e['lfs']['oid']
   p.with_suffix('.part').replace(p)
   return True
  except Exception as err:
   print(p.name,type(err).__name__,getattr(err,'code',''),flush=True)
   time.sleep(2**attempt)
 return False
print('shards',len(files),'bytes',sum(e['size'] for e in files),flush=True)
with cf.ThreadPoolExecutor(max_workers=6) as pool:
 for i,ok in enumerate(pool.map(get,files)):
  if not ok:raise RuntimeError(files[i]['path'])
  if i%10==0:print(i+1,flush=True)
print('verified',len(files),flush=True)
