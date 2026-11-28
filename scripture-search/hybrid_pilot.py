"""Small local semantic + Tantivy experiment; not a full-corpus vector index."""
import argparse, hashlib, json, math, urllib.request
from pathlib import Path

def cosine(a,b):
 if len(a)!=len(b):raise ValueError('vector dimensions differ')
 norm=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
 return sum(x*y for x,y in zip(a,b))/norm if norm else 0.0

def reciprocal_rank_fusion(rankings,k=60):
 scores={}
 for ranking in rankings:
  for pos,ident in enumerate(ranking,1):scores[ident]=scores.get(ident,0)+1/(k+pos)
 return scores

def embed(texts,model):
 payload=json.dumps({'model':model,'input':texts,'truncate':True}).encode()
 req=urllib.request.Request('http://127.0.0.1:11434/api/embed',payload,{'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=180) as response:return json.load(response)['embeddings']

def build(source,dest,model,limit):
 if dest.exists():raise FileExistsError('choose fresh output')
 rows=[]
 with source.open(encoding='utf8') as f:
  for line in f:
   row=json.loads(line)
   if len(row['text'])<80:continue
   rows.append({k:row.get(k) for k in ('chunk_id','document_id','title','locator','source_url','source_version','byte_start','byte_end','text')})
   if len(rows)>=limit:break
 vectors=embed(['search_document: '+r['text'][:1500] for r in rows],model)
 if len(vectors)!=len(rows):raise ValueError('embedding count mismatch')
 digest=hashlib.sha256()
 with source.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):digest.update(block)
 dest.write_text(json.dumps({'status':'experimental_sample_not_full_corpus','model':model,'source_sha256':digest.hexdigest(),'rows':[dict(r,vector=v) for r,v in zip(rows,vectors)]},ensure_ascii=False))
 print(json.dumps({'sample_passages':len(rows),'embedding_model':model}))

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('--model',default='nomic-embed-text:latest');p.add_argument('--limit',type=int,default=100);a=p.parse_args();build(a.source,a.output,a.model,a.limit)
if __name__=='__main__':main()
