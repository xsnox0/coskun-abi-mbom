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
        // Reddit tarzı zincir çizgileri (yalnızca görsel, tıklanmaz): her ata seviyesi için dikey çizgi, kendine kavisli bağlantı
        var sonCocuk = function(p, x) { var cc = agac.cocuklar[p]; return cc[cc.length - 1] === x };
        var cizgi = function(k, sinif) {
            return (0, j.jsx)("span", { className: "pf-zincir " + sinif, style: { "--pf-k": k }, "aria-hidden": "true" }, sinif + k);
        };
        var zincir = function(i, yol, a) {
            var sv = yol.length, z = [], acikCocuk = a && agac.cocuklar[i].length > 0;
            for (var k = 0; k < sv; k++) {
                // grubun (yol[k]) son satırı mı: k'dan aşağı her adım son çocuk ve satırın açık alt grubu yok
                var son = !acikCocuk;
                for (var m = k; son && m < sv; m++) son = sonCocuk(yol[m], m + 1 < sv ? yol[m + 1] : i);
                // grubun son satırında çizgi ve kıvrım çizilmez
                if (!son) z.push(cizgi(k, "pf-zincir-tam"));
            }
            var sonSatir = !acikCocuk && sv > 0 && sonCocuk(yol[sv - 1], i);
            if (sv > 0 && !sonSatir) z.push(cizgi(sv - 1, "pf-zincir-kavis"));
            if (acikCocuk) z.push(cizgi(sv, "pf-zincir-bas"));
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
                        children: (0, j.jsx)(r.default, { name: a ? "chevron-down" : "chevron-right", size: 22, color: "currentColor" }) }) : null],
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
// 6) Modül 4221 kalemAnaIsEmirleri: kalemin ana iş emri yoksa o kaleme ait ALT iş emirlerini döndür
//    (ağaçtaki alt kalemin "1 / 1" linki ve Üretim Takip Panosu boş kalmasın). Ana iş emri varsa davranış aynı.
patchRe(4221, /let _ = n\.filter\(n => String\(n\?\.order_id \|\| ''\) === String\(u\)\)\.filter\(n => !n\?\.parent_work_order_id\);/,
  "const __hepsi = n.filter(n => String(n?.order_id || '') === String(u));" + NL + "        let _ = __hepsi.filter(n => !n?.parent_work_order_id);",
  'kalem iş emirleri: hepsi');
patchRe(4221, /if \(n\.length > 0\)(\s*)return n;(\s*)if \(_\.some\(n => null != t\(n\)\)\)/,
  (m, w1, w2) => m.replace('return n;', 'return n;' + w2 + 'const __alt = __hepsi.filter(x => x?.parent_work_order_id && t(x) === c);' + w2 + 'if (__alt.length > 0)' + w1 + 'return __alt;'),
  'kalem iş emirleri: alt iş emri yedeği');
