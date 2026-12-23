# 17 Aralık: kapsam gerilemesinin kalıcı düzeltmesi

Son uygulama [f0091d3](https://github.com/orhmz/defillama-revenue-radar/commit/f0091d33dc1b34fa787b7ceeb80943bccd3df786); gerçek kapsam **29 → 35 protokol eşleşmesi, 12 → 14 token**. 1376 protokol sınıflandırılmıştır; 1341 kayıt Verified değildir. Bu sonuç yeni altı token eklenmesi değil, altı protokol bağının yeniden doğrulanmasıdır.

## Kök neden ve düzeltme

Uniswap listesinde yalnız `timestamp` değişmiş; 2178 token kaydının hiçbiri değişmemiş. Aave dosyasına USAT sabitleri eklenmiş; `AAVE_UNDERLYING` ve `AAVE_DECIMALS` eski ve yeni arşivde aynı. Tüm dosya hash'ini kimlik kapısı yapmak kapsamı gereksiz düşürüyordu.

UNI için incelenmiş Ethereum chain ID, token adı/sembolü, tam adres ve decimals JSON alanları pinlendi. AAVE için yalnız `AaveV3EthereumAssets` içindeki iki literal sabit seçilir; comment/string spoof, duplicate library/constant, cast/expression ve nested code reddedilir. Her protokolün resmî kanıtına ek olarak bağımsız metadata tam adresi, doğru ağ RPC'si ve decimals kontrolü devam eder. Hash tek başına güncellenip kör onay verilmedi. Eski/yeni belge hash'leri, Aave tam diff'i ve kimlik projeksiyonları [arşivde](../evidence/holders-v2/official/source-drift-review-2026-12-17.json).

## Test ve gerçek state kanıtı

276 offline test, dokuz yeni regresyon başarılı. Gerçek [ilk state yazımı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50092176584) ve [ayrı workflow tekrarı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50092433200) başarılı; yeni state `4053721d7c67f66901080bfd2f2a4490bc2d0e4c`. Aave V2/V3/V4 ve Uniswap V2/V3/V4 gerçek metadata/RPC kontrolünde Verified. Ledger byte olarak aynı: 129 olay, 0 bildirim uygunluğu, son veri günü 2026-12-16. Her run ayrı Python process restart içerir.

CI'nin **7/8 ilk çalıştırması** başarılı; ayrıca state tekrarı başarılı. [Başarısız push market CI](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50092176614) ana Solana RPC timeout ve alternatifte geçmiş status yokluğu nedeniyle incomplete. Aynı kodun PR market CI'ı başarılı olsa da bu başarısızlık silinmedi. Güncel manuel gerçek sorgu da erişim engelini yeniden üretti. Güvenlik kapısı gevşetilmedi, sınırsız rerun yapılmadı. [Tam CI/state/erişim kanıtı](../evidence/holders-v2/source-drift-acceptance-2026-12-17.json).

## Bundan sonraki çalışma düzeni

Gölge görev tarama ve araştırma ipucu toplar; yazılım geliştirme veya hata düzeltme executor'ı değildir. Mevcut görevin üretimden izole kapsamı korunur. Bir tarama başarısı, açık geliştirme işinin kapanması sayılmaz.

Tek kabul matrisine `ID-SOURCE-DRIFT-001` kapalı ve `RPC-ARCHIVE-001` açık olarak eklendi. Sonraki teknik öncelikler: erişilebilir ve incelenmiş tarihsel RPC kanıtı; market arz eksiklerinin kaynaklı tamamlanması; geliri yüksek incelenmemiş kimlikler; gelir fon akışı mekanizmaları. Her kapı somut commit, test, gerçek CI ve kabul kanıtıyla kapanmalı. Aynı değişmemiş erişim hatası için tekrar yama veya sınırsız deneme yapılmamalı.

Son market çekirdek alanları 35/35; **35 eşleşmede dolaşımdaki/maksimum arz eksik**, geniş market kabulü incomplete. Geçmiş 997 tam / 379 eksik-geçersiz. Bu eksikler sıfır değildir. ChatGPT gerçek cihaz teslimatı ve tam mekanizma fon akışı hâlâ açık. Canary tekrar gönderilmedi.

Main `f9517f09b26f7c6147bd4592c86aaf007135ce3f` korunuyor; PR #35 draft, merge/deploy yok. Nihai kabul verilmedi.
