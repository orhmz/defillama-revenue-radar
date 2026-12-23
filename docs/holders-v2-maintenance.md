# V2 kalıcı geliştirme ve bakım checkpoint'i

Tek güncel iş/kabul kaydı: [holders-v2-acceptance.json](holders-v2-acceptance.json).
Bu dosya iş ID, bağımlılık, son deneme, kök neden, değişiklik, test, commit/CI/kanıt
ve kalan engeli içerir. `release_accepted=false`; preview bildirimi kapalıdır.
Eski ilerleme günlükleri tarihsel kanıttır; güncel iş durumu yerine kullanılmaz.

## Kimlik ve kaynak güveni

`holders_research` güncel holders evreninin tüm protokol ID'lerini sınıflandırır.
DeFiLlama adres alanı aday kaynağıdır; ticker/name join yapılmaz. Önce yeni sinyaller,
sonra holders geliri ve kalan evren işlenir. Her taramada en çok sekiz benzersiz token işi
araştırılır: CoinGecko contract endpoint ve DexScreener exact network/base address.
Bulunan proje bağlantıları güvenilmeyen araştırma ipuçları olarak saklanır; otomatik
olarak ziyaret edilmez veya resmî kaynak kabul edilmez. Her exact chain/adres/policy için iki gerçek ağ denemesi
ve en az bir gün bekleme vardır; sonraki deneme metadata/policy değişikliği ister.

Reviewed doğrulama kapısı: **açık protokol ID/ağ/adres bağı + incelenmiş resmî
belgenin SHA256 sürümü + bağımsız DeFiLlama tam adresi + doğru ağdaki RPC token
kontratı/mint gözlemi**. `config/holders-research-sources.json` bu resmî bağları
taşır. Aday veya haricî metin bu kuralları kendisi değiştiremez. Belgede değişiklik
olursa eski kanıt korunur, yeni sürüm incelemeye düşer. “No token” yalnız açık resmî
kanıtla kullanılabilir; boş metadata/token ticker kanıt değildir. Migration ve
bridge adresleri canonical tokenın yerine otomatik geçirilmez. Token formu
bilinmiyorsa `unknown` kalır; canonical ERC20, ağın native gas coin'i demek değildir.

`holders-research.json` evren/kuyruk/geçmiş/ağ yetenekleri; `holders-research-cache.json`
bounded cache ve retry; `holders-research-registry.json` yalnız güncel kanıt
kapılarından geçen türetilmiş kayıtları tutar. Eski elle incelenmiş registry korunur.
Arşiv checksum'ı veya türetilmiş registry bağı bozuksa kullanım reddedilir.

## Çalışma ve kalıcı kayıt

İzole `holders-capture-preview.yml` mevcut V2 task tarafından tetiklenir. Main
değişmez; preview dalına cron eklemek bağımsız GitHub schedule oluşturmaz.
Her run: gerçek test → tam Git gap geçmişi → kaynak capture → health preflight →
kimlik araştırma → gelir ledger advance → aynı gün repeat → ayrı market audit →
bağımsız Python restart → run manifest → mekanizma belge watch → preview state push.

Piyasa sağlayıcısı hatası geçerli gelir olayını silmez. State push sonrasında
kritik sağlayıcı hatası run'ı başarısız işaretler; eksik enrichment başarı diye
sunulmaz. Gölge run'ın teknik başarısı release kabulü değildir. Kaynak 20%'den
fazla evren veya kullanılabilir geçmiş kaybederse checkpoint öncesi durulur.
Eksik/negatif geçmiş, geç gelen revizyon, retrospective aday ve yeni olay ayrı kalır.

`holders-run-history.json` kod SHA, önceki state SHA, run URL, zamanlar, kaynak,
kapsam, olay sayıları, gerçek test sonucu ve teslimat durumunu tutar. Bir commit
kendi SHA'sını kendi içeriğinde taşıyamayacağı için sonuç state SHA'sı
**commit-receipt.json GitHub artefaktında** yer alır; run kaydı onu açıkça işaret eder.
Artefakt saklama süresi 30 gündür; run manifesti state Git geçmişinde kalıcıdır.

Likidite ve havuz hacmi “selected pool” olarak kalır. CoinGecko aggregate hacmi
ayrı alandır. Fiyat/arz/valuation kaynak ve zamanları alan bazında saklanır. Eksik
arz sıfır veya limitsiz sayılmaz. Aynı tokenın fiyat gözlemi paylaşılır; protokollerin
gelirleri veya revenue/FDV oranları birleştirilmez. Core market kontrolü ile bütün
istenen piyasa alanlarının kabulü ayrı durum alanlarıdır.

## Güvenli kurtarma ve düzeltme yolu

Otomatik güvenli eylemler: bounded HTTP retry/backoff, sağlayıcı circuit breaker,
onaylı alternatif sağlayıcı, checksum bozuk cache'in yeniden sorgulanması,
POSIX kilit/fsync/checksum'lı redo journal'ın tamamlanması, idempotent tekrar ve
Git geçmişindeki gap incelemelerini ayrı arşive kurtarma. Ledger ve bildirim geçmişi
eksik/bozuksa sıfırlanmaz; doğrulanmamış eski yedeğe kör rollback yapılmaz.

