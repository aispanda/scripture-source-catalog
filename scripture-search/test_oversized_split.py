import unittest
from oversized_split import split_span
class SplitTests(unittest.TestCase):
 def test_preserves_unicode_and_exact_source_offsets(self):
  data='start नमस्ते world'.encode('utf8'); pieces=split_span(data,6,len(data),7)
  self.assertEqual(b''.join(data[a:b] for a,b in pieces),data[6:])
  for a,b in pieces:data[a:b].decode('utf8')
 def test_rejects_invalid_offsets(self):
  with self.assertRaises(ValueError):split_span(b'abc',0,4,8)
