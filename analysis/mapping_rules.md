# Eşleme kuralları

Kodda tek kaynak `mbom/rules.py` ve `mbom/ebom.py`. Bu dosya onların insan okunur özetidir.

## 0. Normalizasyon
- Tüm hücreler: trim, iç boşluk/satır sonu → tek boşluk.
- Karşılaştırma anahtarı: Türkçe karakterler ASCII'ye katlanır (ı/İ/I→i, ş→s, ğ→g, ü→u, ö→o, ç→c), küçük harf.
  `KAYNAKLI MONTAJ` = `Kaynaklı Montaj`, `ÇELIK` = `Çelik`. Görüntülenen değer orijinal Türkçe haliyle saklanır.
- Başlıklar da anahtarla eşlenir (`Op 1` = `OP 1`).

## 1. Revizyon
| EBOM | MBOM | Not |
|---|---|---|
| `+` | `A` | Doküman kuralı |
| `A`, `B`, … | aynı (büyük harf) | |
| boş, BUY kalem | `-` | Satın alınan kalemde revizyon yok |
| boş, MAKE kalem | `-` + **REV_BOS** uyarısı | Uydurma değil, mühendislik girmeli |

## 2. Kalem kodu
| Durum | Kod |
|---|---|
| Parça No dolu | Parça No (büyük harf) |
| Parça No boş/`-` ve Standart dolu | `STD-<standart>-<ölçü>-<malzeme>`, ör. `STD-DIN912-M6X12-A2`. Ölçü Tanım'daki `M..x..` ifadesidir, yoksa tanımın kısaltması. Aynı vida farklı montajlarda tek kalem olur |
| Parça No boş, Standart boş | `TBD-<tanım>-<malzeme>` + **PN_BOS (HATA)** |
| COTS-RAW açılımı | `<PN>-RAW` |
| Ürün (seviye 0) | Ürün kodu: `GE070101`, `GE070102` |

## 3. Üretim Yöntemi → Item_Type, make/buy, rota
Yöntem metni `+` ve ` ve ` ile parçalanır. Her parça aşağıdaki tabloyla eşlenir. Rota zinciri yazılış sırasını korur,
ardından Özel İşlem'den gelen R07 ve R06 eklenir. Doküman matrisindeki "Döküm+talaşlı+boya = R08→R01→R06" ve
"Kaynaklı+çinko+boya = R04→R07→R06" sıralamaları bu kuralla birebir üretilir.

| Yöntem parçası (anahtar) | Kod |
|---|---|
| `cots urun`, `cots` | COTS |
| `talasli imalat`, `isleme` | R01 |
| `lazer kesim` | R02 |
| `abkant bukum`, `bukum` | R03 |
| `kaynakli montaj`, `kaynak` | R04 |
| `montaj`, `yapistirmali montaj` | R05 |
| `dokum` | R08 |
| `mjf 3d yazici baski` | R09 |
| `dikim` | R10 |
| `balata imalati` | R11 |
| `yay imalati` | R12 |
| `vakumlu dokum` | R13 |
| `profil kesim`, `conta kesim`, `hidrolik boru uretim` | **eşleme yok**: rota boş + YONTEM_TANIMSIZ uyarısı |

| Özel İşlem içinde geçen | Ek rota |
|---|---|
| kaplama, çinko, krom, fosfat, eloksal, galvaniz, plated, pasivasyon | R07 |
| boya, RAL | R06 |

Satın alınan (BUY) kalemlerde Özel İşlem yalnızca `item.special_process` alanına yazılır, rota açılmaz (tedarikçi kaplı getirir).

