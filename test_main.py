import unittest, json, tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import main

class Tests(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as d, patch.object(main,'ROOT',Path(d)), patch.object(main,'request',side_effect=AssertionError('network forbidden')):
            main.demo('2026-12-02')
            r=json.loads((Path(d)/'output/report.json').read_text())
            self.assertTrue(r['demo']); self.assertEqual(len(r['messages']),10)
            self.assertIn('DEMO',(Path(d)/'output/dashboard.html').read_text())
    def test_disabled(self):
        with patch.dict(main.os.environ,{'LIVE_ENABLED':'false'}), patch.object(main,'DB',side_effect=AssertionError('DB forbidden')):
            main.live('2026-12-02')
    def test_approval(self):
        b={'summary':'a','decisions':[],'approval_requests':[],'tasks':[{'owner':'CEO','title':'test','due_date':'today','requires_approval':False}]}
        self.assertTrue(main.clean_brief(json.dumps(b))['tasks'][0]['requires_approval'])
    def test_parse(self):
        r={'output':[{'type':'web_search_call','action':{'sources':[{'url':'https://example.com'}]}},{'type':'message','content':[{'type':'output_text','text':'a','annotations':[]}]}]}
        self.assertEqual(main.response_parts(r),('a',[{'url':'https://example.com','title':'https://example.com'}],1))
    def test_budget_blocks_network(self):
        db=Mock();db.reserve.side_effect=main.BudgetStop('limit')
        with patch.object(main,'request',side_effect=AssertionError('network forbidden')):
            with self.assertRaises(main.BudgetStop): main.ask(db,'2026-12-02','CEO','i','c')
    def test_usage_reconciliation(self):
        db=Mock();db.reserve.return_value='x'
        r={'status':'completed','usage':{'input_tokens':1000,'output_tokens':100},'output':[{'type':'message','content':[{'type':'output_text','text':'ok'}]}]}
        with patch.dict(main.os.environ,{'OPENAI_API_KEY':'test'}),patch.object(main,'request',return_value=r):
            self.assertEqual(main.ask(db,'2026-12-02','CGO','i','c'),('ok',[]))
        db.settle.assert_called_once_with('x',.0015)
if __name__=='__main__': unittest.main()
