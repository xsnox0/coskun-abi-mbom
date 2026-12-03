# PlanFlow-Test yaması: Sipariş Detayı → "Bağlı siparişleri aç" (ürün ağacı)

Sipariş Detayı'ndaki "Sipariş Kalemleri" tablosu, ürün ağacı olan siparişlerde ağaç olarak görünür:
- Montaj satırında **Bağlı siparişleri aç (n)**: alt kalemler aynı tabloda, aynı satır tasarımıyla girintili açılır.
- **# kolonu ağaç numarası:** ana kalemler 1, 2, 3 · alt 1.1, 1.2 · alt-alt 1.1.1 … Gerçek kalem no **SAS n** rozetinde.
- Belirgin görünüm: seviye başına 34 px girinti, kılavuz çizgileri, seviye renkli numara kutuları ve sol şerit, çerçeveler.
- **Alt İş Emri Ekle** (alt kalemlerde, yalnızca imalat parçaları; satın alma kalemlerinde "Satın alma kalemi" etiketi):
  kalem üst kalemin kuyruğuna ağaç sırasıyla girer (Alt İE sırası #1, #2…; × ile çıkarılır). Üst kalemde
  "n alt iş emri sırada" görünür. Kuyruk tarayıcıda saklanır (localStorage `pf-alt-kuyruk-v1`).
- Üst kalemde **İş Emri Ekle** → form açılınca kuyruk, formun **Bağlayıcı İş Emri** listesine sırasıyla otomatik gelir
  (PlanFlow kayıtta WO-…-1, -2, … verir). **Kaydetmek kullanıcıda**; yama kendi başına iş emri oluşturmaz.
- Üstte çubuk: Tümünü aç / Tümünü kapat / Düz liste (düz listede her şey orijinal).

Ağaç bilgisi EBOM'dan gelir (ÖĞE NO.). Sipariş ancak kalem sayısı ve parça no'ları EBOM ile aynı sıradaysa
(≥ %95) ağaç olur; değilse eskisi gibi düz liste. Test verisinde: 26Y00244KE (GE070101, 469/469 eşleşme),
26Y00235KE (GE070102, 81/81).

## Uygulama (PlanFlow-Test kökünde, sunucu kapalıyken)
1. Yedek: `AppEntry-...js` ve `planflow-web/index.html` → `*.yedek-YYYYMMDD-HHMM`
2. Veri: `python "<Coskun Abi>/scripts/pf_bom_agac.py" planflow-web/bom-agac.js`
3. Yama: `node yamalar/siparis-bagli-agac.js planflow-web/_expo/static/js/web/AppEntry-145370556c156103eb725767540a0898.js`
   (6 değişiklik; biri tutmazsa hiçbir şey yazılmaz) → `node --check <AppEntry.js>`
4. `planflow-web/index.html`: AppEntry satırından ÖNCE `<script src="/bom-agac.js?v=20261203-1"></script>`,
   AppEntry `?v=` değerini artır (ör. `20261203-agac1`). Tarayıcıda Ctrl+F5.

Zincir: mevcut 1→14 yamalarından sonra 15. olarak uygulanır (modül 4220, diğer yamalar dokunmuyor).
Sınırlar:
- Alt iş emirleri formda 1. adıma (hammadde) bağlı gelir; rota eklendikten sonra kart üzerinden "Düzenle" ile değiştirilebilir.
  (Gerçek veride 26Y00235KE'nin alt iş emirleri 2. adıma bağlı.)
- Kuyruk tarayıcıya özel; başka bilgisayarda görünmez.
- Ara seviye kalemin (hem alt hem üst) kendi alt iş emirlerini bağlamak için o kalemin iş emri "Düz liste"den açılır.

Denendi: yerel test sunucusunda (5000/8080, gerçek sunucuya istek yok) 26Y00235KE ve 26Y00244KE: aç/kapa, numaralar (1, 1.1…1.26, 2…), Tümünü aç, Düz liste; kuyruk 1.3→1.1→1.2 eklendi, sıra #1 #2 #3 oldu; İş Emri Ekle formunda 3 Bağlayıcı İş Emri sırasıyla geldi (kaydedilmedi); satın alma kalemlerinde etiket; konsolda hata yok.
