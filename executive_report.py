"""Private, source-aware executive briefing. No external assets or scripts."""
import html
import shutil
import subprocess
import tempfile
import uuid
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path

CHANNELS=('X','Threads','Instagram','WhatsApp','Telegram','LinkedIn','Reddit','Facebook','Meetup','Bilet / etkinlik','Yerel web')
def channel(url):
    h=(urlsplit(url).hostname or '').lower()
    domains=[('X',('x.com','twitter.com')),('Threads',('threads.com','threads.net')),('Instagram',('instagram.com',)),('WhatsApp',('whatsapp.com','wa.me')),('Telegram',('t.me','telegram.me','telegram.org')),('LinkedIn',('linkedin.com',)),('Reddit',('reddit.com',)),('Facebook',('facebook.com',)),('Meetup',('meetup.com',)),('Bilet / etkinlik',('biletinial.com','biletix.com','bubilet.com.tr','passo.com.tr','eventbrite.com'))]
    for name,hosts in domains:
        if any(h==v or h.endswith('.'+v) for v in hosts): return name
    return 'Yerel web'

def sources_of(messages):
    return {s['url']:s.get('title') or s['url'] for m in messages for s in m.get('sources',[]) if s.get('url','').startswith(('https://','http://'))}

def validate_research(brief,messages):
    urls=sources_of(messages)
    for key in ('social_pulse','opportunities'):
        for item in brief.get(key,[]):
            url=item.get('source_url','')
            if url not in urls:
                item['source_url']=''
            if key=='social_pulse':
                item['platform']=channel(url) if url in urls else 'Teyit gerekli'
            if key=='opportunities' and item.get('join_url','') not in urls:
                item['join_url']=''
    return brief

def counts(messages):
    result={name:0 for name in CHANNELS}
    for u in sources_of(messages): result[channel(u)]+=1
    return result

def esc(x): return html.escape(str(x),quote=True)
def link(url,label):
    return '<a href="'+esc(url)+'" rel="noreferrer">'+esc(label)+'</a>' if url.startswith(('https://','http://')) else '<span class="muted">Bağlantı teyit gerekli</span>'
def items(rows):
    return '<ol>'+''.join('<li>'+esc(x)+'</li>' for x in rows)+'</ol>' if rows else '<p class="muted">Bu bölüm için çıktı yok.</p>'
def section(n,title,inner):
    return '<section><div class="eyebrow">'+n+'</div><h2>'+title+'</h2>'+inner+'</section>'
def field(title,value):
    return '<div class="field"><b>'+esc(title)+'</b><p>'+esc(value or 'Belirtilmedi')+'</p></div>'
def card(title,meta,body):
    return '<article><div class="eyebrow">'+esc(meta)+'</div><h3>'+esc(title)+'</h3>'+body+'</article>'

