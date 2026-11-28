"""Build a resumable experimental grouped Voyage index in a separate Qdrant collection."""
import argparse, hashlib, json, os, time, unicodedata, urllib.error, urllib.request, uuid
from pathlib import Path
from semantic_index import request
MODEL='hf.co/MongoDB/voyage-4-nano-GGUF:Q8_0'
COLLECTION='scripture_grouped_voyage_v1'
DIMS=2048

def prepare_text(text):
 return 'Represent the document for retrieval: '+unicodedata.normalize('NFC',text)

def partition_rows(rows):
 return ([r for r in rows if len(r['text'])<=12000], [r for r in rows if len(r['text'])>12000])

def prepare_point(row,vector):
 return {'id':str(uuid.uuid5(uuid.NAMESPACE_URL,row['chunk_id'])),'vector':vector,'payload':{k:row[k] for k in ('chunk_id','document_id','source_version','source_url','components')}}

def validate_resume(state,sha,count):
 if state['source_sha256']!=sha: raise ValueError('source changed')
 if count<state.get('base_points',0)+state['records']: raise ValueError('collection shorter than checkpoint')

def embed(texts):
 payload=json.dumps({'model':MODEL,'input':texts,'truncate':False}).encode()
 req=urllib.request.Request('http://127.0.0.1:11434/api/embed',payload,{'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=300) as response: vectors=json.load(response)['embeddings']
 if len(vectors)!=len(texts) or any(len(v)!=DIMS for v in vectors): raise ValueError('incorrect embedding dimensions')
 return vectors

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('checkpoint',type=Path);p.add_argument('--limit',type=int,default=0);p.add_argument('--append',action='store_true');a=p.parse_args()
 digest=hashlib.sha256()
 with a.source.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):digest.update(block)
 sha=digest.hexdigest()
 state=json.loads(a.checkpoint.read_text()) if a.checkpoint.exists() else {'source_sha256':sha,'model':MODEL,'dimensions':DIMS,'collection':COLLECTION,'offset':0,'records':0}
 if state['model']!=MODEL or state['dimensions']!=DIMS or state['collection']!=COLLECTION:raise ValueError('checkpoint configuration changed')
 try:info=request('GET','/collections/'+COLLECTION)['result']
 except urllib.error.HTTPError as e:
  if e.code!=404:raise
  if state['records']:raise ValueError('checkpoint exists but collection missing')
  request('PUT','/collections/'+COLLECTION,{'vectors':{'size':DIMS,'distance':'Cosine','on_disk':True}});info={'points_count':0,'config':{'params':{'vectors':{'size':DIMS}}}}
 if info['config']['params']['vectors']['size']!=DIMS:raise ValueError('collection dimension mismatch')
 if a.append and not a.checkpoint.exists():state['base_points']=info['points_count']
 if not a.append and state.get('base_points',0):raise ValueError('append checkpoint requires --append')
 validate_resume(state,sha,info['points_count'])
 if not state['records'] and info['points_count'] and not a.append:raise ValueError('existing collection without checkpoint')
 with a.source.open('rb') as f:
  f.seek(state['offset'])
  while not a.limit or state['records']<a.limit:
   rows=[]
   for _ in range(min(32,a.limit-state['records']) if a.limit else 32):
    line=f.readline()
    if not line:break
    rows.append(json.loads(line))
   if not rows:break
   accepted,oversized=partition_rows(rows)
   if accepted:
    vectors=embed([prepare_text(r['text']) for r in accepted])
    request('PUT','/collections/'+COLLECTION+'/points?wait=true',{'points':[prepare_point(r,v) for r,v in zip(accepted,vectors)]})
   if oversized:
    with a.checkpoint.with_name('grouped-voyage-oversized.jsonl').open('a') as exceptions:
     for r in oversized:exceptions.write(json.dumps({'chunk_id':r['chunk_id'],'document_id':r['document_id'],'characters':len(r['text'])})+'\n')
   state.update(offset=f.tell(),records=state['records']+len(accepted),oversized=state.get('oversized',0)+len(oversized),updated_unix=time.time())
   tmp=a.checkpoint.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2)+'\n');os.replace(tmp,a.checkpoint)
   print(json.dumps({'records':state['records']}),flush=True)
if __name__=='__main__':main()
