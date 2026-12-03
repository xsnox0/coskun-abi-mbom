"""PlanFlow için `bom-agac.js` üretir: EBOM satırlarının ağaçtaki yeri (ÖĞE NO) + parça no.

PlanFlow'daki sipariş kalemleri EBOM satırlarıyla aynı sırada girilmiş (ör. 26Y00244KE = GE070101'in 469 satırı).
Arayüz bir siparişi ancak kalem sayısı ve parça no'ları birebir tutarsa ağaç olarak gösterir; tutmazsa düz liste kalır.

Kullanım: python scripts/pf_bom_agac.py <çıktı/bom-agac.js>
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URUNLER = ["GE070101", "GE070102"]

METIN = {
    "ac": "Bağlı siparişleri aç", "kapat": "Bağlı siparişleri kapat", "agac": "Ürün ağacı",
    "kalem": "kalem", "ana": "ana kalem", "tumAc": "Tümünü aç", "tumKapat": "Tümünü kapat",
    "duz": "Düz liste", "agacGor": "Ağaç görünümü", "sas": "SAS",
    "altEkle": "Alt İş Emri Ekle", "sirada": "Sırada", "cikar": "Sıradan çıkar",
    "bekleyen": "alt iş emri sırada", "satinAlma": "Satın alma kalemi", "bekleyenAlt": "İş Emri Ekle'de otomatik eklenir",
}

JS = r"""
(function () {
    var css = [
        ".ovm-table tr.pf-agac-cubuk td{padding:8px 14px;font-size:12px;color:#6B7280}",
        ".pf-agac-cubuk-ic{display:flex;align-items:center;gap:14px}",
        ".pf-agac-baslik{font-weight:600;color:#374151}",
        ".pf-agac-ozet{color:#9CA3AF}",
        ".pf-agac-cubuk-btn{display:inline-flex;align-items:center;gap:4px;border:0;background:none;padding:2px 0;font:inherit;font-size:12px;color:#6B7280;cursor:pointer}",
        ".pf-agac-cubuk-btn:hover{color:#111827;text-decoration:underline}",
        ".ovm-table tr.pf-agac-satir td:nth-child(2){padding-left:calc(14px + var(--pf-sev,0) * 24px)}",
        ".ovm-table tr.pf-agac-alt td{background:#FAFAFA}",
        ".pf-agac-no{font-weight:600}",
        ".pf-agac-alt .pf-agac-no{color:#9CA3AF;font-weight:500}",
        ".pf-agac-ok{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;margin-right:4px;border:0;border-radius:4px;background:none;color:#6B7280;cursor:pointer;vertical-align:middle}",
        ".pf-agac-ok:hover{background:#F3F4F6;color:#111827}",
        ".pf-agac-yaprak{display:inline-block;width:18px;margin-right:4px}",
        ".pf-agac-sas{margin-left:6px;font-size:11px;color:#9CA3AF}",
        ".pf-agac-bagli{display:inline-flex;align-items:center;gap:3px;margin-top:4px;padding:0;border:0;background:none;font:inherit;font-size:12px;color:#6B7280;cursor:pointer}",
        ".pf-agac-bagli:hover{color:#111827;text-decoration:underline}",
        ".pf-agac-bagli em{font-style:normal;color:#9CA3AF}",
        ".pf-alt-ekle{white-space:nowrap}",
        ".pf-alt-sirada{display:inline-flex;align-items:center;gap:6px;font-size:12px;color:#059669;white-space:nowrap}",
        ".pf-alt-cikar{border:0;background:none;padding:0;color:#9CA3AF;cursor:pointer;display:inline-flex}",
        ".pf-alt-cikar:hover{color:#DC2626}",
        ".pf-alt-bekleyen{display:inline-flex;align-items:center;gap:3px;margin:4px 0 0 12px;font-size:12px;color:#059669}",
        ".pf-alt-bekleyen small{display:none}",
        ".pf-alt-satin{font-size:12px;color:#9CA3AF;white-space:nowrap}"
    ].join("\n");
    var st = document.createElement("style"); st.id = "pf-agac-stil"; st.textContent = css;
    (document.head || document.documentElement).appendChild(st);
})();
// Alt iş emri kuyruğu (tarayıcıda, localStorage). Sipariş → ana kalem SAS → [alt kalemler, ağaç sırasıyla].
// Ana kalem için "İş Emri Ekle" formu açılınca kuyruk forma "bekleyen alt iş emri" olarak gelir; kaydetmek kullanıcıda.
window.__pfAltKuyruk = (function () {
    var K = "pf-alt-kuyruk-v1", dinleyici = [];
    var oku = function () { try { return JSON.parse(localStorage.getItem(K)) || {}; } catch (e) { return {}; } };
    var yaz = function (v) { try { localStorage.setItem(K, JSON.stringify(v)); } catch (e) {} dinleyici.forEach(function (f) { f(); }); };
    return {
        liste: function (sip) { return oku()[sip] || {}; },
        ekle: function (sip, ust, kalem) {
            var v = oku(), s = v[sip] = v[sip] || {}, l = s[ust] = s[ust] || [];
            if (!l.some(function (x) { return String(x.line) === String(kalem.line); })) l.push(kalem);
            l.sort(function (a, b) { return a.sira - b.sira; }); yaz(v);
        },
        cikar: function (sip, ust, line) {
            var v = oku(), s = v[sip] || {}, l = s[ust] || [];
            s[ust] = l.filter(function (x) { return String(x.line) !== String(line); });
            if (!s[ust].length) delete s[ust]; yaz(v);
        },
        dinle: function (f) { dinleyici.push(f); return function () { dinleyici = dinleyici.filter(function (g) { return g !== f; }); }; }
    };
})();
// İş emri formu (modül 3988) bunu çağırır: kuyruktaki alt kalemleri formun "bekleyen alt iş emri" biçimine çevirir.
window.__pfAltKuyrukForma = function (sipId, kalemId) {
    if (!sipId || kalemId == null) return [];
    var l = window.__pfAltKuyruk.liste(sipId)[String(kalemId)] || [], t = Date.now();
    return l.map(function (x, i) {
        var q = Number(x.adet) || 1;
        return { id: "pfalt_" + t + "_" + i, stepSequence: 1, wo_type: "SUB", product_name: x.ad || x.pn || "",
            planned_quantity: String(q), quantity: q, steps: [], route: [], order_id: sipId, order_item_id: String(x.line),
            priority: "Normal",
            fullPayload: { product_code: x.pn || undefined, revision: x.rev || undefined, part_name: x.ad || "", product_name: x.ad || "",
                quantity: q, order_id: sipId, order_item_id: String(x.line) } };
    });
};
// Sipariş kalemlerini ürün ağacına bağlar. Eşleşme koşulu: kalem sayısı = EBOM satır sayısı
// ve parça no'ların en az %95'i aynı sırada aynı. Aksi halde null döner (ekran düz liste kalır).
window.__pfAgacKur = function (siparis) {
    var kalemler = (siparis && siparis.items) || [];
    if (!kalemler.length) return null;
    var pn = function (x) { return String(x == null || x === "" ? "-" : x).trim().toUpperCase(); };
    for (var u = 0; u < window.__pfBomAgac.length; u++) {
        var veri = window.__pfBomAgac[u], s = veri.satirlar;
        if (s.length !== kalemler.length) continue;
        var esit = 0;
        for (var i = 0; i < s.length; i++) if (pn(s[i][1]) === pn(kalemler[i].part_number)) esit++;
        if (esit < s.length * 0.95) continue;
        var seviye = [], ebeveyn = [], cocuklar = [], kokler = [], sonIndeks = {};
        for (var k = 0; k < s.length; k++) {
            var oge = String(s[k][0]), nokta = oge.lastIndexOf("."), ust = nokta < 0 ? null : oge.slice(0, nokta);
            seviye.push(oge.split(".").length - 1);
            var e = ust != null && sonIndeks[ust] != null ? sonIndeks[ust] : -1;
            ebeveyn.push(e); cocuklar.push([]);
            if (e < 0) kokler.push(k); else cocuklar[e].push(k);
            sonIndeks[oge] = k;
        }
        return { urun: veri.urun, ad: veri.ad, imalat: s.map(function (x) { return !!x[2]; }), seviye: seviye, ebeveyn: ebeveyn, cocuklar: cocuklar, kokler: kokler, esit: esit };
    }
    return null;
};
"""


def imalat_kumesi():
    """mbom veritabanından imalat (MAKE) parça no'ları; bulunamayan = satın alma sayılır (alt iş emri önerilmez)."""
    import sqlite3
    db = ROOT / "out" / "demo.db"
    if not db.exists():
        return set()
    return {r[0].strip().upper() for r in sqlite3.connect(db).execute("SELECT code FROM item WHERE make_buy='MAKE'")}


