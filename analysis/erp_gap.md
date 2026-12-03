# Mevcut ERP ile fark analizi

## Senaryo: ERP kodu yok, modül ayrı servis olarak kuruluyor

Çalışma klasöründe (`C:\Users\ozbek\Desktop\Coskun Abi`) ERP kaynak kodu, şema dökümü ya da migration dosyası **yok**.
Klasörde yalnızca uyum dokümanı vardı ve git deposu da değildi. ERP sunucusuna erişim de yok.
Bu yüzden "mevcut ERP'de hangi dosya/tablo" sütunu doğrulanamadı. Değerler, dokümanın §2.1'deki "perakende tek ürün ERP'si"
tarifinden çıkarılmış **varsayımlardır** ve `?` ile işaretlidir.

**Seçilen mimari:** ERP'nin yanında çalışan ayrı bir servis (`mbom` Python paketi + kendi SQLite veritabanı, ileride PostgreSQL).
- ERP'ye **hiçbir şey yazmaz**. Çıktıları dışa aktarım (CSV/JSON) ve **eşleme katmanı** (`erp_item_map`) üzerinden verilir.
- Sipariş ve iş emri **taslak** olarak üretilir. ERP'ye kayıt her zaman kullanıcı onayıyla yapılır.
- ERP kodu/şeması bulunduğunda `erp_item_map` + bir adaptör (ERP tablo adları) yazılarak entegre edilir. Migration'lar ERP'deki var olan tablolara yalnızca kolon **ekleyecek** biçimde uyarlanabilir.

ERP'nin sipariş ve iş emri ekranlarının kullandığı tablolar: **bilinmiyor** (kod yok). Geçiş planında ilk adım bunu tespit etmek (ROADMAP §3).

## 10 kısıt: mevcut durum ve öneri

| # | Kısıt | Mevcut ERP'de | Dosya/tablo | Önerilen değişiklik (yan servis) | ERP'ye nasıl gider |
|---|---|---|---|---|---|
| 1 | Düz BOM | Yok / tek seviye (?) | ? (ürün tablosu) | `bom_header` + `bom_line` (parent-child, find_no, line_order) + recursive CTE ile explosion/where-used, döngü reddi | Düzleştirilmiş (seviye+yol) BOM CSV'si; ERP tek seviye taşıyorsa her montaj için ayrı tek seviyeli BOM |
| 2 | Parça tipi yok | Yok (?) | ? (ürün tablosu) | `item.item_type` (RM/SA/FA/COTS/STD/DOC/PKG/PHANTOM) + `make_buy` | ERP ürün kartına "tip" ek kolonu (kolon ekleme serbest) |
| 3 | Rota sınırlı | Yok / basit (?) | ? | `work_center`, `operation_master`, `routing`, `routing_operation` (setup/run, is_inspection, is_subcontract) | İş emri taslağında operasyon listesi olarak |
| 4 | Revizyon/ECO yok | Yok (?) | ? | `item.revision`, `bom_header.revision/status/effective_from/to`, `eco`, `eco_line` | Released revizyonun BOM'u. ERP'ye yalnız efektif olan gider |
| 5 | Seri izlenebilirlik yok | Yok (?) | ? | `item.serial_tracking` (none/lot/serial), `serial_master`, `serial_component` | Sevkiyat/etiket verisinde seri no |
| 6 | Phantom yok | Yok (?) | ? | `item.phantom_flag`. Explosion ve iş emri phantom'u geçer, MRP stoklamaz | ERP'ye phantom kalemler hiç gönderilmez (BOM düzleştirilir) |
| 7 | COTS-RAW ayrımı yok | Yok (?) | ? | Import kuralı: `XXX-RAW` (COTS, BUY) + `XXX` (SA, MAKE, R01) | ERP'de iki ayrı ürün kartı |
| 8 | Alternatif malzeme yok | Yok (?) | ? | `alt_item` (item, alt, öncelik, oran, geçerlilik) | Satın alma önerisinde not |
| 9 | Maliyet roll-up yok | Ortalama/son alış (?) | ? | `cost_rollup` + parametrik iş merkezi saat ücreti ve setup/run | Standart maliyet CSV'si |
| 10 | SBOM yok | Yok (?) | ? | `bom_type='SBOM'` başlığı (MBOM'dan bağımsız) + DOC/PKG kalemleri | Satış siparişi/sevkiyat satırları |

## Mevcut ERP'ye geri uyumlu ekleme ilkesi
- Var olan tablo/kolon silinmez ve yeniden adlandırılmaz. Yalnızca nullable kolon ve yeni tablo eklenir.
- Her migration'ın `down` adımı vardır (`mbom/migrations/*.sql`, `-- down` bölümü).
- ERP kodu gelince `item` ↔ ERP ürün kartı eşlemesi `erp_item_map(item_code, erp_product_id)` ile yapılır. Ürün kodları değişmez.
