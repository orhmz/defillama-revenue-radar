# V2 — otomatik araştırma ve bakım geliştirmesi

**Tamamlandı ilan edilmedi; canlıya geçiş kapıları açık.** Güncel uygulama
[72115dc](https://github.com/orhmz/defillama-revenue-radar/commit/72115dc2822a6c1c2155930f55dab72e6dcf45a9),
önceki altyapı commit'i [9b64c78](https://github.com/orhmz/defillama-revenue-radar/commit/9b64c784c99b9159e300fd7ed1e25b83e8b14c0f).
[Tek kabul matrisi](holders-v2-acceptance.json) ve
[yapılandırılmış gerçek kanıt](../evidence/holders-v2/automation-development-2026-12-14.json)
sonraki oturumun başlangıç checkpoint'idir.

## Somut değişiklikler

- Bütün protokol evreni için kalıcı kimlik keşfi, yedi durum sınıfı, exact ID/ağ/adres
  doğrulaması, öncelik kuyruğu, bounded araştırma, cache, retry ve migration geçmişi.
  Adaylar otomatik reviewed sayılmaz. İncelenmiş resmî binding + bağımsız metadata +
  doğru RPC token/mint kontrolü gerekir. PUMP için resmî tablonun token satırı ve
  Solana ifadesi semantik olarak pinlenir; scriptler okunup çalıştırılmaz.
- Fiyat/arz alanları ve exact-contract CoinGecko alternatifi; havuz hacmi ile
  aggregate hacim ayrı. Aynı tokenın piyasa gözlemi paylaşılır, protokol gelirleri
  birleştirilmez. API hatası gelir ledger'ının kalıcı kaydını engellemez.
- Ağ yeteneklerinin RPC ile yenilenmesi, resmî mekanizma belgesi değişiklik kuyruğu,
  sağlık preflight'ı, kapsam düşüşünde durdurma, checksum'lı redo journal ve
  bağımsız process restart. Eski gap review dosyaları tam Git geçmişinden kurtarılır.
- Kod SHA, önceki state SHA, run URL, test sonucu, kapsam ve teslimat durumu kalıcı
  run manifestine yazılır. Sonuç state SHA'sı commit-receipt artefaktıyla eşleştirilir.
- State yazan workflow ayrıca PR #35'in açık/draft olduğunu, head SHA ve preview
  ref'inin beklenen kod olduğunu kontrol eder. Main ve canlı workflow'lar değişmedi.

## Gerçek doğrulama ve kapsam

**215 test** ve güncel uygulamanın tüm GitHub kontrolleri başarılı.
[Unit CI](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49348021334),
[market/on-chain CI](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49348021436),
[read-only restart](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49348021477).
Bu testler fiziksel cihaz teslimatı veya bütün gelir mekanizmalarının kanıtı değildir.

[Gerçek state yazma](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49348007358)
ve [ayrı run ile tekrar](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49348543804)
başarılı. Son state
[`8cef040`](https://github.com/orhmz/defillama-revenue-radar/commit/8cef040b4960af3c7aefe63d6aca08288470e0ee):
veri günü 13 Aralık, **117 olay değişmeden korundu; 0 üretim uygunluğu**.

17:30 UTC run snapshot'ında **1.368 protokolün tamamı sınıflandırıldı**:
21 Verified, 766 Pending review, 289 Insufficient evidence, 292 Unsupported network.
Verified kapsamı **7 token**: AAVE, CAKE, UNI, CVX, PENDLE, RAY, PUMP.
Eski GMX kayıtları silinmedi; güncel RPC kontrolü tamamlanamadığından yeni türetilmiş
registry'ye alınmadı. 1.347 kayıt doğrulanmış değildir.

Son run'da **21/21 temel market eşleşmesi** başarılı; beş protokol eşleşmesinin arz
alanları eksik, dolayısıyla `acceptance_status=incomplete`. Önceki run'da sağlayıcı
engeli nedeniyle eksik kapsam daha genişti; bu değişkenlik gizlenmez. Geçerli
14 günlük geçmiş **998/1.368**, eksik/geçersiz **370**; negatif Hegic gözlemleri
sıfıra dönüştürülmedi. Kaynak revizyonu ile yeni sinyal aynı şey değildir.

İki eski gap incelemesi iki Git commit'inden kurtarıldı; reddedilen dosya yok.
**Teslim edilmiş bildirim olarak aktarılan kayıt: 0.**

## Gerçek tekrarın yakaladığı ikinci hata

İlk geliştirme run'ını izleyen `49346689070`, sıfır HTTP isteğiyle provider cooldown'a
takılan bazı işleri deneme sayıyordu. Ayrıca tek tokenın 404/schema hatası host
genelinde circuit breaker açabiliyordu. `72115dc` bunları resource/provider olarak
ayırır; request yapılmayan ertelemeyi deneme saymaz; Retry-After sayısını ve HTTP
tarihini korur. 12 eski sayaç, önceki kayıtlar checksum'lı geçmişte saklanarak
düzeltildi; ayrıca bir kayıt yeni PUMP binding incelemesiyle eski geçmişine taşındı.
İkinci güncel run düzeltmeyi tekrarlamadı. Gerçek araştırma denemesi bulunan kayıt
sayısı 18; sadece kuyruğa bakılan kayıtlar bu sayıya eklenmez.

## Açık kabul kapıları

Öncelikli kimlik kapsamı ve fon akışı/burn/dağıtım kanıtları genişletilmeli.
Üç resmî mekanizma dokümanı izleniyor; bunlar gerçekleşmiş işlem kanıtı değildir.
Robinhood/Elysium market desteği yok; Elysium RPC erişimi ve Arbitrum token
kontratı için kullanılan historical-state RPC erişimi sorunlu.

Mevcut altı saatlik task korunuyor. Önceki kodda planlı mesaj sonrası
`49343763792` doğrulandı; güncel kodda push tetikleyicisi ve manuel tekrar gerçek
çalıştı. Güncel kodun bir sonraki bağımsız zamanlanmış çalışması ayrıca gözlenecek.
Manuel dispatch tek başına bağımsız schedule kanıtı değildir.

ChatGPT geçmişi araçta boş/kısmi, cihaz teslimatı `unknown`. Mevcut canary marker'ı
tekrar gönderilmedi. Gerçek teslimat ve tam tarihsel teslimat aktarımı kapanmadı.
Genel otonom kod yazan/düzelten executor yok; deterministik cache/journal kurtarması,
regresyon/CI kapıları ve kalıcı geliştirme matrisi var. Bunların kapsamı aynı değildir.

PR #35 draft; merge/deploy yok. Main `f9517f0` ve canlı radar dosyaları korunuyor.
