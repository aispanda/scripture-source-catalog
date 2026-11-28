import unittest
import tempfile
from pathlib import Path
from hybrid_query import read_source_span, read_grouped_spans, fuse_hybrid_results
from hybrid_pilot import cosine, reciprocal_rank_fusion
class HybridTests(unittest.TestCase):
 def test_cosine(self):
  self.assertAlmostEqual(cosine([1,0],[1,0]),1)
  self.assertEqual(cosine([1,0],[0,1]),0)
 def test_fusion_rewards_hits_in_both_lists(self):
  scores=reciprocal_rank_fusion([['a','b'],['b','c']])
  self.assertGreater(scores['b'],scores['a'])
 def test_source_span_checks_hash_and_offsets(self):
  import hashlib
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/"book.md";path.write_bytes(b"hello world")
   row={"source_version":"sha256:"+hashlib.sha256(b"hello world").hexdigest(),"byte_start":6,"byte_end":11}
   self.assertEqual(read_source_span(path,row),"world")
   row["source_version"]="sha256:wrong"
   with self.assertRaises(ValueError):read_source_span(path,row)
 def test_grouped_spans_resolve_original_bytes(self):
  import hashlib
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/"book.md";path.write_bytes(b"hello world")
   row={"source_version":"sha256:"+hashlib.sha256(b"hello world").hexdigest(),"components":[{"byte_start":0,"byte_end":5},{"byte_start":6,"byte_end":11}]}
   self.assertEqual(read_grouped_spans(path,row),["hello","world"])
 def test_fuses_group_with_its_keyword_passage(self):
  lex=[{'chunk_id':['p1']}]
  sem=[{'payload':{'chunk_id':'group','components':[{'chunk_id':'p1'}]}}]
  result=fuse_hybrid_results(lex,sem)
  self.assertEqual(len(result),1)
  self.assertEqual(result[0]['matched_by'],['keyword','meaning'])
 def test_wrong_vector_dimension_rejected(self):
  with self.assertRaises(ValueError):cosine([1],[1,2])
if __name__=='__main__':unittest.main()
