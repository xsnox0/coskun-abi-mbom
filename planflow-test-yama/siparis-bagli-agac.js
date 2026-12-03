// PlanFlow paket yaması: Sipariş Detayı'nda kalemler ürün ağacı olarak (modül 4220 OrderViewModal) — sade sürüm (2026-12-03)
//   Kullanıcı isteği: orijinal tablo tasarımı aynen kalsın; ek kutu/çubuk/çizgi yok.
//     - # kolonu ağaç numarası: ana kalemler 1, 2, 3 · alt 1.1, 1.2 · alt-alt 1.1.1 … (düz yazı)
//     - Parça no altında, "Rev" satırı gibi: "SAS: n" (gerçek kalem no) ve montajlarda "▸ n alt kalem" (aç/kapa)
//     - Alt kalemler parça no hücresinde girintili; düğme yazısı "Alt İş Emri Ekle" — işlevi normal İş Emri Ekle ile aynı
//   Ağaç bilgisi ve Türkçe metinler planflow-web/bom-agac.js'te. Sipariş eşleşmezse ekran eskisi gibi düz liste.
//   Veri değişmez; yalnızca görüntü.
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
        var A = __p.siparis, ciz = __p.ciz, items = A.items || [];
        var agac = n.useMemo(function() { return window.__pfAgacKur ? window.__pfAgacKur(A) : null }, [A]);
        var _a = n.useState(function() { return new Set() }), acik = _a[0], setAcik = _a[1];
        if (!agac) return items.map(function(e, i) { return ciz(e, i, null) });
        var M = window.__pfAgacMetin || {}, no = [], cikti = [];
        agac.kokler.forEach(function(k, ki) { (function ata(i, t) { no[i] = t; agac.cocuklar[i].forEach(function(c, ci) { ata(c, t + "." + (ci + 1)) }) })(k, String(ki + 1)) });
        var degis = function(i) { setAcik(function(x) { var y = new Set(x); y.has(i) ? y.delete(i) : y.add(i); return y }) };
        // Reddit tarzı zincir çizgileri: her ata seviyesi için dikey çizgi (tıklayınca o grubu kapatır), kendine kavisli bağlantı
        var sonCocuk = function(p, x) { var cc = agac.cocuklar[p]; return cc[cc.length - 1] === x };
        var cizgi = function(k, sinif, hedef, ad) {
            return (0, j.jsx)("span", { className: "pf-zincir " + sinif, style: { "--pf-k": k }, title: ad ? M.kapat + ": " + ad : void 0,
                onClick: hedef == null ? void 0 : function(ev) { ev.stopPropagation(); degis(hedef) } }, sinif + k);
        };
        var zincir = function(i, yol, a) {
            var sv = yol.length, z = [];
            for (var k = 0; k < sv; k++) {
                var p = yol[k], sonraki = k + 1 < sv ? yol[k + 1] : i, ad = items[p] && items[p].part_number;
                if (k === sv - 1) {
                    z.push(cizgi(k, sonCocuk(p, i) ? "pf-zincir-yarim" : "pf-zincir-tam", p, ad));
                    z.push(cizgi(k, "pf-zincir-kavis", null));
                } else if (!sonCocuk(p, sonraki)) z.push(cizgi(k, "pf-zincir-tam", p, ad));
            }
            if (a && agac.cocuklar[i].length) z.push(cizgi(sv, "pf-zincir-bas", i, items[i] && items[i].part_number));
            return z;
        };
        var yaz = function(i, yol) {
            yol = yol || [];
            var c = agac.cocuklar[i], sv = agac.seviye[i], a = acik.has(i), e = items[i];
            cikti.push(ciz(e, i, {
                sinif: "pf-agac-satir" + (sv > 0 ? " pf-agac-alt" : "") + (a ? " pf-agac-acik" : ""),
                stil: { "--pf-sev": sv },
                no: [(0, j.jsx)("div", { children: no[i] }, "no"),
                    c.length ? (0, j.jsx)("button", { type: "button", className: "pf-agac-bagli", key: "ac",
                        title: (a ? M.kapat : M.ac) + " (" + c.length + ")", "aria-label": (a ? M.kapat : M.ac) + " (" + c.length + ")",
                        onClick: function() { degis(i) },
                        children: (0, j.jsx)(r.default, { name: a ? "minus-circle-outline" : "plus-circle-outline", size: 20, color: "currentColor" }) }) : null],
                alt: sv > 0,
                altYazi: M.altEkle,
                alti: [(0, j.jsxs)("div", { className: "ovm-rev", children: [M.sas, ": ", e.line_number] }, "sas")
                ].concat(zincir(i, yol, a)),
                dugme: null
            }));
            a && c.forEach(function(x) { yaz(x, yol.concat(i)) });
        };
        agac.kokler.forEach(function(x) { yaz(x, []) });
        return cikti;
    }`;

// 1) Ağaç bileşeni (modül kapsamında: n = React, j = jsx)
patchRe(ID, /(const y = \(0,\s*v\.girisSuzgeci\)\(\/\[\^-\]\/\))/, (m) => m + BILESEN, 'ağaç bileşeni');
// 2) tbody: satırlar bileşen içinden çizilir
patchRe(ID, /children: A\.items\?\.map\( \(e, n\) => \{/,
  'children: (0, j.jsx)(__pfAgacGovde, { siparis: A, ciz: (e, n, __ek) => {', 'tbody -> ağaç bileşeni');
patchRe(ID, /(\}, n\)\s*\})(\s*\))(\s*\}\)\]\s*\}\), \(0,\s*j\.jsxs\)\("div", \{\s*className: "ovm-totals")/,
  (m, a, b, c) => a + NL + '                    })' + c, 'tbody kapanışı');
// 3) Satır sınıfı (girinti için) + # kolonunda ağaç numarası
patchRe(ID, /j\.jsxs\)\("tr", \{(\s*)children: \[\(0,(\s*)j\.jsx\)\("td", \{(\s*)style: \{(\s*)fontWeight: 600,(\s*)color: o\.nd\.textSecondary(\s*)\},(\s*)children: e\.line_number/,
  (m, w1) => m.replace('j.jsxs)("tr", {', 'j.jsxs)("tr", {' + w1 + 'className: __ek ? __ek.sinif : void 0,' + w1 + 'style: __ek ? __ek.stil : void 0,')
              .replace('children: e.line_number', 'children: __ek ? __ek.no : e.line_number'),
  'satır sınıfı + ağaç numarası');
// 4) Parça no hücresi: Rev satırının altına SAS + "▸ n alt kalem"
patchRe(ID, /className: "ovm-rev",(\s*)children: \["Rev: ", e\.revision\](\s*)\}\) : null/,
  (m) => m + ', __ek ? __ek.alti : null', 'parça no: SAS + alt kalem aç/kapa');
// 4b) Tanım hücresi: açıklamanın altına "Bağlı siparişleri aç (n)"
patchRe(ID, /\}\), e\.notes \?/,(m) => '}), __ek ? __ek.dugme : null, e.notes ?', 'tanım: bağlı siparişleri aç/kapat');
// 5) Düğme yazısı: alt kalemlerde "Alt İş Emri Ekle" (işlev aynı)
patchRe(ID, /children: ie \? l \? "D\\xfczenle" : "\\u0130\\u015f Emri Ekle" : "Onay Gerekli"/,
  'children: ie ? l ? "D\\xfczenle" : __ek && __ek.alt ? __ek.altYazi : "\\u0130\\u015f Emri Ekle" : "Onay Gerekli"',
  'düğme: Alt İş Emri Ekle');

fs.writeFileSync(file, s);
console.log('yazıldı.');
