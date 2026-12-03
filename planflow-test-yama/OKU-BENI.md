# PlanFlow-Test yaması: Sipariş Kalemleri ağaç görünümü (sade sürüm)

Sipariş Detayı'ndaki "Sipariş Kalemleri" tablosu, ürün ağacı olan siparişlerde ağaç olarak görünür.
Tasarım orijinal PlanFlow tablosuyla aynıdır; ek kutu, çubuk ya da renk yoktur.

- **# kolonu:** ana kalemler 1, 2, 3 · alt kalemler 1.1, 1.2 · daha alttakiler 1.1.1 (düz yazı).
- **Parça no altında:** "Rev: B" satırının altında gri "SAS: n" (gerçek kalem no).
- **# kolonunda, kalem numarasının altında:** montaj kalemlerinde yalnızca ok simgesi: › (kapalı) / ⌄ (açık, mavi). Üzerine gelince "Bağlı siparişleri aç (n)" ipucu çıkar.
- **Alt kalemler:** parça no ve tanım her seviyede 32 px içeride; düğme yazısı "Alt İş Emri Ekle". İşlevi normal "İş Emri Ekle" ile aynıdır
  (aynı miktar penceresi, aynı form). Bağlayıcı iş emri aktarımı yoktur.
- **Reddit tarzı zincir:** her grubun solunda ince gri dikey çizgi, alt kalemlere kavisli bağlantı; grubun son satırında çizgi yoktur (çizgi bir önceki satırda biter). Çizgiler yalnızca görseldir, tıklanmaz. Aç/kapat yalnızca kalem numarası altındaki okla.
- Sipariş ürün ağacıyla eşleşmezse tablo eskisi gibi düz liste kalır. Veri değişmez; yalnızca görüntü.

## Uygulama
1. Yedek al: `AppEntry-….js` ve `index.html` için `dosya.yedek-YYYYMMDD-HHMM`.
2. `python scripts/pf_bom_agac.py planflow-web/bom-agac.js` (EBOM ham verisinden ağaç dosyası).
3. `index.html`'de AppEntry'den önce: `<script src="/bom-agac.js?v=…"></script>`; AppEntry'nin `?v=` değerini artır.
4. `node siparis-bagli-agac.js planflow-web/_expo/static/js/web/AppEntry-….js` (her eşleşme tek olmalı, yoksa hiçbir şey yazılmaz).
5. `node --check` ile paketi kontrol et.

Denendi: yerel test sunucusunda 26Y00244KE (469 kalem): numaralar, aç/kapat, Alt İş Emri Ekle yazısı; konsolda hata yok.
Gerçek sunucuya uygulanmadı.

## Veri düzeltmesi: 19746202630 (yalnızca yerel test kopyası, 2026-12-03 kullanıcı onayıyla uygulandı)
GE070101 ve GE070102 ayrı sipariş olarak girilmişti (26Y00244KE, 26Y00235KE). Doğrusu: müşteri siparişi 19746202630'un
(PlanFlow 26Y00066KE) kalemleri. `scripts/pf_siparis_birlestir.js up|down <test-veri.json>`:
- 19746202630 kalemleri: 1 GE070101 (altında 469 parça) · 2 GE070102 (altında 81 parça) · 3 BEVEL GEAR BEARING (mevcut, değişmedi).
- Ağaç yeni alanlarda: `parent_line_number`, `oge_no`, `kaynak_siparis_no`, `kaynak_line_number`. Görünüm ağacı bunlardan kurar.
- SAS: GE070101 = 2, parçaları 3–471; GE070102 = 472, parçaları 473–553. Ürün kalemi adedi varsayım: 1.
- Eski iki sipariş `is_deleted: true`, `merged_into` (silinmedi). 11 iş emri + 11 satın alma yeni kaleme taşındı; iş emri adımları değişmedi.
- Test sunucusu (`test-sunucu.js`) silinmiş kayıtları listelemez (gerçek sunucu gibi).
- Yedekler: `test-veri.json.yedek-20261203-1540`, `test-sunucu.js.yedek-20261203-1540`. Geri alma: `down`.
- UYARI: Gerçek sistemden yeniden "Veri Çek" yapılırsa eski hal gelir. Kalıcı düzeltme gerçek PlanFlow'da yapılmalı.
- 2026-12-03 (kullanıcı isteği): SAS 1 GE070101045600 BEVEL GEAR BEARING (21 adet) 19746202630'dan kaldırıldı:
  `scripts/pf_kalem_kaldir.js up|down`. Yedek: `test-veri.json.yedek-20261203-1542`.
  DİKKAT: bu kaleme bağlı WO-2026-9097 (21 adet, Üretimde) değiştirilmedi; artık var olmayan kaleme (SAS 1) bağlı görünür.
