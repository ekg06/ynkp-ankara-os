# V1.6 — Öğrenen icra kurulu

Yerel, düzenlileştirilmiş lojistik regresyon (Python standart kütüphanesi) iki ayrı model eğitir: başkan tercihi (approve/reject) ve gerçekleşen saha sonucu (positive/negative). Fırsatın adı/kategorisi, kaynak platformu ve açık katılım bağlantısı gibi özellikler kullanılır. Her hedef için en az 10 etiket ve iki sınıftan en az ikişer örnek gerekir; aksi halde şeffaf kural tabanlı sıralama kullanılır. Her toplantıda son 500 nottan çıkarılan benzersiz geri bildirimlerle yeniden eğitim yapılır; en son geçerli tercih ve sonuç ayrı tutulur. Son 60 tamamlanan rapordan geçmiş fırsatlar tanınır; son 14 rapordan ve son geri bildirimlerden ajanlara bağlam verilir. Kaynaklı adaylar daima öndedir; yeni bir kaynaklı adayın görünürlüğü korunur. Puanlar sıralama sinyalidir, kalibre edilmiş başarı olasılığı değildir. Yapay zekânın kendi kalite puanı eğitim etiketi yapılmaz. Ek model API çağrısı, abonelik, tablo veya SQL kurulumu yoktur.

Geri bildirim: Actions → YNKP AI Yonetim Kurulu → Run workflow → mode=feedback. Rapor tarihi, PDF/Telegram'daki 12 karakterli fırsat kodu, tercih ve/veya gözlemlenmiş saha sonucu seçilir; kısa gerekçe isteğe bağlıdır. Henüz gerçekleşmemiş sonuç için none seçin. Yalnızca CEO onaylı kaynaklı fırsatlar kabul edilir; geri bildirim üçüncü kişiye mesaj göndermez veya görev icra etmez. Notları kişisel veri içermeden yazın. Veriler mevcut özel ynkp_notes tablosunda JSON olarak tutulur. Demo gerçek eğitim verisi üretmez. Testler Actions demo çalıştırmasında doğrulanır; bu sürümün canlı performansı ve gerçek veriyle genelleme başarısı henüz doğrulanmamıştır.

---

# V1.5 — CEO son kalite kapısı

CEO taslağı tamamlandıktan ve kaynak URL'leri kontrol edildikten sonra ayrı bir model çağrısı ile son teslimat değerlendirmesi yapılır. Kanıt, uygulanabilirlik, etki, özgünlük ve teslimat hazırlığı 0–100 puanlanır. Geçiş için CEO'nun açık onayı, ortalama en az 85, her kriter en az 75 ve kodun somut teslimat kontrolleri gerekir. En az iki farklı isimli kaynaklı fırsat, üç tarihli görev, üç karar, iki taktik, en az bir kaynaklı iş birliği metni, KPI ve stratejik tercih gerekçeleri beklenir. Puanlar modelin iç değerlendirmesidir, bağımsız doğrulama değildir.

Ret durumunda bir hedefli ek web araştırması, bir CEO revizyonu ve yeniden son kalite kontrolü yapılır; toplam en fazla 17 model çağrısı ve üç arama. İlk seferde onaylanırsa 14 çağrı, iki arama. Her çağrı mevcut 0.40 USD/gün ve 12 USD/ay bütçe kontrolünden geçer. Bütçe yetmezse revizyon tamamlanmayabilir. İkinci ret veya servis/bütçe hatasında onaylanmamış öneriler, e-posta taslakları ve rapor eki Telegram'a gönderilmez; yalnızca kısa durum bildirimi gelir. Taslak, tutanak ve değerlendirmeler özel Supabase/Actions kayıtlarında saklanır. Onaylanmamış görevler görev havuzuna eklenmez. CEO onayı harici iletişim veya harcama izni değildir. Günlük tek toplantı ve bütçe kontrolü korunur. Yeni mocked testler demo çalışmasında koşar; canlı performans henüz doğrulanmamıştır.

