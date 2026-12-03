# PlanFlow-Test yaması: Sipariş Detayı → "Bağlı siparişleri aç" (ürün ağacı)

Sipariş Detayı'ndaki "Sipariş Kalemleri" tablosu, ürün ağacı olan siparişlerde ağaç olarak görünür:
montaj satırının altında **Bağlı siparişleri aç (n)**, alt kalemler aynı tabloda, aynı satır tasarımıyla
(Planlanan, İş Emri Ekle/Düzenle dahil) girintili açılır; yanlarında **SAS no** (kalem sıra no) yazar.
Üstte çubuk: Tümünü aç / Tümünü kapat / Düz liste. Veri değişmez, yalnızca görüntü.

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
Denendi: yerel test sunucusunda (5000/8080, gerçek sunucuya istek yok) 26Y00235KE aç/kapa, Tümünü aç, Düz liste; konsolda hata yok.
