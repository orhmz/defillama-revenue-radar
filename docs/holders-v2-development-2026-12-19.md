# V2 geliştirme checkpoint'i — 19 Aralık 2026

Güncel uygulama [4493979](https://github.com/orhmz/defillama-revenue-radar/commit/4493979c08d8a79e358eef109583217cd386b6a3), state `d83660e25fd6116cea50aec259ace2f60628893a`. **286 test**, son uygulamada **7/7 gerçek CI**, önceki a6b6634 uygulamasında **8/8 CI** başarılı. Kabul tamamlanmadı.

## Kapatılan işler

[fb8b6f9](https://github.com/orhmz/defillama-revenue-radar/commit/fb8b6f97e8711e28e7e54f23e96240f32c0c14da): Aero migration sayfasının eski ve güncel **makalesinin tamamı ve bağlantıları aynı**; ham HTML değişmiş. Tam makale metni, tek h1 ve linkler pinlendi; site chrome/script/style değişimi tek başına kimliği düşürmez. Eklenen uyarı, dönüşüm oranı, tarih, kaldırılan içerik veya retarget edilen link doğrulamayı durdurur. İki Aero kimliği ve beş legacy migration sınıflandırması gerçek çalışmada geri kazanıldı. Sekiz yeni offline regresyon.

[a6b6634](https://github.com/orhmz/defillama-revenue-radar/commit/a6b6634969d242b44f0b76852bafec12e4ec7fca): Öncelikli Venice protokol ID7891 için VVV Base kontratı resmî [doküman tablosu](https://docs.venice.ai/overview/vvv-diem), bağımsız exact-ID/adres metadata ve finalized Base RPC ile doğrulandı. VVV adresi `0xacfe6019ed1a7dc6f7b508c02d1b04ec88cc21bf`; DIEM ve sVVV ayrı tutuldu. İki yeni offline sınır testi. Staking emissions / compute credit açıklaması nakit gelir veya buyback fon akışı kanıtı sayılmadı.

[4493979](https://github.com/orhmz/defillama-revenue-radar/commit/4493979c08d8a79e358eef109583217cd386b6a3): Eski Aero migration notundaki kaynakla desteklenmeyen xAERO receipt ifadesi kaldırıldı. Kaynakta açıkça geçen sAERO staking ayrımı kaydedildi; eski kayıt Git/state tarihçesinde korunur. Bu düzeltme migration işleminin gerçekleştiğini kanıtlamaz.

## Gerçek doğrulama

| Ölçü | Son state |
| --- | ---: |
| Sınıflandırılan protokol | 1384 |
| Verified eşleşme / benzersiz token | 36 / 15 |
| Pending / insufficient / unsupported / migrated | 748 / 300 / 295 / 5 |
| Preview olay / uygun bildirim | 137 / 0 |
| Son veri günü | 2026-12-18 |
| Tam geçmiş / eksik-geçersiz geçmiş | 1010 / 374 |
| Core market / eksik geniş arz kapsamı | 36/36 / 36 eşleşme |

[İlk Venice state](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50537951013) ve [ayrı tekrar](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50538063384) başarılı. [Son migration-claim düzeltmesi state](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50538143488) de başarılı. Üç ledger byte olarak aynı; mevcut olaylar silinmedi, yinelenen olay/bildirim oluşmadı. Ayrı Python process restart da her run'da doğrulandı.

[Makinece okunur CI/state kanıtı](../evidence/holders-v2/research-acceptance-2026-12-19.json), [Aero makale kanıtı](../evidence/holders-v2/official/aero-article-review.json), [Venice kimlik kanıtı](../evidence/holders-v2/official/venice-identity-review.json).

## Dış erişim ve açık kabul kapıları

Solana publicnode gerçek sorguda hem eski status hem getTransaction için null döndürdü. Resmî [OnFinality Solana sayfasında](https://onfinality.io/en/networks/solana) belirtilen alternatif public endpoint denendi; genesis/status/transaction sorguları HTTP429 aldı, sağlayıcı olarak eklenmedi. [Gerçek erişim kaydı](../evidence/holders-v2/rpc-provider-access-review.json). Güncel CI'nın mevcut sağlayıcılarla geçmesi kalıcı arşiv erişim garantisi değildir; önceki başarısız run'lar korunur. İstikrarlı arşiv erişimi için gerekli geçmiş slotlarını sunan kimlik doğrulamalı RPC erişimi sağlanırsa önce kapsamı doğrulanmalı, erişim bilgisi güvenli secret olarak entegre edilmelidir. Anahtar sohbete veya Git'e yazılmamalı.

1348 protokol Verified değil. Tüm 36 market eşleşmesinin circulating/max supply alanları son state'te eksik; eksikler sıfır sayılmıyor, geniş market kabulü incomplete. Gelir kaynağı/buyback/burn/dağıtımın tam fon izi ve gerçek ChatGPT cihaz teslimatı açık. Canary reserved_before_result durumunda tekrar gönderilmedi. Son uygulamanın bağımsız zamanlı çalışması henüz gözlenmedi; manual repeat schedule kanıtı değildir.

[Tek kabul matrisi](holders-v2-acceptance.json) güncellendi. Main `f9517f09b26f7c6147bd4592c86aaf007135ce3f` aynı, mevcut otomasyonlar/canlı radarlar değişmedi; PR#35 draft, merge/deploy yok. Sonraki oturum bu checkpoint'ten devam etmeli.
