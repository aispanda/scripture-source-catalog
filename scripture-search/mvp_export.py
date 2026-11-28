"""Prepare an experimental lexical corpus without changing source Markdown."""
import argparse, collections, hashlib, json
from pathlib import Path
import passage_parser
from tools.metadata_regions import classify_metadata, overlaps_metadata

def extract(raw,document_id,title,source_url):
 metadata=classify_metadata(raw)
 if metadata['status']=='incomplete_header':raise ValueError('incomplete metadata markers')
 if document_id.startswith('muktabodha-'):
  rows=passage_parser.parse_muktabodha(raw,document_id,title,source_url)
 else:
  fences=list(passage_parser.FENCE.finditer(raw))
  if not fences:raise ValueError('no supported text fence')
  rows=[]; source_digest=hashlib.sha256(raw).hexdigest()
  for fence in fences:
   segment=raw[fence.start():fence.end()]
   for row in passage_parser.parse(segment,document_id,title,source_url):
    row['byte_start']+=fence.start();row['byte_end']+=fence.start()
    row['chunk_id']=f"{document_id}:seq{len(rows)+1:06d}"
    row['locator']=f"source paragraph {len(rows)+1}" + (f"; source marker {row['source_marker']}" if row['source_marker'] else "")
    row['source_version']='sha256:'+source_digest
    row['passage_set_version']=hashlib.sha256((row['source_version'][7:]+':'+row['parser_id']+':'+row['parser_version']).encode()).hexdigest()
    rows.append(row)
 return [r for r in rows if not overlaps_metadata(r['byte_start'],r['byte_end'],metadata)]

PILOT_EXCLUDED_IDS = {"muktabodha-m00289", "muktabodha-m00570"}

def eligible(book):
 gh=book.get("github") or {}
 return bool(gh.get("path") and gh.get("url")) and not book.get("edition_hold") and book.get("edition_selection") != "supplementary" and book.get("catalogue_id") not in PILOT_EXCLUDED_IDS

def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);args=p.parse_args();root=args.repo; dest=args.out
 if dest.exists():raise FileExistsError('choose a fresh output directory')
 dest.mkdir(parents=True); index=json.loads((root/'scripture-search/book-index.json').read_text()); catalogue=json.loads((root/'source-plan.json').read_text()); titles={x['id']:x['title'] for x in catalogue['catalog_items']}; report=collections.Counter(); errors=[]; input_file=dest/'passages.jsonl'
 with input_file.open('x',encoding='utf-8') as f:
  for book in index['books']:
   gh=book.get('github') or {}; ident=book['catalogue_id']
   if not gh.get('path') or not gh.get('url'):report['no_github_source']+=1;continue
   if not eligible(book):report['held_supplementary_or_source_mismatch']+=1;continue
   try:
    source=(root/gh['path']).resolve()
    if not source.is_relative_to(root.resolve()):raise ValueError('source path outside repository')
    raw=source.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
    if digest!=gh.get('markdown_sha256'):raise ValueError('source hash mismatch')
    rows=extract(raw,ident,titles.get(ident) or ident,gh['url'])
    if not rows:raise ValueError('no indexable passages')
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
    report['files_indexed']+=1; report['passages']+=len(rows)
   except (OSError,ValueError,UnicodeError) as e:report['failed']+=1;errors.append({'id':ident,'reason':str(e)})
 manifest={'status':'experimental_not_boundary_validated','description':'Paragraph search; source metadata filtered only where recognisable. Edition selection is not established for every source.','counts':dict(report),'errors':errors,'input_sha256':hashlib.sha256(input_file.read_bytes()).hexdigest()};(dest/'export-manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n');print(json.dumps(manifest['counts']))
if __name__=='__main__':main()
