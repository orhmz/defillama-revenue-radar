# V2 öncelikli kimlik ve CI düzeltme checkpoint'i — 15 Aralık 2026

## Son ek doğrulama — 267 test

[106798f](https://github.com/orhmz/defillama-revenue-radar/commit/106798ffd630df2c14cd837494fe811fdd9165d5) ile tarihsel Solana RPC kapsam kesintisine sınırlı fallback eklendi. [Başarısız kontrol](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49581917549) `getSignatureStatuses(searchTransactionHistory=true)` için null döndürdü. Birincil kaynak sonraki gerçek okumada toparlandı; alternatif de gözlem sırasında kayıt veremedi. İki kaynağın da kanıt verememesi başarı sayılmaz. Her kaynak genesis/mint/program/decimals ve finalized işlem kanıtını ayrı doğrular; kanıtlar karıştırılmaz. Dört yeni offline regresyon eklendi.

Güncel uygulama **267 test ve 8/8 gerçek CI** geçti. [Gerçek state yazımı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49582428956) `6d352fbcf07d39244a2ff42879d85308e39bf00b` → `2ffbd2f6ee6c9b79755d9ca7606e55e7c9e60202`; bağımsız Python restart başarılı, ledger önceki ayrı workflow tekrarına byte olarak eşit. 119 olay, 0 bildirim uygunluğu, veri günü 2026-12-14. Kalıcı token kuyruğunda 70 farklı token gerçek deneme gördü; sahiplik onayı bu ipuçlarından türetilmez.

Son sağlık: 1005 tam / 367 eksik-geçersiz geçmiş; 30 market eşleşmesinde dolaşımdaki/maksimum arz eksik. Verified kapsam 35 eşleşme / 14 token. Genel sağlık degraded ve nihai kabul incomplete kalır. [Ham hata, gerçek yeniden sorgulama ve CI/state kanıtı](../evidence/holders-v2/solana-provider-recovery-2026-12-15.json).

Aşağıdaki 263 testli aşama önceki checkpoint'tir; açık kabul engelleri geçerlidir.


Uygulama [564deee](https://github.com/orhmz/defillama-revenue-radar/commit/564deeecb0e99b97a992217eeed1961040d91bc8): **263 offline regresyon testi**, **8/8 gerçek CI**, ardından ayrı workflow tekrarı başarılı. Sistem preview; nihai kabul tamamlanmadı.

## Somut geliştirmeler

- [0764260](https://github.com/orhmz/defillama-revenue-radar/commit/076426043753a0f65bb3c6e0305ce5917741f4a3): protokol başına yinelenen araştırma yerine exact chain/adres/policy ile kalıcı token kuyruğu. Önceki sayaçlar korunur; en çok iki gerçek deneme ve her run sekiz token işi. Cache okuması ağ denemesi sayılmaz; desteklenmeyen sağlayıcı ağı aynı policy ile tekrar denenmez. Token ipucu hiçbir protokolün sahipliğini otomatik doğrulamaz.
- İncelenmiş parent ID + tam HTTPS hostname kuralı, ardından resmî doküman + bağımsız DeFiLlama tam adresi + doğru ağ RPC kontrolü. Aero yeni Base tokenı iki ürün için, ASTER BNB için, ORE Solana için doğrulandı. ORE mint harf büyüklüğü ve 11 decimals korunur. Beş Aerodrome/Velodrome kaydı `Deprecated or migrated`; işlem gerçekleşmesi veya gelirin sıfır olduğu iddia edilmez.
- [7cd0474](https://github.com/orhmz/defillama-revenue-radar/commit/7cd047499a40d71bacad8de7244199e40f47ed97): gerçek [başarısız CI](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49526312043) PR guard'da kimliksiz GitHub rate limit 403 nedeniyle state yazmadan durdu. Mevcut workflow credential yalnız iki tam GitHub GET adresine eklenir; redirect kapalı, yetki değişikliği yok. Altı regresyon testi ve gerçek CI ile doğrulandı.
- [564deee](https://github.com/orhmz/defillama-revenue-radar/commit/564deeecb0e99b97a992217eeed1961040d91bc8): ASTER extensionless belge yanıtı CI'da farklı hash verdi; eski ham CI gövdesi bulunmadığından farkın içeriği varsayılmadı. Açık `.md` kaynak ve incelenmiş Overview bölümünün tamamı pinlendi. Adres/ağ/ticker/arz veya bölümdeki yeni uyarı değişirse doğrulama durur. Beş regresyon testi; ASTER gerçek CI'da Verified.

## Gerçek kapsam

| Ölçü | Son gerçek tekrar |
| --- | ---: |
| Sınıflandırılmış evren | 1372 |
| Verified protokol eşleşmesi / benzersiz token | 35 / 14 |
| Pending review | 748 |
| Insufficient evidence | 292 |
| Unsupported network | 292 |
| Deprecated or migrated | 5 |
| Kalıcı token araştırma kaydı / gerçek deneme görmüş token | 556 / 62 |
| Temel market alanları başarılı | 35/35 |
| Dolaşımdaki/maksimum arz alanları eksik eşleşme | 30 |
| Tam 14 günlük geçmiş / eksik-geçersiz | 1005 / 367 |
| Preview olay / bildirim uygunluğu | 119 / 0 |

Tokenlar: AAVE, CAKE, UNI, CVX, PENDLE, RAY, PUMP, LIT, SKY, CRV, LINK, AERO, ASTER, ORE. Yerel ve önceki CI kapsamı farklı olabilir; yukarıdaki sayı son gerçek CI gözlemidir. Eksikler sıfır değildir. Piyasa kabulü `incomplete`, genel sağlık `degraded` kalır.

## Kalıcı state ve otomatik çalışma kanıtı

[İlk yazım](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49527620115): `319678f68f143b2c658fb7dfb190c57a134f0d5c` → `21f814f0d847518df5ef7a57e456babb5a85a552`.
[Ayrı tekrar](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49581322343): `21f814f0d847518df5ef7a57e456babb5a85a552` → `6d352fbcf07d39244a2ff42879d85308e39bf00b`.
Her ikisi 263 test ve ayrı Python process restart içerir. Ledger byte olarak aynı; son veri günü **2026-12-14**. Araştırma 59'dan 62 gerçek deneme görmüş benzersiz tokena ilerledi; tekrar olay oluşmadı.

[Planlı V2 görev mesajından çalıştırma](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49526009809) önceki `0f165b0` kodunu doğruladı; state `14e6e83bd9e01738c2ba8914dd19e667ba9410ef`. En son uygulamanın manuel tekrarı bağımsız zamanlama kanıtı sayılmaz. Son uygulamanın bir sonraki zamanlı gözlemi beklenir.

## Açık kabul kapıları ve devam noktası

1337 kayıt Verified değil. Öncelikli sıradaki doğrulamalar resmî kanıt gerektiriyor. Tam gelir fon kaynağı/buyback/burn/dağıtım kanıtları geniş kapsamda eksik. RPC erişimi doğrulanmış Robinhood 4663 ve Kinetiq Elysium 99901 için market adaptörleri desteklenmiyor; Robinhood explorer eksik. Bu ağlar token/gelir desteği olarak sunulmaz.

Canary `944e41d7-ff87-4de5-b9b5-7319eb8751e6` hâlâ `reserved_before_result`; tekrar gönderilmedi. Gerçek ChatGPT sonuç/cihaz/geçmiş teslimat kayıtları mevcut araçlarla doğrulanamıyor. Rezervasyon teslimat kanıtı değildir. Genel otonom kod düzeltme executor'ı kurulmuş sayılmıyor; sınırlı kurtarma ve CI hata kuyruğu çalışıyor.

[Tek kabul matrisi](holders-v2-acceptance.json) ve [makinece okunur gerçek kanıt](../evidence/holders-v2/priority-acceptance-2026-12-15.json) güncellendi. Sonraki oturum bu state/koddan devam etmeli; aynı kontroller sıfırlanmamalı.
Main `f9517f09b26f7c6147bd4592c86aaf007135ce3f` aynı; 61 değişen dosyanın tamamı V2 kapsamında. PR #35 draft, merge/deploy yapılmadı.
