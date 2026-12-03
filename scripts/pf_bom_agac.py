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
    "altEkle": "Alt İş Emri Ekle", "sirada": "Alt İE sırası", "cikar": "Sıradan çıkar",
    "bekleyen": "alt iş emri sırada", "satinAlma": "Satın alma kalemi", "bekleyenAlt": "İş Emri Ekle'de otomatik eklenir",
}

JS = r"""
(function () {
    var css = [
        ".ovm-table tr.pf-agac-cubuk td{background:linear-gradient(90deg,#EFF6FF,#F8FAFC);padding:10px 14px;border-top:1px solid #BFDBFE;border-bottom:2px solid #BFDBFE}",
        ".pf-agac-cubuk-ic{display:flex;align-items:center;gap:8px;font-size:12px}",
        ".pf-agac-baslik{font-weight:700;color:#1E3A8A}",
        ".pf-agac-ozet{color:#64748B;font-size:11px;background:#fff;border:1px solid #CBD5E1;border-radius:999px;padding:1px 9px}",
        ".pf-agac-cubuk-btn{display:inline-flex;align-items:center;gap:4px;border:1.5px solid #CBD5E1;background:#fff;border-radius:7px;padding:5px 10px;font:inherit;font-size:11px;font-weight:600;color:#334155;cursor:pointer}",
        ".pf-agac-cubuk-btn:hover{border-color:#3B82F6;color:#2563EB}",
        /* satırlar: belirgin çerçeve */
        ".ovm-table tr.pf-agac-satir td{border-bottom:1px solid #D5DDE8}",
        ".ovm-table tr.pf-agac-satir.sev-0 td{border-top:2px solid #CBD5E1}",
        /* # kolonu: ağaç numarası kutusu */
        ".pf-agac-no{display:inline-block;min-width:30px;padding:3px 7px;border:1.5px solid #94A3B8;border-radius:6px;background:#fff;color:#0F172A;font:700 11px 'IBM Plex Mono',ui-monospace,monospace;text-align:center;white-space:nowrap}",
        ".pf-agac-satir.sev-1 .pf-agac-no{border-color:#60A5FA;color:#1D4ED8;background:#EFF6FF}",
        ".pf-agac-satir.sev-2 .pf-agac-no{border-color:#A78BFA;color:#6D28D9;background:#F5F3FF}",
        ".pf-agac-satir.sev-3 .pf-agac-no,.pf-agac-satir.sev-4 .pf-agac-no{border-color:#2DD4BF;color:#0F766E;background:#F0FDFA}",
        /* girinti: seviye başına 34px + kılavuz çizgileri */
        ".ovm-table tr.pf-agac-satir td:nth-child(2){padding-left:calc(12px + var(--pf-sev,0) * 34px);white-space:nowrap;position:relative}",
        ".ovm-table tr.pf-agac-alt td:nth-child(2){background-image:repeating-linear-gradient(90deg,transparent 0 22px,#BFDBFE 22px 24px,transparent 24px 34px);background-size:calc(var(--pf-sev,0) * 34px) 100%;background-repeat:no-repeat;background-position:0 0}",
        ".ovm-table tr.pf-agac-alt td:nth-child(2)::before{content:'';position:absolute;left:calc(var(--pf-sev,0) * 34px - 11px);top:22px;width:12px;border-top:2px solid #BFDBFE}",
        ".ovm-table tr.pf-agac-alt td{background-color:#FAFCFF}",
        ".ovm-table tr.pf-agac-alt.sev-2 td{background-color:#F7F5FF}",
        ".ovm-table tr.pf-agac-alt.sev-3 td,.ovm-table tr.pf-agac-alt.sev-4 td{background-color:#F3FBFA}",
        ".ovm-table tr.pf-agac-satir td:first-child{box-shadow:inset 4px 0 0 transparent}",
        ".ovm-table tr.pf-agac-satir.sev-1 td:first-child{box-shadow:inset 4px 0 0 #60A5FA}",
        ".ovm-table tr.pf-agac-satir.sev-2 td:first-child{box-shadow:inset 4px 0 0 #A78BFA}",
        ".ovm-table tr.pf-agac-satir.sev-3 td:first-child,.ovm-table tr.pf-agac-satir.sev-4 td:first-child{box-shadow:inset 4px 0 0 #2DD4BF}",
        ".ovm-table tr.pf-agac-acik td{background-color:#EEF5FF}",
        ".pf-agac-ok{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;margin-right:6px;border:1.5px solid #93C5FD;border-radius:6px;background:#fff;color:#2563EB;cursor:pointer;vertical-align:middle}",
        ".pf-agac-ok:hover{background:#DBEAFE}",
        ".pf-agac-yaprak{display:inline-block;width:22px;margin-right:6px;vertical-align:middle;text-align:center;color:#94A3B8}",
        ".pf-agac-yaprak::before{content:'•'}",
        ".pf-agac-sas{display:inline-block;margin-left:8px;padding:1px 7px;border:1.5px solid #A5B4FC;border-radius:5px;background:#EEF2FF;color:#4338CA;font-size:10px;font-weight:700;vertical-align:1px}",
        ".pf-agac-bagli{display:inline-flex;align-items:center;gap:5px;margin-top:7px;padding:4px 10px;border:1.5px solid #60A5FA;border-radius:6px;background:#EFF6FF;color:#1D4ED8;font:inherit;font-size:11px;font-weight:700;cursor:pointer}",
        ".pf-agac-bagli em{font-style:normal;background:#fff;border:1px solid #93C5FD;border-radius:999px;padding:0 7px;font-size:10px}",
        ".pf-agac-bagli.acik{background:#2563EB;border-color:#1D4ED8;color:#fff}",
        ".pf-agac-bagli.acik em{color:#1D4ED8}",
        ".ovm-table tr.pf-agac-satir .ovm-planned{border-width:1.5px}",
        /* alt iş emri kuyruğu */
        ".pf-alt-ekle{white-space:nowrap}",
        ".pf-alt-sirada{display:inline-flex;align-items:center;gap:6px;padding:5px 6px 5px 10px;border:1.5px solid #34D399;border-radius:7px;background:#ECFDF5;color:#047857;font-size:11px;font-weight:700;white-space:nowrap}",
        ".pf-alt-cikar{width:20px;height:20px;border:1px solid #6EE7B7;border-radius:5px;background:#fff;color:#047857;cursor:pointer;display:inline-flex;align-items:center;justify-content:center}",
        ".pf-alt-cikar:hover{border-color:#F87171;color:#DC2626}",
        ".pf-alt-bekleyen{display:inline-flex;align-items:center;gap:5px;margin:7px 0 0 6px;padding:4px 10px;border:1.5px dashed #34D399;border-radius:6px;background:#F0FDF4;color:#047857;font-size:11px;font-weight:700}",
        ".pf-alt-bekleyen small{font-weight:500;color:#059669}",
        ".pf-alt-satin{display:inline-flex;align-items:center;gap:5px;padding:5px 10px;border:1.5px solid #FCD34D;border-radius:7px;background:#FFFBEB;color:#B45309;font-size:11px;font-weight:700;white-space:nowrap}"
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
