import unittest
from decision_report import code,evidence,norm
class Decision(unittest.TestCase):
 def test_ebook_not_notebook(self):
  self.assertIsNone(evidence('one notebook for every tool','ebook'))
  self.assertIsNotNone(evidence('I read an ebook','ebook'))
 def test_repo_not_report(self):
  self.assertIsNone(evidence('a business report','repo'))
 def test_overlap_and_quote(self):
  d=code('I use shared memory and markdown',{'purpose':{'共同上下文':['shared memory']},'solution':{'文本':['markdown']}})
  self.assertEqual(d['purpose'][0]['label'],'共同上下文')
  self.assertIn('markdown',d['solution'][0]['quote'])
 def test_absence(self):
  self.assertEqual(code('not discussed',{'purpose':{'题库':['question bank']}})['purpose'],[])
 def test_format_dedup(self):
  self.assertEqual(norm('**same**\ntext!'),norm('same text'))
if __name__=='__main__':unittest.main()

class HandoffScope(unittest.TestCase):
 def test_handoff_is_not_always_cross_tool(self):
  rules={'jobs':{'跨工具续接任务':['handoff'],'把任务交给另一个 Agent':['handoff']}}
  d=code('one agent makes a handoff to another agent',rules)
  self.assertEqual([x['label'] for x in d['jobs']],['把任务交给另一个 Agent'])
 def test_two_tools(self):
  d=code('handoff from Claude to Codex',{'jobs':{'跨工具续接任务':['handoff']}})
  self.assertEqual(len(d['jobs']),1)