---

# V1.4 — Ankara Executive Intelligence

Her gün iki ayrı web araştırması: CIO (X, Threads, Reddit, LinkedIn, yerel haber ve etkinlik takvimleri), CBO (Instagram, açık WhatsApp/Telegram davetleri, Facebook, Meetup, üniversite kulüpleri, organizatörler ve bilet platformları). Günlük odak haftalık rotasyonla değişir. Bu, kamuya açık web aramasıdır; platformların tüm akışlarına, kapalı gruplara veya ücretli sosyal dinleme API'lerine erişim anlamına gelmez. Kaynak URL'leri araç çıktısıyla eşleştirilir; bu bağımsız doğrulama değildir. Kaynak bulunmayan başlık ve açık davetler teyit gerekli olarak gösterilir. Kanal grafiği farklı kaynak URL'lerinin sayısıdır, platform trend veya etkileşim metriği değildir.

Telegram'da kısa biçimlendirilmiş brifing, en fazla iki kopyalanabilir iş birliği taslağı ve görsel rapor eki gönderilir. GitHub runner'da mevcut Chrome/Chromium ile PDF oluşturulması denenir; başarısızsa HTML eki kullanılır. Artifact içinde dashboard.html, report.json, icra_dosyasi.txt ve mümkünse ynkp-icra-raporu.pdf vardır. HTML'de ayrıntılı tutanak açılır kapanır. PDF, karar ve fırsat odaklıdır. Rapor bütçe veya model hatasında kısmi olarak işaretlenir. Ek yazılım aboneliği yok; 13 model çağrısına kadar mevcut plan ve 2 arama korunur, ancak çıktı token sınırı yükseltildiği için kullanım maliyeti değişebilir; mevcut 0.40 USD/gün ve 12 USD/ay yazılım bütçe kontrolü korunur. Demo örnek veridir, API çağrısı ve Telegram gönderimi yapmaz. Yeni testler GitHub Actions demo koşusunda doğrulanmalıdır.

---

# V1.3 — İcra kurulu

10 uzman rol; T1: 9 uzman öneri ve eleştiri, T2: CGO/CBO/COO karşılıklı itiraz ve revizyon, T3: CEO nihai tercih ve teslimat. Toplam en fazla 13 model çağrısı, iki web araması (CIO ve CBO, her biri en fazla bir araç çağrısı). Tüm konuşmalar Supabase'e kaydedilir. Telegram'da strateji, taktikler, KPI, başkanın aksiyonları, kurum özelinde e-posta/DM taslakları ve kaynaklı araştırma ayrı bölümlerde iletilir; artifact içinde icra_dosyasi.txt, dashboard.html ve report.json bulunur. Taslaklar gönderilmez, görevler dış dünyada yürütülmez. Kaynaksız kanal ve bağlantılar teyit gerektirir. Eksik CEO raporu needs_review olarak işaretlenir. Bütçe sınırında süreç durur; kısmi rapor gönderilmeye çalışılır. Mevcut 0.40 USD/gün ve 12 USD/ay tahmini kullanım limitleri ve günlük tek toplantı kuralı korunur. Yeni yerel/mocked testler gerçek model kalitesini kanıtlamaz. Aşağıdaki eski kurulum rehberi halen geçerli olmakla birlikte çağrı sayısı ve rapor formatı için bu V1.3 notu geçerlidir.

---

# YNKP Ankara OS · V1.0

10 yapay zekâ rolü, sırayla birbirinin görüşünü okuyarak günlük yönetim toplantısı yapar. CIO internet araması yapar; denetim ajanı itiraz eder; CEO yapılandırılmış karar ve görev önerileri üretir. Supabase toplantı tutanağını, görevleri ve kullanım defterini saklar. Telegram isteğe bağlı olarak brifing gönderir. Bu sürüm harici kişilere mesaj göndermez veya para harcamaz.

