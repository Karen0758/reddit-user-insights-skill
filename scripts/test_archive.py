import tempfile,unittest
from archive import *
from research import stamp,deleted
class Checks(unittest.TestCase):
 def test_timezone(self):
  self.assertEqual(stamp('2026-08-01'),1785513600)
  self.assertEqual(stamp('2026-08-01',True)-stamp('2026-08-01'),86400)
 def test_overlap(self):
  class Fake:
   audit=[]
   def read(self,k,p):
    self.audit.append(dict(seconds=1))
    return ([dict(id='a',created_utc=10,subreddit='x'),dict(id='b',created_utc=11,subreddit='x')] if p['after']==9 else [dict(id='b',created_utc=11,subreddit='x')])
  d,i,h,ok=scan(Fake(),'posts','x',10,15,2,0)
  self.assertTrue(ok);self.assertEqual(set(d),{'a','b'})
 def test_saturated(self):
  class Fake:
   audit=[]
   def read(self,k,p):
    self.audit.append(dict(seconds=1))
    return [dict(id=x,created_utc=10,subreddit='x') for x in ['a','b']]
  self.assertFalse(scan(Fake(),'posts','x',10,15,2,0)[3])
 def test_cache(self):
  with tempfile.TemporaryDirectory() as t:
   c=Client(t,fetch=lambda u:dict(data=[]));self.assertEqual(c.read('posts',dict(ids='a')),[])
   d=Client(t,mode='offline');self.assertEqual(d.read('posts',dict(ids='a')),[]);self.assertEqual(d.calls,0)
   with self.assertRaises(Unavailable):d.read('posts',dict(ids='b'))
 def test_failure(self):
  with tempfile.TemporaryDirectory() as t:
   c=Client(t,retries=0,fetch=lambda u:dict(data=None,error='bad'))
   with self.assertRaises(Unavailable):c.read('posts',{})
   self.assertEqual(list(Path(t).glob('*.gz')),[])
 def test_removal(self):
  self.assertTrue(deleted(dict(body='[removed]')))
  self.assertFalse(deleted(dict(selftext='',num_comments=0)))
 def test_reset(self):
  self.assertEqual(delay({'X-RateLimit-Reset-At':'1797330000000'},1797329990),10)
if __name__=='__main__':unittest.main()
