// PlanFlow paket yaması: Sipariş Detayı'nda (modül 4220 OrderViewModal) kalemler ürün ağacı olarak (2026-12-03)
//   Kullanıcı isteği: montaj satırının altında "Bağlı siparişleri aç" → alt kalemler aynı tabloda, aynı satır
//   tasarımıyla (aynı hücreler, Planlanan, İş Emri Ekle) girintili açılır; yanlarında SAS no (kalem sıra no).
//   Ağaç bilgisi planflow-web/bom-agac.js'ten gelir (EBOM ÖĞE NO.). Sipariş eşleşmezse ekran eskisi gibi düz liste.
//   Veri değişmez; yalnızca görüntü. Türkçe metinler bom-agac.js'te (paket içine kaçışlı metin yazmamak için).
// Kullanım: node siparis-bagli-agac.js <AppEntry.js>  — her eşleşme tam 1 kez olmalı, yoksa hiçbir şey yazılmaz.
const fs = require('fs');
const file = process.argv[2];
let s = fs.readFileSync(file, 'utf8');
const CRLF = s.includes('\r\n');
const NL = CRLF ? '\r\n' : '\n';
const ID = 4220;

function modRange(id) {
  const tail = NL + `}, ${id}, [`;
  const i = s.indexOf(tail);
  if (i < 0) throw new Error('modül yok: ' + id);
  if (s.indexOf(tail, i + 1) >= 0) throw new Error('modül iki kez: ' + id);
  return [s.lastIndexOf('__d(function', i), i];
}
// Boşluk/satır sonu farklarına dayanıklı tek eşleşmeli değiştirme
function patchRe(id, re, repl, label) {
  const [a, b] = modRange(id);
  const body = s.slice(a, b);
  const all = [...body.matchAll(new RegExp(re.source, 'g'))];
  if (all.length === 0) throw new Error(`[${label}] bulunamadı`);
  if (all.length > 1) throw new Error(`[${label}] birden fazla eşleşme (${all.length})`);
  const yeni = body.replace(re, repl);
  s = s.slice(0, a) + yeni + s.slice(b);
  console.log('tamam:', label);
}
if (s.includes('__pfAgacGovde')) throw new Error('yama zaten uygulanmış');

const BILESEN = `, __pfAgacGovde = function(__p) {
        var A = __p.siparis, ciz = __p.ciz, items = A.items || [];
        var agac = n.useMemo(function() { return window.__pfAgacKur ? window.__pfAgacKur(A) : null }, [A]);
        var _a = n.useState(function() { return new Set() }), acik = _a[0], setAcik = _a[1];
        var _d = n.useState(!1), duz = _d[0], setDuz = _d[1];
        if (!agac) return items.map(function(e, i) { return ciz(e, i, null) });
        var M = window.__pfAgacMetin || {};
        var degis = function(i) { setAcik(function(x) { var y = new Set(x); y.has(i) ? y.delete(i) : y.add(i); return y }) };
        var acilabilir = [];
        agac.cocuklar.forEach(function(c, i) { c.length && acilabilir.push(i) });
        var btn = function(yazi, fn, ikon) { return (0, j.jsxs)("button", { type: "button", className: "pf-agac-cubuk-btn", onClick: fn,
            children: [(0, j.jsx)(r.default, { name: ikon, size: 13, color: "currentColor" }), yazi] }) };
        var cikti = [(0, j.jsx)("tr", { className: "pf-agac-cubuk", children: (0, j.jsx)("td", { colSpan: 9, children: (0, j.jsxs)("div", {
            className: "pf-agac-cubuk-ic", children: [
                (0, j.jsx)(r.default, { name: "file-tree-outline", size: 15, color: o.nd.accent }),
                (0, j.jsxs)("span", { className: "pf-agac-baslik", children: [M.agac, ": ", agac.urun] }),
                (0, j.jsxs)("span", { className: "pf-agac-ozet", children: [items.length, " ", M.kalem, " \\xb7 ", agac.kokler.length, " ", M.ana] }),
                (0, j.jsx)("span", { style: { flex: 1 } }),
                duz ? null : btn(M.tumAc, function() { setAcik(new Set(acilabilir)) }, "arrow-expand-vertical"),
                duz ? null : btn(M.tumKapat, function() { setAcik(new Set()) }, "arrow-collapse-vertical"),
                btn(duz ? M.agacGor : M.duz, function() { setDuz(!duz) }, duz ? "file-tree-outline" : "format-list-bulleted")] }) }) }, "pf-agac-cubuk")];
        if (duz) { items.forEach(function(e, i) { cikti.push(ciz(e, i, null)) }); return cikti }
        var yaz = function(i) {
            var c = agac.cocuklar[i], sv = agac.seviye[i], a = acik.has(i), e = items[i];
            cikti.push(ciz(e, i, {
                sinif: "pf-agac-satir" + (sv > 0 ? " pf-agac-alt" : "") + (a ? " pf-agac-acik" : ""),
                stil: { "--pf-sev": sv },
                girinti: c.length ? (0, j.jsx)("button", { type: "button", className: "pf-agac-ok", onClick: function() { degis(i) },
                    children: (0, j.jsx)(r.default, { name: a ? "chevron-down" : "chevron-right", size: 15, color: "currentColor" }) })
                    : (0, j.jsx)("span", { className: "pf-agac-yaprak" }),
                sas: sv > 0 ? (0, j.jsxs)("span", { className: "pf-agac-sas", children: [M.sas, " ", e.line_number] }) : null,
                dugme: c.length ? (0, j.jsxs)("button", { type: "button", className: "pf-agac-bagli" + (a ? " acik" : ""), onClick: function() { degis(i) },
                    children: [(0, j.jsx)(r.default, { name: a ? "chevron-up" : "chevron-down", size: 12, color: "currentColor" }), a ? M.kapat : M.ac,
                        (0, j.jsx)("em", { children: c.length })] }) : null
            }));
            a && c.forEach(yaz);
        };
        agac.kokler.forEach(yaz);
        return cikti;
    }`;