## 1. GitHub — ücretsiz demo
1. https://github.com/new adresinde `ynkp-ankara-os` isimli **Private** repository aç. README eklemek zorunlu değil.
2. ZIP'i aç. İçindeki dosya ve klasörleri repository köküne yükle. `.github/workflows/board.yml` görünmeyen klasör olabilir; GitHub web arayüzünde Add file > Create new file ile tam yolu yazarak dosyayı elle oluşturabilirsin. Mac'te Finder'da Cmd+Shift+. gizli dosyaları gösterir. `.gitignore` da kökte olmalı. ZIP dosyasının kendisini yükleme.
3. Actions > YNKP AI Yonetim Kurulu > Run workflow > `demo` > Run workflow. Gerekirse Actions'ı etkinleştir. Son çalışmanın Artifacts alanından `ynkp-report` indir, `dashboard.html` aç. Demo gerçek AI veya arama kullanmaz ve anahtar istemez.

## 2. Supabase — kalıcı hafıza
1. https://supabase.com/dashboard adresinden önceki uygulamalardan ayrı bir proje aç: `ynkp-ankara`. Free plan uygunsa seç; ücretli plana geçme. Mevcut boş ücretsiz proje kotanı kontrol et.
2. SQL Editor > New query. `supabase/schema.sql` dosyasının tamamını yapıştırıp Run'a bas. Bu script yalnızca `ynkp_` tablolarını oluşturur. RLS etkin, istemci erişimi kapalı; yalnızca sunucu secret key erişebilir.
3. Project URL ve Settings > API Keys içindeki `sb_secret_...` secret key'i al. Eski projelerde service_role key de desteklenir. Secret key'i hiçbir zaman tarayıcı koduna veya sohbete koyma.

## 3. OpenAI API — ayrı bütçe
1. https://platform.openai.com/ adresinde ayrı bir API project oluştur ve proje API key üret. Model `gpt-6.1-terra` erişimin olduğundan emin ol.
2. API Billing'de ödeme yöntemini ekle; varsa düşük başlangıç kredisi (ör. 5 USD) al, otomatik yüklemeyi kapat. Kredi biterse sistem çalışmayı durdurabilir. Proje bütçe uyarısını 12 USD ayarla; bunun tek başına sert bir limit olmadığını unutma.
3. GitHub repository > Settings > Secrets and variables > Actions > Secrets > New repository secret. Aşağıdaki isimleri birebir kullan:

| Secret | Değer |
|---|---|
| `OPENAI_API_KEY` | OpenAI proje anahtarı |
| `SUPABASE_URL` | Supabase proje URL'si (https://...supabase.co) |
| `SUPABASE_SECRET_KEY` | Supabase secret key |
| `TELEGRAM_BOT_TOKEN` | İsteğe bağlı, BotFather'dan |
| `TELEGRAM_CHAT_ID` | İsteğe bağlı, kendi özel sohbet ID'n |

Anahtarları kod dosyalarına yazma, paylaşma veya ekran görüntüsüyle gönderme.

## 4. İsteğe bağlı Telegram
https://t.me/BotFather üzerinden `/newbot` ile bot oluştur. Botun özel sohbetini açıp `/start` gönder. Kendi bilgisayarında Telegram Bot API `getUpdates` çağrısı ile `message.chat.id` değerini bul (token'ı üçüncü taraf sitelere gönderme). Örnek terminal komutu: `read -rs TOKEN; echo; curl -s "https://api.telegram.org/bot${TOKEN}/getUpdates"; unset TOKEN` (token terminalde görünmeden girilir). Bu iki secret olmadan rapor yalnızca GitHub artifact ve Supabase'de olur. Telegram yalnızca başkana brifing gönderir; onay düğmesi bu sürümde yoktur.

