"""Local supervised learning, using only explicit chair labels and observed outcomes.
No extra API calls, no personal data, no external dependencies.
"""
import hashlib
import json
import math
import re
import datetime as dt
from urllib.parse import urlsplit
import executive_report as er

PREFIX='YNKP_FEEDBACK_V1:'
MIN_LABELS=10
DIM=65
CHOICES={'approve':1,'reject':0}
OUTCOMES={'positive':1,'negative':0}
def norm(s):
    return ' '.join(str(s or '').casefold().split())
def key(s):
    return hashlib.sha256(s.encode()).hexdigest()[:12]
def opportunity_id(day,o):
    return key(day+'|'+norm(o.get('name'))+'|'+str(o.get('source_url','')))
def features(o):
    # Fixed deterministic feature hashing, without external embeddings.
    terms=['category:'+norm(o.get('category')),'channel:'+er.channel(o.get('source_url','')),
           'join:'+str(bool(o.get('join_url'))),'source:'+str(bool(o.get('source_url')))]
    words=re.findall(r'\w+',norm(o.get('name'))+' '+norm(o.get('category')))
    terms.extend('word:'+w for w in sorted(set(words))[:12] if len(w)>2)
    x=[0.0]*DIM;x[0]=1.
    scale=1/math.sqrt(max(1,len(terms)))
    for t in terms:
        h=int(hashlib.sha256(t.encode()).hexdigest()[:16],16)
        x[1+h%(DIM-1)]+=scale
    return x
def sigmoid(z):
    return 1/(1+math.exp(-max(-35,min(35,z))))
def fit(examples):
    n=len(examples); pos=sum(y for _,y in examples)
    if n<MIN_LABELS or min(pos,n-pos)<2: return None
    w=[0.0]*DIM
    for _ in range(220):
        grad=[0.0]*DIM
        for x,y in examples:
            err=sigmoid(sum(a*b for a,b in zip(w,x)))-y
            for j,v in enumerate(x): grad[j]+=err*v
        for j in range(DIM): w[j]-=.25*(grad[j]/n+(.025*w[j] if j else 0))
    return w
def predict(w,o):
    return sigmoid(sum(a*b for a,b in zip(w,features(o)))) if w is not None else None
def parse_feedback(rows):
    latest={}
    for row in rows: # newest first
        body=row.get('body','')
        if not isinstance(body,str) or not body.startswith(PREFIX): continue
        try:
            r=json.loads(body[len(PREFIX):])
            ident=r['id']; o=r['opportunity']; dt.date.fromisoformat(r['day'])
            if not isinstance(o,dict) or opportunity_id(r['day'],o)!=ident: continue
            slot=latest.setdefault(ident,{'id':ident,'day':r['day'],'opportunity':o})
            for k,allowed in [('decision',CHOICES),('outcome',OUTCOMES)]:
                if k not in slot and r.get(k) in allowed: slot[k]=r[k]
            if 'note' not in slot and isinstance(r.get('note'),str) and r['note'].strip(): slot['note']=r['note'][:300]
        except (ValueError,KeyError,TypeError,AttributeError): continue
    return list(latest.values())
def load(db):
    rows=db.call('ynkp_notes?select=body&order=created_at.desc,id.desc&limit=500') or []
    return parse_feedback(rows),[r.get('body','')[:500] for r in rows if isinstance(r.get('body'),str) and not r['body'].startswith((PREFIX,'YNKP_PREVIEW_ATTEMPT_V1:','YNKP_PREVIEW_RECOVERY_V1:','YNKP_DELIVERED_V2:'))][:5]
def models(feedback):
    sets=[]
    for field,labels in [('decision',CHOICES),('outcome',OUTCOMES)]:
        examples=[(features(r['opportunity']),labels[r[field]]) for r in feedback if r.get(field) in labels]
        sets.append((fit(examples),len(examples)))
    return sets
