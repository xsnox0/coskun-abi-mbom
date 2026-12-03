// PlanFlow paket yaması: Sipariş Detayı'nda kalemler ürün ağacı olarak + alt iş emri kuyruğu (2026-12-03)
//   Modül 4220 (OrderViewModal):
//     - Montaj satırında "Bağlı siparişleri aç (n)": alt kalemler aynı tabloda, aynı satır tasarımıyla girintili açılır.
//     - # kolonu ağaç numarası: ana kalemler 1, 2, 3 · alt 1.1, 1.2 · alt-alt 1.1.1 … ; gerçek kalem no "SAS n" rozeti.
//     - Alt kalemlerde "İş Emri Ekle" yerine "Alt İş Emri Ekle": kalem, üst kalemin kuyruğuna ağaç sırasıyla girer
//       (tarayıcıda saklanır). Üst kalemde "n alt iş emri sırada" görünür.
//   Modül 3988 (iş emri formu): siparişten yeni iş emri açılınca o kalemin kuyruğu formun "bekleyen alt iş emri"
//     listesine otomatik gelir (sırasıyla → kayıtta WO-…-1, -2, …). Kaydetmek her zaman kullanıcıda.
//   Ağaç bilgisi ve Türkçe metinler planflow-web/bom-agac.js'te. Sipariş eşleşmezse ekran eskisi gibi düz liste.
//   Veri (test-veri.json) bu yamayla değişmez; iş emri yalnızca kullanıcı formu kaydedince oluşur.
// Kullanım: node siparis-bagli-agac.js <AppEntry.js>  — her eşleşme tam 1 kez olmalı, yoksa hiçbir şey yazılmaz.
const fs = require('fs');
const file = process.argv[2];
let s = fs.readFileSync(file, 'utf8');
const CRLF = s.includes('\r\n');
const NL = CRLF ? '\r\n' : '\n';

function modRange(id) {
  const tail = NL + `}, ${id}, [`;
  const i = s.indexOf(tail);
  if (i < 0) throw new Error('modül yok: ' + id);
  if (s.indexOf(tail, i + 1) >= 0) throw new Error('modül iki kez: ' + id);
  return [s.lastIndexOf('__d(function', i), i];
}
function patchRe(id, re, repl, label) {
  const [a, b] = modRange(id);
  const body = s.slice(a, b);
  const all = [...body.matchAll(new RegExp(re.source, 'g'))];
  if (all.length === 0) throw new Error(`[${label}] bulunamadı`);
  if (all.length > 1) throw new Error(`[${label}] birden fazla eşleşme (${all.length})`);
  s = s.slice(0, a) + body.replace(re, repl) + s.slice(b);
  console.log('tamam:', label);
}
if (s.includes('__pfAgacGovde')) throw new Error('yama zaten uygulanmış (önce yedeğe dönün)');

