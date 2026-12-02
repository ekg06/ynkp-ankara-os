import unittest, json, tempfile
from pathlib import Path
from unittest.mock import patch, Mock
import main

class Tests(unittest.TestCase):
    def test_demo(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(main.os.environ,{'YNKP_TEST_MODE':'1'}), patch.object(main,'ROOT',Path(d)), patch.object(main,'request',side_effect=AssertionError('network forbidden')):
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
    def test_executive_quality_and_source(self):
        b={'summary':'test','decisions':['a','b','c'],'tasks':[{'title':x,'due_date':'2026-12-03','owner':'COO','requires_approval':True} for x in ['a','b','c']],
           'tactics':['a','b'],'outreach':[{'institution':'Örnek kurum','channel':'E-posta','source_url':'https://example.com/unknown','subject':'Ortak etkinlik','body':'Merhaba, ortak pilot öneriyoruz.'}],
           'chair_actions':['taslağı incele'],'tradeoffs':['A yerine B'],'kpis':['7 günde 2 görüşme'],'approval_requests':[],'opportunities':[{'source_url':'https://example.com/official'}]}
        self.assertEqual(main.quality_issues(b),[])
        self.assertTrue(main.quality_issues({'decisions':[],'tasks':[]}))
        main.validate_outreach(b,[{'sources':[{'url':'https://example.com/official'}]}])
        self.assertEqual(b['outreach'][0]['source_url'],'')
        self.assertIn('teyit',b['outreach'][0]['channel'])
        self.assertTrue(any('Ortak etkinlik' in p for p in main.executive_sections(b)))

    def test_debate_context_keeps_evidence_and_replies(self):
        msgs=[{'agent':'CIO · Araştırma','body':'Kurum araştırması','sources':[{'url':'https://example.com/official','title':'Kurum'}]},
              {'agent':'CAO · Denetim','body':'Maliyet itirazı','sources':[]},
              {'agent':'CGO · Büyüme [T2]','body':'İtiraza cevap','sources':[]}]
        ctx=main.meeting_context('Hedef',msgs)
        for token in ['https://example.com/official','Maliyet itirazı','İtiraza cevap','T2']:
            self.assertIn(token,ctx)

    def test_full_board_three_phases_without_network(self):
        db=Mock()
        db.call.side_effect=lambda path,*a,**k: [] if '?' in path and not a else None
        brief={'summary':'İcra planı','decisions':['D1','D2','D3'],'approval_requests':['Taslağı incele'],
               'tasks':[{'owner':'COO','title':x,'due_date':'2026-12-03','requires_approval':False} for x in ['A','B','C']],
               'tactics':['Taktik 1','Taktik 2'],'outreach':[{'institution':'Örnek','channel':'Kurumsal form','source_url':'https://example.com/official','subject':'Ortak pilot','body':'Merhaba, ortak pilot öneriyoruz.'}],
               'chair_actions':['İncele'],'tradeoffs':['CFO itirazı kabul'],'kpis':['2 görüşme hedefi'],'opportunities':[{'name':'Örnek','source_url':'https://example.com/official','join_url':'','category':'Topluluk','date':'2026-12-03','why':'Pilot','next_step':'İncele','priority':'Yüksek'}],'social_pulse':[]}
        def answer(db,day,code,instructions,context,search=False,ceo=False):
            return (json.dumps(brief,ensure_ascii=False) if ceo else 'Somut öneri '+code,[{'url':'https://example.com/official','title':'Örnek'}] if search else [])
        env={'LIVE_ENABLED':'true','OPENAI_API_KEY':'test','SUPABASE_URL':'https://example.com','SUPABASE_SECRET_KEY':'test'}
        with patch.dict(main.os.environ,env),patch.object(main,'DB',return_value=db),patch.object(main,'ask',side_effect=answer) as ask,patch.object(main,'notify') as notify,patch.object(main,'render'):
            main.live('2026-12-03')
        calls=ask.call_args_list
        self.assertEqual(len(calls),13)
        self.assertEqual([c.args[2] for c in calls if c.kwargs['search']],['CIO','CBO'])
        self.assertEqual([c.args[2] for c in calls[-4:]],['CGO','CBO','COO','CEO'])
        self.assertIn('[T2]',calls[-1].args[4])
        args=notify.call_args.args
        self.assertEqual(args[3],'completed')
        self.assertEqual(len(args[2]),13)
        self.assertTrue(all(t['requires_approval'] for t in args[1]['tasks']))

    def test_social_source_validation_and_visual_report(self):
        er=main.er
        msgs=[{'agent':'CIO','body':'<script>unsafe</script>','sources':[{'url':'https://x.com/org/status/123','title':'Örnek gönderi'},{'url':'https://instagram.com/org/','title':'Örnek kurum'}]}]
        brief={'summary':'Örnek','decisions':['Pilot'],'opportunities':[{'name':'Örnek kurum','category':'Topluluk','priority':'Yüksek','source_url':'https://instagram.com/org/','join_url':'https://chat.whatsapp.com/unknown','date':'2026-12-03','why':'Ortak hedef','next_step':'İncele'}],
               'social_pulse':[{'topic':'Ankara','platform':'Yanlış','signal':'Örnek','date':'2026-12-03','action':'İncele','source_url':'https://x.com/org/status/123'}]}
        er.validate_research(brief,msgs)
        self.assertEqual(brief['opportunities'][0]['join_url'],'')
        self.assertEqual(brief['social_pulse'][0]['platform'],'X')
        self.assertEqual(er.counts(msgs)['X'],1)
        self.assertEqual(er.counts(msgs)['Threads'],0)
        self.assertEqual(er.channel('https://notinstagram.com/'),'Yerel web')
        with tempfile.TemporaryDirectory() as d:
            p=er.render_report('2026-12-03',msgs,brief,'completed',False,Path(d))
            page=p.read_text()
            self.assertIn('FIRSAT RADARI',page)
            self.assertIn('https://x.com/org/status/123',page)
            self.assertNotIn('<script>unsafe</script>',page)
            self.assertNotIn('https://chat.whatsapp.com/unknown',page)

if __name__=='__main__': unittest.main()

