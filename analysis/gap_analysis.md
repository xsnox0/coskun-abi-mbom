# Doküman (ERP-MBOM-2026-001) ile gerçek EBOM karşılaştırması

Kaynaklar: `docs/ERP_UYUM_DOSYASI.docx` (python-docx ile `docs/ERP_UYUM_DOSYASI.md`'ye çevrildi; pandoc kurulu değil) ve
`data/raw/GE070101_Sayfa1.csv`, `data/raw/GE070102_Sayfa1.csv`. Sayıların ayrıntısı `ebom_profile.md` dosyasında.

## 1. Portatif Vinç (GE070101): doküman rakamları ve veri

| Dokümandaki iddia | Gerçek veri | Durum |
|---|---|---|
| 97 ana satır | Toplam **469** satır var. **97** sayısı *seviye-1* satır sayısıyla birebir tutuyor | ⚠ "ana satır" = seviye-1. Toplam satır sayısı dokümanda yok |
| 4 seviye derinlik | ÖĞE NO. maks. **4** nokta seviyesi (1.5.6.1, 5.44.6.1 vb.). Ürün (seviye 0) EBOM'da satır olarak yok | ✅ (ürün dahil 5 seviye; doküman hedef yapıda da "5 Seviye" diyor) |
| ~230 tekil parça (standart dahil) | **309** tekil Parça No + 130 boş/`-` PN'li satır. STD kodu türetildikten sonra **390** tekil kalem, COTS-RAW ile **407** | ❌ ~%75 fazla |
| 16 RM | EBOM'da RM satırı **yok**. Açıklamalar'dan ayrıştırılabilen stok ölçüsü **10** (8 kare kutu profil, 1 boru, 1 plaka) | ❌ RM'ler EBOM'da tanımlı değil. Kalan 6 ve diğer ~200 imalat parçasının stok ölçüsü bilinmiyor |
| ~85 COTS/STD (COTS ~50, STD ~35) | COTS (SC + PN'siz/standartsız + COTS-RAW'ın RAW yarısı) **78**, STD (DIN/ISO) **81** | ❌ İkisi de fazla, STD iki katından fazla |
| 5 ana montaj (1, 2, 5, 19, 85) | Alt yapısı olan seviye-1 kalem **7**: 1, 2, 5, **9 SCREW JACK ASSY**, 19, 85, **94 COVER ASSY**. Kalan 90 seviye-1 satırı doğrudan ürün altındaki parçalar (bağlantı elemanları, aksesuarlar, tekil imalat parçaları) | ⚠ 9 ve 94 eksik |
| Seviye 2: 12 alt montaj | Alt yapısı olan seviye-2 kalem **23** | ❌ |
| SA ~30 | Montaj niteliğinde SA (R04/R05 rotalı) **32**. Ama tekil imalat parçası (talaşlı/lazer…) **216** ve dokümanda bunlar için tip yok | ⚠ Aşağıdaki "tip boşluğu"na bakın |
| FA = "1 MOBİLE AİRCRAFT…" ama Level-1 tablosunda "1 TELESCOPIC BALANCE BOOM = FA" | EBOM'da 1 = TELESCOPIC BALANCE BOOM (GE070101000800). Ürünün kendisi satır değil | ❌ Doküman kendi içinde çelişkili. **Karar:** FA = ürün (GE070101), seviye-1 montajlar SA |
| SBOM: TB-VINÇ-001 (Son Ürün) | Bu kod veride yok. Ürün kodu GE070101 | ⚠ FA kodu GE070101 alındı, TB-VINÇ-001 not olarak saklandı |
| SBOM aksesuarları SC11207600, SC11204700, SC11203800, SC11203900 | Dördü de EBOM'da **seviye-1 satırı** (öğe 45–48) | ⚠ MBOM'dan çıkarılıp SBOM'a taşınmalı, yoksa MRP'de çift sayılır |
| Kritik: 5.33 Sonsuz Dişli Mekanizması (seri) | 5.33'ün PN'si **GE070101000200 = 5 MAST ile aynı**. Bu bir döngü: MAST kendi içinde MAST içeriyor | ❌ **Kritik veri hatası.** 5.33 alt ağacı mühendislik yeni PN verene kadar MBOM'a alınamaz |
| Kritik: 9 SCREW JACK ASSY (COTS, seri) | PN `VK50-VH-A` hem 9 hem 9.1 (SCREW JACK) için kullanılmış (döngü). Ön ek kuralına da uymuyor | ❌ |
| COTS-RAW örnekleri (SC11203100, SC11201700, SC11202500, SC11204500, SC11202100) | Veride "COTS (ÜRÜN) + TALAŞLI/İşleme" işaretli **17** satır var. 5 örneğin hepsi içinde. Ama 4'ü **GE-** ön ekli (1.17.11, 43, 85.64, 90) | ⚠ Kural 17 satıra uygulanır |
| Rota matrisi | "Profil Kesim", "Conta Kesim", "Hidrolik Boru Üretim" (Tripod) ve "Yapıştırmalı Montaj" için rota yok. "Yapıştırmalı Montaj" R05'e eşlendi | ⚠ Rota master'a eklenmeli |
| Malzeme sertifikaları: S355JR, A36, 17-4PH, 4340 | Veride hepsi var (S355JR 16, A36 141, 17-4PH 11, 4340 16 satır). Ayrıca AL 6061-T6, C45, PA6, Kalaylı Bronz, AISI 304 gibi sertifika kuralı tanımsız malzemeler de var | ⚠ Sertifika tablosu genişletilmeli |
| R06 Boya: iş merkezi "Dış Kaynak" | Operasyon detayında BOYA-01/BOYA-02/FIRIN-01 iç iş merkezleri kullanılmış | ⚠ Doküman içi çelişki. **Karar:** R06 alt yüklenici, 4 op dokümandaki iş merkezi kodlarıyla tutuldu |
| EBOM Op 1…20 sütunları | İmalat (MAKE) satırlarının yalnızca **8/274**'ünde op var. Bu 8'in hepsi aynı 10 operasyonluk zincir (1→1.1→1.1.1/1.1.2, 1.3→1.3.1-3) ve **kopyala-yapıştır**. COTS satırlarında "Giriş Kontrol, Mekanik Montaj" var | ❌ Op sütunları rota kaynağı olarak kullanılamaz. Rotalar Üretim Yöntemi + Özel İşlem'den üretildi |
| Tedarik süresi | Dolu olan yalnızca **3/469** | ❌ MRP termin hesabı için veri yok |
| Ağırlık | Birim belirtilmemiş (ör. 297412.07; gram olduğu varsayıldı, doğrulanmadı) | ⚠ |

### Tip boşluğu
Dokümandaki tip listesi (RM, SA, FA, COTS, STD, DOC, PKG, PHANTOM) **imalat parçasını** (talaşlı/lazer tekil parça) ayrıca tanımlamıyor.
"SA = Yarı Mamul" tanımı Türkçe karşılığıyla imalat parçasını da kapsıyor. **Karar:** Şirket içinde üretilen her ara ürün `SA`.
Montaj mı parça mı ayrımı BOM'da alt kalem olup olmamasından türetilir. Yeni tip açılmadı.

## 2. Tripod Jack (GE070102) uyarlaması: farklar

| Konu | Portatif Vinç | Tripod Jack | Uyarlama |
|---|---|---|---|
| Satır / derinlik | 469 satır, 4 seviye | **81 satır, 3 seviye** (L1=30, L2=45, L3=6) | Model değişmez; recursive yapı derinlikten bağımsız |
| Toplam Adet | MİKT. zinciri × **1** | MİKT. zinciri × **60**. Toplam Adet bir **parti/sipariş miktarı** (60 adet seri üretim) içeriyor | MBOM yalnız **birim** MİKT. ile tutulur. 60 iş emri/MRP talep miktarıdır, BOM'a yazılmaz. Import kök çarpanını otomatik tespit eder |
| Toplam Adet tutarlılığı | 469/469 tutarlı | **3 tutarsız**: 18.1–18.3 (RULET MOUNT ASSY ×3 altında) Toplam=60, beklenen 180 | Sheet formülü üst montaj MİKT.'ını çarpmamış. MBOM doğru hesaplar, rapor edildi |
| Op adlandırma | "Op 1…Op 20" | **"OP 1…OP 20"** | Başlık eşlemesi büyük/küçük harf duyarsız |
| Üretim Yöntemi yazımı | Karışık (Talaşlı İmalat / TALAŞLI İMALAT) | Tamamı BÜYÜK HARF, İngilizce klavye (`ÇELIK`, `SıKMALı`) | Karşılaştırma anahtarı Türkçe→ASCII katlamalı |
| Yeni yöntemler | — | `PROFİL KESİM`, `CONTA KESİM`, `HİDROLİK BORU ÜRETİM`, `LAZER KESİM + TALAŞLI İMALAT` | İlk üçü için rota yok → rota boş + uyarı. Sonuncu R02→R01 |
| Tedarikçi | 74/469 dolu | **0/81** | COTS'ların tamamı tedarikçisiz → satın alma önerisi tedarikçisiz çıkar |
| PN tutarlılığı | 5↔5.33 ve 9↔9.1 döngü, 4 tanım çelişkisi | **SC22401700** 3 satırda 2 farklı parça (düz nipel / ters rekor), **SC22401800** 2 farklı parça (emiş hortumu / sıkmalı fitting) | Aynı kod iki farklı malzemeye işaret ediyor. HATA olarak raporlandı, import ilk tanımı kullanır |
| Seri/lot listesi | Dokümanda var | **Yok** | Varsayım: yalnızca FA seri izlenir. Kritik SA listesi mühendislikten gelmeli |
| SBOM | Doküman şablonu | Şablon yok. Öğe 26–30 "INSTALLATION TOOL" müşteriye giden alet olabilir | Varsayım: SBOM = FA + DOC×3 + PKG. Aletler MBOM'da kaldı, karar mühendisliğe bırakıldı |
| Hammadde | 10 ayrıştırılabilir | **1** (POD: iç Ø40 et 5). 1.5 "ST52 YADA C45" belirsiz → türetilmedi | |
| Kök montaj op'u | — | 1 STRUCTURAL WELD ASSY (Kaynaklı) satırında "Talaşlı İmalat 3 Eksen 1. Operasyon" | Kaynak sonrası işleme olabilir ama rota matrisinde yok. Çelişki olarak raporlandı |