const BILESEN = `, __pfAgacGovde = function(__p) {
        var A = __p.siparis, ciz = __p.ciz, izin = !!__p.izin, items = A.items || [];
        var agac = n.useMemo(function() { return window.__pfAgacKur ? window.__pfAgacKur(A) : null }, [A]);
        var _a = n.useState(function() { return new Set() }), acik = _a[0], setAcik = _a[1];
        var _d = n.useState(!1), duz = _d[0], setDuz = _d[1];
        var _k = n.useState(0), tazele = _k[1];
        n.useEffect(function() { return window.__pfAltKuyruk ? window.__pfAltKuyruk.dinle(function() { tazele(function(x) { return x + 1 }) }) : void 0 }, []);
        if (!agac) return items.map(function(e, i) { return ciz(e, i, null) });
        var M = window.__pfAgacMetin || {}, KY = window.__pfAltKuyruk, kuyruk = KY ? KY.liste(A._id) : {};
        var degis = function(i) { setAcik(function(x) { var y = new Set(x); y.has(i) ? y.delete(i) : y.add(i); return y }) };
        var acilabilir = [], no = [];
        agac.cocuklar.forEach(function(c, i) { c.length && acilabilir.push(i) });
        agac.kokler.forEach(function(k, ki) { (function ata(i, t) { no[i] = t; agac.cocuklar[i].forEach(function(c, ci) { ata(c, t + "." + (ci + 1)) }) })(k, String(ki + 1)) });
        var btn = function(yazi, fn, ikon) { return (0, j.jsxs)("button", { type: "button", className: "pf-agac-cubuk-btn", onClick: fn,
            children: [(0, j.jsx)(r.default, { name: ikon, size: 13, color: "currentColor" }), yazi] }) };
        var cikti = [(0, j.jsx)("tr", { className: "pf-agac-cubuk", children: (0, j.jsx)("td", { colSpan: 9, children: (0, j.jsxs)("div", {
            className: "pf-agac-cubuk-ic", children: [
                (0, j.jsx)(r.default, { name: "file-tree-outline", size: 16, color: o.nd.accent }),
                (0, j.jsxs)("span", { className: "pf-agac-baslik", children: [M.agac, ": ", agac.urun] }),
                (0, j.jsxs)("span", { className: "pf-agac-ozet", children: [items.length, " ", M.kalem, " \\xb7 ", agac.kokler.length, " ", M.ana] }),
                (0, j.jsx)("span", { style: { flex: 1 } }),
                duz ? null : btn(M.tumAc, function() { setAcik(new Set(acilabilir)) }, "arrow-expand-vertical"),
                duz ? null : btn(M.tumKapat, function() { setAcik(new Set()) }, "arrow-collapse-vertical"),
                btn(duz ? M.agacGor : M.duz, function() { setDuz(!duz) }, duz ? "file-tree-outline" : "format-list-bulleted")] }) }) }, "pf-agac-cubuk")];
        if (duz) { items.forEach(function(e, i) { cikti.push(ciz(e, i, null)) }); return cikti }
        var altDugmesi = function(i, e) {
            var ui = agac.ebeveyn[i]; if (ui < 0 || !izin || !KY) return null;
            if (agac.imalat && !agac.imalat[i]) return (0, j.jsxs)("span", { className: "pf-alt-satin",
                children: [(0, j.jsx)(r.default, { name: "cart-outline", size: 13, color: "currentColor" }), M.satinAlma] });
            var ust = String(items[ui].line_number), liste = kuyruk[ust] || [];
            var sira = liste.findIndex(function(x) { return String(x.line) === String(e.line_number) });
            if (sira < 0) return (0, j.jsxs)("button", { type: "button", className: "ovm-action-btn primary pf-alt-ekle", onClick: function() {
                var q = Math.max(0, (Number(e.quantity) || 0) - (Number(e.planned_quantity) || 0)) || Number(e.quantity) || 1;
                KY.ekle(A._id, ust, { line: e.line_number, pn: e.part_number, ad: e.description, rev: e.revision, adet: q, sira: i, no: no[i] }) },
                children: ["+ ", M.altEkle] });
            return (0, j.jsxs)("span", { className: "pf-alt-sirada", children: [(0, j.jsx)(r.default, { name: "check-circle", size: 13, color: "currentColor" }),
                M.sirada, " #", sira + 1, (0, j.jsx)("button", { type: "button", className: "pf-alt-cikar", title: M.cikar,
                    onClick: function() { KY.cikar(A._id, ust, e.line_number) }, children: (0, j.jsx)(r.default, { name: "close", size: 12, color: "currentColor" }) })] });
        };
        var yaz = function(i) {
            var c = agac.cocuklar[i], sv = agac.seviye[i], a = acik.has(i), e = items[i], bek = (kuyruk[String(e.line_number)] || []).length;
            cikti.push(ciz(e, i, {
                sinif: "pf-agac-satir sev-" + Math.min(sv, 4) + (sv > 0 ? " pf-agac-alt" : "") + (a ? " pf-agac-acik" : ""),
                stil: { "--pf-sev": sv },
                no: (0, j.jsx)("span", { className: "pf-agac-no", children: no[i] }),
                girinti: c.length ? (0, j.jsx)("button", { type: "button", className: "pf-agac-ok", onClick: function() { degis(i) },
                    children: (0, j.jsx)(r.default, { name: a ? "chevron-down" : "chevron-right", size: 16, color: "currentColor" }) })
                    : (0, j.jsx)("span", { className: "pf-agac-yaprak" }),
                sas: (0, j.jsxs)("span", { className: "pf-agac-sas", children: [M.sas, " ", e.line_number] }),
                dugme: [c.length ? (0, j.jsxs)("button", { type: "button", className: "pf-agac-bagli" + (a ? " acik" : ""), onClick: function() { degis(i) },
                    children: [(0, j.jsx)(r.default, { name: a ? "chevron-up" : "chevron-down", size: 13, color: "currentColor" }), a ? M.kapat : M.ac,
                        (0, j.jsx)("em", { children: c.length })] }, "b") : null,
                    bek ? (0, j.jsxs)("span", { className: "pf-alt-bekleyen", children: [(0, j.jsx)(r.default, { name: "source-branch", size: 13, color: "currentColor" }),
                        bek, " ", M.bekleyen, (0, j.jsxs)("small", { children: [" \\xb7 ", M.bekleyenAlt] })] }, "k") : null],
                altDugme: sv > 0 ? altDugmesi(i, e) : null
            }));
            a && c.forEach(yaz);
        };
        agac.kokler.forEach(yaz);
        return cikti;
    }`;