CSS=r"""
@page{size:A4;margin:15mm}*{box-sizing:border-box}body{margin:0;background:#eef1f4;color:#152b36;font:15px/1.55 system-ui,Arial,sans-serif}main{max-width:920px;margin:auto;padding:28px}header{background:#12313a;color:#fff;padding:32px;border-radius:16px;border-top:7px solid #d7b36a}h1{font-size:38px;line-height:1.08;margin:12px 0}h2{font-size:23px;line-height:1.2;margin:5px 0 16px}h3{font-size:17px;margin:5px 0 10px}p{margin:5px 0 10px;white-space:pre-wrap;overflow-wrap:anywhere}a{color:#087064;overflow-wrap:anywhere;text-decoration:underline}.eyebrow{font-weight:750;font-size:11px;letter-spacing:1.5px;text-transform:uppercase;color:#87682f}header .eyebrow{color:#e0bd79}header p{color:#d5e4e7}.muted{color:#52636d;font-size:13px}.summary{font-size:18px;font-weight:600}section{background:#fff;margin:16px 0;padding:24px;border:1px solid #dfe5e8;border-radius:14px}article{background:#f7f9f9;border:1px solid #dbe6e5;border-left:4px solid #28796c;padding:15px;margin:10px 0;border-radius:7px;break-inside:avoid}ol{padding-left:23px;margin:5px 0}li{margin:9px 0;white-space:pre-wrap;overflow-wrap:anywhere}.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin:15px 0}.metric{background:#fff;padding:14px;border-radius:9px;border:1px solid #dfe5e8}.metric strong{display:block;font-size:29px;color:#17675c}.metric span{font-size:12px;color:#52636d}.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}.field b{font-size:12px;color:#52636d}.field p{margin:2px 0 10px}.barrow{display:grid;grid-template-columns:115px 1fr 30px;gap:10px;align-items:center;margin:6px 0;font-size:13px}.track{height:8px;background:#e5e9eb;border-radius:5px}.bar{height:8px;background:#28796c;border-radius:5px}.warning{border-left:4px solid #b27a27;padding:10px 15px;background:#fff8e8;margin:10px 0}.letter{background:white;padding:15px;border:1px solid #dbe6e5;border-radius:5px;white-space:pre-wrap;overflow-wrap:anywhere}.appendix details{border-bottom:1px solid #dfe5e8;padding:10px 0}summary{cursor:pointer;font-weight:650}.footer{font-size:12px;color:#52636d;margin:15px 0}nav{display:flex;flex-wrap:wrap;gap:12px;margin:15px 0;font-size:13px}@media(max-width:600px){main{padding:12px}header{padding:22px}h1{font-size:31px}.metrics{grid-template-columns:1fr 1fr}.grid{grid-template-columns:1fr}section{padding:16px}}@media print{body{background:white;font-size:11pt}main{padding:0;max-width:none}header,article,.metric,.track,.bar,.warning{-webkit-print-color-adjust:exact;print-color-adjust:exact}header{border-radius:0}section{border:0;padding:12px 0;margin:12px 0}h2,h3{break-after:avoid}article{break-inside:auto}nav,.appendix{display:none}.metrics{break-inside:avoid}.grid{display:block}a{color:#087064}}
"""

