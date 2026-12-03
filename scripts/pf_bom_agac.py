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

METIN = {"sas": "SAS", "ac": "Bağlı siparişleri aç", "kapat": "Bağlı siparişleri kapat", "altEkle": "Alt İş Emri Ekle"}

JS = r"""
(function () {
    var css = [
        ".ovm-table tr.pf-agac-alt td:nth-child(2),.ovm-table tr.pf-agac-alt td:nth-child(3){padding-left:calc(14px + var(--pf-sev,0) * 32px)}",
        ".pf-agac-bagli{display:flex;align-items:center;justify-content:center;width:22px;height:22px;margin:5px 0 0 -3px;padding:0;border:0;border-radius:50%;background:#fff;color:#6B7280;cursor:pointer;position:relative;z-index:2}",
        ".pf-agac-bagli:hover{color:#2563EB;background:#EFF6FF}",
        ".pf-agac-acik .pf-agac-bagli{color:#2563EB}",
        ".ovm-table tr.pf-agac-satir .ovm-action-btn{white-space:nowrap}",
        /* Reddit tarzı zincir: x = 14px + seviye*32px + 7px (oklar hizasında) */
        ".ovm-table tr.pf-agac-satir td:nth-child(2){position:relative}",
        ".pf-zincir{position:absolute;left:calc(23px + var(--pf-k) * 32px);width:16px;pointer-events:none;z-index:1}",
        ".pf-zincir::before{content:'';position:absolute;left:7px;top:0;bottom:0;width:2px;border-radius:1px;background:#D1D5DB;transition:background .12s}",
        ".pf-zincir-tam{top:0;bottom:0}",
        ".pf-zincir-yarim{top:0;height:22px}",
        ".pf-zincir-bas{height:12px;bottom:0}",
        ".pf-zincir-kavis{top:0;height:22px;width:26px;pointer-events:none}",
        ".pf-zincir-kavis::before{display:none}",
        ".pf-zincir-kavis::after{content:'';position:absolute;left:7px;top:0;height:22px;width:13px;border-left:2px solid #D1D5DB;border-bottom:2px solid #D1D5DB;border-bottom-left-radius:12px;box-sizing:border-box}"
    ].join("\n");
    var st = document.createElement("style"); st.id = "pf-agac-stil"; st.textContent = css;
    (document.head || document.documentElement).appendChild(st);
})();
// Sipariş kalemlerini ürün ağacına bağlar. Eşleşme koşulu: kalem sayısı = EBOM satır sayısı
// ve parça no'ların en az %95'i aynı sırada aynı. Aksi halde null döner (ekran düz liste kalır).
window.__pfAgacKur = function (siparis) {
    var kalemler = (siparis && siparis.items) || [];
    if (!kalemler.length) return null;
    // 1) Veride ağaç bilgisi varsa (parent_line_number) doğrudan onu kullan
    if (kalemler.some(function (x) { return x.parent_line_number != null; })) {
        var hangi = {}, sv = [], eb = [], co = [], ko = [];
        kalemler.forEach(function (x, i) { hangi[String(x.line_number)] = i; co.push([]); });
        kalemler.forEach(function (x, i) {
            var p = x.parent_line_number == null ? -1 : hangi[String(x.parent_line_number)];
            if (p == null || p === i) p = -1;
            eb.push(p); if (p < 0) ko.push(i); else co[p].push(i);
        });
        kalemler.forEach(function (x, i) { var s = 0, p = eb[i]; while (p >= 0 && s < 50) { s++; p = eb[p]; } sv.push(s); });
        return { urun: null, seviye: sv, ebeveyn: eb, cocuklar: co, kokler: ko, esit: kalemler.length };
    }
    // 2) Yoksa EBOM ham verisiyle sıra eşleştirmesi (eski düzen)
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