## 5. Gerçek çalışma
1. GitHub Settings > Secrets and variables > Actions > Variables > New repository variable: `LIVE_ENABLED` = `true`. Varsayılan kapalıdır. Bunu sadece tüm secret'lar ve SQL hazır olduğunda yap.
2. Actions > Run workflow > `live`. İlk gerçek toplantının tutanağını ve Supabase tablolarını kontrol et. API model veya araç erişimi sorununda Actions log'undaki HTTP kodunu paylaş, secret'ları paylaşma.
3. Başarılı olunca her gün Türkiye saatiyle 17:17 civarı otomatik çalışır (GitHub yoğunluğunda gecikme olabilir). `LIVE_ENABLED=false` yaparak ücretli çalışmaları durdur. Çalışmakta olan işi gerekirse Actions'tan iptal et.

## Bütçe ve güvenlik
- API için 12 USD/ay, 0.40 USD/gün muhafazakâr uygulama limiti. 1.000 TL toplam hedefi içinde kur/vergi ve diğer giderler için pay bırakır. 12 USD'nin TL karşılığını ve vergi durumunu düzenli kontrol et. config.json'dan limitleri azaltabilirsin; kodda üst sınırlar sabittir.
- Her çağrıdan önce veritabanında atomik rezervasyon: araştırma 0.12 USD, diğer çağrılar 0.03 USD. Başarılı çağrıda bildirilen token ve arama sayısıyla tutar güncellenir. Fiyat varsayımı 1M giriş 1 USD, çıkış 5 USD, arama 0.01 USD. Fiyat değişirse kodu güncelle. Belirsiz/başarısız çağrıda rezervasyon tutulur. Sağlayıcı faturası esastır; tek çağrının tahmini aşması, vergi/kur, fiyat değişikliği, başka API kullanımı veya dış altyapı maliyeti nedeniyle mutlak 1.000 TL garantisi yoktur. Tek çağrı rezervasyonunu aşarsa yeni çağrılar durur. Ücretli retry yoktur.
- Günde bir toplantı (10 çağrı, bir web araması için araç çağrısı limiti), en fazla 5 görev. Aynı gün ikinci çalıştırma ücretli çağrı yapmaz. Başarısız toplantıda da günlük kayıt korunur; aynı gün tekrar açmak için geliştirici incelemesi gerekir, sırf tekrar çalıştırmak için kayıt silme.
- Başkandan gelen yeni hedefi `config.json` içindeki `goal` alanında değiştir. Supabase Table Editor > `ynkp_notes` içine başkan notu ekleyebilirsin (kişisel veya gizli veri koyma). Ajanlar son üç tamamlanmış toplantı brifingi ve son beş notu okur. Tüm geçmiş mesajlar saklanır, fakat tamamı modele gönderilmez.
- `ynkp_tasks` görev önerileri ve `status` alanı; tüm görevler başkan onayı gerektirir. Ajanlar görevleri otomatik yerine getirmez; sonraki sürüm görev yürütme ve onay ekranıdır. Dış iletişim, etkinlik rezervasyonu ve para harcama kodda yoktur.
- GitHub artifact özel repo erişimine tabidir, 14 gün saklanır. Supabase ve GitHub ücretsiz plan limitleri ayrıca kontrol edilmelidir. Canlı, web üzerinde girişli yönetim paneli bu pakette yoktur.

## Yerel test
Python 3.11+ (ek bağımlılık yok): `python -m unittest -v` ve `python main.py --mode demo`. `output/dashboard.html` aç.

Yerel testler gerçek servis bağlantısı kullanmaz. Gerçek API ve Supabase şeması kullanıcı hesabında ilk canlı koşuda doğrulanmalıdır.

Resmi belgeler: https://developers.openai.com/api/docs/models/gpt-6.1-terra ; https://developers.openai.com/api/docs/pricing ; https://developers.openai.com/api/docs/guides/tools-web-search ; https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets ; https://supabase.com/docs/guides/getting-started/api-keys
