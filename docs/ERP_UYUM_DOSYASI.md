EBOM'DAN ERP'YE DÖNÜŞÜM VE YOL HARİTASI

Montajlı Son Kullanıcı Ürün için Uyarlama

| Alan | Değer |
|---|---|
| Belge No | ERP-MBOM-2026-001 |
| Versiyon | 1.0 |
| Tarih | 03.12.2026 |
| Kapsam | Mobile Aircraft Maintenance Hoisting (Portatif Vinç) ürün ailesi |
| Hazırlayan | Üretim Planlama ve Proje Mühendisliği |
| Onay | — |

1. YÖNETİCİ ÖZETİ

1.1 Amaç

Bu belge, PLM/CAD ortamında EBOM (Mühendislik Ürün Ağacı) olarak ayrıştırılmış, çok seviyeli ve montajlı bir son kullanıcı ürününün (Portatif Vinç), perakende tek ürün üretimi için tasarlanmış özel bir ERP sistemine aktarılması için gereken yapısal dönüşümü, veri modeli genişletmelerini ve yol haritasını tanımlar.

1.2 Mevcut Durum

EBOM: 97 ana satır, 4 seviye derinlik, ~230 tekil parça (standart parçalar dahil).

Ürün yapısı: Montaj → Kaynaklı Montaj → Talaşlı/Lazer Parça → Hammadde.

Sorun: EBOM'un karmaşıklığı, mevcut ERP veri modeliyle doğrudan uyumsuz.

1.3 Hedef

Son kullanıcıya tek bir satılabilir ürün olarak teslim edilecek yapıyı, ERP'de çok seviyeli, izlenebilir, maliyetlenebilir ve revizyon kontrollü bir yapıya dönüştürmek.

Teslim yapısını SBOM (Sevkiyat Ürün Ağacı) ile MBOM (Üretim Ürün Ağacı) olarak ikiye ayırmak.

ERP'nin mevcut kısıtlarını veri modeli genişletmeleri ile aşmak.

1.4 Yaklaşım

4 katmanlı dönüşüm modeli:

Veri temizliği (parça no, revizyon, malzeme, tedarikçi).