| Sonuç | Item_Type | make_buy |
|---|---|---|
| Yalnız COTS, PN boş + Standart dolu (veya `STD-`) | STD | BUY |
| Yalnız COTS | COTS | BUY |
| COTS + işlem (talaşlı/kaynak/işleme) | **COTS-RAW açılımı**: `XXX` = SA/MAKE (rota: işlemler), `XXX-RAW` = COTS/BUY, `XXX → XXX-RAW ×1` | |
| Diğer | SA | MAKE |
| Ürünün kendisi (seviye 0) | FA | MAKE, rota R05 |
| PHANTOM | Otomatik atanmaz (EBOM'da bilgi yok). `phantom_flag` elle/ECO ile açılır | |

Örnekler:

| Yöntem (+ Özel İşlem) | Rota |
|---|---|
| Talaşlı İmalat | R01 |
| Lazer Kesim ve Abkant Büküm | R02→R03 |
| Kaynaklı Montaj + "EPOKSİ … RAL 6038" | R04→R06 |
| Kaynaklı Montaj + "ÇİNKO … + EPOKSİ … RAL" | R04→R07→R06 |
| Döküm + Talaşlı İmalat (+boya) | R08→R01(→R06) |
| COTS ÜRÜN + TALAŞLI İMALAT | XXX: R01, XXX-RAW: BUY |
| COTS + TALAŞLI İMALAT + KAYNAK | XXX: R01→R04, XXX-RAW: BUY |

## 4. Rota şablonları ve iş merkezleri
| Rota | İş merkezi | Alt yüklenici | Op'lar |
|---|---|---|---|
| R01 | CNC | hayır | 10 Talaşlı İmalat |
| R02 | DK-LAZER | **evet** | 10 Lazer Kesim |
| R03 | DK-ABKANT | evet | 10 Abkant Büküm |
| R04 | DK-KAYNAK | evet | 10 Kaynaklı Montaj |
| R05 | MONTAJ | hayır | 10 Genel Montaj |
| R06 | BOYA-01/02, FIRIN-01 | evet | 10 Yüzey Hazırlık (5/2), 20 Epoksi Astar (10/5), 30 Toz Boya (15/8), 40 Fırın (20/30) |
| R07 | DK-KAPLAMA | evet | 10 Kaplama |
| R08 | DK-DOKUM | evet | 10 Döküm |
| R09 | 3D-MJF | hayır | 10 3D Baskı |
| R10 | DIKIM | hayır | 10 Dikim |
| R11 | DK-BALATA | evet | 10 Balata İmalatı |
| R12 | YAY | hayır | 10 Yay İmalatı |
| R13 | VAKUM | hayır | 10 Vakum Döküm |

"Dış Kaynak" yazan rotalar alt yüklenici kabul edildi. Setup/run süreleri yalnızca R06 için dokümanda var. Diğerleri **boş**
bırakıldı ve maliyet raporunda "süre yok" diye işaretlenir. Parametre dosyası: `config/cost_params.json`.

Bir kalemin rotası, rota zincirindeki şablonların ardışık birleşimidir. Op no'lar 10'ar artar.
Ardından **kalite adımı** eklenir: MAKE kalemlerde zincir sonuna `Son Kontrol` (KALITE), her alt yüklenici bloğundan sonra `Giriş Kontrol` (KALITE).

## 5. Op sütunu değeri → tip + iş merkezi
| Op değeri (Operasyonlar listesi) | Tip | İş merkezi | Rota |
|---|---|---|---|
| Talaşlı İmalat … (tüm eksen/op varyantları), Torna 1–8, Torna, Freze, Kayar Otomat, Dişli İşleme | IMALAT | CNC | R01 |
| Taşlama, Honlama, Planyalama | IMALAT | TASLAMA | R01 |
| Dalma Erezyon, Tel Erezyon | IMALAT | EREZYON | R01 |
| Mekanik Montaj, Helicoil Takma, Pim Çakma | IMALAT | MONTAJ | R05 |
| Tesviye | IMALAT | TESVIYE | — |
| Lazer Markalama, Markalama, Poşet Markalama / Etiketleme, Serigrafi | IMALAT | MARKALAMA | — |
| PAKETLEME | IMALAT | PAKETLEME | — |
| Üretime Hazırlık Operasyonu | IMALAT | HAZIRLIK | — |
| Yay | IMALAT | YAY | R12 |
| Giriş Kontrol, Ara Kontrol, Son Kontrol, Kaynağında Muayene, Sıvı Penetrant Testi | KALITE | KALITE | — |
| Lazer Kesim | ALT_YUKLENICI | DK-LAZER | R02 |
| Sac Kesim / Büküm | ALT_YUKLENICI | DK-ABKANT | R03 |
| Kaynak | ALT_YUKLENICI | DK-KAYNAK | R04 |
| Boya | ALT_YUKLENICI | DK-BOYA | R06 |
| Kaplama | ALT_YUKLENICI | DK-KAPLAMA | R07 |
| Isıl İşlem, Kumlama, Pasivasyon, Su Jeti, Plastik Enjeksiyon | ALT_YUKLENICI | DK-GENEL | — (varsayım: dışarıda yapılıyor) |
| Boş Bırak, Hazır Ürün | YOK | — | yer tutucu, yok sayılır |

### EBOM op zincirinin kullanımı
- **BUY kalemler:** `Giriş Kontrol` → `item.incoming_inspection = 1`. `Mekanik Montaj` üst montajın R05 adımına aittir, kalemin rotası olmaz.
- **MAKE kalemler:** EBOM op zinciri ancak (a) üst montajın zinciriyle birebir aynı **değilse** (kopya şüphesi) ve
  (b) içindeki her imalat/alt yüklenici op'u kalemin rota zinciriyle **tutarlıysa** rota olarak kullanılır.
  Aksi halde yok sayılır, şablon rota kullanılır ve uyarı yazılır.
  Mevcut iki üründe bu koşulları sağlayan **hiçbir** MAKE zinciri yok, yani tüm rotalar şablondan üretiliyor.

## 6. COTS-RAW açılımı uygulanan satırlar
Yöntem anahtarında hem `cots`/`cots urun` hem de bir işlem parçası (talaşlı/işleme/kaynak) olan satırlar:
GE070101'de 17 satır (`COTS ÜRÜN + TALAŞLI İMALAT`×13, `COTS + TALAŞLI İMALAT`, `COTS+Talaşlı İmalat`,
`COTS ÜRÜN + İşleme`, `COTS + TALAŞLI İMALAT + KAYNAK`), GE070102'de 1 satır (18.3 RULET SCREW).
Tedarikçi, Tedarikçi P/N ve Tedarik Süresi `-RAW` kalemine yazılır. Malzeme ve Özel İşlem işlenmiş kaleme yazılır.