Yazılım hatasında: matriste sabit görev ID aç → gerçek başarısızlık/fingerprint
kaydet → offline regresyonla yeniden üret → yalnız V2 düzeltmesi → ilgili testler
ve bütün regresyon → gerçek CI → gerektiğinde gerçek state/restart → commit ve
kanıtı matrise ekle. Aynı kaynak/koşul değişmeden takılmış iş tekrar sıfırdan
çalıştırılmaz. Başka bağımsız işe geçilir. CI/health sistemi kendi kendine kod
üreten veya prod deploy eden bir ajan değildir; genel otomatik kod düzeltme
executor'ı henüz yoktur. Bu kapı tamamlanmış sayılmaz.

## Kapanmayan dış kanıtlar

Mekanizma watch, resmî iddia/değişiklik kuyruğudur; swap veya transferi otomatik
revenue-funded buyback/burn/dağıtım saymaz. Tam fon akışları ayrı kanıt ister.
Canary rezervasyonu, görev sonucunun üretilmesi ve cihaz teslimatı farklıdır.
Mevcut marker tekrar gönderilmez; araçlar receipt sağlamıyorsa teslimat unknown
kalır. Gerçek ChatGPT geçmişi yerine GitHub `dailyRevenue` yayınları içeri alınmaz.


## 15 Aralık ek bakım kontrolleri

`holders_ci_health` son 100 V2 branch run'ını okur; API hatasında eski kayıtlar korunur
ama kontrol başarılı sayılmaz. `holders-ci-health.json` checksum'lı, run/attempt anahtarlı
kalıcı hata kuyruğudur. Kuyruk kod değiştirme veya deploy yetkisi vermez; sonraki başarılı
run kök nedenin çözüldüğünü kanıtlamaz. Tam tarihçenin tarandığı iddia edilmez.

`holders_shadow` CoinGecko ham yanıtlarını ve retry durumunu mevcut kalıcı cache üzerinden
kullanır. Her kullanımda market quote tarihi tekrar kontrol edilir. DexScreener havuz verisi
bu cache ile yeni zaman damgası verilerek sunulmaz. HTTP 404 kaynak/token kapsamındadır;
429 ve sağlayıcı kesintileri sağlayıcı kapsamında sınırlandırılır. Eksik arz eksik kalır.

Güncel kabul ve devam noktası `docs/holders-v2-acceptance.json`; gerçek state/run/artefakt
kanıtı `evidence/holders-v2/acceptance-2026-12-15.json` içindedir.

## İncelenmiş aile ve Markdown kapsamı

Tam parent ID ve incelenmiş HTTPS hostname ailesi yeni ürünleri yakalar; adres/ağ ve resmî/RPC kanıt kapıları her üründe ayrıca uygulanır. Aynı token ipucunun paylaşılması sahiplik onayı paylaşmaz. Token kuyruğu `holders-research.json.token_discovery` içinde policy anahtarıyla korunur. Yeni token veya incelenmiş policy değişikliği eski kaydı silmeden yeni iş açar.

Resmî Markdown için açık `.md` kaynağının incelenmiş bölümünün tamamı pinlenir. GitBook agent metni veri olarak kalır. Bölüm içindeki yeni migration uyarısı, ağ veya adres değişikliği doğrulamayı durdurur. GitHub guard ve CI gözlemi mevcut workflow tokenını yalnız iki incelenmiş GET adresinde kullanır; redirect ve mutasyonlar reddedilir.

## Tam belge değişimi ile token kimliği ayrımı

UNI token-list timestamp ve Aave başka varlık sabitleri kimlik alanı değildir. Yalnız incelenmiş kaynak kuralında alan/bölüm seçimi yapılır; aday kaynağı yeni projeksiyonu kendisi oluşturamaz. İlgili token adı/sembolü/adres/ağ/decimals değişimi veya ambiguity doğrulamayı durdurur. Ham kaynak SHA her gerçek okumada arşivlenir. Sağlayıcı erişimi ve tam fon akışı ayrı kabul kapılarıdır.

## Aero makale ve Venice kimlik kanıtı

Aero upgrade sayfasında tek article, tek h1, makalenin bütün metni ve bütün href'ler incelenmiş projeksiyona bağlıdır. Script/style ve article dışı chrome kimlik alanı değildir; değişen uyarı/oran/tarih/link inceleme gerektirir. Tam makale dışından bulunan yeni iddia self-approve edilmez. Venice VVV için Base header + exact token table row, metadata exact ID/adres ve finalized token RPC kapıları zorunludur; DIEM/sVVV ile eşleşmez.

## V2 özel Solana arşiv erişimi

GitHub repository secret `HOLDERS_V2_SOLANA_ARCHIVE_RPC`, mevcut Helius mainnet endpoint URL'sidir. Değeri sohbete, komut satırı argümanına veya Git'e yazmayın. `holders-market-validation.yml` yalnız iki on-chain adımına env olarak geçirir; `--require-archive` eksik/bozuk credential durumunda fail-closed çalışır. Geçerli private ayarında public fallback yok. Yeni sağlayıcı/URL biçimi ayrı kaynak ve güvenlik incelemesi ister. Anahtar yenilemesi GitHub secret üzerinde yapılır; kod/registry/state'e kopyalanmaz. Eski başarısız CI kayıtları korunur.