// 7) Modül 4397 (Akış Tahtası sütunu): bu iş emrinin bu adımına bağlı ALT iş emirleri (birleşecek parçalar)
//    sütunun en üstünde "BİRLEŞECEK PARÇALAR" bölümünde kart olarak görünür; karta tıklayınca o iş emrinin akış tahtası açılır.
//    Kaynak: Redux workorder.workOrders (boşsa bir kez getAllWorkOrdersRequest, modül 1624). Alt iş emri yoksa ekran aynı.
const BIRLESEN = `
          , pfWoList = (0,
        h.useAppSelector)(e => e.workorder?.workOrders ?? S)
          , pfDispatch = (0,
        h.useAppDispatch)()
          , pfWoIste = (0,
        t.useEffect)( () => {
            if (!pfWoList.length && !window.__pfWoIstendi) {
                window.__pfWoIstendi = !0;
                try { pfDispatch((0, _r(1624).getAllWorkOrdersRequest)()) } catch (e) {}
            }
        }, [pfWoList.length])
          , pfBir = (0,
        t.useMemo)( () => pfWoList.filter(w => w && !w.is_deleted && xe && String(w.parent_work_order_id || '') === xe && Number(w.parent_step_sequence ?? 1) === de).sort( (a, b) => String(a.work_order_no || '').localeCompare(String(b.work_order_no || ''), 'tr', { numeric: !0 })), [pfWoList, xe, de])
          , pfDurumRenk = { 'Tamamland\\u0131': '#10B981', '\\xdcretimde': '#8B5CF6', 'Planlamada': '#94A3B8' }
          , pfKart = w => (0,
        T.jsxs)("div", {
            role: "link",
            tabIndex: 0,
            title: w.work_order_no + " \\u2014 ak\\u0131\\u015f tahtas\\u0131n\\u0131 a\\xe7",
            onClick: () => window.location.assign('/akis-tahtasi/' + w._id),
            onKeyDown: e => { 'Enter' === e.key && window.location.assign('/akis-tahtasi/' + w._id) },
            style: { background: '#fff', border: '1px solid #E5E7EB', borderLeft: '3px solid #8B5CF6', borderRadius: 10, padding: '9px 11px', margin: '0 0 8px', cursor: 'pointer', boxShadow: '0 1px 2px rgba(15,23,42,.06)' },
            children: [(0,
            T.jsx)("div", {
                style: { fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace', fontWeight: 700, fontSize: 13, color: '#312E81', letterSpacing: .2 },
                children: w.work_order_no
            }), (0,
            T.jsx)("div", {
                style: { fontSize: 11.5, color: '#334155', marginTop: 3, lineHeight: 1.35 },
                children: [w.product_code, w.product_name].filter(Boolean).join(' \\xb7 ')
            }), (0,
            T.jsxs)("div", {
                style: { display: 'flex', alignItems: 'center', gap: 6, marginTop: 5, fontSize: 10.5, color: '#64748B' },
                children: [(0,
                T.jsx)("span", {
                    style: { width: 7, height: 7, borderRadius: 4, background: pfDurumRenk[w.status] || '#F59E0B', display: 'inline-block' }
                }), (w.planned_quantity ?? w.quantity ?? 0) + ' adet \\xb7 ' + (w.status || '')]
            })]
        }, w._id)
          , pfBirlesen = pfBir.length ? (0,
        T.jsxs)(o.default, {
            style: W.sectionWrap,
            dataSet: { class: 'col-section col-section-birlesen' },
            children: [(0,
            T.jsxs)(o.default, {
                dataSet: { class: 'col-section-header' },
                accessibilityRole: "header",
                style: W.sectionHeader,
                children: [(0,
                T.jsx)(r.default, {
                    style: [W.sectionLabel, { color: p.BOARD_THEME.text2 }],
                    children: "B\\u0130RLE\\u015eECEK PAR\\xc7ALAR"
                }), (0,
                T.jsx)(r.default, {
                    style: W.sectionCount,
                    children: pfBir.length
                })]
            }), pfBir.map(pfKart)]
        }, 'pf-birlesen') : null`.replace(/\n/g, NL);
patchRe(4397, /, pfAdimlar = \(0,\s*h\.useAppSelector\)\(e => e\.board\?\.byWoId\?\.\[xe\]\?\.work_order\?\.steps \?\? S\)/,
  (m) => m + BIRLESEN, 'akış tahtası: birleşecek parçalar verisi');
patchRe(4397, /0 === kr\.length && !ge\)/, '0 === kr.length && !ge && !pfBir.length)', 'akış tahtası: birleşecek varken "kart yok" yazma');
patchRe(4397, /children: \[u\('TAMAMLANDI', t, 'hazir', 'green'\)/, "children: [pfBirlesen, u('TAMAMLANDI', t, 'hazir', 'green')", 'akış tahtası: birleşecek parçalar bölümü');

fs.writeFileSync(file, s);
console.log('yazıldı.');
