"""Experimental lexical and local Qdrant meaning search; index may be incomplete."""
import argparse,hashlib,json,sys,urllib.request,unicodedata
from pathlib import Path
from hybrid_pilot import embed,reciprocal_rank_fusion

def read_source_span(path,row):
 raw=path.read_bytes()
 if row["source_version"] != "sha256:"+hashlib.sha256(raw).hexdigest():raise ValueError("source hash mismatch")
 start,end=row["byte_start"],row["byte_end"]
 if not isinstance(start,int) or not isinstance(end,int) or start<0 or end<=start or end>len(raw):raise ValueError("invalid source offsets")
 return raw[start:end].decode("utf-8")

def read_grouped_spans(path,row):
 raw=path.read_bytes()
 if row['source_version'] != 'sha256:'+hashlib.sha256(raw).hexdigest():raise ValueError('source hash mismatch')
 result=[]
 for component in row['components']:
  start,end=component['byte_start'],component['byte_end']
  if not isinstance(start,int) or not isinstance(end,int) or start<0 or end<=start or end>len(raw):raise ValueError('invalid source offsets')
  result.append(raw[start:end].decode('utf-8'))
 return result

def qdrant_search(vector,collection,limit):
 payload=json.dumps({'query':vector,'limit':limit,'with_payload':True}).encode()
 req=urllib.request.Request(f'http://127.0.0.1:6333/collections/{collection}/points/query',payload,{'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=60) as response:return json.load(response)['result']['points']

def fuse_hybrid_results(lex,sem):
 li=[r['chunk_id'][0] for r in lex]; lexical=set(li); si=[]; semantic={}
 for hit in sem:
  row=hit['payload']; matches=[c['chunk_id'] for c in row.get('components',[]) if c['chunk_id'] in lexical]
  ident=min(matches,key=li.index) if matches else row['chunk_id']
  if ident not in semantic:si.append(ident);semantic[ident]=row
 scores=reciprocal_rank_fusion([li,si]); lexical_records={r['chunk_id'][0]:r for r in lex}
 return [{'chunk_id':i,'fusion_score':scores[i],'matched_by':(['keyword'] if i in lexical else [])+(['meaning'] if i in semantic else []),'keyword_record':lexical_records.get(i),'meaning_record':semantic.get(i)} for i in sorted(scores,key=scores.get,reverse=True)]

def main():
 p=argparse.ArgumentParser();p.add_argument('--legal-repo',type=Path,required=True);p.add_argument('--index',type=Path,required=True);p.add_argument('--collection',default='scripture_grouped_voyage_v1');p.add_argument('--model',default='hf.co/MongoDB/voyage-4-nano-GGUF:Q8_0');p.add_argument('--repo',type=Path,required=True);p.add_argument('query');p.add_argument('--limit',type=int,default=5);a=p.parse_args()
 sys.path.insert(0,str(a.legal_repo));import search_index
 q=embed(['Represent the query for retrieving supporting documents: '+unicodedata.normalize('NFC',a.query)],a.model)[0];sem=qdrant_search(q,a.collection,a.limit);book_index=json.loads((a.repo/'scripture-search/book-index.json').read_text()); paths={b['catalogue_id']:(b.get('github') or {}).get('path') for b in book_index['books']}
 for hit in sem:
  row=hit['payload']; rel=paths.get(row['document_id'])
  if not rel:raise ValueError('source path not recorded')
  path=(a.repo/rel).resolve()
  if not path.is_relative_to(a.repo.resolve()):raise ValueError('source path outside repository')
  row['text']='\n\n'.join(read_grouped_spans(path,row)) if 'components' in row else read_source_span(path,row)
 lex=search_index.search(search_index.open_index(a.index),a.query,limit=a.limit)
 result=fuse_hybrid_results(lex,sem)[:a.limit]
 print(json.dumps({'status':'experimental_vector_index_may_be_incomplete','results':result},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
