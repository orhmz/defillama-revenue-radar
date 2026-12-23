# V2 kimlik doğrulamalı arşiv RPC — doğrulama kaydı

[d89e3a2](https://github.com/orhmz/defillama-revenue-radar/commit/d89e3a2e39de294412816f30624ad1f28b077c3d): kullanıcının eklediği `HOLDERS_V2_SOLANA_ARCHIVE_RPC` secret'ı yalnız V2 market workflow'undaki iki read-only on-chain adımına bağlandı. **298 offline test ve 8/8 gerçek uygulama CI** başarılı. RPC-ARCHIVE-001 test edilen kapsam için kapatıldı; projenin nihai kabulü açık.

## Gerçek canlı doğrulama

[Push run50541299604](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50541299604) ve [ayrı PR run50541305842](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50541305842) secret ile Helius Mainnet kaynağından bağımsız olarak okudu. Her iki çalışmada `authenticated_archive_verified=true`, `verified_source=helius_mainnet_authenticated`. Private endpoint ayarlandığında public fallback yapılmaz; eksik/bozuk secret public başarıyla gizlenemez.

| Kanıt | Gerçek sonuç |
| --- | --- |
| Raydium collector swap | finalized slot479059156; 145155593 raw WSOL harcaması / 7199997 raw RAY alımı |
| PUMP Token-2022 transfer | finalized slot481573955; 50962665381 gross raw, decimals6 |
| Ağ/token kapıları | Solana genesis + exact mint + token program + decimals + finalized status/transaction bağı |

Bu işlemler önceki public RPC hataları yerine gerçek authenticated sorgularla okundu. İşlemin görülmesi gelir kaynağını, burn veya doğrudan holder dağıtımını kanıtlamaz; bu bayraklar false kalır. İki geçmiş işlemin başarısı tüm geçmiş için SLA/retention garantisi değildir. [Ham, temizlenmiş RPC cevapları ve CI kanıtı](../evidence/holders-v2/authenticated-archive-validation.json).

## Secret sınırları

- Yalnız incelenmiş Helius mainnet ve Z2 hostları, HTTPS ve tek api-key parametresi kabul edilir. Devnet, userinfo, fragment, ek query, farklı path/host reddedilir.
- Yönlendirme yok. İstekler yalnız dört gerekli read metoduyla sınırlıdır; wallet/private key veya transaction gönderimi yok.
- Secret değeri ajan tarafından okunmadı. Kaynak alanı sabit sağlayıcı etiketiyle kaydedilir; RPC cevaplarında ve execution alanlarında olası URL/key yansımaları recursive temizlenir. Özel endpoint hatalarının metni yerine sınıf/HTTP kodu kaydedilir.
- GitHub secret yalnız iki adımın env alanındadır; enrichment/test/capture process'lerine verilmez. Aynı repo/preview head kapısı korunur; fork PR'ları bu job'a alınmaz. Permissions contents:read olarak kalır.
- Push/PR log ve JSON artefaktlarında özel endpoint URL deseni bulunmadı. Raw loglar Git'e eklenmedi. Offline redaction/auth-failure/redirect/missing-secret testleri canlı erişim kanıtı sayılmadı.

## State ve açık kapılar

[Gerçek state capture](https://github.com/orhmz/defillama-revenue-radar/actions/runs/50541299610), state `2a29398dff2cb8728f522c4ebf2936e3f9d2461d`: 298 test, independent Python restart, ledger 137 olay / 0 uygun bildirim, son veri günü 2026-12-18. Kimlik kapsamı 36 eşleşme / 15 token korunuyor. Private archive sorguları market CI'dadır; gelir checkpoint'i bu sağlayıcıya bağımlı hale getirilmedi.

Arz/market eksikleri, incelenmemiş kimlikler, tam fon akışı ve gerçek ChatGPT cihaz teslimatı açık. Canary yeniden gönderilmedi. [Tek kabul matrisi](holders-v2-acceptance.json) güncellendi. Main `f9517f09b26f7c6147bd4592c86aaf007135ce3f` aynı; canlı radarlar ve mevcut otomasyonlar değişmedi. PR#35 draft; merge/deploy yok.