// 1) Ağaç bileşeni (modül kapsamında: n = React, j = jsx, r = ikon, o = tema)
patchRe(ID, /(const y = \(0,\s*v\.girisSuzgeci\)\(\/\[\^-\]\/\))/, (m) => m + BILESEN, 'ağaç bileşeni');

// 2) tbody: kalem satırları bileşen içinden çizilir
patchRe(ID, /children: A\.items\?\.map\( \(e, n\) => \{/,
  'children: (0, j.jsx)(__pfAgacGovde, { siparis: A, ciz: (e, n, __ek) => {', 'tbody -> ağaç bileşeni');
patchRe(ID, /(\}, n\)\s*\})(\s*\))(\s*\}\)\]\s*\}\), \(0,\s*j\.jsxs\)\("div", \{\s*className: "ovm-totals")/,
  (m, a, b, c) => a + NL + '                    })' + c, 'tbody kapanışı');

// 3) Satır: sınıf + seviye değişkeni
patchRe(ID, /j\.jsxs\)\("tr", \{(\s*)children: \[\(0,(\s*)j\.jsx\)\("td", \{(\s*)style: \{(\s*)fontWeight: 600,/,
  (m, w1) => m.replace('j.jsxs)("tr", {', 'j.jsxs)("tr", {' + w1 + 'className: __ek ? __ek.sinif : void 0,' + w1 + 'style: __ek ? __ek.stil : void 0,'),
  'satır sınıfı');

// 4) Parça no hücresi: aç/kapa oku + SAS no
patchRe(ID, /children: \[\(0,(\s*)j\.jsx\)\("span", \{(\s*)className: "ovm-pn",(\s*)children: e\.part_number(\s*)\}\)/,
  (m) => m.replace('children: [(0,', 'children: [__ek ? __ek.girinti : null, (0,') + ', __ek ? __ek.sas : null',
  'parça no: ok + SAS');

// 5) Tanım hücresi: "Bağlı siparişleri aç"
patchRe(ID, /j\.jsx\)\("div", \{(\s*)children: e\.description(\s*)\}\), e\.notes \?/,
  (m) => m.replace('}), e.notes ?', '}), __ek ? __ek.dugme : null, e.notes ?'), 'tanım: bağlı siparişler düğmesi');

fs.writeFileSync(file, s);
console.log('yazıldı.');