def render_report(day,messages,brief,status,demo,out,issues=()):
    out=Path(out); out.mkdir(exist_ok=True)
    src=sources_of(messages); coverage=counts(messages)
    opportunity=brief.get('opportunities',[]); pulse=brief.get('social_pulse',[])
    decision=brief.get('decisions',[]); actions=brief.get('chair_actions',[])
    approved=bool(brief.get('quality_review',{}).get('passed') and status=='completed')
    draft=not demo and not approved
    metrics=[(len(src),'Kaynak bağlantısı'),(len([x for x in opportunity if x.get('source_url')]),'Kaynaklı fırsat'),(len(decision),'Karar önerisi' if draft else 'İcra kararı'),(len(brief.get('outreach',[])),'İletişim taslağı')]
    mhtml='<div class="metrics">'+''.join('<div class="metric"><strong>'+str(n)+'</strong><span>'+t+'</span></div>' for n,t in metrics)+'</div>'
    state={'completed':'Tamamlandı','needs_review':'İnceleme gerekli','budget_stop':'Bütçe nedeniyle kısmi','failed':'Kısmi / hata','demo':'Örnek veri'}.get(status,status)
    top='<header><div class="eyebrow">YNKP ANKARA / EXECUTIVE INTELLIGENCE</div><h1>Ankara’nın nabzı.<br>İcranın gündemi.</h1><p>'+esc(day)+' &nbsp; | &nbsp; '+esc(state)+' &nbsp; | &nbsp; '+('DEMO - gerçek araştırma değil' if demo else ('Canlı önizleme · normal kayıt değişmedi' if brief.get('preview') else 'Özel yönetim raporu'))+'</p></header>'
    warning='<div class="warning"><b>Rapor notu</b><p>'+esc(' '.join(issues))+'</p></div>' if issues and not demo else ''
    gate=brief.get('quality_review',{})
    if draft: warning='<div class="warning"><b>CEO ONAYI YOK — İÇ TASLAK</b><p>Öneriler ve iletişim taslakları uygulanabilirliği doğrulanmamış değerlendirmelerdir. Dış iletişim ve harcama onay gerektirir.</p></div>'+warning
    gate_html=''
    if gate:
        names={'evidence':'Kanıt','actionability':'Uygulanabilirlik','impact':'Etki','originality':'Özgünlük','readiness':'Teslimat hazırlığı'}
        grade='CEO ONAYLI' if gate.get('passed') and status=='completed' else 'ONAYLANMADI / İÇ TASLAK'
        gate_html=card(grade,'SON KALİTE KAPISI',field('İç değerlendirme',str(gate.get('average','-'))+'/100 · Tur '+str(gate.get('attempt','-')))+field('Gerekçe',gate.get('reason'))+items([names.get(k,k)+': '+str(v)+'/100' for k,v in gate.get('scores',{}).items()]))
    one=section('01 / YÖNETİM KURULU','İncelenecek karar önerileri' if draft else 'Bugün hangi kararı alıyoruz?', '<p class="summary">'+esc(brief.get('summary','Toplantı tamamlanmadı.'))+'</p>'+warning+gate_html+('<h3>Onaylanmamış karar önerileri</h3>' if draft else '<h3>Öncelikli kararlar</h3>')+items(decision)+('<h3>Başkana sunulan seçenekler</h3>' if draft else '<h3>Başkanın yapacağı işler</h3>')+items(actions)+'<h3>Özel onay gerekenler</h3>'+items(brief.get('approval_requests',[])))
    bars=''.join('<div class="barrow"><span>'+esc(k)+'</span><div class="track"><div class="bar" style="width:'+str(round(100*v/max(1,max(coverage.values()))))+'%"></div></div><b>'+str(v)+'</b></div>' for k,v in coverage.items())
    cards=''.join(card(x.get('topic','Başlık'),x.get('platform','Teyit gerekli'),field('Gözlenen sinyal',x.get('signal'))+field('YNKP için hamle',x.get('action'))+field('Tarih / belirsizlik',x.get('date'))+link(x.get('source_url',''),'Kaynak gönderi / sayfa')) for x in pulse)
    two=section('02 / SOSYAL NABIZ','Ankara ne konuşuyor?',cards or '<p class="muted">Bu çalışmada kaynaklı sosyal gündem başlığı bulunamadı.</p>')
    two+=section('03 / ARAŞTIRMA KAPSAMI','Hangi kanallardan veri geldi?', '<p class="muted">Grafik yalnızca bulunan farklı URL sayısını gösterir. Sıfır, platformda gündem olmadığı anlamına gelmez; kaynak erişimi yetersiz olabilir. Trend veya etkileşim istatistiği değildir.</p>'+bars)
    opp=''.join(card(x.get('name','Fırsat'),x.get('priority','')+' / '+x.get('category',''),field('Neden şimdi?',x.get('why'))+field('İlk hamle',x.get('next_step'))+field('Tarih / durum',x.get('date'))+link(x.get('source_url',''),'Kaynak / kurum sayfası')+('<p>'+link(x['join_url'],'Kamuya açık katılım bağlantısı')+'</p>' if x.get('join_url') else '<p class="muted">Açık katılım bağlantısı teyit edilmedi.</p>')) for x in opportunity)
    learning=brief.get('learning',{})
    if learning:
        mode=lambda k: 'Öğreniyor' if learning.get(k) else 'Veri topluyor'
        lhtml=field('Başkan tercihi',str(learning.get('preference_labels',0))+' etiket · '+mode('preference_trained'))+field('Gerçek saha sonucu',str(learning.get('outcome_labels',0))+' etiket · '+mode('outcome_trained'))+field('Model notu',learning.get('note'))+'<p class="muted">İlk eğitim için her hedefte en az 10 etiket ve iki sınıftan en az ikişer örnek gerekir. Tahmini puan kesin başarı değildir.</p>'
        rows=''.join(card(x.get('name','Fırsat'),('Daha önce görüldü' if x.get('seen_before') else 'Yeni aday')+' · Sıralama '+str(x.get('learning_score','-'))+'/100',field('Geri bildirim kodu',x.get('feedback_id'))+field('Tercih sinyali',str(x['preference_estimate'])+'/100' if x.get('preference_estimate') is not None else 'Henüz eğitim yok')+field('Saha sonucu sinyali',str(x['outcome_estimate'])+'/100' if x.get('outcome_estimate') is not None else 'Henüz eğitim yok')) for x in opportunity if x.get('source_url'))
        learning_html=section('04A / KURUMSAL ÖĞRENME','Seni tanıyan icra ekibi',lhtml+rows)
    else: learning_html=''
    three=section('04 / FIRSAT RADARI','Ulaşılacak topluluklar ve etkinlikler',opp or '<p class="muted">Bu çalışmada fırsat kartı üretilemedi.</p>')
    four=section('05 / İCRA','7 günlük büyüme planı','<h3>Taktikler</h3>'+items(brief.get('tactics',[]))+'<h3>Hedefler / KPI (gerçekleşen sonuç değildir)</h3>'+items(brief.get('kpis',[]))+'<h3>Görev sırası</h3>'+items([t.get('owner','')+' | '+t.get('due_date','')+' | '+t.get('title','') for t in brief.get('tasks',[])]))
    letters=''.join(card(x['institution'],'GÖNDERİLMEDİ / TASLAK',field('Kanal',x.get('channel'))+link(x.get('source_url',''),'Kurumsal kaynak')+field('Konu',x.get('subject'))+'<div class="letter">'+esc(x.get('body',''))+'</div>') for x in brief.get('outreach',[]))
    five=section('06 / İŞ GELİŞTİRME','Kopyala, incele, gönder',letters or '<p class="muted">Hazır iletişim taslağı yok.</p>')
    six=section('07 / STRATEJİ','İcra kurulunun tercih gerekçeleri',items(brief.get('tradeoffs',[])))
    seven=section('08 / KAYNAKLAR','Araştırma kaynakları','<p class="muted">Aracın döndürdüğü bağlantılar; bağımsız doğrulama yerine geçmez.</p>'+'<ol>'+''.join('<li>'+link(u,t)+'</li>' for u,t in src.items())+'</ol>')
    appendix='<section class="appendix"><h2>Toplantı tutanağı</h2>'+''.join('<details><summary>'+esc(m['agent'])+'</summary><p>'+esc(m['body'])+'</p></details>' for m in messages)+'</section>'
    page='<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>YNKP Ankara — İcra Raporu</title><style>'+CSS+'</style></head><body><main>'+top+mhtml+one+two+three+learning_html+four+five+six+seven+appendix+'<div class="footer">YNKP Ankara OS · İç kullanım · E-posta ve görevler taslaktır, dış eylem gerçekleştirilmemiştir.</div></main></body></html>'
    path=out/'dashboard.html';path.write_text(page,encoding='utf-8')
    return path

