// PlanFlow test verisi: GE070101 ve GE070102 siparişlerini müşteri siparişi 19746202630'un (26Y00066KE) kalemleri yap.
//
// Kullanım:  node pf_siparis_birlestir.js up   <test-veri.json>
//            node pf_siparis_birlestir.js down <test-veri.json>
// YALNIZCA yerel test kopyası içindir. Canlı sunucuya/veritabanına hiçbir şey göndermez.
//
// up:
//  - 26Y00066KE (dış no 19746202630) ana sipariş olur. Var olan kalemi (SAS 1, BEVEL GEAR BEARING) aynen kalır.
//  - Yeni kalemler: GE070101 (ürün), altında 26Y00244KE'nin 469 kalemi; GE070102 (ürün), altında 26Y00235KE'nin 81 kalemi.
//    SAS (line_number) 2'den başlayarak ağaç sırasıyla verilir. Ağaç bilgisi yeni alanlarda: parent_line_number, oge_no.
//    Kaynak izi: kaynak_siparis_no, kaynak_line_number.
//  - Eski iki sipariş silinmez: is_deleted = true, merged_into = ana sipariş _id (geri alınabilir).
//  - Eski siparişlere bağlı iş emri ve satın almalar ana siparişe taşınır (order_id, order_item_id, order_no, siparis_no).
//    İş emri adımlarına (steps) dokunulmaz.
// down: up'ın kaydettiği önceki halleri geri yazar.
const fs = require('fs'), path = require('path');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.birlestir-geri.json';
const ANA = '6a74262c7aa28bc0932ec7b4';                         // 26Y00066KE / 19746202630
const KAYNAK = [
  { id: '6afaae6f9256fffc3c63ad3b', urun: 'GE070101', csv: 'GE070101_Sayfa1.csv' },   // 26Y00244KE
  { id: '6aeb3fb17bd7488831557a32', urun: 'GE070102', csv: 'GE070102_Sayfa1.csv' },   // 26Y00235KE
];
const RAW = path.join(__dirname, '..', 'data', 'raw');
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const kopya = (x) => JSON.parse(JSON.stringify(x));

if (yon === 'down') {
  if (!fs.existsSync(GERI)) throw new Error('geri alma dosyası yok: ' + GERI);
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  for (const [tablo, kayitlar] of Object.entries(g)) for (const k of kayitlar) {
    const i = d[tablo].findIndex((x) => x._id === k._id);
    if (i < 0) throw new Error(`${tablo} ${k._id} bulunamadı`);
    d[tablo][i] = k;
  }
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı:', Object.entries(g).map(([t, k]) => `${t}=${k.length}`).join(' '));
  process.exit(0);
}

// ---- up ----
const ana = d.order.find((o) => o._id === ANA);
if (!ana) throw new Error('ana sipariş yok');
if (ana.items.some((x) => x.parent_line_number != null || x.kaynak_siparis_no)) throw new Error('zaten birleştirilmiş');
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);