Veri modeli genişletme (ERP'ye yeni alanlar/tablolar).

MBOM + SBOM yapısı (üretim ve teslim ayrımı).

Kademeli göç (ham veri → rota → BOM → test → geçiş).

1.5 Beklenen Kazanımlar

| Kazanım | Ölçü |
|---|---|
| Doğru maliyetlendirme | ±%3 sapma (mevcut: bilinmiyor) |
| MRP doğruluğu | ≥%95 |
| İzlenebilirlik | Seri no ile tam ağaç |
| Revizyon kontrolü | Her ECO'da tek kaynak |
| Teslim doğruluğu | SBOM ile eksiksiz sevkiyat |

2. MEVCUT ERP YAPISI VE KISITLAR

2.1 Perakende Tek Ürün ERP'sinin Doğası

Tipik bir perakende odaklı ERP şu varsayımlarla tasarlanır:

Her ürün tek parça olarak satılır (BOM yok veya 1 seviye).

Üretim basit (hammadde → mamul).

Maliyet ortalama maliyet veya son alış fiyatı.

İzlenebilirlik opsiyonel.

2.2 Bu Ürün İçin Karşılaşılacak 10 Temel Kısıt ve Çözüm

| # | Kısıt | Etki | Çözüm |
|---|---|---|---|
| 1 | Düz (tek seviye) BOM | 4 seviyeli yapı sığmaz | BOM_HEADER + BOM_LINE (parent-child) tablosu, recursive sorgu |
| 2 | Parça tipi ayrımı yok | Hammadde/mamul/COTS karışır | Item_Type alanı: RM, SA, FA, COTS, STD, PHANTOM |
| 3 | Rota desteği sınırlı | Talaşlı/kaynak/boya ayrımı yok | Routing + Operation + WorkCenter tabloları |
| 4 | Revizyon kontrolü yok | ECO yönetilemez | Revision alanı + ECO tablosu + efektif tarih |
| 5 | Seri no izlenebilirliği yok | Son ürün izlenemez | Serial_Master + Serial_Component tablosu (sadece FA ve kritik SA) |
| 6 | Phantom montaj desteği yok | Ara montajlar stok şişirir | Phantom_Flag alanı |
| 7 | COTS-RAW ayrımı yok | Satın alma + imalat karışır | -RAW sonekli paralel parça |
| 8 | Alternatif malzeme yok | Tedarik riski | Alt_Item tablosu |
| 9 | Maliyet rulup yok | Gerçek maliyet bilinmez | Cost_Rollup tablosu (RM → SA → FA) |
| 10 | SBOM (sevkiyat) ayrımı yok | Müşteriye giden ürünün takibi | SBOM tablosu, MBOM'dan bağımsız |

HEDEF YAPI: SON KULLANICI TESLİM MODELİ

Ürün Hiyerarşisi (5 Seviye)

Level 0: END ITEM (Satılabilir Ürün)

└─ Mobile Aircraft Maintenance Hoisting (Portatif Vinç)

│

Level 1: ANA MONTAJLAR (Top-level assemblies)

├─ 1  TELESCOPIC BALANCE BOOM

├─ 2  CASTER (×4)

├─ 5  MAST

├─ 19 ARM

└─ 85 HAND WINCH

│

Level 2: ALT MONTAJLAR (Sub-assemblies)

├─ 1.1 BALANCE BOOM WELDING BODY

├─ 1.2 BALANCE BOOM 02 WELDING

├─ 2.1 CASTER WELDING STRUCTURE

├─ 5.1 MAST BOOM WELDING 01

├─ 5.33 Sonsuz Dişli Mekanizması

├─ 85.2 HW BODY WELDING ASSY

└─ ...

│

Level 3: YAPRAK MONTAJLAR / İMALAT PARÇALARI

├─ 1.1.1 BALANCE BOOM 01 (Talaşlı)

├─ 1.1.2 CASTER PLATE (Lazer)

├─ 5.1.5 HAND WINCH BOTTOM (Talaşlı)

└─ ...

│

Level 4: HAMMADDE (Raw Material)

├─ RM-120x120x5-S355JR

├─ RM-Plaka-200x150x20-A36

└─ ...

SBOM vs MBOM Ayrımı

MBOM (Üretim Ürün Ağacı) — Üretimin nasıl yapıldığını gösterir:

Hammadde → Talaşlı parça → Kaynaklı montaj → Boya → Ana montaj → Son ürün.

Tüm ara montajlar, yarı mamuller, hammaddeler dahil.

ERP'de üretim emri, MRP, maliyet için kullanılır.

SBOM (Sevkiyat Ürün Ağacı) — Müşteriye ne gittiğini gösterir:

Son ürün + aksesuarlar + dokümanlar + ambalaj.

Üretim içi ara parçalar görünmez.

ERP'de satış siparişi, sevkiyat, fatura için kullanılır.

Bu ürün için SBOM örneği:

| Line | Item | Qty | Tip | Not |
|---|---|---|---|---|
| 10 | TB-VINÇ-001 (Son Ürün) | 1 | FA | Seri no izlenir |
| 20 | SC11207600 WIRE ROPE (25m) | 1 | COTS | Aksesuar |
| 30 | SC11204700 Snatch Block | 1 | COTS | Aksesuar |
| 40 | SC11203800 Radansa (9mm) | 1 | COTS | Aksesuar |
| 50 | SC11203900 Wire Rope Clip | 2 | COTS | Aksesuar |
| 60 | KULLANIM_KILAVUZU | 1 | DOC | PDF + basılı |
| 70 | GARANTI_BELGESI | 1 | DOC | — |
| 80 | CE_UYGUNLUK_BEYANI | 1 | DOC | — |
| 90 | AMBALAJ-KASA-TB | 1 | PKG | Ahşap kasa |
| 100 | NAKLIYE-KORUMA | 1 | PKG | — |

Müşteriye Teslim Edilen Paket Yapısı

📦 TELESCOPIC BALANCE BOOM (TB-VINÇ-001)

├── 🏗️ Ana Ürün (seri no ile)

├── 🔧 Aksesuar Kiti (halat, makara, radansa, klips)

├── 📄 Dokümantasyon (kılavuz, garanti, CE)

├── 📦 Ambalaj (ahşap kasa + koruma)

└── 🏷️ Etiket (seri no, ağırlık, boyut)

MBOM – TAM YAPI (ÖZET TABLO)

Detaylı alt montaj tabloları önceki mesajdadır; burada özet seviye verilmiştir.

Seviye Dağılımı

| Seviye | Montaj Sayısı | Yaprak Parça | Hammadde | COTS/STD |
|---|---|---|---|---|
| 0 (Ürün) | 1 | — | — | — |
| 1 (Ana Montaj) | 5 | — | — | — |
| 2 (Alt Montaj) | 12 | — | — | — |
| 3 (Yaprak/İmalat) | 8 | ~80 | 16 | — |
| 4 (Hammadde) | — | — | — | — |
| COTS/STD (düz) | — | — | — | ~85 |
| TOPLAM | ~26 | ~80 | 16 | ~85 |

Ana Montaj Listesi (Level 1)

| Kod | Tanım | Qty | Tip | Rota | Seri İzleme |
|---|---|---|---|---|---|
| 1 | TELESCOPIC BALANCE BOOM | 1 | FA | R05-Montaj | ✅ |
| 2 | CASTER | 4 | SA | R05-Montaj | ❌ |
| 5 | MAST | 1 | SA | R05-Montaj | ✅ |
| 19 | ARM | 1 | SA | R05-Montaj | ✅ |
| 85 | HAND WINCH | 1 | SA | R05-Montaj | ❌ |

Kritik Alt Montajlar (Seri/Lot İzlenen)

| Kod | Tanım | İzleme | Gerekçe |
|---|---|---|---|
| 1.1 | BALANCE BOOM WELDING BODY | Lot | Boya/kaplama izlenebilirliği |
| 1.5 | ARROWHEAD | Seri | Güvenlik kritik (NATO tip) |
| 5.1 | MAST BOOM WELDING 01 | Lot | Yapısal kaynak |
| 5.33 | Sonsuz Dişli Mekanizması | Seri | Fonksiyonel kritik |
| 85 | HAND WINCH | Seri | Güvenlik kritik (yük kaldırma) |
| 9 | SCREW JACK ASSY | Seri | COTS ama kritik |

MALZEME ANA VERİSİ (MATERIAL MASTER)

Parça Tipi Sınıflandırması

| Tip Kodu | Açıklama | Örnek | Sayı |
|---|---|---|---|
| RM | Raw Material (Hammadde) | RM-120x120x5-S355JR | 16 |
| SA | Semi-Assembly (Yarı Mamul) | 1.1 BALANCE BOOM WELDING BODY | ~30 |
| FA | Finished Assembly (Mamul) | 1 MOBİLE AİRCRAFT MAİNTENANCE HOİSTİNG (Portatif Vinç) | 1 |
| COTS | Commercial Off-The-Shelf | SC11206000 Rulman | ~50 |
| STD | Standart Parça | STD-DIN912-M6x12-A2 | ~35 |
| DOC | Doküman | KULLANIM_KILAVUZU | 3 |
| PKG | Ambalaj | AMBALAJ-KASA-TB | 1 |

COTS-RAW Ayrımı (Kritik Kural)

"COTS + Talaşlı İmalat" olarak işaretlenmiş parçalar iki parça olarak açılır:

| Örnek | COTS-RAW (Satın Alınan) | Mamul (İşlenen) |
|---|---|---|
| SC11203100 NATO TYPE ARROWHEAD | SC11203100-RAW (COTS) | SC11203100 (Talaşlı) |
| SC11201700 SPROCKET | SC11201700-RAW | SC11201700 |
| SC11202500 WORM WHEEL | SC11202500-RAW | SC11202500 |
| SC11204500 Spur gear | SC11204500-RAW | SC11204500 |
| SC11202100 BEVEL GEAR | SC11202100-RAW | SC11202100 |

BOM yapısı:

SC11203100 (Mamul, İmalat)

└── SC11203100-RAW (COTS, BUY) × 1

└── Rota: R01-Talaşlı İmalat

ROTA VE OPERASYONLAR

Rota Master

| Rota | Ad | İş Merkezi | Operasyon Sayısı |
|---|---|---|---|
| R01 | Talaşlı İmalat | CNC/Torna/Freze | 1-3 |
| R02 | Lazer Kesim | Dış Kaynak  Lazer | 1 |
| R03 | Abkant Büküm | Dış Kaynak Abkant | 1 |
| R04 | Kaynaklı Montaj | Dış Kaynak  Kaynak | 1-2 |
| R05 | Genel Montaj | Montaj Hattı | 1 |
| R06 | Boya | Dış Kaynak | 4 (hazırlık+astar+yaş+fırın) |
| R07 | Kaplama | Dış Kaynak | 1 |
| R08 | Döküm | Dış Kaynak | 1 |
| R09 | 3D Baskı (MJF) | 3D Yazıcı | 1 |
| R10 | Dikim | Dikim | 1 |
| R11 | Balata İmalatı | Dış Kaynak | 1 |
| R12 | Yay İmalatı | Yay | 1 |
| R13 | Vakum Döküm | Vakum | 1 |

Operasyon Detayları (Örnek: R06-Boya)

| Op No | Operasyon | İş Merkezi | Setup (dk) | Run (dk/parça) | Açıklama |
|---|---|---|---|---|---|
| 10 | Yüzey Hazırlık | BOYA-01 | 5 | 2 | Yağ alma, maskeleme |
| 20 | Epoksi Astar | BOYA-01 | 10 | 5 | — |
| 30 | Elektrostatik Toz Boya | BOYA-02 | 15 | 8 | RAL 7040 |
| 40 | Fırın | FIRIN-01 | 20 | 30 | 180°C, 20 dk |

Rota Atama Matrisi (Özet)

| Parça Tipi | Rota |
|---|---|
| Talaşlı imalat | R01 |
| Lazer kesim | R02 |
| Lazer + büküm | R02 → R03 |
| Kaynaklı montaj + boya | R04 → R06 |
| Kaynaklı montaj + çinko + boya | R04 → R07 → R06 |
| Döküm + talaşlı + boya | R08 → R01 → R06 |
| COTS + talaşlı | R01 (RAW altında) |
| 3D baskı | R09 |
| Dikim | R10 |
| Balata | R11 |
| Yay | R12 |
| Vakum döküm | R13 |

DEĞİŞİKLİK YÖNETİMİ (ECO)

Revizyon Kontrolü

Her parça için:

Revizyon: A, B, C, ... (EBOM'daki "+" → "A" olarak normalize edildi)

Efektif Tarih: Değişikliğin geçerli olduğu tarih

Durum: Draft → Review → Approved → Released → Obsolete

ECO Akışı

1. Mühendislik değişikliği talebi (ECR)

2. Etki analizi (hangi parçalar, hangi BOM'lar)

3. ECO açılır (yeni revizyon)

4. PLM'de EBOM güncellenir

5. MBOM'a yansıtılır (onaylı)

6. ERP'ye aktarılır (efektif tarih ile)

7. Eski revizyon "Obsolete" işaretlenir

Cut-over Stratejisi

Yeni üretim: Yeni revizyon ile başlar.

Devam eden üretim: Eski revizyon ile bitirilir (stok tüketimi).

ERP'de: Her iki revizyon da yaşar; efektif tarih ile ayrılır.

Sertifika Gereksinimleri

| Malzeme | Sertifika | Kaynak |
|---|---|---|
| S355JR | EN 10204 3.1 | Tedarikçi |
| ASTM A36 | Mill Certificate | Tedarikçi |
| 17-4PH | AMS 5643 | Tedarikçi |
| AISI 4340 | AMS 6414 | Tedarikçi |
| Boya | RAL 7040 uygunluk | Tedarikçi |

Ek B: Rota Kodları

| Kod | Ad |
|---|---|
| R01 | Talaşlı İmalat |
| R02 | Lazer Kesim |
| R03 | Abkant Büküm |
| R04 | Kaynaklı Montaj |
| R05 | Genel Montaj |
| R06 | Boya |
| R07 | Kaplama |
| R08 | Döküm |
| R09 | 3D Baskı (MJF) |
| R10 | Dikim |
| R11 | Balata İmalatı |
| R12 | Yay İmalatı |
| R13 | Vakum Döküm |

Ek C: Standart Parça Ön Ekleri

| Ön Ek | Anlam | Örnek |
|---|---|---|
| STD- | Standart parça | STD-DIN912-M6x12-A2 |
| RM- | Hammadde | RM-120x120x5-S355JR |
| SC- | COTS | SC11206000 |
| GE- | Şirket içi imalat | GE070101031000 |

