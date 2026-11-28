"""Resumable local Qdrant semantic pilot. Experimental: embeddings are not validated."""
import argparse,hashlib,json,os,time,urllib.error,urllib.request,uuid
from pathlib import Path
from hybrid_pilot import embed
COLLECTION='scripture_mvp_20261128'; MODEL='nomic-embed-text:latest'; PREFIX='search_document: '; MAX_CHARS=1500

def make_point(row,vector):
 return {'id':str(uuid.uuid5(uuid.NAMESPACE_URL,row['chunk_id'])),'vector':vector,'payload':{'chunk_id':row['chunk_id'],'document_id':row['document_id'],'title':row.get('title',''),'locator':row.get('locator',''),'source_url':row['source_url'],'source_version':row['source_version'],'byte_start':row['byte_start'],'byte_end':row['byte_end'],'embedding_text_truncated':len(row['text'])>MAX_CHARS}}

def validate_batch(rows,vectors):
 if len(rows)!=len(vectors) or any(len(v)!=768 for v in vectors):raise ValueError('embedding count or dimensions mismatch')

def validate_resume(state,info):
 if state["records"] and (info is None or info.get("points_count",0)<state["records"]):raise ValueError("collection missing or shorter than checkpoint")
 if not state["records"] and info and info.get("points_count",0):raise ValueError("existing collection has no matching checkpoint")

def request(method,path,data=None):
 raw=json.dumps(data,ensure_ascii=False).encode() if data is not None else None
 req=urllib.request.Request('http://127.0.0.1:6333'+path,data=raw,headers={'Content-Type':'application/json'},method=method)
 with urllib.request.urlopen(req,timeout=180) as r:return json.load(r)

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--checkpoint',required=True,type=Path);p.add_argument('--max-records',type=int,default=0);a=p.parse_args(); manifest=json.loads((a.source.parent/'export-manifest.json').read_text()); sha=manifest['input_sha256']; ck=a.checkpoint
 if ck.exists():
  state=json.loads(ck.read_text())
  if state['source_sha256']!=sha or state['model']!=MODEL:raise ValueError('checkpoint input or model differs')
 else:state={'source_sha256':sha,'model':MODEL,'collection':COLLECTION,'offset':0,'records':0,'text_truncations':0}
 try:
  info=request('GET','/collections/'+COLLECTION)['result']; size=info['config']['params']['vectors']['size']
  if size!=768:raise ValueError('existing collection dimensions differ')
  validate_resume(state,info)
 except urllib.error.HTTPError as e:
  if e.code!=404:raise
  validate_resume(state,None)
  request('PUT','/collections/'+COLLECTION,{'vectors':{'size':768,'distance':'Cosine','on_disk':True}})
 start=time.monotonic()
 with a.source.open('rb') as f:
  f.seek(state['offset'])
  while True:
   rows=[]
   target= min(64,a.max_records-state['records']) if a.max_records else 64
   while len(rows)<target:
    line=f.readline()
    if not line:break
    rows.append(json.loads(line))
   if not rows:break
   vectors=embed([PREFIX+r['text'][:MAX_CHARS] for r in rows],MODEL);validate_batch(rows,vectors)
   request('PUT','/collections/'+COLLECTION+'/points?wait=true',{'points':[make_point(r,v) for r,v in zip(rows,vectors)]})
   state['offset']=f.tell();state['records']+=len(rows);state['text_truncations']+=sum(len(r['text'])>MAX_CHARS for r in rows);state['updated_unix']=time.time()
   tmp=ck.with_suffix('.tmp');tmp.write_text(json.dumps(state,indent=2)+'\n');os.replace(tmp,ck)
   print(json.dumps({'records':state['records'],'seconds':round(time.monotonic()-start,1),'truncated':state['text_truncations']}),flush=True)
   if a.max_records and state['records']>=a.max_records:break
if __name__=='__main__':main()
