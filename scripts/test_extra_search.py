import io, json, unittest
from unittest.mock import patch
import extra_search as x

class Response(io.BytesIO):
 def __enter__(self): return self
 def __exit__(self,*args): self.close()
class ExtraSearchTests(unittest.TestCase):
 def test_reddit_url_validation(self):
  self.assertEqual(x.safe_url({'permalink':'/r/test/comments/abc/title/'}),'https://www.reddit.com/r/test/comments/abc/title/')
  self.assertEqual(x.safe_url({'url':'https://evil.example/r/test/comments/abc/'}),'')
 def test_provider_request_and_normalization(self):
  with patch('urllib.request.urlopen',return_value=Response(json.dumps({'success':True,'posts':[{'id':'abc'}],'credits_charged':1}).encode())) as call:
   rows,charged=x.execute('scrapecreators','creator support','secret-test')
  self.assertEqual(rows[0]['id'],'abc'); self.assertEqual(charged,1)
  self.assertEqual(call.call_args.args[0].get_header('X-api-key'),'secret-test')
 def test_unexpected_schema_is_not_empty_success(self):
  with patch('urllib.request.urlopen',return_value=Response(b'{"success":true}')):
   with self.assertRaises(ValueError): x.execute('reddapi','test','test')
if __name__=='__main__': unittest.main()
