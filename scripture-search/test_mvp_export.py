import hashlib
import unittest
import mvp_export
class ExportTests(unittest.TestCase):
 def test_excludes_header_and_preserves_source_offsets(self):
  raw=b'```text\n####################\nMUKTABODHA INDOLOGICAL RESEARCH INSTITUTE\nCatalog number : M00001\n####################\n\nFirst verse.\n\nSecond paragraph.\n```\n'
  rows=mvp_export.extract(raw,'muktabodha-m00001','Example','https://example.org/text')
  self.assertEqual([r['text'] for r in rows],['First verse.','Second paragraph.'])
  for r in rows:self.assertEqual(raw[r['byte_start']:r['byte_end']].decode(),r['text'])
 def test_known_source_mismatches_are_excluded(self):
  self.assertFalse(mvp_export.eligible({"catalogue_id":"muktabodha-m00289","github":{"path":"x","url":"u"}}))
  self.assertTrue(mvp_export.eligible({"catalogue_id":"muktabodha-m00288","github":{"path":"x","url":"u"}}))
 def test_padded_source_ids_resolve(self):
  raw=b"```text\n####################\nMUKTABODHA INDOLOGICAL RESEARCH INSTITUTE\nCatalog number : E0002\n####################\n\nBody text.\n```\n"
  self.assertEqual(mvp_export.extract(raw,"muktabodha-e00002","Title","https://example.org")[0]["text"],"Body text.")
 def test_multifence_source_offsets(self):
  raw=b"```text\nOne.\n```\n\n```text\nTwo.\n```\n"
  rows=mvp_export.extract(raw,"gretil-one","Title","https://example.org")
  self.assertEqual([r["text"] for r in rows],["One.","Two."])
  self.assertTrue(all(raw[r["byte_start"]:r["byte_end"]].decode()==r["text"] for r in rows))
 def test_unsupported_input_is_explicit_failure(self):
  with self.assertRaises(ValueError):mvp_export.extract(b'no fences','id','Title','https://example.org')
if __name__=='__main__':unittest.main()