// ---- Modül 4220: Sipariş Detayı ----
patchRe(4220, /(const y = \(0,\s*v\.girisSuzgeci\)\(\/\[\^-\]\/\))/, (m) => m + BILESEN, 'ağaç bileşeni');
patchRe(4220, /children: A\.items\?\.map\( \(e, n\) => \{/,
  'children: (0, j.jsx)(__pfAgacGovde, { siparis: A, izin: ie, ciz: (e, n, __ek) => {', 'tbody -> ağaç bileşeni');
patchRe(4220, /(\}, n\)\s*\})(\s*\))(\s*\}\)\]\s*\}\), \(0,\s*j\.jsxs\)\("div", \{\s*className: "ovm-totals")/,
  (m, a, b, c) => a + NL + '                    })' + c, 'tbody kapanışı');
patchRe(4220, /j\.jsxs\)\("tr", \{(\s*)children: \[\(0,(\s*)j\.jsx\)\("td", \{(\s*)style: \{(\s*)fontWeight: 600,(\s*)color: o\.nd\.textSecondary(\s*)\},(\s*)children: e\.line_number/,
  (m, w1) => m.replace('j.jsxs)("tr", {', 'j.jsxs)("tr", {' + w1 + 'className: __ek ? __ek.sinif : void 0,' + w1 + 'style: __ek ? __ek.stil : void 0,')
              .replace('children: e.line_number', 'children: __ek ? __ek.no : e.line_number'),
  'satır sınıfı + ağaç numarası');
patchRe(4220, /children: \[\(0,(\s*)j\.jsx\)\("span", \{(\s*)className: "ovm-pn",(\s*)children: e\.part_number(\s*)\}\)/,
  (m) => m.replace('children: [(0,', 'children: [__ek ? __ek.girinti : null, (0,') + ', __ek ? __ek.sas : null',
  'parça no: ok + SAS');
patchRe(4220, /j\.jsx\)\("div", \{(\s*)children: e\.description(\s*)\}\), e\.notes \?/,
  (m) => m.replace('}), e.notes ?', '}), __ek ? __ek.dugme : null, e.notes ?'), 'tanım: bağlı siparişler + kuyruk');
patchRe(4220, /children: s && !l \|\| c && l \? \(0,/,
  'children: __ek && __ek.altDugme ? __ek.altDugme : s && !l || c && l ? (0,', 'iş emri hücresi: Alt İş Emri Ekle');

// ---- Modül 3988: iş emri formu — siparişten yeni iş emrinde kuyruk otomatik ----
patchRe(3988, /isPrefilled: !0,(\s*)requires_fai: i\.requires_fai \|\| !1(\s*)\}\),(\s*)Ae\(\[\{(\s*)id: 'step_init_material',[\s\S]{0,400}?\}\]\),(\s*)\$t\(!0\),/,
  (m, w1, w2, w3, w4, w5) => m + w5 + 'Ct(!o && window.__pfAltKuyrukForma ? window.__pfAltKuyrukForma(i.order_id, i.order_item_id) : []),',
  'form: kuyruk -> bekleyen alt iş emirleri');

fs.writeFileSync(file, s);
console.log('yazıldı.');
