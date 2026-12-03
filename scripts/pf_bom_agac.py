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
}

JS = r"""
(function () {
    var css = [
        ".ovm-table tr.pf-agac-cubuk td{background:#F8FAFC;padding:8px 14px;border-bottom:1px solid #EEF2F6}",
        ".pf-agac-cubuk-ic{display:flex;align-items:center;gap:8px;font-size:12px}",
        ".pf-agac-baslik{font-weight:700;color:#1F2937}",
        ".pf-agac-ozet{color:#9CA3AF;font-size:11px}",
        ".pf-agac-cubuk-btn{display:inline-flex;align-items:center;gap:4px;border:1px solid #E5E7EB;background:#fff;border-radius:6px;padding:4px 9px;font:inherit;font-size:11px;font-weight:600;color:#4B5563;cursor:pointer}",
        ".pf-agac-cubuk-btn:hover{border-color:#93C5FD;color:#2563EB}",
        ".ovm-table tr.pf-agac-satir td:nth-child(2){padding-left:calc(10px + var(--pf-sev,0) * 22px);white-space:nowrap}",
        ".pf-agac-ok{display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;margin-right:4px;border:0;border-radius:5px;background:transparent;color:#2563EB;cursor:pointer;vertical-align:middle}",
        ".pf-agac-ok:hover{background:#EFF6FF}",
        ".pf-agac-yaprak{display:inline-block;width:20px;margin-right:4px}",
        ".ovm-table tr.pf-agac-alt td{background:#FAFBFD}",
        ".ovm-table tr.pf-agac-alt td:first-child{box-shadow:inset 3px 0 0 #BFDBFE;color:#9CA3AF}",
        ".ovm-table tr.pf-agac-acik td{background:#F5F9FF}",
        ".pf-agac-sas{display:inline-block;margin-left:6px;padding:1px 6px;border-radius:4px;background:#EEF2FF;color:#4F46E5;font-size:10px;font-weight:700;vertical-align:1px}",
        ".pf-agac-bagli{display:inline-flex;align-items:center;gap:4px;margin-top:6px;padding:3px 8px;border:1px solid #BFDBFE;border-radius:5px;background:#EFF6FF;color:#2563EB;font:inherit;font-size:11px;font-weight:600;cursor:pointer}",
        ".pf-agac-bagli em{font-style:normal;background:#fff;border-radius:999px;padding:0 6px;font-size:10px}",
        ".pf-agac-bagli.acik{background:#2563EB;border-color:#2563EB;color:#fff}",
        ".pf-agac-bagli.acik em{color:#2563EB}"
    ].join("\n");
    var st = document.createElement("style"); st.id = "pf-agac-stil"; st.textContent = css;
    (document.head || document.documentElement).appendChild(st);
})();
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
        return { urun: veri.urun, ad: veri.ad, seviye: seviye, ebeveyn: ebeveyn, cocuklar: cocuklar, kokler: kokler, esit: esit };
    }
    return null;
};
"""


def main(out):
    veriler = []
    for urun in URUNLER:
        rows = list(csv.DictReader(open(ROOT / "data" / "raw" / f"{urun}_Sayfa1.csv", encoding="utf-8-sig")))
        satirlar = [[(r["ÖĞE NO."] or "").strip(), (r["Parça No"] or "").strip()] for r in rows]
        veriler.append({"urun": urun, "satirlar": satirlar})
    js = ("// OTOMATİK ÜRETİLDİ (Coskun Abi/scripts/pf_bom_agac.py) — elle düzenlemeyin.\n"
          "// Kaynak: EBOM ham verisi data/raw/*_Sayfa1.csv (ÖĞE NO. + Parça No).\n"
          "window.__pfBomAgac = " + json.dumps(veriler, ensure_ascii=False, separators=(",", ":")) + ";\n"
          "window.__pfAgacMetin = " + json.dumps(METIN, ensure_ascii=False) + ";\n" + JS)
    Path(out).write_text(js, encoding="utf-8")
    print(out, len(js.encode()), "bayt;", ", ".join(f"{v['urun']}={len(v['satirlar'])}" for v in veriler))


if __name__ == "__main__":
    main(sys.argv[1])
