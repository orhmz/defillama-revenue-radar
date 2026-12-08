# Holders Revenue Radar V2 — doğrulama günlüğü

V2 **preview** olarak kalır. PR #35 draft; main, canlı radarlar ve mevcut otomasyonlar değiştirilmez. Bu dosya gerçek sağlayıcı kanıtını offline/fixture testinden ayırır. Kritik kriterlerin tamamı henüz geçmedi; canlıya alma onayı istenmiyor.

## Başlangıç (8 Aralık 2026 UTC)

- [PR #35](https://github.com/orhmz/defillama-revenue-radar/pull/35), başlangıç commit'i [341eadd](https://github.com/orhmz/defillama-revenue-radar/commit/341eadd9c7a1891fcfc76f1e99b6679893e8331a).
- State başlangıcı `9b0ce9d`, veri günü 30 Kasım; 21 preview olay, doğrulanmış ChatGPT teslimatı değil.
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
| Dedup / restart | Dosya kilidi, fsync + redo journal; aynı dönem tekrarında ledger değişmez; 7 tam sessiz günle rearm | Otomatik gölge tarama/CI ve state kanıtları aşağıya eklenecek |
| ChatGPT | İzole canary dosyası; prod sinyali değil | Gerçek görev sonucu ve teslimat durumu ayrıca kaydedilecek; push alındı varsayılmaz |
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

Çalıştırma sonuçları doğrulandıktan sonra eklenecek.
