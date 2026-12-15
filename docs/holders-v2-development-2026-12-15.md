> Daha yeni checkpoint: [263 test / 35 eşleşme / 14 token raporu](holders-v2-priority-checkpoint-2026-12-15.md). Aşağıdaki 237 testli kayıt tarihsel kanıttır.

# Holders V2 — kalıcı geliştirme ve kabul checkpoint'i

15 Aralık 2026 UTC. **Somut geliştirmeler GitHub'a kaydedildi; V2 henüz bütün kabul
kriterlerini karşılamıyor.** PR #35 açık/draft. Merge, canlıya alma ve üretim
bildirimi yapılmadı. [Tek kabul matrisi](holders-v2-acceptance.json) ve
[yapılandırılmış kanıt](../evidence/holders-v2/acceptance-2026-12-15.json)
bundan sonraki oturumun başlangıç kaydıdır. 14 Aralık raporları tarihsel kalır.

## Kod ve gerçek CI

| Commit | Kalıcı değişiklik | Doğrulama |
|---|---|---|
| [fd13d77](https://github.com/orhmz/defillama-revenue-radar/commit/fd13d772c49926fc3b06e007016a1f842ac4e620) | LIT, SKY, CRV, LINK resmî kimlikleri; Token-2022; ağ kapsamını açıkça ayırma | 226 test; [gerçek state yazımı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49409250467) |
| [7a36802](https://github.com/orhmz/defillama-revenue-radar/commit/7a368029b7ce68ff9197f5c33ecfbd0a128e555f) | GitHub CI sağlık izleyicisi, kaçırılan tarama kontrolü, kalıcı hata kuyruğu | 234 test; [state/CI sağlık kontrolü](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49409967900) |
| [861052e](https://github.com/orhmz/defillama-revenue-radar/commit/861052e224e696b11fa2d0c8054fafe5f1a015d4) | Tokena özel 404 izolasyonu; kalıcı piyasa cache/cooldown; quote tarihini koruma | **237 test**, [unit CI](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49469656813), [gerçek market/on-chain CI](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49469656798) |

Güncel uygulama için **8/8 CI success**; ayrıca bağımsız workflow tekrar çalıştırması
başarılı. Başarılı CI, eksik arz verisi veya teslimat kanıtının kabul edildiği
anlamına gelmez. Offline hata enjeksiyonları gerçek API kesintisi olarak sunulmaz.

## Kimlik araştırması ve piyasa kapsamı

**1.372 protokolün tamamı sınıflandırıldı**: 31 Verified, 757 Pending review,
292 Insufficient evidence, 292 Unsupported network. **1.341 kayıt doğrulanmış değildir.**
Eksik adres, “No token” olarak etiketlenmez. Yeni protokoller kalıcı kuyruğa alınır;
önceki binding ve migration bilgisi silinmez.

31 eşleşme **11 benzersiz tokenı** kapsar: AAVE, CAKE, UNI, CVX, PENDLE, RAY,
PUMP, LIT, SKY, CRV, LINK. Önceki GMX kaydı korunur; güncel Arbitrum token-state
kanıtı tamamlanamadığı için etkin türetilmiş registry'ye alınmaz.

Yeni resmî kaynaklar:

- [Lighter mainnet asset API](https://mainnet.zklighter.elliot.ai/api/v1/assetDetails)
  ve [L1 ağ API](https://mainnet.zklighter.elliot.ai/api/v1/layer1BasicInfo): asset ID 2,
  LIT L1 adresi, decimals, chainId/networkId birlikte pinlenir. Fiyat değişimi
  kimlik değişimi sayılmaz; adres/ağ alanı değişirse doğrulama durur.
- [Sky mainnet chainlog](https://raw.githubusercontent.com/sky-ecosystem/chainlog-ui/main/api/mainnet/active.json):
  SKY, MKR ve migration converter ayrı tutulur. Belgelenmiş migration, gerçekleşmiş
  migration işlemi olarak gösterilmez.
- [Curve resmî SDK ağ sabitleri](https://raw.githubusercontent.com/curvefi/curve-js/master/src/constants/network_constants.ts):
  Ethereum CRV adresi crvUSD ve veCRV'den ayrılır.
- [Chainlink resmî LINK kontrat dokümanı](https://raw.githubusercontent.com/smartcontractkit/documentation/main/src/content/resources/link-token-contracts.mdx):
  Ethereum Mainnet/chain ID 1 bağlamı kontrol edilir.

Bu kaynaklar tek başına yeterli değildir: her eşleşmede bağımsız exact-ID/adres
DeFiLlama metadata'sı ve doğru ağdaki gerçek RPC token/mint kontrolü de gerekir.
Kanıtları olmayan otomatik adaylar reviewed registry'ye geçirilmez.

Son CI'da **31/31 temel piyasa eşleşmesi başarılı**. Fiyat, MC, FDV, seçilen havuzun
likiditesi/hacmi ve protokole özgü yıllıklandırılmış gelir oranları alınır. Havuz
likiditesi tokenın toplam likiditesi olarak gösterilmez; aynı tokenı kullanan
protokollerin gelirleri toplanmaz. **Son CI gözleminde 31 eşleşmenin dolaşımdaki ve
maksimum arz alanları eksiktir; `acceptance_status=incomplete`.** Önceki yerel
canlı sorguda daha fazla arz alanı alınabilmişti; sağlayıcı erişimi değişkenliği
kalıcı kanıtta açıkça korunur.

Tokena özel HTTP 404 artık sağlayıcının bütün token sorgularını kapatmaz; 429 ve
sağlayıcı kesintileri sınırlandırılır. CoinGecko cache/cooldown state dalında
korunur. Her kullanımda sağlayıcının kendi quote tarihi denetlenir; eski cache
verisine yeni tarih verilmez. Son tekrarda CoinGecko bekleme durumu korundu ve
**0 yeni CoinGecko HTTP isteği** yapıldı. Bu, başarılı arz temini kanıtı değildir.

## Ağlar ve mekanizmalar

Ethereum, Solana, Base, Arbitrum, BNB ve ek yapılandırılmış ağlar gerçek RPC
kimlik kontrolünden geçer. Ağın erişilebilir olması her token veya gelir
mekanizmasının desteklendiği anlamına gelmez. Solana mint harf büyüklüğü korunur.

15 Aralık 05:15:23 UTC yenilemesinde:

- Robinhood RPC `0x1237` → **4663** döndürdü. Explorer hâlâ yapılandırılmamış;
  token piyasa adaptörü desteklenmiyor.
- Kinetiq Elysium'un [resmî RPC'si](https://rpc.elysium.kinetiq.xyz) `0x1863d` →
  **99901** döndürdü. Önceki 403 engelinden sonra otomatik yeniden kontrol başarılı
  oldu. Token piyasa adaptörü hâlâ desteklenmiyor; Vulcan 1339 ile eşleştirilmedi.
- LIT'nin Ethereum token fiyatının alınması zkLighter/Robinhood gelir işlemleri
  için ağ desteği iddiası oluşturmaz.

[PUMP gerçek RPC arşivi](../evidence/holders-v2/pump-transfer-verification.json)
iki finalized Token-2022 transferini gösterir. Örnek
[Solana işlemi](https://solscan.io/tx/5A6LohGRzQnXrxPfgiyiYfL9xFkUaitaTxvtoTyGRXdGPHe6smFhseD9ophTuTdfu88v4cHyxzTnLfqGiH7uJ94F)
resmî sayfada adı geçen cüzdana transfer içerir. **Cüzdanın “Burn addresses” altında
listelenmesi burn kanıtı değildir.** Bu transferlerde gelir kaynağı, net receipt,
burn ve dağıtım doğrulanmış sayılmaz. Version-1 işlem parser'ı henüz desteklenmez.
CI ayrıca önceden arşivlenen Raydium collector swap'ını yeniden sorgular; o da tam
fon kaynağı/burn/dağıtım kanıtı değildir. Resmî mekanizma değişiklikleri ayrı kuyruğa alınır.

## Gerçek state yazma, yeniden başlatma ve zamanlama

Gelen planlı V2 görev mesajı, güvenlik kontrollerinden sonra
[49469480997](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49469480997)
çalıştırmasını `7a36802` üzerinde başlattı. Job ve indirilen commit receipt başarıyı
doğruladı; veri günü 14 Aralık'a ilerledi, iki yeni **izole preview** olay eklendi.
Görev aracının geçmişi boş/kısmi olduğundan önceki teslimatlar hakkında çıkarım yapılmadı.

Son uygulamanın [ilk state yazımı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49469649135)
`cd367194` → `edbd7bd3`, [ayrı workflow tekrarı](https://github.com/orhmz/defillama-revenue-radar/actions/runs/49469805890)
`edbd7bd3` → [5b2c3bb5](https://github.com/orhmz/defillama-revenue-radar/commit/5b2c3bb5edfe601a7d77aa5b08e559871373c2ca)
üzerinde doğrulandı. Her iki çalışma da ayrı Python process ile yeniden yükleme
yaptı. Ledger dosyaları **byte olarak aynı**: **119 olay, 0 bildirim uygunluğu,
son gün 2026-12-14**. State SHA'larının değişmesi araştırma/sağlık manifestlerinden
kaynaklanır; aynı dönem yeni olay üretmedi.

Bu iki son çalışma push ve manuel dispatch'tir. En son cache değişikliğinin ayrıca
bağımsız zamanlı çalıştırılması hâlâ beklenir; manuel tekrar schedule kanıtı sayılmaz.
Main'e schedule eklenmedi ve mevcut altı saatlik V2 görevi değiştirilmedi.

## Kalıcı bakım ve açık kapılar

CI izleyicisi son 100 branch run'ını okur; bunun tam tarihçe olmadığı raporlanır.
Hata kuyruğu run ID/attempt ile tekilleşir. Daha sonraki başarılı run geçmiş hatayı
silmez veya kök nedenin düzeltildiğini iddia etmez. API erişilemezse eski gözlemler
korunur, yeni kontrol başarılı sayılmaz. Otomatik kod değişikliği yapmaz; yeni kod,
yeni deneme veya incelenmiş neden değişikliği olmadan sınırsız tekrar çalıştırmaz.

14 günlük geçerli geçmiş **986/1.372**, eksik/geçersiz **386**. Eski iki gap incelemesi
Git geçmişinden kurtarılmıştır. Teslim edilmiş ChatGPT bildirimi olarak aktarılan
kayıt **0**; gerçek teslimat kaydı olmayan olaylara teslim etiketi verilmez.

Mevcut canary `944e41d7-ff87-4de5-b9b5-7319eb8751e6`, `reserved_before_result`
durumunda yeniden okundu ve **tekrar gönderilmedi**. ChatGPT sonuç/cihaz teslimatı
hâlâ gözlemlenemiyor. Rezervasyon, başarılı teslimat değildir.

Açık kabul kriterleri: öncelikli kimlik kapsamının genişletilmesi, eksik arz/geçmiş
verisi, tam gelir fon akışı/burn/dağıtım kanıtları, desteklenmeyen ağ piyasa kapsamı,
güncel kodun bağımsız zamanlı çalışması, gerçek tarihsel/cihaz teslimatı ve genel
otonom yazılım düzeltme executor'ı. Bu maddeler kullanıcı adına kabul edilmedi.

Main SHA `f9517f09b26f7c6147bd4592c86aaf007135ce3f` aynı kaldı. Başlangıç kodundan
`861052e` uygulama checkpoint'ine kadar değişen 50 dosyanın tamamı V2 kapsamındadır. Canlı radarlar korunmuştur.