def main(out):
    veriler = []
    make = imalat_kumesi()
    for urun in URUNLER:
        rows = list(csv.DictReader(open(ROOT / "data" / "raw" / f"{urun}_Sayfa1.csv", encoding="utf-8-sig")))
        satirlar = [[(r["ÖĞE NO."] or "").strip(), (r["Parça No"] or "").strip(),
                     1 if (r["Parça No"] or "").strip().upper() in make else 0] for r in rows]
        veriler.append({"urun": urun, "satirlar": satirlar})
    js = ("// OTOMATİK ÜRETİLDİ (Coskun Abi/scripts/pf_bom_agac.py) — elle düzenlemeyin.\n"
          "// Kaynak: EBOM ham verisi data/raw/*_Sayfa1.csv (ÖĞE NO. + Parça No).\n"
          "window.__pfBomAgac = " + json.dumps(veriler, ensure_ascii=False, separators=(",", ":")) + ";\n"
          "window.__pfAgacMetin = " + json.dumps(METIN, ensure_ascii=False) + ";\n" + JS)
    Path(out).write_text(js, encoding="utf-8")
    print(out, len(js.encode()), "bayt;", ", ".join(f"{v['urun']}={len(v['satirlar'])}" for v in veriler))


if __name__ == "__main__":
    main(sys.argv[1])