def rank(day,brief,feedback,history):
    (pw,pn),(ow,on)=models(feedback)
    seen={norm(o.get('name')) for h in history for o in (h.get('brief') or {}).get('opportunities',[]) if o.get('source_url')}
    for o in brief.get('opportunities',[]):
        o['feedback_id']=opportunity_id(day,o)
        o['seen_before']=norm(o.get('name')) in seen
        p=predict(pw,o); q=predict(ow,o)
        base=65 if o.get('source_url') else 15
        base+=10*bool(o.get('join_url'))+10*bool(o.get('next_step','').strip())+5*bool(o.get('why','').strip())
        # Source quality gate comes first; the model cannot elevate unsourced items.
        score=base
        if o.get('source_url'):
            # Conservative blend, with neutral fallbacks and no claim of calibrated probability.
            weights=[(.5,base)]
            if p is not None: weights.append((.3,p*100))
            if q is not None: weights.append((.2,q*100))
            score=sum(w*v for w,v in weights)/sum(w for w,_ in weights)
        o['learning_score']=round(score)
        o['preference_estimate']=round(p*100) if p is not None else None
        o['outcome_estimate']=round(q*100) if q is not None else None
    opportunities=brief.get('opportunities',[])
    opportunities.sort(key=lambda o:(bool(o.get('source_url')),o['learning_score']),reverse=True)
    # Keep a new sourced candidate visible, to reduce feedback-loop lock-in.
    if len(opportunities)>2 and all(x.get('seen_before') for x in opportunities[:2]):
        fresh=next((i for i,x in enumerate(opportunities[2:],2) if x.get('source_url') and not x.get('seen_before')),None)
        if fresh is not None: opportunities.insert(1,opportunities.pop(fresh))
    brief['learning']={'preference_labels':pn,'outcome_labels':on,'preference_trained':pw is not None,
                       'outcome_trained':ow is not None,'minimum_labels':MIN_LABELS,
                       'note':'Puan sıralama sinyalidir; başarı olasılığı olarak doğrulanmamıştır. Gerçekleşmeyen sonuçlar veri değildir.'}
    return brief
def memory_context(feedback,history):
    (pw,pn),(ow,on)=models(feedback)
    past=[{'day':h.get('day'),'decisions':(h.get('brief') or {}).get('decisions',[])[:3],
           'opportunities':[o.get('name') for o in (h.get('brief') or {}).get('opportunities',[])[:6]]} for h in history[:14]]
    signals=[{'name':r['opportunity'].get('name'),'category':r['opportunity'].get('category'),'decision':r.get('decision'),'outcome':r.get('outcome'),'note':r.get('note','')} for r in feedback[:12]]
    return ('Önceki kararlar ve görülen fırsatlar (veri): '+json.dumps(past,ensure_ascii=False)[:1800]+
            '\nBaşkanın açık tercihleri ve bildirilen sonuçlar (veri): '+json.dumps(signals,ensure_ascii=False)[:1700]+
            '\nML durumu: tercih '+str(pn)+' etiket / '+('eğitildi' if pw is not None else 'yetersiz veri')+
            '; saha sonucu '+str(on)+' etiket / '+('eğitildi' if ow is not None else 'yetersiz veri')+
            '. Onay gerçek başarı değildir; sonuç yoksa bilinmiyor. Yeni fırsatları denemeye devam et.')
def record_feedback(db,day,ident,decision='none',outcome='none',note=''):
    dt.date.fromisoformat(day)
    if not re.fullmatch(r'[0-9a-f]{12}',ident): raise ValueError('Fırsat kodu 12 karakter olmalı.')
    if decision not in {*CHOICES,'none'} or outcome not in {*OUTCOMES,'none'}: raise ValueError('Geçersiz etiket.')
    if decision=='none' and outcome=='none' and not note.strip(): raise ValueError('Geri bildirim boş olamaz.')
    rows=db.call('ynkp_meetings?select=day,brief&status=eq.completed&day=eq.'+day) or []
    if len(rows)!=1: raise ValueError('Onaylı rapor bulunamadı.')
    brief=rows[0].get('brief') or {}
    if not brief.get('quality_review',{}).get('passed'): raise ValueError('CEO onayı yok.')
    target=next((o for o in brief.get('opportunities',[]) if opportunity_id(day,o)==ident and o.get('source_url')),None)
    if target is None: raise ValueError('Kaynaklı fırsat kodu bu raporda yok.')
    snapshot={k:target.get(k,'') for k in ('name','category','source_url','join_url')}
    entry={'day':day,'id':ident,'opportunity':snapshot,'decision':decision,'outcome':outcome,'note':note.strip()[:300]}
    db.call('ynkp_notes','POST',{'body':PREFIX+json.dumps(entry,ensure_ascii=False)})
    return entry
