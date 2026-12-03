# Coskun Abi: EBOM → MBOM/SBOM + PlanFlow test yamaları (Claude için notlar)

Son güncelleme: 2026-12-03. Başka bilgisayarda (evde) kaldığın yerden devam etmek için önce bunu oku.
GitHub: `xsnox0/coskun-abi-mbom` (PRIVATE, herkese açık yapılmamalı: gerçek şirket verisi içerir).

## Kullanıcı hakkında
- Türkçe yazar, sade dil ister. ERP'nin kullanıcısıdır, geliştiricisi değil.
- Önemli kararlarda önce sor. Gerçek PlanFlow sunucusuna hiçbir şey yazılmaz; her şey yerel test kopyasında denenir.
- Değişiklikten önce yedek al (`dosya.yedek-YYYYMMDD-HHMM`), veri betiklerini `up|down` (geri alınabilir) yaz.

## Bu klasörde ne var

| Yol | Ne işe yarar |
|---|---|
| `mbom/` | Python paketi (`erp` komutu). EBOM'u (mühendislik ürün ağacı) MBOM/SBOM'a çevirir. Yerel SQLite (`mbom.db`), ERP'ye yazmaz. Komutlar: `analyze`, `import-ebom`, `tree`, `cost`, `wo`, `mrp`, `eco`, `serial`, `ship` (bkz. `README.md`). |
| `mbom/migrations/` | Veritabanı şeması (0001 çekirdek, 0002 BOM, 0003 ECO/maliyet/izlenebilirlik). |
| `tests/` | pytest, 30 test. Çalıştır: `.venv\Scripts\python -m pytest` |
| `data/raw/` | Ham EBOM verisi: GE070101 ve GE070102 ürünleri (Sayfa1 = ağaç, Operasyonlar = rotalar). Salt okunur. |
| `analysis/` | Analiz raporları. **Başlangıç noktası: `analysis/ROADMAP.md`** (ne yapıldı, açık veri sorunları, varsayımlar). |
| `config/` | Maliyet parametreleri (boş: süre/ücret bilinmiyor) ve SBOM şablonları. |
| `docs/`, `ERP UYUM DOSYASI.docx` | Şirketin verdiği ERP uyum dokümanı (+ markdown çevirisi). |
| `scripts/pf_*.js` | PlanFlow **test verisi** betikleri (`node scripts/pf_x.js up|down <test-veri.json>`). Hepsi geri alınabilir. |
| `scripts/pf_bom_agac.py` | EBOM'dan PlanFlow için `bom-agac.js` (sipariş kalemi ağacı) üretir. |
| `planflow-test-yama/` | PlanFlow-Test'e uygulanan yamanın kopyası + **`OKU-BENI.md` (bugün yapılan her şeyin ayrıntılı günlüğü)**. |
| `planflow-klon/` | Ayrı git deposu (bu depoya dahil değil, .gitignore'da). Bkz. aşağıda. |
| `css1.txt`, `css2.txt`, `index.txt`, `js.txt` | Gerçek PlanFlow "Siparişler" sayfasının kaydedilmiş HTML/CSS/JS dökümü (tasarım referansı). |
| `PlanFlow-Test-main.zip` | PlanFlow-Test deposunun 2026-12-03 tarihli zip kopyası. |
| `out/`, `.venv/`, `mbom.db` | Üretilen dosyalar, git'e gitmez. |

Kurulum (yeni bilgisayarda):
```powershell
python -m venv .venv; .venv\Scripts\pip install -e .[dev]
.venv\Scripts\python -m pytest
```

## 2026-12-03'te yapılanlar (özet)
1. **mbom modülü** sıfırdan yazıldı: analiz → veri modeli → import → fonksiyonlar → testler (ayrıntı `analysis/ROADMAP.md`).
2. **PlanFlow-Test (yerel test kopyası) yamaları** (`planflow-test-yama/OKU-BENI.md`):
   - Sipariş Detayı'nda "Sipariş Kalemleri" ürün ağacı olarak (1, 1.1, 1.1.1; aç/kapat oku; Reddit tarzı çizgiler; "Alt İş Emri Ekle").
   - Akış Tahtası: alt iş emri olan her iş emrinin kartlarında "⧉ N alt kalem %X" butonu + ilerleme çubukları; tıklayınca alt kalem listesi. İş emri listesi her açılışta tazelenir.
   - İlerleme = bütün partiler (adımına göre) + içindeki bütün alt iş emirleri (özyinelemeli, eşit ağırlık). Hesap test sunucusunda (gerçek sunucuda yok).
   - test-sunucu.js: gerçek sunucu gibi iş emri numarası (WO-YYYY-N), hedef adedi kadar ilk kart, `pf_ilerleme`/`pf_genel` ilerleme alanları.
3. **Test verisi** (yalnızca yerel kopya): 19746202630 siparişi GE070101 + GE070102 kalemleriyle birleştirildi, 519 iş emri açıldı,
   örnek rotalar ve rastgele örnek kartlar eklendi, ara montajlara Son Kontrol adımı eklendi. Hepsi `scripts/pf_*.js down` ile geri alınır.
   **Şu anki görünüm:** GE070101 altındaki 470 iş emri TAMAMLANDI gösteriliyor (`scripts/pf_urun_tamamla.js`; eski 512 kart geri alma dosyasında, `down` ile döner).
   UYARI: Gerçek sistemden yeniden "Veri Çek" yapılırsa bu değişiklikler gider.

4. **Günlük rapor (Word):** `docs/PLANFLOW_GUNCELLEME_20261203.docx` (ekran görüntüleri `docs/ekran-20261203/`). Kopyası PlanFlow-Test deposunda `belgeler/`.

## İlgili depolar (hepsi xsnox0, hepsi private)
| Depo | Yerel yol (iş bilgisayarı) | İçerik |
|---|---|---|
| `coskun-abi-mbom` | `Desktop\Coskun Abi` | Bu depo. |
| `PlanFlow-Test` | `Desktop\pf-test-inceleme\PlanFlow-Test-main` | Yerel klasör artık bu deponun git kopyası (17:30 bağlandı). PlanFlow'un yerel test kopyası (derlenmiş arayüz + sahte Node sunucu). Bugünkü yamalar ve test verisi burada. Kendi `CLAUDE.md`'si var. |
| `planflow-klon` | `Desktop\Coskun Abi\planflow-klon` (dal `mbom-entegrasyon`), `Desktop\Arastirma\planflow-klon` (dal `kor-sayim`) | PlanFlow'un sıfırdan yazılmış HTML/JS klonu. `mbom-entegrasyon`: Mühendislik menüsü (Ürün Ağaçları, İş Emri Önerisi, MRP, Sevkiyat, ECO, Veri Sorunları) + canlı ERP düzeninde Sipariş Detayı. `kor-sayim`: rol bazlı kör stok sayımı. |
| `ENG-HAVACILIK-ERP` | `Desktop\Arastirma\ENG-HAVACILIK-ERP` | Tüm PlanFlow sürümlerinin ve ENG-Havacilik / ENG-MES projelerinin geçmişleriyle toplandığı arşiv deposu. |

## Açık işler
- `analysis/ROADMAP.md` bölüm 2: mühendislikçe düzeltilmesi gereken veri sorunları (aynı PN'li farklı parçalar vb.).
- WO-2026-9097, kaldırılan SAS 1 kalemine bağlı kaldı (test verisi).
- Örnek rotalar ve ürün rotası (Mekanik Montaj → Son Kalite) varsayımdır; gerçek rotalar gelince değiştirilmeli.
- Yamalar gerçek PlanFlow'a uygulanmadı (kullanıcı "at" demeden uygulanmaz). İlerleme hesabı ve hedef kartı gerçek sunucuya da eklenmeli.
- Gerçek WO-2026-10097-1..10 hepsi kalem 473'e bağlı; kendi kalemlerine bağlanması önerildi, onay bekliyor.
- Geri alma dosyaları (`test-veri.json.*-geri.json`) .gitignore yüzünden depoda yok: yalnız iş bilgisayarında. Evde `down` çalışmaz; evde veri değişecekse önce yedek al.
