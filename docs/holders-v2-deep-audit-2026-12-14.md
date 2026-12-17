# Holders V2 — 14 Aralık 2026 derin kontrolü

**Sonuç: preview çalışıyor; canlıya hazır değil.** Üç somut kabul/doğrulama hatası düzeltildi. Mevcut gerçek state'in bozuk olduğu saptanmadı: 117 kayıt şema, dönem ve event kimliği kontrollerini geçti. Negatif testlerde kabul edilen bozuk girdiler artık checkpoint ilerlemeden reddediliyor.

İncelenen başlangıç kodu `5fc8185`; düzeltmeler [9c72807](https://github.com/orhmz/defillama-revenue-radar/commit/9c7280733b7a3654c964945344992fcf48982dc2) ve [6022c56](https://github.com/orhmz/defillama-revenue-radar/commit/6022c56e5a4402234ce4521a7f0c424b128bda4d). [Yapılandırılmış kontrol kaydı](../evidence/holders-v2/deep-audit-2026-12-14.json) yeniden üretim örneklerini, kaynak gününü, CI/run/state SHA'larını ve gerçek RPC sonuçlarını içerir.

## Bulunan ve düzeltilen hatalar

| Bulgu | Önceki davranış | Düzeltme ve doğrulama |
| --- | --- | --- |
| Ledger kontrolü bazı dallarda atlanıyordu | Aynı gün tekrarında sürüm `2` veya `notification_eligible=true` içeren bir ledger `same_period_preserved` kabul ediliyordu; gap dalı da sürümü doğrulamıyordu | Her load/reconcile girişinde sürüm, olay koleksiyonları, dönem, event hash/ID bağı, preview bayrakları ve quiet sayaçları doğrulanır. Gerçek state'in geçerli olduğu ayrıca kontrol edildi. Sentetik bozuk girdilerle reddetme ve dosyanın değişmemesi test edildi |
| Geçmiş incelemesinin kapsamı eksik görünüyordu | Hiç tam 14 günlük verisi olmayan bir gün bile tarihin sonuç listesinde bulunması nedeniyle `uncovered_days` dışında kalabiliyordu; kısmi protokol kapsamı ayrıca işaretlenmiyordu | Gün başına beklenen/tam protokol sayısı, eksik/geçersiz protokol ID'leri ve `complete/partial/unavailable` durumu eklenir. Hiç tam protokolü olmayan günler uncovered, kısmi günler ayrı listelenir. Eksik değerler sıfır yapılmaz |
| Eksik piyasa alanları başarı sayılabiliyordu | Kimlik eşleşip market detayı oluştuğunda FDV, market cap veya hacim eksik olsa da validation `passed` dönebiliyordu | Market cap/FDV/likidite için pozitif ve sonlu değer, hacim için sıfır dahil geçerli gözlem gerekir. Eksikler alan adıyla raporlanır ve CLI başarısız çıkar. Mevcut gerçek 8 eşleşmede alanlar tam; negatif senaryolar offline test edildi |

Geçmiş bildirim importer'ı da kaynak/chain/protokol alanlarının boş veya yanlış tipte olmasını ve canonical olmayan tarihi reddeder. Saklanmış tarihsel bildirim için doğrulanmış teslimat işaretleri ve gelir baseline'ı gerekir. Fixture receipt kayıtları gerçek teslimat kanıtı değildir.

## Test ve gerçek çalışma kanıtları

- **175 offline regresyon testi**, önceki 161 teste ek 14 test: ledger bozulması, yanlış event kimliği, boolean/negatif quiet sayacı, doğrulanmamış geçmiş, eksik baseline, kısmi/bilinmeyen geçmiş, yinelenen protokol, eksik piyasa verisi ve gerçek sıfır hacim ayrımı. Önceki kesinti/yeniden başlatma testleri de geçti.
- Son uygulama commit'i `6022c56` için gerçek GitHub CI: [175 test](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306702480), [preview](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306702568), [retrospective replay](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306702537), [read-only restart](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306702495), [market ve Solana](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306702673): **success**.
- [State yazan gerçek preview run 49306741588](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306741588): kod `6022c56`, job `151713127117`, **success**. [State 9f16c5b](https://github.com/orhmz/defillama-revenue-radar/commit/9f16c5b3008a39e4fc19816eac1c97d4d9889587), son veri günü **13 Aralık**, 117 olay ve **0 bildirim uygunluğu**. Ledger aynen korundu; iki advance çağrısı `same_period_preserved`. Yalnız market audit ve revision inceleme dosyası değişti. [Gerçek artefakt](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49306741588/artifacts/16761531956).
- Gerçek sağlayıcı kontrolü **8/8 protokol eşleşmesi**, `incomplete_market_fields={}`. Bunlar **3 farklı token**: AAVE, GMX ve RAY. Sekiz bağımsız token veya bütün protokol evreni olarak sunulmamalı.
- Solana CI, resmî kolektörün daha önce seçilmiş finalized swap işlemini bağımsız RPC'den yeniden doğruladı. Sonuç `passed_bounded_execution_only`; tüm fonların revenue kökenini, burn veya holder dağıtımını kanıtlamaz.
- Robinhood RPC `eth_chainId=0x1237` (**4663**) yanıtını yeniden verdi. Kinetiq Elysium (**99901**) için birincil ve alternatif RPC **HTTP 403** döndürdü. Bu, o ağda faaliyet veya gelir olmadığı anlamına gelmez. Robinhood ve Elysium market adapterleri hâlâ desteklenmiyor; Elysium 99901, Vulcan 1339 ile birleştirilmez.

## Güncel veri kapsamı

13 Aralık kaynak snapshot'ında **1.367 ürün protokolü** var; 8 reviewed eşleşme dışında **1.359 kimlik** incelenmemiş durumda. Önceki dokümanlardaki 1.339 sayısı 8 Aralık arşivinin kuyruğuydu.

Yeni retrospective replay'in son gününde **981/1.367 protokol** hesaplamaya uygun tam 14 günlük gözleme sahip; **386** protokol eksik/geçersiz gözlem nedeniyle kapsam dışı. Kaynak snapshot'ının `complete_14d_protocols=982` sayısıyla bir fark vardır: Hegic kaydındaki negatif gelir gözlemleri kaynakta korunurken, V2 replay'in negatif olmayan gelir kriterini karşılamaz. Bu değerler sıfıra çevrilmedi. Bütün evren için “sinyal yok” veya “kaçırılan bildirimlerin tamamı incelendi” sonucu çıkarılamaz.

## Canlıya geçmeden önce yapılacak işler

1. **Kimlik kapsamı:** 1.359 protokolün token/protokol/network bağı resmî kanıtla incelenmeli. Tokenı veya desteklenen piyasa kapsamı olmayanlar açıkça sınıflandırılmalı; ticker üzerinden eşleşme yapılmamalı.
2. **Mekanizma ve fon kökeni:** Protokol bazında resmî gelir → buyback/burn/paylaşım akışı ve bağımsız on-chain yürütme kanıtı tamamlanmalı. Tek kolektör swap'ı tüm kriterleri karşılamıyor.
3. **Kesinti incelemesi:** Eksik/geçersiz protokol günleri ve daha önce son dosyadan kaldırılmış, yalnız Git geçmişinde duran eski gap review'lar ayrıca incelenmeli. Yeni arşiv eski tüm incelemeleri kendiliğinden yeniden oluşturmadı. Retrospective adaylar doğrulanmış kaçırılan bildirim değildir.
4. **Teslimat geçmişi:** Gerçek ChatGPT teslimat kaydı olmadan eski bildirimler “teslim edilmiş” dedup olarak aktarılamaz. Arşivlenmiş GitHub `dailyRevenue` yayınları farklı metriktedir.
5. **Ağ desteği:** Elysium için erişilebilir ve doğrulanmış RPC; Robinhood/Elysium için resmî token eşleşmeleri ve piyasa adapterleri gerekir.
6. **Otomasyon/teslimat gözlemlenebilirliği:** Cloud başlangıç/erişim kesintileri dış bağımlılık olarak sürüyor. Altı saatlik görev yalnız gölge tarama yapar. `automations.peek` kısmi/boş geçmiş ve unknown teslimat döndürdü. Canary rezervasyonu `reserved_before_result`; tekrar çıktı üretilmedi ve cihaz teslimatı doğrulanmadı.

Main commit'i `f9517f0` korundu. Canlı radar Python dosyaları ve workflow'ları main ile aynı. PR #35 açık/draft; merge, deployment veya üretim bildirimi yapılmadı. Bu kontrol kalan kabul kriterlerini kapatmaz; canlıya alma onayı istenmiyor.
