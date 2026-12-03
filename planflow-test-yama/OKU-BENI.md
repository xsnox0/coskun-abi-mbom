# PlanFlow-Test yaması: Sipariş Kalemleri ağaç görünümü (sade sürüm)

Sipariş Detayı'ndaki "Sipariş Kalemleri" tablosu, ürün ağacı olan siparişlerde ağaç olarak görünür.
Tasarım orijinal PlanFlow tablosuyla aynıdır; ek kutu, çubuk ya da renk yoktur.

- **# kolonu:** ana kalemler 1, 2, 3 · alt kalemler 1.1, 1.2 · daha alttakiler 1.1.1 (düz yazı).
- **Parça no altında:** "Rev: B" satırının altında gri "SAS: n" (gerçek kalem no).
- **# kolonunda, kalem numarasının altında:** montaj kalemlerinde yalnızca ok simgesi: › (kapalı) / ⌄ (açık, mavi). Üzerine gelince "Bağlı siparişleri aç (n)" ipucu çıkar.
- **Alt kalemler:** parça no ve tanım her seviyede 32 px içeride; düğme yazısı "Alt İş Emri Ekle". İşlevi normal "İş Emri Ekle" ile aynıdır
  (aynı miktar penceresi, aynı form). Bağlayıcı iş emri aktarımı yoktur.
- **Reddit tarzı zincir:** her grubun solunda ince gri dikey çizgi, alt kalemlere kavisli bağlantı; grubun son satırında çizgi açık gri yatay bitiş çubuğuyla (└──) kapanır. Çizgiler yalnızca görseldir, tıklanmaz. Aç/kapat yalnızca kalem numarası altındaki okla.
- Sipariş ürün ağacıyla eşleşmezse tablo eskisi gibi düz liste kalır. Veri değişmez; yalnızca görüntü.

## Uygulama
1. Yedek al: `AppEntry-….js` ve `index.html` için `dosya.yedek-YYYYMMDD-HHMM`.
2. `python scripts/pf_bom_agac.py planflow-web/bom-agac.js` (EBOM ham verisinden ağaç dosyası).
3. `index.html`'de AppEntry'den önce: `<script src="/bom-agac.js?v=…"></script>`; AppEntry'nin `?v=` değerini artır.
4. `node siparis-bagli-agac.js planflow-web/_expo/static/js/web/AppEntry-….js` (her eşleşme tek olmalı, yoksa hiçbir şey yazılmaz).
5. `node --check` ile paketi kontrol et.

Denendi: yerel test sunucusunda 26Y00244KE (469 kalem): numaralar, aç/kapat, Alt İş Emri Ekle yazısı; konsolda hata yok.
Gerçek sunucuya uygulanmadı.