def make_pdf(path):
    browser=next((p for n in ('google-chrome','google-chrome-stable','chromium','chromium-browser') if (p:=shutil.which(n))),None)
    if not browser: return None
    pdf=path.with_name('ynkp-icra-raporu.pdf')
    try:
        with tempfile.TemporaryDirectory() as profile:
            result=subprocess.run([browser,'--headless','--disable-gpu','--disable-dev-shm-usage','--no-sandbox','--no-pdf-header-footer','--disable-background-networking','--no-first-run','--user-data-dir='+profile,'--print-to-pdf='+str(pdf.resolve()),path.resolve().as_uri()],capture_output=True,timeout=40)
        if result.returncode==0 and pdf.is_file() and pdf.read_bytes().startswith(b'%PDF'): return pdf
    except (OSError,subprocess.TimeoutExpired): pass
    if pdf.exists(): pdf.unlink()
    print('PDF oluşturulamadı; HTML raporu korundu.')
    return None

def telegram_document(token,chat,path):
    boundary='ynkp'+uuid.uuid4().hex
    data=b''
    for k,v in [('chat_id',chat),('caption','YNKP Ankara | Görsel icra raporu')]:
        data+=('--'+boundary+'\r\nContent-Disposition: form-data; name="'+k+'"\r\n\r\n'+str(v)+'\r\n').encode()
    mime='application/pdf' if path.suffix=='.pdf' else 'text/html'
    data+=('--'+boundary+'\r\nContent-Disposition: form-data; name="document"; filename="'+path.name+'"\r\nContent-Type: '+mime+'\r\n\r\n').encode()+path.read_bytes()+('\r\n--'+boundary+'--\r\n').encode()
    req=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendDocument',data=data,headers={'Content-Type':'multipart/form-data; boundary='+boundary},method='POST')
    try:
        with urllib.request.urlopen(req,timeout=60) as response:
            import json
            if not json.loads(response.read()).get('ok'): raise RuntimeError('Telegram belge gönderimi başarısız.')
    except Exception:
        raise RuntimeError('Telegram belge gönderimi başarısız; GitHub artifact kontrol edilmeli.') from None
