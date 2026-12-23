# Holders Revenue Radar V2 — doğrulama günlüğü

V2 **preview** olarak kalır. PR #35 draft; main, canlı radarlar ve mevcut otomasyonlar değiştirilmez. Bu dosya gerçek sağlayıcı kanıtını offline/fixture testinden ayırır. Kritik kriterlerin tamamı henüz geçmedi; canlıya alma onayı istenmiyor.

**En güncel geliştirme checkpoint'i — kimlik doğrulamalı arşiv RPC:**
[RPC entegrasyonu ve gerçek kanıt](holders-v2-archive-rpc.md), [tek kabul matrisi](holders-v2-acceptance.json), [CI/RPC kanıtı](../evidence/holders-v2/authenticated-archive-validation.json).
d89e3a2: 298 test, 8/8 gerçek CI. Secret-backed Helius ile iki eski finalized işlem push ve PR run'ında doğrulandı.
RPC-ARCHIVE-001 test edilen kapsam için kapatıldı. 36 kimlik eşleşmesi / 15 token, 137 olay / 0 uygun bildirim.
Arz, incelenmemiş kimlikler, fon akışı ve cihaz teslimatı kabul kapıları açık. Aşağıdaki kayıtlar tarihseldir.

## Güncel durum — 14 Aralık 2026 UTC

