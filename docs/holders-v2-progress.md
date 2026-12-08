# Holders Revenue Radar V2 — doğrulama günlüğü

V2 **preview** olarak kalır. PR #35 draft; main, canlı radarlar ve mevcut otomasyonlar değiştirilmez. Bu dosya gerçek sağlayıcı kanıtını offline/fixture testinden ayırır. Kritik kriterlerin tamamı henüz geçmedi; canlıya alma onayı istenmiyor.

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
| Dedup / restart | Dosya kilidi, fsync + redo journal; aynı dönem tekrarında ledger değişmez; 7 tam sessiz günle rearm | Kalıcı state ve CI aşağıda; otomatik tetikleyici görev limiti nedeniyle bekliyor |
| ChatGPT | İzole canary dosyası; prod sinyali değil | Görev limiti nedeniyle test oluşturulamadı; push alındı varsayılmaz |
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