- 2026-12-03: Test sunucusu (`test-sunucu.js`) iş emri kaydında gerçek sunucu gibi davranır: numara (WO-YYYY-N / -k), tip (MAIN/SUB),
  is_deleted, product_code ve sipariş kalemindeki planned_quantity / work_order_quantity artışı. Yedek: `test-sunucu.js.yedek-20261203-1553`.
- 2026-12-03 (kullanıcı onayı): eski test sunucusuyla numarasız kaydedilmiş iki ARM iş emri silindi
  (kopyası `test-sunucu/workorder-silinen-ARM-20261203-1554.json`, veri yedeği `test-veri.json.yedek-20261203-1554`).
- 2026-12-03 (kullanıcı isteği): ARM (WO-2026-10343, kullanıcı oluşturdu) altına 21 alt iş emri: `scripts/pf_arm_alt_is_emri.js up|down`.
  Ara montaj: Mekanik Montaj → Mekanik Montaj · imal parça: Mekanik Montaj (önceki imalat adımları boş, eklenmeli) ·
  satın alma: GKK → Mekanik Montaj. Yedek: `test-veri.json.yedek-20261203-1601`.
- 2026-12-03: Yama 6 (modül 4221 `kalemAnaIsEmirleri`): kalemin ana iş emri yoksa o kaleme ait alt iş emirleri gösterilir.
  Ağaçtaki alt kalemlerin yeşil "x / x" linki ve Üretim Takip Panosu artık boş gelmez. Ana iş emri olan kalemlerde davranış değişmedi.
  index.html önbellek: `?v=20261203-agac16`. Yedekler: `*.yedek-20261203-1606`.
- 2026-12-03 (kullanıcı isteği, "örnek olsun"): ARM dalındaki 11 imal uç parçaya ÖRNEK rota: `scripts/pf_arm_ornek_rota.js up|down`.
  Lazer parçalar: Sac Kesim/Büküm → Tesviye → Ara Kalite → Mekanik Montaj · torna parçalar: Torna 1 → Torna 2 → Tesviye → Ara Kalite → MM ·
  PULLEY 100: Torna 1 → Talaşlı 3E 1.Op → … · PA COVER: Talaşlı 3E 1.Op → 2.Op → … Gerçek rota değil; iş emri notunda yazıyor.
  Sadece Claude'un oluşturduğu iş emirleri değişti. Yedek: `test-veri.json.yedek-20261203-1612`.
- 2026-12-03 (kullanıcı: "bütün iş emirlerini aç 19746202630 ... sen yap, kurala dikkat ederek"): `scripts/pf_siparis_is_emirleri.js up|down`.
  519 yeni iş emri: ANA WO-2026-10344 (GE070101, 447 alt) ve WO-2026-10345 (GE070102, 70 alt). Ürün: Mekanik Montaj → Son Kalite (varsayım);
  ara montaj MM → MM; imal uç parça örnek imalat → Tesviye → Ara Kalite → MM; satın alma GKK → MM. ARM dalı ve gerçek WO-2026-10097 dalı atlandı.
  2.1 STRUCTURAL WELD ASSY'nin 10 alt kalemi gerçek veride WO-2026-10097-1..10 ile karşılanıyor ama o iş emirleri kalem 473'e bağlı;
  bu yüzden o satırlar "Alt İş Emri Ekle" gösteriyor (gerçek iş emirlerine dokunulmadı, kopya da açılmadı).
- Aynı gün (kullanıcı: "kartlarını rastgele yerlerine koy, sadece üretim olacak olanlara"): `scripts/pf_rastgele_kartlar.js up|down`.
  302 üretim iş emrine 363 örnek kart (bekliyor 129, devam ediyor 126, hazır 108; sabit tohumlu rastgele). Satın alma ve ürün ana iş emirlerine kart yok.
  Yedek: `test-veri.json.yedek-20261203-1623`. Geri alma sırası: önce kartlar down, sonra iş emirleri down.
- 2026-12-03 (kullanıcı: "mekanik montaj mekanik montaj yaptıklarının arasına son kontrol eklenecek"): `scripts/pf_ara_montaj_son_kontrol.js up|down`.
  36 ara montaj iş emri (ARM dalı 3 + yeni 33): Mekanik Montaj → Son Kontrol → Mekanik Montaj. 2. adımdaki 19 örnek kart 3. adıma kaydı.
  Ürün ana iş emirleri (WO-2026-10344/10345) değişmedi. Yedek: `test-veri.json.yedek-20261203-1629`.
- 2026-12-03: Yama 7 (modül 4397, Akış Tahtası sütunu): iş emrinin bir adımına bağlı alt iş emirleri (birleşecek parçalar)
  o adımın sütununda en üstte "BİRLEŞECEK PARÇALAR · n" bölümünde kart olarak görünür (WO no, parça no · ad, adet · durum).
  Karta tıklayınca o iş emrinin akış tahtası açılır. Veri: Redux workorder.workOrders (boşsa bir kez getAllWorkOrdersRequest).
  Cache: `?v=20261203-agac17`. Yedekler: `*.yedek-20261203-1633`.