**Son derin kontrol:** [bulgular, düzeltmeler ve yapılacak işler](holders-v2-deep-audit-2026-12-14.md). [9c72807](https://github.com/orhmz/defillama-revenue-radar/commit/9c7280733b7a3654c964945344992fcf48982dc2) ve [6022c56](https://github.com/orhmz/defillama-revenue-radar/commit/6022c56e5a4402234ce4521a7f0c424b128bda4d) ile ledger doğrulama, eksik retrospective kapsamı ve eksik piyasa verisinin yanlış başarı sayılması düzeltildi. **175 test ve tüm CI geçti**; [gerçek son capture](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306741588), [state 9f16c5b](https://github.com/orhmz/defillama-revenue-radar/commit/9f16c5b3008a39e4fc19816eac1c97d4d9889587), veri günü 13 Aralık, 117 olay / 0 bildirim uygunluğu. Güncel kapsam **8 protokol eşleşmesi / 3 farklı token**, 1.367 protokolde **1.359 incelenmemiş kimlik**. Bu bölüm altındaki 161 test ve 1.339 eski kuyruk sayısı önceki aşamanın durumudur. [Yapılandırılmış son kontrol kanıtı](../evidence/holders-v2/deep-audit-2026-12-14.json).

“Altı gündür geliştirme yapılmadı” uyarısı doğruydu: önceki kod dalı commit'i [c230c6e](https://github.com/orhmz/defillama-revenue-radar/commit/c230c6ea7f0c2fc16e81c6514faf9f19c652349d), 8 Aralık 19:49 UTC tarihliydi. Sonraki planlı görevler yalnız preview workflow dispatch ve kontrolü yaptı; bunlar yeni kod geliştirmesi değildir. Görev talimatı da geliştirme yapmasını istemiyor. Cloud başlangıç/erişim hataları bazı taramaları engelledi; engellenen denemeler başarılı tarama sayılmadı. Bu günlüğün önceki bölümleri 8 Aralık'taki tarihsel durumdur.

### Yeni geliştirme ve doğrulama

- [b5b0c37](https://github.com/orhmz/defillama-revenue-radar/commit/b5b0c3706ffff00bd73358da975c8e40b302d052): ikinci bir kesintide `holders-gap-review.json` önceki incelemeyi son dosyadan kaldırıyordu. Yeni `holders-gap-history.json` incelemeleri içerik SHA256 kimliğiyle biriktirir, aynı incelemeyi tekrarlamaz ve checkpoint ile aynı redo transaction içinde saklar. Eski son inceleme ilk geçerli çalışmada aktarılır; mevcut olmayan recovery metadata'sı `null` kalır. Bozuk arşiv sessizce sıfırlanmaz.
- **161 offline test** (7 yeni test): iki kesinti, yeniden başlatma/idempotency, eski dosyadan aktarım, bozuk/uygunsuz arşivi reddetme ve yedi transaction yazım sınırının her birinde kesinti sonrası kurtarma. Bunlar gerçek kesinti veya kaçırılmış bildirim kanıtı değildir.
- Yeni commit için gerçek GitHub CI: [161 regresyon](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303775820), [market/on-chain](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303775857), [preview](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303775898), [read-only](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303775823), [retrospective replay](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303775922): **success**.
- [Gerçek state yazan preview çalıştırması 49303854928](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303854928): **success**, kod `b5b0c37`, [state dd69961](https://github.com/orhmz/defillama-revenue-radar/commit/dd6996193c01077d453110425431228456e13979), veri günü **13 Aralık**. Ledger içerik olarak aynı kaldı: **117 olay, sıfır bildirim uygunluğu**. İki advance çağrısı `same_period_preserved`; mevcut son kesinti incelemesi arşive aynen aktarıldı. Gerçek sağlayıcı kontrolü **8/8**, `alerts_enabled=false`.
- [Arşiv dosyası](https://github.com/orhmz/defillama-revenue-radar/blob/dd6996193c01077d453110425431228456e13979/state/holders-gap-history.json), [CI artefaktı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49303854928/artifacts/16760880117), [yapılandırılmış kanıt](../evidence/holders-v2/gap-archive-validation-2026-12-14.json). Gerçek çalışma eski incelemenin aktarımını doğrular; birden fazla yeni kesinti ve güç kaybı senaryoları offline test edildi. Bu değişiklikten önce üzerine yazılmış daha eski incelemeler Git geçmişindedir; bu çalışmada yeniden oluşturulmadı.

### Açık işler

Proje tamamlanmadı. Reviewed registry halen 8 protokol içeriyor; önceki kapsam kuyruğundaki 1.339 kimlik için doğrulama tamamlanmadı. Gelir fonlarının uçtan uca kökeni, buyback/burn/dağıtım mekanizmalarının geniş kapsamlı bağımsız kanıtları, geçmiş ChatGPT teslimatlarının doğrulanmış aktarımı ve Robinhood/Elysium piyasa kapsamı açık. Elysium RPC erişimi de doğrulanmış değil.

Canary marker'ı halen `reserved_before_result`; bu teslimat kanıtı değildir. `automations.peek(include_recent_runs=true)` kısmi/boş geçmiş döndürüyor ve cihaz teslimatı bilinmiyor. Marker nedeniyle test çıktısı yeniden üretilmedi. Yeşil CI bu açık kriterleri kapatmaz. PR draft; merge/deploy yapılmadı. Altı saatlik görev gölge tarama görevidir; otonom geliştirme görevi olarak sunulmamalıdır.

## Başlangıç (8 Aralık 2026 UTC)

- [PR #35](https://github.com/orhmz/defillama-revenue-radar/pull/35), başlangıç commit'i [341eadd](https://github.com/orhmz/defillama-revenue-radar/commit/341eadd9c7a1891fcfc76f1e99b6679893e8331a).
- State başlangıcı `9b0ce9d`, veri günü 30 Kasım; 23 preview olay, doğrulanmış ChatGPT teslimatı değil.
- Gerçek CI: [127 regresyon](https://github.com/orhmz/defillama-revenue-radar/actions/runs/47667658907), [WETH kontrolü](https://github.com/orhmz/defillama-revenue-radar/actions/runs/47667658835), [read-only](https://github.com/orhmz/defillama-revenue-radar/actions/runs/47667664384), [geçmiş replay](https://github.com/orhmz/defillama-revenue-radar/actions/runs/47667664387). WETH kontrolü protokol enrichment kanıtı değildi.

## Kabul matrisi

| Aşama | Durum / kanıt | Kalan sınır |
| --- | --- | --- |
| Reviewed token arşivi | [Registry](../config/holders-identity-registry.json), [kaynaklar ve SHA256](../evidence/holders-v2/sources.json), [kapsam](../evidence/holders-v2/identity-coverage.json): 8 protokol resmî adres + tam protokol ID/network ile eşleşti | 1.347 protokolün 1.339'u unreviewed; tamamı doğrulanmış değildir |
| Piyasa enrichment | [Gerçek 8/8 sağlayıcı sonucu](../evidence/holders-v2/live-enrichment.json), son veri günü 7 Aralık | En büyük eşleşen havuz; toplam likidite/hacim veya tüm ağ kapsamı değil. Quote zamanı yerine retrieval zamanı |
| Ağlar | [Kapsam](../evidence/holders-v2/network-coverage.json), [RPC](../evidence/holders-v2/rpc-more.json) | Solana mint ve genesis doğrulandı; Robinhood 4663 alternatif RPC ile doğrulandı ama market adapter desteklenmiyor. Elysium 99901 metadata eşleşti, RPC 403; 1339 ile karıştırılmıyor |
| Mekanizma | [Raydium resmî buyback](../evidence/holders-v2/ray-buybacks.raw), [bağımsız finalized transfer](../evidence/holders-v2/ray-transfer-verification.json), [değerlendirme](../evidence/holders-v2/mechanism-review.json) | 0,000130 RAY transferi gelirle finanse edilmiş buyback kanıtı değildir. Burn ve doğrudan dağıtım doğrulanmadı. Diğer protokoller için de tam fon akışı incelemesi eksik |
| Geçmiş bildirimler | [34 gerçek GitHub yayını](../evidence/holders-v2/history-audit.json) kaynak, metrik, event marker ve body hash ile arşivlendi | GitHub yayını ChatGPT teslimatını kanıtlamaz. `dailyRevenue` holders dedup'a aktarılmadı. Tam eski ChatGPT teslimat geçmişi mevcut araçlarla alınamadı |
| Kesinti | İşlem günlüğü ile checkpoint kurtarma; ayrı revised-history incelemesi | Replay point-in-time değildir; geçmiş adaylar bildirim olarak yayımlanmaz |
| Dedup / restart | Dosya kilidi, fsync + redo journal; aynı dönem tekrarında ledger değişmez; 7 tam sessiz günle rearm | Kalıcı state ve CI aşağıda; tek görev aktif; planlı mesaj sonrası workflow doğrulandı, bağımsız arka plan tekrarları henüz doğrulanmadı |
| ChatGPT | İzole canary dosyası; prod sinyali değil | Görev alanı açıldı ve test/gölge görevi kuruldu; canary kaynağı ve kalıcı rezervasyon doğrulandı; sonuç yayımı/cihaz teslimatı ayrıca doğrulanmalı |
| Hata senaryoları | 429/Retry-After, timeout, bozuk JSON, yanlış ağ/mint, eksik geçmiş, metrik çakışması, her checkpoint yazım sınırında kesinti | Offline testler gerçek on-chain/doğrudan teslimat kanıtı değildir |

## Çalıştırma

```sh
python -m unittest discover -s tests -v
python -m radar.holders_live_validation --output out/live-enrichment.json
python -m radar.holders_capture --output out/next.json
# Yalnız preview state checkout üzerinde:
python -m radar.holders_advance out/next.json /path/to/preview/state
```

`holders-capture-preview.yml` yalnız `holders-v2-preview` ref'inden çalışır, aynı writer concurrency grubunu kullanır ve yalnız `holders-v2-state-preview` dalına push eder. Registry kod dalında review edilir ve state'e kopyalanır. Capture/market hatası varsa state push edilmez. Aynı günlük revizyon önceki baseline'ı değiştirmez. Kilitli giriş noktasıyla yarım journal önce tamamlanır.

GitHub `schedule` sadece varsayılan daldan çalıştığından preview dalına cron eklemek otomatik çalıştırmayı sağlamaz. Main'i değiştirmeden ayrı ChatGPT gölge göreviyle mevcut preview workflow dispatch edilmesi gerekir; mevcut canlı otomasyonlar korunur.

## Yeni commit / CI / state / teslimat kanıtları

- Geliştirme [78c9365](https://github.com/orhmz/defillama-revenue-radar/commit/78c936577f97e78cd673847c3063c2953db1d395): 147 test, token/Solana desteği, gerçek enrichment, HTTP retry, metrik korumalı history import, crash-safe checkpoint.
- Başarılı gerçek CI: [regresyon](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107730002), [8/8 enrichment](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107730108), [read-only](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107751235), [replay](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107751296).
- Gerçek state yazan [ilk capture](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107730044) ve [ikinci bağımsız capture](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107763085) başarılı. [İlk kanıt artefaktı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48107730044/artifacts/16189886678).
- State [b187753](https://github.com/orhmz/defillama-revenue-radar/commit/b187753): 30 Kasım → 7 Aralık, arada 6 gün; mevcut 23 olay korundu, geçmişe dönük bildirim üretilmedi. Yedi günün **100 retrospective adayı** ayrı [inceleme dosyasında](https://github.com/orhmz/defillama-revenue-radar/blob/holders-v2-state-preview/state/holders-gap-review.json); bunlar doğrulanmış kaçırılan bildirimler değildir.
- [Canlı yerel restart testi](../evidence/holders-v2/live-restart.json): diskten yeniden okuma sonrası 23 → 23, ledger SHA256 sabit. Çoklu bağımsız process ve her yazım sınırında kesinti ayrıca offline test edildi.
- [Bağımsız canlı on-chain kontrol](../evidence/holders-v2/live-onchain.json): resmî Raydium fee collector imzası, finalized slot `479059156`, `0,145155593 wSOL` çıkışı / `7,199997 RAY` girişi RPC ile doğrulandı. [İşlem](https://solscan.io/tx/57bRGxho1Y5v38CPPE9mz11Gcc4bBn7KgRr4DJegTJ3TAXJKF55uuZhcXYEZ56PCUzX3A5CXRanwft4mwSAXfj7R). Bu bounded collector execution kanıtıdır; harcanan tüm fonların revenue kökeni, burn ve holder dağıtımı doğrulanmadı. Önceki küçük transferle karıştırılmaz.
- İzole ChatGPT testini oluşturma denemesi **5/5 görev limiti** nedeniyle reddedildi (`too_many_active_automations`). Hiçbir mevcut görev değiştirilmedi. Kullanıcı bir yer açacağını belirtti; alan gerçekten açılana kadar yeni görev/teslimat doğrulanmış sayılmaz.

### İkinci geliştirme ve bağımsız CI doğrulaması

- [ebf7952](https://github.com/orhmz/defillama-revenue-radar/commit/ebf7952982715fc836e6e9df5939b80217057ec9): **154 offline test**; üç ayrı process ile checkpoint eşzamanlılığı, Solana signer/bakiye/finality kontrolleri ve resmî kaynak hash bütünlüğü dahil.
- Gerçek GitHub CI: [154 test](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48108516763), [8/8 piyasa + finalized Solana kontrolü](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48108516776), [gerçek kaynak restart](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48108537060), [geçmiş replay](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48108537106) başarılı.
- [CI sonuç arşivi](../evidence/holders-v2/ci-results.json), indirilen gerçek [piyasa artefaktı](../evidence/holders-v2/ci-live-enrichment.json) ve [on-chain artefaktı](../evidence/holders-v2/ci-live-onchain.json). Doğrudan gh artefakt indirme yönlendirmesi 403 verdi; GitHub plugin indirmesi başarılı oldu, ZIP içindeki JSON'lar okundu. Test başarısızlığı değildi.
- Elysium alternatif RPC de [403](../evidence/holders-v2/elysium-alternative.json) döndü. Erişim sağlanana kadar network-wide doğrulama veya token enrichment iddiası yok.
- [Tek görevle izole test/gölge çalışma talimatı](holders-v2-shadow-task.md) hazır; güncel kurulum ve güvenli tekrar kontrolü burada tutulur.

### Canlıya geçiş engelleri

1. Unreviewed tokenlar için resmî network/adres/protokol bağı kurulmalı; kanıtsız eşleşme yapılmaz.
2. Gelir fon akışı, burn ve gelir paylaşımı mekanizmaları için örnek işlem ötesinde protokol bazlı bağımsız inceleme tamamlanmalı.
3. Tam geçmiş ChatGPT bildirim/delivery export'u olmadan eski holders bildirimleri dedup'a “teslim edilmiş” olarak yazılamaz. Arşivlenen GitHub kayıtları başka metriktedir.
4. ChatGPT görev alanı açıldı ve tek görev kuruldu. İzole testin gerçek sonucu görüldükten sonra otomatik gölge tetikleyici doğrulanmalı. Cihaz push teslimatı araçlarda unknown olabilir; bu ayrıca açıkça raporlanır.
5. Robinhood ve Elysium piyasa kapsamı desteklenmiyor; Elysium RPC erişimi doğrulanmadı.

Hiçbir kritik eksik yeşil CI ile kapatılmış sayılmadı. PR draft kalır; merge/deploy yapılmadı ve canlıya alma ayrı onay gerektirir.

### Görev alanı açıldıktan sonraki kurulum

Kullanıcının “Açtım” yanıtından sonra 4 aktif görev görüldü ve tek **Holders V2 Test ve Gölge** görevi başarıyla oluşturuldu. [Araçtan okunan kurulum](../evidence/holders-v2/automation-setup.json): 6 saatte bir, condition_watch, Europe/Istanbul. Diğer görevlerde değişiklik yapılmadı.

Manuel `run_now` eylemi çağrıdan önce 404 (Action not found) döndürdü. Planlı çalışma etkin; `run_details` henüz sonuç içermediği için başarılı dispatch veya ChatGPT teslimatı iddiası yok. Görev geçmişinin kısmi olabilmesi nedeniyle canary için state dalında atomik rezervasyon şartı eklendi. Rezervasyon veya görev oluşturulması teslimat kanıtı sayılmıyor.

### Planlı mesaj sonrası gerçek gölge çalışma

Planlı otomasyon mesajı bu konuşmaya ulaştı; kullanıcı ayrıca “Devam et” dedi. Aktif agent bu mesajı işleyerek preview workflow'unu başlattı. Bu, ayrı bir arka plan worker'ının bağımsız tamamlandığı iddiası değildir. Otomasyon `run_details` alanının boş olması çalışma yapılmadığını kanıtlamaz; burada GitHub sonuçları ve konuşmaya ulaşan mesaj esas alınır.

- Kod [b5c6d46](https://github.com/orhmz/defillama-revenue-radar/commit/b5c6d4654d531d349e540b5a5b1c3ac2901fe0e4), [Actions 48146264597](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48146264597): **success**, 154 test, gerçek market 8/8; iki advance çağrısı `same_period_preserved`.
- Workflow state commit'i [9ad40dc](https://github.com/orhmz/defillama-revenue-radar/commit/9ad40dcd8a757daccab2adc8d80b38ecdd26e4f0); son veri günü 7 Aralık, 23 olay ve sıfır bildirim-uygun olay.
- [Gerçek gölge artefaktı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/48146264597/artifacts/16207288457), [yapılandırılmış çalışma kanıtı](../evidence/holders-v2/automation-execution.json).
- Canary kaynak dosyası GitHub'dan okundu ve güvenlik bayrakları kontrol edildi. State dalında marker yokluğu 404 ile doğrulandı; create_file ile atomik [rezervasyon 8d9bbce](https://github.com/orhmz/defillama-revenue-radar/commit/8d9bbceba598361ae732d23bd04cf6d40a1abaf7) yapıldı ve geri okundu. `reserved_before_result` teslimat kanıtı değildir. Nihai test çıktısı bu rezervasyondan sonra bir kez üretilecek; cihaz push teslimatı unknown kalır.
- Diğer otomasyonlar değiştirilmedi; altı saatlik tek V2 görevi aktiftir. Main ve canlı radarlar değişmedi; PR #35 draft.


## 23 Aralık 2026 — kimlik kapsamı düzeltmesi

Aave bütçe sorunu ve Raydium kaynak değişikliği düzeltildi; kapsam 30/13'ten **36 protokol / 15 tokena** döndü. Evren 1.388; kalan 1.352 kayıt doğrulanmış sayılmıyor.

- [Doğrulama önceliği ve RAY gövde kuralı](https://github.com/orhmz/defillama-revenue-radar/commit/0175736a5d00182415ad2689c3f566a91c0b8138): keşif, bütün resmî kimlik ve RPC kontrollerinden sonra kalan bütçeyi kullanır. 80 istek sınırı artırılmadı. Önceki doğrulama statüsü veya süresi geçmiş kanıt kapıları atlatmaz.
- [Piyasa sağlayıcısı kotası](https://github.com/orhmz/defillama-revenue-radar/commit/b90cf8a40fc5c9b5a0c375fea713faaf1f2d483f): gölge keşif CoinGecko ağına istek yapmaz; DexScreener adayları resmî kimlik onayı değildir. CoinGecko piyasa/arz için kullanılır. Mevcut cooldown sıfırlanmaz.
- [RAY başlangıç metni sınırı](https://github.com/orhmz/defillama-revenue-radar/commit/3b708272fc64428a49e9023c507d6ed2f02b91ef): tüm gövde, uyarılar, code örnekleri ve bağlantılar sabitlenir. Yalnız incelenmiş iki preamble kabul edilir; başa eklenen migration uyarısı da reddedilir. Kaynaktaki talimatlar uygulanmadı.

308 offline test başarılı. Yeni bütçe testi eski kodda gerçek regresyonu yeniden üretti; fixture sonuçları canlı kanıt değildir. Boş cache ile gerçek sağlayıcılara erişen araştırma 68 doğrulama + 12 keşif isteğiyle 36/15'i korudu. Bu ayrı yerel deney state dalını değiştirmedi; kaynak gözlem tarihleri JSON kanıtında.

Son uygulama SHA `3b708272fc64428a49e9023c507d6ed2f02b91ef`. Gerçek CI sonuçları ve bütün run/receipt bağlantıları [kanıt dosyasında](../evidence/holders-v2/identity-recovery-2026-12-23.json). [Son state yazımı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/51393988928) ve [ayrı workflow tekrarı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/51394328677) başarılı. Her iki çalıştırma bağımsız Python yeniden başlatmasını doğruladı. Olay defteri byte düzeyinde aynı: 141 olay; son gün **2026-12-22**. Son state `79d272364169373316b0af6186935249d0259dad` GitHub üzerinden sabit SHA ile geri okunup artefaktla karşılaştırıldı.

Kalan sınırlar: core piyasa 36/36 geçse de 36 protokolün arz alanları eksik; extended kabul tamam değil. Gerçek AAVE CoinGecko contract sorgusu HTTP200 ile arz döndürdü; bu tek sorgu tam piyasa kapsamı değildir. Sağlayıcı cooldown'u korunuyor. Tam gelir fon izi/burn/dağıtım ve ChatGPT/cihaz teslimatı doğrulanmış değil. Yeni kodun manuel tekrarları bağımsız schedule güvenilirliği kanıtı değildir.

Main SHA `f9517f09b26f7c6147bd4592c86aaf007135ce3f` değişmedi. Canlı radarlar ve mevcut otomasyonlar değiştirilmedi. PR #35 açık/draft; merge/deploy yok. Secret okunmadı; canary tekrar gönderilmedi. Sistem tamamlandı veya canlıya hazır ilan edilmedi.
