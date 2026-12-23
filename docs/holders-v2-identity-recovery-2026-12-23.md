# Holders V2 — 23 Aralık 2026 geliştirme kabul kaydı

Aave bütçe sorunu ve Raydium kaynak değişikliği düzeltildi; kapsam 30/13'ten **36 protokol / 15 tokena** döndü. Evren 1.388; kalan 1.352 kayıt doğrulanmış sayılmıyor.

- [Doğrulama önceliği ve RAY gövde kuralı](https://github.com/orhmz/defillama-revenue-radar/commit/0175736a5d00182415ad2689c3f566a91c0b8138): keşif, bütün resmî kimlik ve RPC kontrollerinden sonra kalan bütçeyi kullanır. 80 istek sınırı artırılmadı. Önceki doğrulama statüsü veya süresi geçmiş kanıt kapıları atlatmaz.
- [Piyasa sağlayıcısı kotası](https://github.com/orhmz/defillama-revenue-radar/commit/b90cf8a40fc5c9b5a0c375fea713faaf1f2d483f): gölge keşif CoinGecko ağına istek yapmaz; DexScreener adayları resmî kimlik onayı değildir. CoinGecko piyasa/arz için kullanılır. Mevcut cooldown sıfırlanmaz.
- [RAY başlangıç metni sınırı](https://github.com/orhmz/defillama-revenue-radar/commit/3b708272fc64428a49e9023c507d6ed2f02b91ef): tüm gövde, uyarılar, code örnekleri ve bağlantılar sabitlenir. Yalnız incelenmiş iki preamble kabul edilir; başa eklenen migration uyarısı da reddedilir. Kaynaktaki talimatlar uygulanmadı.

308 offline test başarılı. Yeni bütçe testi eski kodda gerçek regresyonu yeniden üretti; fixture sonuçları canlı kanıt değildir. Boş cache ile gerçek sağlayıcılara erişen araştırma 68 doğrulama + 12 keşif isteğiyle 36/15'i korudu. Bu ayrı yerel deney state dalını değiştirmedi; kaynak gözlem tarihleri JSON kanıtında.

Son uygulama SHA `3b708272fc64428a49e9023c507d6ed2f02b91ef`. Gerçek CI sonuçları ve bütün run/receipt bağlantıları [kanıt dosyasında](../evidence/holders-v2/identity-recovery-2026-12-23.json). [Son state yazımı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/51393988928) ve [ayrı workflow tekrarı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/51394328677) başarılı. Her iki çalıştırma bağımsız Python yeniden başlatmasını doğruladı. Olay defteri byte düzeyinde aynı: 141 olay; son gün **2026-12-22**. Son state `79d272364169373316b0af6186935249d0259dad` GitHub üzerinden sabit SHA ile geri okunup artefaktla karşılaştırıldı.

Kalan sınırlar: core piyasa 36/36 geçse de 36 protokolün arz alanları eksik; extended kabul tamam değil. Gerçek AAVE CoinGecko contract sorgusu HTTP200 ile arz döndürdü; bu tek sorgu tam piyasa kapsamı değildir. Sağlayıcı cooldown'u korunuyor. Tam gelir fon izi/burn/dağıtım ve ChatGPT/cihaz teslimatı doğrulanmış değil. Yeni kodun manuel tekrarları bağımsız schedule güvenilirliği kanıtı değildir.

Main SHA `f9517f09b26f7c6147bd4592c86aaf007135ce3f` değişmedi. Canlı radarlar ve mevcut otomasyonlar değiştirilmedi. PR #35 açık/draft; merge/deploy yok. Secret okunmadı; canary tekrar gönderilmedi. Sistem tamamlandı veya canlıya hazır ilan edilmedi.
