import unittest
from semantic_index import make_point,validate_batch,validate_resume
class SemanticIndexTests(unittest.TestCase):
 def test_point_keeps_source_and_truncation(self):
  row={'chunk_id':'a','document_id':'book','source_version':'sha256:abc','source_url':'https://example.org','byte_start':1,'byte_end':5,'text':'x'*2000}
  p=make_point(row,[.1,.2]); self.assertEqual(p['payload']['byte_start'],1);self.assertTrue(p['payload']['embedding_text_truncated']); self.assertEqual(p['payload']['chunk_id'],'a')
 def test_resume_rejects_missing_or_wrong_collection(self):
  with self.assertRaises(ValueError):validate_resume({"records":10},None)
  with self.assertRaises(ValueError):validate_resume({"records":10},{"points_count":2})
  validate_resume({"records":10},{"points_count":10})
 def test_bad_batch_rejected(self):
  with self.assertRaises(ValueError):validate_batch([{'chunk_id':'a'}],[])
if __name__=='__main__':unittest.main()