## 7. Hammadde (RM)
EBOM'da RM satırı yok. Yalnızca Açıklamalar sütununda stok ölçüsü **açıkça** yazılı ve Malzeme tek bir kaliteye eşlenebiliyorsa üretilir:
| Desen | Kod | Birim / miktar |
|---|---|---|
| `AxBxC Kare Kutu Profil, L=n` | `RM-AxBxC-<kalite>` | M, n/1000 |
| `ÇAP d mm, ET KALINLIĞI t mm, L=n` | `RM-BORU-dxt-<kalite>` | M, n/1000 |
| `L:n mm, İÇ ÇAP:d mm, T:t` | `RM-BORU-IDdxt-<kalite>` | M, n/1000 |
| `AxBxC PLAKA` | `RM-Plaka-AxBxC-<kalite>` | AD, 1 |
Kalite: S355→S355JR, A36→A36, C45/1.0503→C45, 17-4→17-4PH, 4340, 6061→AL6061T6, 5754→AL5754.
"YADA/VEYA" içeren malzeme ("ST52 YADA C45") belirsiz sayılır ve RM türetilmez. Fire/kesim payı **eklenmez** (veri yok).

## 8. Seri/lot izleme
- FA: her zaman `serial`.
- GE070101 (doküman): 1, 5, 19, 1.5, 5.33, 85, 9 → serial; 1.1, 5.1 → lot. Atama ÖĞE NO. üzerinden kalem koduna yapılır.
  5.33 döngü nedeniyle MBOM'a alınamıyor. 9'un PN'si (VK50-VH-A) geçerli olduğu için 9 izlenir.
- GE070102: listede yok, yalnızca FA izlenir (varsayım).

## 9. SBOM şablonu
`config/sbom_templates.json`: FA + aksesuarlar (EBOM'daki kodlarla) + DOC + PKG. Aksesuar olarak işaretlenen EBOM satırları
MBOM'dan **çıkarılır** ve yalnızca SBOM'da yer alır. Böylece MRP'de çift sayılmaz.
