import unittest
from grouped_index import prepare_point, prepare_text, validate_resume, partition_rows

class GroupedIndexTests(unittest.TestCase):
 def test_source_components_are_retained(self):
  row={'chunk_id':'d:g','document_id':'d','source_version':'sha','source_url':'url','text':'a','components':[{'chunk_id':'d:1','byte_start':2,'byte_end':3}]}
  point=prepare_point(row,[0.1]*256)
  self.assertEqual(point['payload']['components'],row['components'])
  self.assertNotIn('text',point['payload'])
 def test_text_is_not_silently_truncated(self):
  text='x'*5000
  self.assertTrue(prepare_text(text).endswith(text))
 def test_oversized_rows_are_recorded_separately(self):
  good,big=partition_rows([{'text':'a'},{'text':'b'*12001}])
  self.assertEqual(len(good),1)
  self.assertEqual(len(big),1)
 def test_resume_accounts_for_existing_points(self):
  with self.assertRaises(ValueError):validate_resume({'source_sha256':'ok','records':3,'base_points':100},'ok',102)
 def test_resume_rejects_changed_source(self):
  with self.assertRaises(ValueError):validate_resume({'source_sha256':'old','records':0},'new',0)
