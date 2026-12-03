# ROADMAP: EBOM → MBOM/SBOM modülü

Belge referansı: ERP-MBOM-2026-001. Tarih: 2026-12-03.

## 1. Yapılanlar

| Aşama | Commit | İçerik |
|---|---|---|
| 0–1 Analiz | `533de77` | Ham veri (`data/raw`, salt okunur), doküman çevirisi, `ebom_profile.md`, `data_issues.csv`, `gap_analysis.md`, `erp_gap.md`, `mapping_rules.md` |
| 2 Veri modeli | `6e60ddf` | 3 migration (up/down): item, bom_header/line (EBOM/MBOM/SBOM), routing, work_center, operation_master, eco/eco_line/eco_history, alt_item, cost_rollup, serial_master/component, material_cert, iş emri taslakları, erp_item_map, import_run. Recursive CTE ile explosion, where-used ve döngü reddi |
| 3 Import | `0b5f9d5` | `erp import-ebom --source <csv/xlsx/sheets-url> [--dry-run]`: normalizasyon, ağaç, tip/rota, COTS-RAW, RM türetme, SBOM şablonu, fark + hata raporu, idempotency, yeni revizyonda ECO taslağı |
| 4 Fonksiyonlar | `da4d894` | `tree` (ağaç, seviye, where-used, as-of), `cost`, `wo` (taslak + onay), `mrp`, `eco`, `serial`, `ship` |
| Testler | tüm commit'ler | 30 otomatik test: gerçek iki ürünle entegrasyon, toplam adet doğrulaması, döngü, COTS-RAW, idempotent import, revizyon/ECO cut-over, xlsx kaynağı |

**Mimari:** ERP kodu ve erişimi olmadığından ERP'nin yanında çalışan ayrı bir servis kuruldu (Python 3.13, SQLite, stdlib sqlite3).
ERP'ye hiçbir şey yazmaz. İş emri ve satın alma önerileri taslaktır, onay kullanıcı adıyla ayrı bir komuttur.
`db.connect` URL biçimli (uzak) bağlantıyı reddeder.

**Seçilen varsayımlar** (hepsi `mapping_rules.md` / `gap_analysis.md` içinde):
- FA = ürünün kendisi (GE070101 / GE070102). Seviye-1 montajlar SA. Dokümandaki "1 = FA" çelişkisi bu yönde çözüldü.
- Şirket içi üretilen her ara ürün (parça veya montaj) `SA`. Yeni tip açılmadı.
- Rotalar EBOM Op sütunlarından değil, Üretim Yöntemi + Özel İşlem'den. Op sütunları kopya ve çelişkili.
- "Dış Kaynak" iş merkezli rotalar (R02, R03, R04, R06, R07, R08, R11) alt yüklenici.
- MBOM birim miktarla tutulur. Tripod'daki ×60, iş emri/MRP talep miktarıdır.
- SBOM aksesuarları MBOM'dan çıkarılır. GE070102 SBOM şablonu varsayımdır.
- Hammadde yalnızca Açıklamalar'da stok ölçüsü açıkça varsa türetilir. Fire eklenmez.
- Süre, saat ücreti ve fiyatlar bilinmiyor; boş bırakıldı (`config/cost_params.json`). Roll-up eksikleri ayrıca listeler.

## 2. Açık veri sorunları (mühendislikle düzeltilmeli)

Tam liste: `analysis/data_issues.csv` ve her import'ta `out/import_*/errors.csv`.

### Bloklayıcı (HATA)
| # | Ürün | Sorun | Etki |
|---|---|---|---|
| 1 | GE070101 | **5 MAST ve 5.33 Sonsuz Dişli Mekanizması aynı PN (GE070101000200)** | 5.33 ve alt ağacı (17 satır) MBOM'a alınmadı. Seri izlenen kritik montaj eksik, maliyet ve MRP eksik |
| 2 | GE070101 | **9 SCREW JACK ASSY ve 9.1 SCREW JACK aynı PN (VK50-VH-A)**. Ön ek kuralına da uymuyor (VK50-VH-A, TR_40x7) | 9 tek COTS kalem olarak alındı, 9.1/9.2 atlandı |
| 3 | GE070102 | **SC22401700** iki farklı parça (düz nipel / ters rekor), **SC22401800** iki farklı parça (emiş hortumu / sıkmalı fitting) | Tek kalem oluştu, ilk tanım kullanıldı. Satın almada yanlış parça riski |

### Düzeltilmesi gereken (UYARI)
| Sorun | GE070101 | GE070102 |
|---|---|---|
| Toplam Adet tutarsız (18.1–18.3: 60 yazılmış, 180 olmalı) | 0 | 3 |
| Op zinciri üst montajın kopyası / yöntemle çelişkili | 7 / 8 | 0 / 1 |
| Rota matrisinde olmayan yöntem (Profil Kesim, Conta Kesim, Hidrolik Boru Üretim) | 0 | 3 |
| İmalat parçasında revizyon boş | 17 | 1 |
| İmalat parçasında malzeme boş | 10 | 0 |
| COTS tedarikçisi boş | 9 | 21 (tümü) |
| Parça no boş (STD kodu türetildi) | 130 | 9 |
| Ön ek kuralı ihlali (GE- ön ekli satın alma, standart dışı PN) | 4 | 0 |
| Montaj yöntemli ama alt parçası yok (1.11 SWIVEL JACK) | 1 | 0 |

