import unittest
from semantic_chunking import chunk_rows, make_group
class ChunkingTests(unittest.TestCase):
 def row(self,doc,start,end,text):return {'document_id':doc,'chunk_id':str(start),'source_version':'sha256:x','byte_start':start,'byte_end':end,'text':text}
 def test_group_preserves_all_source_spans(self):
  a=self.row("book",0,3,"one");b=self.row("book",5,8,"two");g=make_group([a,b]);self.assertEqual(g["text"],"one\n\ntwo");self.assertEqual([x["chunk_id"] for x in g["components"]],["0","5"]);self.assertEqual(g["components"][1]["byte_end"],8)
 def test_joins_adjacent_and_preserves_parts(self):
  a=self.row('book',0,3,'one');b=self.row('book',5,8,'two'); result=list(chunk_rows([a,b],100));self.assertEqual(len(result),1);self.assertEqual([r['chunk_id'] for r in result[0]],['0','5'])
 def test_never_crosses_document_or_large_gap(self):
  rows=[self.row('a',0,3,'one'),self.row('a',50,53,'two'),self.row('b',55,58,'end')];self.assertEqual(len(list(chunk_rows(rows,100))),3)
 def test_separates_known_root_and_commentary(self):
  a=self.row("book",0,3,"one");b=self.row("book",5,8,"two");a["content_role"]="root_verse";b["content_role"]="commentary_prose"
  self.assertEqual(len(list(chunk_rows([a,b],100))),2)
 def test_separates_known_chapters(self):
  a=self.row("book",0,3,"one");b=self.row("book",5,8,"two");a["hierarchy"]=[{"unit":"chapter","value":"1"}];b["hierarchy"]=[{"unit":"chapter","value":"2"}]
  self.assertEqual(len(list(chunk_rows([a,b],100))),2)
 def test_obeys_size_limit(self):
  rows=[self.row('a',0,3,'one'),self.row('a',5,8,'two')]; self.assertEqual(len(list(chunk_rows(rows,5))),2)
if __name__=='__main__':unittest.main()
