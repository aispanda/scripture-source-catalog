"""Create traceable smaller spans for oversized semantic groups."""
import hashlib,json
from pathlib import Path

def split_span(raw,start,end,max_bytes=6000):
 if start<0 or end>len(raw) or start>=end or max_bytes<4:raise ValueError('invalid span')
 raw[start:end].decode('utf8')
 result=[];pos=start
 while pos<end:
  stop=min(end,pos+max_bytes)
  while stop<end and raw[stop]&0xc0==0x80:stop-=1
  if stop<end:
   space=raw.rfind(b' ',pos,stop)
   newline=raw.rfind(b'\n',pos,stop)
   boundary=max(space,newline)
   if boundary>pos+max_bytes//2:stop=boundary+1
  result.append((pos,stop));pos=stop
 return result

def generate(groups,exceptions,book_index,repo,out):
 ids={json.loads(line)['chunk_id'] for line in exceptions.open()}
 books=json.loads(book_index.read_text())['books'];paths={x['catalogue_id']:(x.get('github') or {}).get('path') for x in books}
 seen=set();count=0
 with groups.open(encoding='utf8') as f,out.open('x',encoding='utf8') as dest:
  for line in f:
   group=json.loads(line)
   if group['chunk_id'] not in ids:continue
   seen.add(group['chunk_id']);rel=paths.get(group['document_id'])
   if not rel:raise ValueError('missing source path')
   path=(repo/rel).resolve()
   if not path.is_relative_to(repo.resolve()):raise ValueError('invalid source path')
   raw=path.read_bytes()
   if 'sha256:'+hashlib.sha256(raw).hexdigest()!=group['source_version']:raise ValueError('source changed')
   for c in group['components']:
    for start,end in split_span(raw,c['byte_start'],c['byte_end']):
     row={k:group[k] for k in ('document_id','source_version','source_url')}
     row['chunk_id']=group['chunk_id']+f':{start}-{end}'
     row['text']=raw[start:end].decode('utf8')
     row['components']=[{'chunk_id':c['chunk_id'],'byte_start':start,'byte_end':end}]
     dest.write(json.dumps(row,ensure_ascii=False)+'\n');count+=1
 if seen!=ids:raise ValueError('not all oversized groups found')
 return {'groups':len(seen),'parts':count}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('groups',type=Path);p.add_argument('exceptions',type=Path);p.add_argument('book_index',type=Path);p.add_argument('repo',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 print(json.dumps(generate(a.groups,a.exceptions,a.book_index,a.repo,a.output)))