function csvOku(ad) {   // ÖĞE NO. + Parça No, ham veriden (değiştirilmez)
  // RFC 4180: tırnak içindeki virgül, satır sonu ve "" kaçışı desteklenir
  const t = fs.readFileSync(path.join(RAW, ad), 'utf8').replace(/^﻿/, '');
  const satirlar = []; let r = [], c = '', q = false;
  for (let i = 0; i < t.length; i++) {
    const ch = t[i];
    if (q) { if (ch === '"') { if (t[i + 1] === '"') { c += '"'; i++; } else q = false; } else c += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { r.push(c); c = ''; }
    else if (ch === '\n' || ch === '\r') { if (ch === '\r' && t[i + 1] === '\n') i++; r.push(c); c = ''; if (r.some((x) => x !== '')) satirlar.push(r); r = []; }
    else c += ch;
  }
  r.push(c); if (r.some((x) => x !== '')) satirlar.push(r);
  const [h, ...veri] = satirlar, iOge = h.indexOf('ÖĞE NO.'), iPn = h.indexOf('Parça No');
  return veri.map((p) => ({ oge: (p[iOge] || '').trim(), pn: (p[iPn] || '').trim() }));
}

const geri = { order: [kopya(ana)], workorder: [], purchase: [] };
const yeniKalemler = [];
let sas = Math.max(...ana.items.map((x) => +x.line_number || 0)) + 1;
const esle = {};   // kaynakId -> {eskiLine: yeniLine}

for (const k of KAYNAK) {
  const s = d.order.find((o) => o._id === k.id);
  if (!s) throw new Error('kaynak sipariş yok ' + k.id);
  geri.order.push(kopya(s));
  const bom = csvOku(k.csv);
  const pn = (x) => String(x == null || x === '' ? '-' : x).trim().toUpperCase();
  const tut = bom.filter((b, i) => s.items[i] && pn(b.pn) === pn(s.items[i].part_number)).length;
  if (bom.length !== s.items.length || tut < bom.length * 0.95) throw new Error(`${k.urun}: kalemler EBOM ile eşleşmiyor (${tut}/${bom.length})`);

  const urunLine = sas++;
  yeniKalemler.push({
    line_number: urunLine, part_number: k.urun, description: s.notes ? s.notes.trim() : '', quantity: 1,
    unit_price: 0, delivery_date: null, revision: '', quality_conditions: [], attachments: [],
    notes: `${s.order_no} siparişinden taşındı (ürün kalemi; adet varsayım: 1)`, item_notes: [], total_amount: 0,
    delivered_quantity: 0, planned_quantity: 0, work_order_quantity: 0, delivery_status: 'pending',
    requires_fai: false, customer_wo_no: null, seri_kafile_no: null,
    parent_line_number: null, oge_no: '', kaynak_siparis_no: s.order_no, kaynak_line_number: null,
  });
  const ogeLine = {}; esle[k.id] = {};
  s.items.forEach((it, i) => {
    const oge = bom[i].oge, nokta = oge.lastIndexOf('.'), ust = nokta < 0 ? null : oge.slice(0, nokta);
    const yeni = Object.assign(kopya(it), {
      line_number: sas, parent_line_number: ust == null ? urunLine : (ogeLine[ust] ?? urunLine), oge_no: oge,
      kaynak_siparis_no: s.order_no, kaynak_line_number: it.line_number,
    });
    ogeLine[oge] = sas; esle[k.id][String(it.line_number)] = String(sas); sas++;
    yeniKalemler.push(yeni);
  });
  s.is_deleted = true; s.merged_into = ANA;
}

// Ağaç sırası: ürünler (ve altları) önce, var olan kalem(ler) sonda → ağaç no 1 = GE070101, 2 = GE070102, 3 = mevcut kalem
ana.items = yeniKalemler.concat(ana.items);
ana.item_count = ana.items.length;
if ('pending_items_count' in ana) ana.pending_items_count = ana.items.filter((x) => x.delivery_status === 'pending').length;

// Bağlı kayıtlar
for (const w of d.workorder) {
  const m = esle[w.order_id]; if (!m) continue;
  geri.workorder.push(kopya(w));
  w.order_id = ANA;
  if (w.order_item_id != null && m[String(w.order_item_id)]) w.order_item_id = m[String(w.order_item_id)];
}
for (const p of d.purchase) {
  const t = JSON.stringify(p); const kaynak = KAYNAK.find((k) => t.includes(k.id)); if (!kaynak) continue;
  const m = esle[kaynak.id]; geri.purchase.push(kopya(p));
  if (p.order_id === kaynak.id) p.order_id = ANA;
  if (p.order_no === kaynak.urun) p.order_no = ana.external_order_no;
  if (p.order_item_id != null && m[String(p.order_item_id)]) p.order_item_id = m[String(p.order_item_id)];
  for (const it of p.items || []) {
    if (it.order_id === kaynak.id) it.order_id = ANA;
    for (const a of ['order_item_id', 'order_line_number', 'line_number']) if (it[a] != null && m[String(it[a])]) it[a] = typeof it[a] === 'number' ? +m[String(it[a])] : m[String(it[a])];
  }
  for (const b of p.parca_bagi || []) if (b.siparis_no === kaynak.urun) b.siparis_no = ana.external_order_no;
}

fs.writeFileSync(GERI, JSON.stringify(geri));
fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${ana.order_no}/${ana.external_order_no} kalem=${ana.items.length} · iş emri taşındı=${geri.workorder.length} · satın alma=${geri.purchase.length}`);