### Eksik ana veri (BİLGİ, ama canlıya geçişi engeller)
- Hammadde stok ölçüsü bilinmeyen imalat parçası: 202 + 42. Doküman 16 RM diyor, veride türetilebilen 10 + 1.
- Tedarik süresi dolu: 3/469 ve 0/81. MRP termin hesabı yapılamaz.
- Setup/run süreleri yalnızca R06 için var. İş merkezi saat ücretleri yok. Alış/alt yüklenici fiyatları yok.
- Ağırlık sütununun birimi belirsiz (gram varsayımı doğrulanmadı). Ürün ağırlığı ve boyutu yok, etikette boş kalır.
- Tripod için seri/lot izlenecek kritik SA listesi ve SBOM (aksesuar, ambalaj) tanımı yok.
- Sertifika kuralları yalnızca 4 malzeme için tanımlı. AL 6061, C45, 17-4PH dışı paslanmazlar, PA6, bronz vb. için kural yok.

## 3. Canlıya geçiş: kademeli göç planı (doküman: ham veri → rota → BOM → test → geçiş)

| Adım | İş | Çıkış kriteri | Sorumlu |
|---|---|---|---|
| 0. ERP keşfi | ERP kaynak kodu/şeması temin edilir. Ürün, sipariş, iş emri, stok tabloları ve iş emri ekranının kullandığı tablolar çıkarılır. `erp_item_map` ve bir dışa aktarım adaptörü yazılır | ERP tablo eşleme dokümanı onaylı | BT + bu modül |
| 1. Ham veri | `data_issues.csv` HATA'ları kapatılır (5.33, VK50, SC22401700/1800). REV/malzeme/tedarikçi boşlukları doldurulur. RM ölçüleri ve tedarik süreleri girilir. EBOM yeniden çekilir (`data/raw` yeni tarihli klasöre) | `import-ebom --dry-run` HATA = 0 | Mühendislik + Satın alma |
| 2. Rota | İş merkezleri, saat ücretleri, setup/run süreleri ve alt yüklenici fiyatları `cost_params.json`'a girilir. Yeni rotalar eklenir (Profil Kesim, Conta Kesim, Hidrolik Boru). Op zincirleri EBOM'da düzeltilirse importer onları kullanır | `erp cost GE070101` → `complete: true` | Üretim planlama + Finans |
| 3. BOM | Test DB'sine import. ECO-…-001 Review → Approved → Released (efektif tarih). SBOM şablonları onaylanır | İki ürünün MBOM'u mühendislik tarafından satır satır onaylı | Mühendislik |
| 4. Test (paralel) | Bir gerçek sipariş için iş emri taslağı + MRP önerisi, mevcut ERP'deki manuel planla karşılaştırılır. Maliyet ±%3 hedefi (doküman) | MRP doğruluğu ≥ %95, maliyet sapması ≤ %3 | Planlama |
| 5. Geçiş | ERP'ye **kolon ekleyen** migration'lar (tip, revizyon, make_buy…) ERP test kopyasında denenir, sonra onaylı bakım penceresinde canlıya. Ürün kartları ve tek seviyeli BOM'lar dışa aktarım dosyasıyla, kullanıcı onayıyla yüklenir. Önce Tripod (küçük, 81 satır), sonra Vinç | Onaylı geçiş kontrol listesi | BT + Planlama |
| 6. İşletim | Her EBOM değişikliği `import-ebom` → ECO → Release. Eski revizyon açık iş emri bitince Obsolete | — | Mühendislik |

Not: 5. adımdaki canlı veritabanı yazımları bu çalışmada **yapılmadı** ve kullanıcı onayı olmadan yapılmayacak.

## 4. Riskler

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| ERP şeması bilinmiyor. Gerçek tablo yapısı tek seviyeli BOM'u bile desteklemiyor olabilir | Yüksek | Yüksek | Adım 0. Yan servis + dışa aktarım modeli ERP değişikliğini en aza indirir |
| EBOM'da PN tekrarları/döngüler (5.33, VK50, SC224017/18) düzeltilmeden geçiş | Orta | Yüksek | Import HATA > 0 iken Release yapılmamalı (süreç kuralı) |
| RM, süre ve fiyat verisi eksik, maliyet ve MRP güvenilmez | Yüksek | Yüksek | Roll-up eksikleri listeler, `complete=false` iken maliyet onaylanmaz |
| Türetilmiş kodlar (STD-, RM-, -RAW) ERP'deki mevcut stok kodlarıyla çakışabilir | Orta | Orta | `erp_item_map` ile eşleme, geçiş öncesi stok kodu karşılaştırması |
| Ortak STD/COTS kalemlerde iki ürün arasında öznitelik farkı | Düşük | Düşük | Importer üzerine yazmaz, ÇAKIŞMA raporlar |
| Dokümandaki rakamlar ve tanımlar veriyle tutmuyor (97/469, 230/407, FA tanımı) | Kesin | Orta | `gap_analysis.md`. Doküman revize edilmeli |
| Tripod SBOM şablonu ve seri listesi varsayım | Orta | Orta | Şablon `assumption: true` işaretli, onay bekliyor |
| SQLite tek kullanıcılı | Orta | Düşük | SQL standart tutuldu. PostgreSQL'e taşıma için recursive CTE'ler uyumlu, yalnızca `printf`/`instr` karşılıkları değişmeli |
| Google Sheets kaynağı canlı değişebilir | Orta | Orta | Her import kaynak hash'i ile `import_run`'a yazılır. Ham veri `data/raw`'da dondurulur |
