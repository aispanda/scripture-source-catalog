"""Experimental adjacent passage groups, preserving every original component."""
def chunk_rows(rows,max_chars=1000,max_gap=4):
 group=[];size=0
 for row in rows:
  if group:
   prev=group[-1];gap=row['byte_start']-prev['byte_end']
   if row['document_id']!=prev['document_id'] or row['source_version']!=prev['source_version'] or gap<0 or gap>max_gap or row.get('content_role')!=prev.get('content_role') or row.get('hierarchy')!=prev.get('hierarchy') or size+1+len(row['text'])>max_chars:
    yield group;group=[];size=0
  group.append(row);size+=len(row['text'])+(1 if len(group)>1 else 0)
 if group:yield group

def make_group(rows):
 import hashlib
 if not rows:raise ValueError('empty group')
 first=rows[0]; ids=[r['chunk_id'] for r in rows]; fingerprint=hashlib.sha256(('\0'.join(ids)).encode()).hexdigest()[:20]
 return {'chunk_id':first['document_id']+':group:'+fingerprint,'document_id':first['document_id'],'title':first.get('title',''),'source_url':first.get('source_url',''),'source_version':first['source_version'],'text':'\n\n'.join(r['text'] for r in rows),'components':[{'chunk_id':r['chunk_id'],'byte_start':r['byte_start'],'byte_end':r['byte_end']} for r in rows], 'content_role':first.get('content_role','unclassified')}
