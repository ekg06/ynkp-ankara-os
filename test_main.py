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

    def test_full_board_review_paths_without_network(self):
        brief={'summary':'İcra planı','decisions':['D1','D2','D3'],'approval_requests':['Taslağı incele'],
               'tasks':[{'owner':'COO','title':x,'due_date':'2026-12-03','requires_approval':False} for x in ['A','B','C']],
               'tactics':['Taktik 1','Taktik 2'],'outreach':[{'institution':'Örnek','channel':'Kurumsal form','source_url':'https://example.com/official','subject':'Ortak pilot','body':'Merhabalar, birlikte bir ortak kültür etkinliği düzenlemeyi ve bu hafta kısa bir tanışma görüşmesi yapmayı öneriyoruz.'}],
               'chair_actions':['İncele'],'tradeoffs':['CFO itirazı kabul'],'kpis':['2 görüşme hedefi'],'opportunities':[{'name':name,'source_url':url,'join_url':'','category':'Topluluk','date':'2026-12-03','why':'Pilot','next_step':'İncele','priority':'Yüksek'} for name,url in [('Örnek A','https://example.com/official'),('Örnek B','https://example.com/other')]],'social_pulse':[]}
        env={'LIVE_ENABLED':'true','OPENAI_API_KEY':'test','SUPABASE_URL':'https://example.com','SUPABASE_SECRET_KEY':'test'}
        for verdicts,count,state in [([True],13,'completed'),([False,True],16,'completed'),([False,False],16,'needs_review')]:
            with self.subTest(verdicts=verdicts):
                db=Mock()
                db.call.side_effect=lambda path,*a,**k: [] if '?' in path and not a else None
                it=iter(verdicts)
                def answer(db,day,code,instructions,context,search=False,ceo=False,review=False):
                    if review:
                        ok=next(it)
                        return json.dumps({'approved':ok,'scores':{k:90 if ok else 50 for k in ('evidence','actionability','impact','originality','readiness')},'reason':'Test','corrections':['Kaynak ekle'],'research_focus':'Örnek'}),[]
                    return (json.dumps(brief,ensure_ascii=False) if ceo else 'Somut öneri '+code,[{'url':url,'title':'Örnek'} for url in ('https://example.com/official','https://example.com/other')] if search else [])
                with patch.dict(main.os.environ,env),patch.object(main,'DB',return_value=db),patch.object(main,'ask',side_effect=answer) as ask,patch.object(main,'notify') as notify,patch.object(main,'render'):
                    if state=='completed': main.live('2026-12-03')
                    else:
                        with self.assertRaisesRegex(RuntimeError,'CEO son kalite'): main.live('2026-12-03')
                calls=ask.call_args_list
                self.assertEqual(len(calls),count)
                self.assertEqual([c.args[2] for c in calls if c.kwargs.get('search')],['CIO','CBO']+(['CIO'] if count==16 else []))
                self.assertEqual(sum(bool(c.kwargs.get('review')) for c in calls),len(verdicts))
                self.assertIn('[T2]',calls[11].args[4])
                args=notify.call_args.args
                self.assertEqual(args[3],state)
                self.assertEqual(len(args[2]),count)
                self.assertEqual(args[1]['quality_review']['passed'],state=='completed')
                self.assertTrue(all(t['requires_approval'] for t in args[1]['tasks']))
                self.assertEqual(any(c.args[0]=='ynkp_tasks' for c in db.call.call_args_list),state=='completed')

    def test_review_gate_rejects_low_score_and_missing_evidence(self):
        r={'approved':True,'scores':{k:90 for k in ('evidence','actionability','impact','originality','readiness')},'reason':'test','corrections':[],'research_focus':''}
        self.assertTrue(main.assess_review(json.dumps(r),[])['passed'])
        self.assertFalse(main.assess_review(json.dumps(r),['Kaynak yok'])['passed'])
        r['scores']['evidence']=74
        self.assertFalse(main.assess_review(json.dumps(r),[])['passed'])
        r['scores']['evidence']=101
        self.assertFalse(main.assess_review(json.dumps(r),[])['passed'])

    def test_unapproved_notification_and_document(self):
        with patch.dict(main.os.environ,{'TELEGRAM_BOT_TOKEN':'test','TELEGRAM_CHAT_ID':'1'}),patch.object(main,'request',return_value={'ok':True}) as req,patch.object(main,'send_report_document') as doc:
            main.notify('2026-12-03',{'decisions':['SECRET_DRAFT'],'quality_review':{'passed':False,'reason':'Yetersiz','average':72}},[],'needs_review')
            self.assertEqual(req.call_count,1)
            self.assertIn('ONAYLANMADI',req.call_args.args[2]['text'])
            self.assertNotIn('SECRET_DRAFT',req.call_args.args[2]['text'])
            doc.assert_called_once_with('test','1')

    def test_resend_uses_saved_data_without_model(self):
        db=Mock()
        def call(path,*args):
            if path.startswith('ynkp_meetings?'): return [{'id':'saved','status':'needs_review','brief':{'summary':'Kayıtlı'}}]
            if path.startswith('ynkp_messages?'): return []
            if path.startswith('ynkp_notes?'): return []
            return None
        db.call.side_effect=call
        with patch.object(main,'ask',side_effect=AssertionError('paid call forbidden')),patch.object(main,'render') as render,patch.object(main,'notify') as notice:
            main.resend('2026-12-03',db)
            render.assert_called_once_with('2026-12-03',[],{'summary':'Kayıtlı'},'needs_review',False)
            notice.assert_called_once_with('2026-12-03',{'summary':'Kayıtlı'},[],'needs_review')
        self.assertTrue(any(c.args==('ynkp_notes','POST',{'body':'YNKP_DELIVERED_V2:2026-12-03'}) for c in db.call.call_args_list))

    def test_delivery_marker_requires_success(self):
        db=Mock()
        with patch.object(main,'notify',side_effect=RuntimeError('delivery failure')):
            with self.assertRaises(RuntimeError): main.deliver(db,'2026-12-03',{},[],'failed')
        db.call.assert_not_called()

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

    def test_ml_learns_only_explicit_labels(self):
        ml=main.ml
        good={'name':'Kültür sanat topluluğu','category':'kültür','source_url':'https://example.com/a','join_url':''}
        bad={'name':'Ticari reklam firması','category':'reklam','source_url':'https://example.com/b','join_url':''}
        examples=[(ml.features(good),1),(ml.features(bad),0)]*6
        self.assertIsNone(ml.fit(examples[:8]))
        self.assertIsNone(ml.fit([(ml.features(good),1)]*12))
        model=ml.fit(examples)
        self.assertGreater(ml.predict(model,good),ml.predict(model,bad))
        b={'opportunities':[dict(good),dict(bad)]}
        feedback=[{'opportunity':good if i%2==0 else bad,'decision':'approve' if i%2==0 else 'reject'} for i in range(12)]
        ml.rank('2026-12-03',b,feedback,[])
        self.assertTrue(b['learning']['preference_trained'])
        self.assertFalse(b['learning']['outcome_trained'])
        self.assertEqual(b['learning']['outcome_labels'],0)
        self.assertEqual(b['opportunities'][0]['name'],good['name'])

    def test_feedback_snapshot_and_deduplication(self):
        ml=main.ml; day='2026-12-03'
        o={'name':'Örnek kurum','category':'kültür','source_url':'https://example.com','join_url':''}
        ident=ml.opportunity_id(day,o)
        db=Mock(); db.call.return_value=[{'day':day,'brief':{'quality_review':{'passed':True},'opportunities':[o]}}]
        ml.record_feedback(db,day,ident,'approve','none','uygun')
        old=db.call.call_args.args[2]
        ml.record_feedback(db,day,ident,'none','positive','görüşme gerçekleşti')
        new=db.call.call_args.args[2]
        rows=ml.parse_feedback([new,old,old,{'body':'ordinary note'}])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['decision'],'approve')
        self.assertEqual(rows[0]['outcome'],'positive')
        self.assertEqual(ml.models(rows)[0][1],1)
        self.assertEqual(ml.models(rows)[1][1],1)
        with self.assertRaises(ValueError): ml.record_feedback(db,day,'000000000000','approve')
        db.call.return_value=[{'day':day,'brief':{'quality_review':{'passed':False},'opportunities':[o]}}]
        with self.assertRaises(ValueError): ml.record_feedback(db,day,ident,'approve')

    def test_ml_unsourced_never_outranks_sourced(self):
        ml=main.ml
        b={'opportunities':[{'name':'Unverified','source_url':'','join_url':'https://example.com/j','next_step':'a','why':'b'},{'name':'Sourced','source_url':'https://example.com'}]}
        ml.rank('2026-12-03',b,[],[])
        self.assertEqual(b['opportunities'][0]['name'],'Sourced')
        self.assertFalse(b['learning']['preference_trained'])

    def test_preview_once_and_no_meeting_overwrite(self):
        env={'LIVE_ENABLED':'true','OPENAI_API_KEY':'test','SUPABASE_URL':'https://example.com','SUPABASE_SECRET_KEY':'test'}
        for used in (True,False):
            with self.subTest(used=used):
                db=Mock()
                def call(path,*args):
                    if path.startswith('ynkp_meetings?select=id'): return [{'id':'old','status':'completed'}]
                    if path.startswith('ynkp_notes?select=id'): return [{'id':1}] if used else []
                    if '?' in path: return []
                    return None
                db.call.side_effect=call
                with patch.dict(main.os.environ,env),patch.object(main,'DB',return_value=db),patch.object(main,'ask',side_effect=main.BudgetStop('limit')) as ask,patch.object(main,'notify'),patch.object(main,'render'):
                    if used: main.live('2026-12-02',preview=True)
                    else:
                        with self.assertRaises(main.BudgetStop): main.live('2026-12-02',preview=True)
                self.assertEqual(ask.call_count,0 if used else 1)
                writes=[c.args[0] for c in db.call.call_args_list if len(c.args)>1]
                self.assertEqual(writes,[] if used else ['ynkp_notes'])

    def test_token_limit_retry_reconciles_both_calls(self):
        db=Mock();db.reserve.side_effect=['first','second']
        initial={'status':'incomplete','incomplete_details':{'reason':'max_output_tokens'},'usage':{'input_tokens':1000,'output_tokens':2600},'output':[]}
        final={'status':'completed','usage':{'input_tokens':1000,'output_tokens':100},'output':[{'type':'message','content':[{'type':'output_text','text':'Tamam','annotations':[]}]}]}
        with patch.dict(main.os.environ,{'OPENAI_API_KEY':'test'}),patch.object(main,'request',side_effect=[initial,final]) as req:
            self.assertEqual(main.ask(db,'2026-12-02','CGO','i','c'),('Tamam',[]))
        self.assertEqual(req.call_count,2)
        self.assertGreater(req.call_args_list[1].args[2]['max_output_tokens'],req.call_args_list[0].args[2]['max_output_tokens'])
        self.assertEqual(db.reserve.call_count,2)
        self.assertEqual(db.settle.call_count,2)

    def test_non_token_incomplete_is_not_retried(self):
        db=Mock();db.reserve.return_value='first'
        response={'status':'incomplete','incomplete_details':{'reason':'content_filter'},'usage':{'input_tokens':1000,'output_tokens':100},'output':[]}
        with patch.dict(main.os.environ,{'OPENAI_API_KEY':'test'}),patch.object(main,'request',return_value=response) as req:
            with self.assertRaisesRegex(RuntimeError,'CGO.*content_filter'):
                main.ask(db,'2026-12-02','CGO','i','c')
        self.assertEqual(req.call_count,1)

    def test_retry_budget_blocks_second_request(self):
        db=Mock();db.reserve.side_effect=['first',main.BudgetStop('limit')]
        response={'status':'incomplete','incomplete_details':{'reason':'max_output_tokens'},'usage':{'input_tokens':1000,'output_tokens':2600},'output':[]}
        with patch.dict(main.os.environ,{'OPENAI_API_KEY':'test'}),patch.object(main,'request',return_value=response) as req:
            with self.assertRaises(main.BudgetStop):
                main.ask(db,'2026-12-02','CGO','i','c')
        self.assertEqual(req.call_count,1)
        self.assertEqual(db.settle.call_count,1)

    def test_research_packet_preserves_late_candidates_and_review_evidence(self):
        msgs=[{'agent':'CIO · Araştırma','body':'A'*2200+'\nSON_ADAY: resmi iletişim sayfası ve somut faaliyet kanıtı','sources':[{'url':'https://example.com/official','title':'Kurum'}]},
              {'agent':'CBO · İş Birlikleri','body':'B'*2100+'\nİKİNCİ_KANIT: kayıt kanalı','sources':[{'url':'https://example.com/contact','title':'İletişim'}]}]
        for context in (main.meeting_context('Hedef',msgs),main.gate_context({'summary':'Taslak'},msgs,'Hedef')):
            self.assertIn('SON_ADAY',context)
            self.assertIn('İKİNCİ_KANIT',context)
            self.assertIn('https://example.com/official',context)
            self.assertLessEqual(len(context),22000)

if __name__=='__main__': unittest.main()