- 2026-12-03 (kullanıcı: "hedefte kaç yazıyorsa o kadar kart olacak"; "birleştirilecek parçalar diye bir kart, tıklayınca parçaları görürüz"):
  * Yama 7 değişti: sütunda tek kart "N Birleştirilecek Parçalar · toplam X adet · k / N tamamlandı"; tıklayınca liste penceresi (arama,
    her parça kartı tıklanınca o iş emrinin akış tahtası). Esc / × / dışarı tıklama kapatır. Cache `?v=20261203-agac18`.
  * test-sunucu.js `hedefKarti()`: yeni açılan her iş emrine (ana ve alt) ilk adımda hedef adedi kadar "üretime hazır" kart.
    Yedek: `test-sunucu.js.yedek-20261203-1652`.
  * `scripts/pf_hedef_kartlari.js up|down`: kartı olmayan test iş emirlerine hedef kartı (2 ana + 236 satın alma). Yedek: `test-veri.json.yedek-20261203-1654`.
    Kullanıcının 16:49'da WO-2026-10344'e eklediği kart korundu, ikinci kart konmadı.
- 2026-12-03 (kullanıcı: "kartın sağ altına bir buton koyalım, tıklayınca orası açılsın"): ayrı "Birleştirilecek Parçalar" kartı kaldırıldı;
  adımdaki her üretim kartının sağ altında "⧉ N parça" butonu (kart altta 38px uzar), tıklayınca parça listesi penceresi açılır.
  Adımda hiç üretim kartı yoksa eski tek kart gösterilir. Cache `?v=20261203-agac20`. Yedekler: `*.yedek-20261203-1657`.
- 2026-12-03 (kullanıcı: "96 alt kalem olsun ... 1.1'lere, 1.1.1'lere, birleştirme olan bütün parçalara lazım"): buton yazısı "⧉ N alt kalem";
  altında alt iş emri olan HER iş emrinin bütün üretim kartlarında (kart hangi adımda olursa olsun) çıkar. İş emrinin hiç kartı yoksa
  ilk adımda tek "Birleştirilecek Parçalar" kartı. Cache `?v=20261203-agac23`. Yedekler: `*.yedek-20261203-1701`.
- 2026-12-03 (kullanıcı: "progress bar ekle"): alt kalem ilerleme çubukları — kart butonunda "⧉ N alt kalem k/N" + ince çubuk,
  liste penceresi başlığında genel % çubuğu, her alt kalem kartında kendi % çubuğu (%100 yeşil). İlerleme = max(completed_quantity,
  pf_uretilen) / planlanan; "Tamamlandı" = %100. test-sunucu.js iş emri listesine `pf_uretilen` ekler (Akış Tahtası ile aynı hesap:
  son adımda "hazır" kartlar; kayda yazılmaz). Cache `?v=20261203-agac25`. Yedekler: `*.yedek-20261203-1704`, `test-sunucu.js.yedek-20261203-17*`.
- 2026-12-03 (kullanıcı: "bütün partiler dahil olsun, içindekiler de dahil olsun"): ilerleme yeniden tanımlandı (test-sunucu.js `ilerlemeEkle`):
  pf_ilerleme = iş emrinin kendi kartları, her parti rotadaki adımına göre (hazır = adım bitti, devam = yarım adım, bekliyor = adım başı) / hedef;
  pf_genel = (kendi + her alt iş emrinin pf_genel'i) / (1 + alt sayısı), en alta kadar özyinelemeli. Çubuklar pf_genel'i kullanır;
  liste başlığı ve buton = alt kalemlerin ortalaması. Gerçek sunucu bu alanları göndermez (orada completed_quantity'ye düşer).
  Cache `?v=20261203-agac26`. Yedekler: `*.yedek-20261203-1709`.
- 2026-12-03 (kullanıcı: "illa %100 olmasına gerek yok, olduğu kadarını göster"): iş emri listesi artık her akış tahtası açılışında
  ve "alt kalem" penceresi her açıldığında sunucudan taze çekilir (eskiden oturumda bir kez); butonda "k/N" yerine genel yüzde.
  Cache `?v=20261203-agac27`. Yedekler: `*.yedek-20261203-1713`.
- 2026-12-03 (kullanıcı: "GE070101 için hepsini tamamla bakalım nasıl gözükecek"): `scripts/pf_urun_tamamla.js up test-veri.json`
  — GE070101 altındaki 470 iş emri (WO-2026-10344 ağacı + ARM WO-2026-10343 ağacı) son adımda "hazır" tek kart, status Tamamlandı.
  Eski 512 kart geri alma dosyasında. Geri almak: `node scripts/pf_urun_tamamla.js down test-veri.json` (sunucu kapalıyken).
  Yedek: `test-veri.json.yedek-20261203-1718`.
