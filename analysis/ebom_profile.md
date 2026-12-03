# EBOM Veri Profili

Kaynak: `data/raw/*.csv` (Google Sheets CSV export, 2026-12-03). Üretici: `python -m mbom analyze`.

## GE070101 — Mobile Aircraft Maintenance Hoisting (Portatif Vinç)

- Veri satırı: **469**
- Maksimum seviye derinliği (ÖĞE NO.): **4** (ürünün kendisi = seviye 0 olarak EBOM'da satır değil)
- Seviye başına satır: L1=97, L2=214, L3=148, L4=10
- Tekil Parça No: **309** (Parça No boş/'-' olan satır: 130)
- Boş PN'lere STD-/TBD- kodu türetildikten sonra tekil kalem: **390**
- Sınıf dağılımı (satır): COTS=65, COTS-RAW açılımı=17, SA=257, STD=130

### Seviye 1 (ana montaj / doğrudan ürün altı)

| ÖĞE NO. | Parça No | Tanım | MİKT. | Yöntem |
|---|---|---|---|---|
| 1 | GE070101000800 | TELESCOPIC BALANCE BOOM | 1 | Montaj |
| 2 | GE070101001000 | CASTER | 4 | Montaj |
| 3 | SC11204400 | DONER TABLA RULMANI | 1 | COTS ÜRÜN |
| 4 | GE070101041400 | RULLER PLATE | 1 | Talaşlı İmalat |
| 5 | GE070101000200 | MAST | 1 | Montaj |
| 6 | GE070101041600 | MAST HOLDER BEARING | 2 | DÖKÜM + TALAŞLI İMALAT |
| 7 | GE070101041800 | STOPPER | 2 | Talaşlı İmalat |
| 8 | GE070101042000 | SHAFT | 1 | Talaşlı İmalat |
| 9 | VK50-VH-A | SCREW JACK ASSY | 1 | COTS ÜRÜN |
| 10 | GE070101042200 | PIVOT BEARING | 1 | Talaşlı İmalat |
| 11 | GE070101042400 | PIVOT JOINT | 1 | Talaşlı İmalat |
| 12 | GE070101042600 | PIVOT PIN | 1 | Talaşlı İmalat |
| 13 | GE070101042800 | SCREW JACK CRADLE | 1 | Talaşlı İmalat |
| 14 | GE070101043000 | CRADLE PIN | 2 | Talaşlı İmalat |
| 15 | GE070101043200 | SUPPORT PLATE | 1 | Talaşlı İmalat |
| 16 | GE070101043400 | SUPPORT BOTTOM JOINT | 1 | Talaşlı İmalat |
| 17 | GE070101043800 | MAST SUPPORT | 2 | Talaşlı İmalat |
| 18 | GE070101044000 | HOOK FIX | 1 | Lazer Kesim ve Abkant Büküm |
| 19 | GE070101001200 | ARM | 1 | Montaj |
| 20 | GE070101044200 | ARM FIX PIN | 1 | Talaşlı İmalat |
| 21 | GE070101044400 | ARM QUICK RELEASE PIN | 2 | Talaşlı İmalat |
| 22 | SC11200700 | HANDWHEEL | 1 | COTS ÜRÜN |
| 23 | GE070101044600 | SCREWJACK ADAPTOR 1 | 1 | Talaşlı İmalat |
| 24 | GE070101029800 | M8 LARGE WASHER | 1 | Talaşlı İmalat |
| 25 | - | 6X6X16 KAMA | 3 | COTS ÜRÜN |
| 26 | SC11205300 | TEK SIRALI KONİK MAKARALI RULMAN | 1 | COTS ÜRÜN |
| 27 | SC11205800 | TEK YÖNLÜ EKSENEL BİLYALI RULMAN | 1 | COTS ÜRÜN |
| 28 | SC11204500 | Spur gear | 1 | COTS ÜRÜN + TALAŞLI İMALAT |
| 29 | SC11202200 | BEVEL GEAR | 1 | COTS ÜRÜN + TALAŞLI İMALAT |
| 30 | SC11202100 | BEVEL GEAR | 2 | COTS ÜRÜN + TALAŞLI İMALAT |
| 31 | GE070101044800 | 360 SHAFT | 2 | Talaşlı İmalat |
| 32 | SC11202800 | INSERT BEARING | 2 | COTS ÜRÜN |
| 33 | GE070101045000 | SEAL | 1 | Talaşlı İmalat |
| 34 | GE070101045200 | SEAL 2 | 1 | Talaşlı İmalat |
| 35 | GE070101045400 | PAN SHAFT | 1 | Talaşlı İmalat |
| 36 | SC11205100 | TEK SIRALI KONİK MAKARALI RULMAN | 2 | COTS ÜRÜN |
| 37 | GE070101045600 | BEVEL GEAR BEARING | 2 | Talaşlı İmalat |
| 38 | SC11205600 | TEK YÖNLÜ EKSENEL BİLYALI RULMAN | 2 | COTS ÜRÜN |
| 39 | GE070101045800 | SEAL 3 | 2 | Talaşlı İmalat |
| 40 | GE070101046000 | PILLOW BLOCK BEARING | 2 | Talaşlı İmalat |
| 41 | GE070101046200 | BEVEL GEAR COVER | 1 | MJF 3D Yazıcı Baskı |
| 42 | SC11200400 | PAN LOCK HANDLE | 2 | COTS ÜRÜN |
| 43 | GE070101046400 | Stand | 2 | COTS+Talaşlı İmalat |
| 44 | SC11200900 | SU TERAZİSİ | 1 | COTS ÜRÜN |
| 45 | SC11207600 | WIRE ROPE | 1 | COTS ÜRÜN |
| 46 | SC11204700 | Snatch Block | 1 | COTS ÜRÜN |
| 47 | SC11203800 | RADANSA (9mm) | 1 | COTS ÜRÜN |
| 48 | SC11203900 | Wire Rope Clips_06 | 2 | COTS ÜRÜN |
| 49 | GE070101048400 | PULLEY COVER | 1 | DİKİM |
| 50 | SC11207400 | BRONZ BURÇ | 2 | COTS ÜRÜN |
| 51 | SC11207100 | KY SİLİNDİRİK BURÇ | 1 | COTS ÜRÜN |
| 52 | SC11206900 | KY SİLİNDİRİK BURÇ | 2 | COTS ÜRÜN |
| 53 | SC11207000 | KY SİLİNDİRİK BURÇ | 2 | COTS ÜRÜN |
| 54 | - | M6x12 İMBUS CİVATA | 4 | COTS ÜRÜN |
| 55 | - | M8x20 İMBUS CİVATA | 9 | COTS ÜRÜN |
| 56 | - | M6x20 İmbus Civata | 6 | COTS ÜRÜN |
| 57 | - | M10x25 İMBUS CİVATA | 5 | COTS ÜRÜN |
| 58 | - | PUL, İÇ ÇAP 19, DIŞ ÇAP 30 | 40 | COTS ÜRÜN |
| 59 | - | PUL, İÇ ÇAP 13, DIŞ ÇAP 20 | 6 | COTS ÜRÜN |
| 60 | - | PUL, İÇ ÇAP 17 | 15 | COTS ÜRÜN |
| 61 | - | PUL, İÇ ÇAP 13 | 58 | COTS ÜRÜN |
| 62 | - | PUL, İÇ ÇAP 19 | 1 | COTS ÜRÜN |
| 63 | - | PUL, İÇ ÇAP 8.4 | 12 | COTS ÜRÜN |
| 64 | - | PUL, İÇ ÇAP 10,5 | 5 | COTS ÜRÜN |
| 65 | - | M12 FİBERLİ SOMUN | 19 | COTS ÜRÜN |
| 66 | - | M18 FİBERLİ SOMUN | 20 | COTS ÜRÜN |
| 67 | - | M8 FİBERLİ SOMUN | 2 | COTS ÜRÜN |
| 68 | - | M12x45 ALTIKÖŞE CİVATA | 16 | COTS ÜRÜN |
| 69 | - | M18x60 ALTIKÖŞE CİVATA | 20 | COTS ÜRÜN |
| 70 | - | M12x35 ALTIKÖŞE CİVATA | 12 | COTS ÜRÜN |
| 71 | - | M16x40 ALTIKÖŞE CİVATA | 15 | COTS ÜRÜN |
| 72 | - | M12x25 ALTIKÖŞE CİVATA | 4 | COTS ÜRÜN |
| 73 | - | M12x65 ALTIKÖŞE CİVATA | 6 | COTS ÜRÜN |
| 74 | - | M12x70 ALTIKÖŞE CİVATA | 2 | COTS ÜRÜN |
| 75 | - | M12x80 ALTIKÖŞE CİVATA | 1 | COTS ÜRÜN |
| 76 | - | M12x40 ALTIKÖŞE CİVATA | 4 | COTS ÜRÜN |
| 77 | - | YAYLI PİM ÇAP5X32 | 2 | COTS ÜRÜN |
| 78 | - | M18 TAÇ SOMUN | 2 | COTS ÜRÜN |
| 79 | - | KOPİLYA 4x40 | 2 | COTS ÜRÜN |
| 80 | - | M30 TAÇ SOMUN | 1 | COTS ÜRÜN |
| 81 | SC11203600 | 6x55, DELİKLİ PİM | 1 | COTS ÜRÜN |
| 82 | - | M6x14, SETSKUR | 3 | COTS ÜRÜN |
| 83 | - | M8 TAÇ SOMUN | 2 | COTS ÜRÜN |
| 84 | - | KOPİLYA 2X25 | 2 | COTS ÜRÜN |
| 85 | GE070101005800 | HAND WINCH | 1 | MONTAJ |
| 86 | SC11201100 | CHAIN | 1 | COTS ÜRÜN |
| 87 | SC11201000 | CHAIN LINK | 1 | COTS ÜRÜN |
| 88 | SC11200600 | HANDWHEEL | 2 | COTS ÜRÜN |
| 89 | - | 5x5x20 KAMA | 2 | COTS ÜRÜN |
| 90 | GE070101055800 | Tilt Stop | 2 | COTS ÜRÜN + İşleme |
| 91 | GE070101058400 | AIR GUN TOOL HOLDER | 1 | Talaşlı İmalat |
| 92 | - | SİLİNDİRİK PİM, 8x40 | 5 | COTS ÜRÜN |
| 93 | GE070101057600 | Air Gun Tool | 1 | Talaşlı İmalat |
| 94 | GE070101006600 | COVER ASSY | 1 | YAPIŞTIRMALI MONTAJ |
| 95 | - | PUL, İÇ ÇAP 6.4 | 1 | COTS ÜRÜN |
| 96 | - | M6X10 BOMBE BAŞLI İMBUS CİVATA | 6 | COTS ÜRÜN |
| 97 | - | SETSKUR, M3x3.5 | 2 | COTS ÜRÜN |

### Tekrar eden parça numaraları

| Parça No | Tanım | Satır sayısı | Farklı üst montaj |
|---|---|---|---|
| GE070101062400 | INDEKS PIN NUT | 5 | 5 |
| GE070101032800 | BOOM 03-04 LİMİT | 4 | 4 |
| GE070101060600 | LANYARD HANG | 3 | 3 |
| GE070101026000 | CHAIN BEARING BOTTOM | 3 | 3 |
| GE070101025000 | OUT STOPPER | 3 | 3 |
| GE070101026600 | INSIDE CHAIN BRACKET | 3 | 3 |
| GE070101033000 | 03-04 STOPER | 2 | 2 |
| GE070101033800 | JACK YATAK | 2 | 2 |
| GE070101060200 | SWIVEL JACK PIN | 2 | 2 |
| GE070101000200 | MAST | 2 | 2 |
| GE070101059200 | SPACER | 2 | 2 |
| GE070101058200 | Kama 4x4x20 | 2 | 2 |
| GE070101061800 | KAMA 5x5x20 | 2 | 2 |
| GE070101061400 | DUST SEAL-4 | 2 | 2 |
| GE070101029800 | M8 LARGE WASHER | 2 | 2 |
| SC11206000 | Tek sıra silindirik makaralı rulman | 2 | 2 |
| GE070101047200 | PULLEY SHAFT | 2 | 2 |
| GE070101054200 | HW Spacer | 2 | 2 |
| SC11203400 | BEARING WASHER | 2 | 2 |
| VK50-VH-A | SCREW JACK ASSY | 2 | 2 |
| SC11205600 | TEK YÖNLÜ EKSENEL BİLYALI RULMAN | 2 | 2 |

### Üretim Yöntemi (büyük/küçük harf normalize)

| Adet | Normalize değer (görülen yazımlar) |
|---|---|
| 194 | `COTS ÜRÜN`×194 |
| 163 | `Talaşlı İmalat`×146 / `TALAŞLI İMALAT`×17 |
| 35 | `Lazer Kesim`×33 / `LAZER KESİM`×2 |
| 21 | `Kaynaklı Montaj`×21 |
| 13 | `COTS ÜRÜN + TALAŞLI İMALAT`×13 |
| 12 | `Lazer Kesim ve Abkant Büküm`×12 |
| 10 | `Montaj`×9 / `MONTAJ`×1 |
| 4 | `LAZER KESİM + BÜKÜM`×4 |
| 2 | `YAY İMALATI`×1 / `Yay İmalatı`×1 |
| 2 | `Döküm + Talaşlı İmalat`×1 / `DÖKÜM + TALAŞLI İMALAT`×1 |
| 2 | `MJF 3D Yazıcı Baskı`×2 |
| 1 | `BÜKÜM`×1 |
| 1 | `COTS + TALAŞLI İMALAT + KAYNAK`×1 |
| 1 | `COTS + TALAŞLI İMALAT`×1 |
| 1 | `COTS+Talaşlı İmalat`×1 |
| 1 | `DİKİM`×1 |
| 1 | `BALATA İMALATI`×1 |
| 1 | `Talaşlı İmalat + BÜKÜM`×1 |
| 1 | `COTS`×1 |
| 1 | `COTS ÜRÜN + İşleme`×1 |
| 1 | `YAPIŞTIRMALI MONTAJ`×1 |
| 1 | `VAKUMLU DÖKÜM`×1 |

### Rev dağılımı

Tüm satırlar: `(boş)`=210, `+`=162, `B`=97

- MAKE: `B`=97, `+`=160, `(boş)`=17
- BUY: `(boş)`=193, `+`=2

### Doluluk oranları

| Alan | Dolu | Toplam | Oran |
|---|---|---|---|
| Malzeme (tüm) | 366 | 469 | 78% |
| Malzeme (imalat) | 231 | 274 | 84% |
| Özel İşlem (tüm) | 120 | 469 | 26% |
| Tedarikçi (tüm) | 74 | 469 | 16% |
| Tedarikçi (COTS + COTS-RAW) | 73 | 82 | 89% |
| Tedarikçi P/N (COTS + COTS-RAW) | 70 | 82 | 85% |
| Tedarik Süresi (tüm) | 3 | 469 | 1% |
| Ağırlık (tüm) | 224 | 469 | 48% |

### MİKT. × üst montaj MİKT. = Toplam Adet kontrolü

Kök çarpanı (seviye-1 Toplam/MİKT. modu): **1**. Tutarlı: **469**, tutarsız: **0**.


### Op 1…Op 20 kullanımı

Op dolu satır: 203 / 469; imalat (MAKE) satırlarında op dolu: 8 / 274. Ana liste (64 değer) ile eşleşme:

| Operasyon | Kullanım | Ana listede | Tip | İş merkezi |
|---|---|---|---|---|
| Giriş Kontrol | 211 | evet | KALITE | KALITE |
| Mekanik Montaj | 203 | evet | IMALAT | MONTAJ |
| Boş Bırak | 28 | evet | YOK | - |
| Ara Kontrol | 24 | evet | KALITE | KALITE |
| Lazer Kesim | 8 | evet | ALT_YUKLENICI | DK-LAZER |
| Tesviye | 8 | evet | IMALAT | TESVIYE |
| Kaynak | 8 | evet | ALT_YUKLENICI | DK-KAYNAK |
| Son Kontrol | 8 | evet | KALITE | KALITE |

Ana listede olmayan değerler: yok. Ana listedeki `Boş Bırak` bir operasyon değil yer tutucudur; yok sayılır.

### Açıklamalar'dan türetilebilen hammaddeler

10 adet: `RM-100x100x4-S355JR`, `RM-120x120x5-S355JR`, `RM-140x140x5-S355JR`, `RM-160x160x5-S355JR`, `RM-180x180x5-S355JR`, `RM-80x80x5-A36`, `RM-80x80x5-S355JR`, `RM-90x90x4-S355JR`, `RM-BORU-273.1x5-A36`, `RM-Plaka-200x150x20-A36`

## GE070102 — Aircraft Tripod Jack

- Veri satırı: **81**
- Maksimum seviye derinliği (ÖĞE NO.): **3** (ürünün kendisi = seviye 0 olarak EBOM'da satır değil)
- Seviye başına satır: L1=30, L2=45, L3=6
- Tekil Parça No: **69** (Parça No boş/'-' olan satır: 9)
- Boş PN'lere STD-/TBD- kodu türetildikten sonra tekil kalem: **78**
- Sınıf dağılımı (satır): COTS=20, COTS-RAW açılımı=1, SA=51, STD=9

### Seviye 1 (ana montaj / doğrudan ürün altı)

| ÖĞE NO. | Parça No | Tanım | MİKT. | Yöntem |
|---|---|---|---|---|
| 1 | GE070102000200 | STRUCTURAL WELD ASSY | 1 | KAYNAKLI MONTAJ |
| 2 | GE070102000400 | TELESCOPIC CYLINDER ASSY | 1 | MONTAJ |
| 3 | GE070102000800 | HYDRAULIC ASSY | 1 | MONTAJ |
| 4 | GE070102001000 | HYDRAULIC HOSE ASSY | 1 | MONTAJ |
| 5 | GE070102024800 | AIRCRAFT ADAPTOR | 1 | TALAŞLI İMALAT |
| 6 | GE070102025000 | KNURL RING | 1 | TALAŞLI İMALAT |
| 7 | SC22401400 | PISTON BEARING, K69-045 | 1 | COTS ÜRÜN |
| 8 | GE070102020000 | TR40X5 SCREW SHAFT | 1 | TALAŞLI İMALAT |
| 9 | GE070102020400 | TR40x5 SCREW GLAND | 1 | TALAŞLI İMALAT |
| 10 | GE070102020200 | TR40X5 LOCK NUT | 1 | TALAŞLI İMALAT |
| 11 | SC22401100 | LEVER | 1 | COTS ÜRÜN |
| 12 | SC11200100 | RULET | 3 | COTS ÜRÜN |
| 13 | GE070102025200 | RULET SPRING | 3 | YAY İMALATI |
| 14 | - | M5X10 SETSKUR | 1 | COTS ÜRÜN |
| 15 | - | PUL, İÇ ÇAP 6.4 | 6 | COTS ÜRÜN |
| 16 | - | M6X16 İMBUS CİVATA | 6 | COTS ÜRÜN |
| 17 | GE070102027600 | HOSE PROTECT | 1 | MJF 3D YAZICI BASKI |
| 18 | GE070102001200 | RULET MOUNT ASSY | 3 | KAYNAKLI MONTAJ |
| 19 | - | PUL, İÇ ÇAP 10,5 | 12 | COTS ÜRÜN |
| 20 | - | M10 FİBERLİ SOMUN | 12 | COTS ÜRÜN |
| 21 | - | M10X25 ALTIKÖŞE CİVATA | 12 | COTS ÜRÜN |
| 22 | GE070102025400 | RULET SPRING PIN | 3 | TALAŞLI İMALAT |
| 23 | GE070102028600 | RULET CAP | 3 | TALAŞLI İMALAT |
| 24 | SC22401500 | M8X60, SUSTALı KOL | 3 | COTS ÜRÜN |
| 25 | SC22401700 | BSP STRAIGHT UNION CONNECTOR 3/8 | 1 | COTS ÜRÜN |
| 26 | GE070102029000 | TR40x5 SCREW GLAND INSTALLATION TOOL | 1 | LAZER KESİM |
| 27 | GE070102029200 | STAGE2 GLAND INSTALLATION TOOL | 1 | LAZER KESİM |
| 28 | GE070102029400 | STAGE1 GLAND INSTALLATION TOOL | 1 | LAZER KESİM |
| 29 | GE070102029600 | PISTON INSTALLATION TOOL STAGE 1 | 1 | TALAŞLI İMALAT |
| 30 | GE070102029800 | PISTON INSTALLATION TOOL STAGE 2 | 1 | TALAŞLI İMALAT |

### Tekrar eden parça numaraları

| Parça No | Tanım | Satır sayısı | Farklı üst montaj |
|---|---|---|---|
| SC22401700 | BSP STRAIGHT UNION CONNECTOR 3/8 | 3 | 2 |
| SC22401800 | SUCTION FLEX HOSE | 2 | 2 |

### Üretim Yöntemi (büyük/küçük harf normalize)

| Adet | Normalize değer (görülen yazımlar) |
|---|---|
| 29 | `COTS ÜRÜN`×29 |
| 28 | `TALAŞLI İMALAT`×28 |
| 9 | `LAZER KESİM`×9 |
| 3 | `KAYNAKLI MONTAJ`×3 |
| 3 | `MONTAJ`×3 |
| 2 | `LAZER KESİM + TALAŞLI İMALAT`×2 |
| 1 | `PROFİL KESİM`×1 |
| 1 | `LAZER KESİM + ABKANT BÜKÜM`×1 |
| 1 | `CONTA KESİM`×1 |
| 1 | `HİDROLİK BORU ÜRETİM`×1 |
| 1 | `YAY İMALATI`×1 |
| 1 | `MJF 3D YAZICI BASKI`×1 |
| 1 | `COTS ÜRÜN + TALAŞLI İMALAT`×1 |

### Rev dağılımı

Tüm satırlar: `(boş)`=30, `+`=27, `B`=24

- MAKE: `B`=24, `+`=27, `(boş)`=1
- BUY: `(boş)`=29

### Doluluk oranları

| Alan | Dolu | Toplam | Oran |
|---|---|---|---|
| Malzeme (tüm) | 60 | 81 | 74% |
| Malzeme (imalat) | 46 | 52 | 88% |
| Özel İşlem (tüm) | 20 | 81 | 25% |
| Tedarikçi (tüm) | 0 | 81 | 0% |
| Tedarikçi (COTS + COTS-RAW) | 0 | 21 | 0% |
| Tedarikçi P/N (COTS + COTS-RAW) | 0 | 21 | 0% |
| Tedarik Süresi (tüm) | 0 | 81 | 0% |
| Ağırlık (tüm) | 0 | 81 | 0% |

### MİKT. × üst montaj MİKT. = Toplam Adet kontrolü

Kök çarpanı (seviye-1 Toplam/MİKT. modu): **60**. Tutarlı: **78**, tutarsız: **3**.

| ÖĞE NO. | Parça | MİKT. | Toplam Adet (EBOM) | Beklenen |
|---|---|---|---|---|
| 18.1 | GE070102025600 | 1 | 60 | 180 |
| 18.2 | GE070102027800 | 1 | 60 | 180 |
| 18.3 | GE070102028400 | 1 | 60 | 180 |

### Op 1…Op 20 kullanımı

Op dolu satır: 30 / 81; imalat (MAKE) satırlarında op dolu: 1 / 52. Ana liste (64 değer) ile eşleşme:

| Operasyon | Kullanım | Ana listede | Tip | İş merkezi |
|---|---|---|---|---|
| Giriş Kontrol | 29 | evet | KALITE | KALITE |
| Mekanik Montaj | 29 | evet | IMALAT | MONTAJ |
| Talaşlı İmalat 3 Eksen 1. Operasyon | 1 | evet | IMALAT | CNC |
| Boş Bırak | 1 | evet | YOK | - |

Ana listede olmayan değerler: yok. Ana listedeki `Boş Bırak` bir operasyon değil yer tutucudur; yok sayılır.

### Açıklamalar'dan türetilebilen hammaddeler

1 adet: `RM-BORU-ID40x5-A36`
