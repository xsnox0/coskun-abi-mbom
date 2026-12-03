// 19746202630 siparişinin İŞ EMRİ OLMAYAN tüm kalemlerine BOM ağacına göre iş emri açar — YALNIZCA yerel test kopyası.
// Kullanıcı açıkça istedi (2026-12-03: "bütün iş emirlerini aç 19746202630 ... sen yap, dediğim kurala dikkat ederek").
// Kullanım: node pf_siparis_is_emirleri.js up|down <test-veri.json>
// Kural:
//  - Ürün (kök: GE070101, GE070102 — sadece altında parça var): ANA iş emri, Mekanik Montaj → Son Kalite (varsayım).
//  - Ara montaj (üstünde ve altında parça var): Mekanik Montaj → Mekanik Montaj.
//  - İmal uç parça (sadece üstünde parça var): ÖRNEK imalat → Tesviye → Ara Kalite → Mekanik Montaj (kullanıcı "örnek olsun" dedi).
//  - Satın alınan (parça no GE ile başlamayan): Giriş Kalite Kontrol → Mekanik Montaj.
// Zaten iş emri olan kalem (ARM dalı, gerçek WO-2026-10097 ve alt iş emirleri) atlanır; mevcut iş emirlerine dokunulmaz,
// yalnızca eksik alt kalemler onların altına eklenir. down: oluşturulanları siler, adetleri geri alır.
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.siparis-is-emirleri-geri.json';
const SIP = '6a74262c7aa28bc0932ec7b4';
const OP = {
  MM: '696f5d896b54de97e4f60d6e', GKK: '696f5d896b54de97e4f60d71', SAC: '696f5d896b54de97e4f60d6a', TESVIYE: '69d3a59461ff75aefbc396cb',
  TORNA1: '696f5d896b54de97e4f60d5e', TORNA2: '696f5d896b54de97e4f60d5f', TAL1: '696f5d896b54de97e4f60d4e', TAL2: '696f5d896b54de97e4f60d4f',
};
const AD = { MM: 'Mekanik Montaj', GKK: 'Giriş Kalite', SAC: 'Sac Kesim/Büküm', TESVIYE: 'Tesviye', TORNA1: 'Torna 1', TORNA2: 'Torna 2',
  TAL1: 'Talaşlı 3E 1.Op', TAL2: 'Talaşlı 3E 2.Op', ARA: 'Ara Kalite', SON: 'Son Kalite' };
const ROTA = {
  urun: ['MM', 'SON'], ara: ['MM', 'MM'], alim: ['GKK', 'MM'],
  lazer: ['SAC', 'TESVIYE', 'ARA', 'MM'], torna: ['TORNA1', 'TORNA2', 'TESVIYE', 'ARA', 'MM'], frez: ['TAL1', 'TAL2', 'TESVIYE', 'ARA', 'MM'],
};
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const sip = d.order.find((o) => o._id === SIP);
const kalemNo = (n) => sip.items.find((i) => String(i.line_number) === String(n));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  const sil = new Set(g.olusan);
  d.workorder = d.workorder.filter((w) => !sil.has(w._id));
  for (const [line, q] of Object.entries(g.adet)) {
    const k = kalemNo(line);
    k.planned_quantity = (+k.planned_quantity || 0) - q; k.work_order_quantity = (+k.work_order_quantity || 0) - q;
  }
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı: silinen iş emri', g.olusan.length);
  process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);

const tum = d.workorder.filter((w) => w.order_id === SIP && !w.is_deleted);
// aynı kaleme birden çok iş emri bağlı olabilir (gerçek veri: WO-2026-10097 ve 10 alt iş emri hepsi kalem 473):
// önce adı kalemle aynı olanı, yoksa ana iş emrini seç
const kalemWo = (k) => {
  const l = tum.filter((w) => String(w.order_item_id) === String(k.line_number));
  const ad = (k.description || '').trim();
  return l.find((w) => (w.product_name || '').trim() === ad) || l.find((w) => !w.parent_work_order_id) || l[0];
};
const yontem = (k) => ((k.notes || '').match(/Üretim Yöntemi:\s*([^:]*?)(?= Açıklamalar| Tedarikçi|$)/) || [])[1] || '';
function imalTipi(k) {
  const y = yontem(k).toLocaleLowerCase('tr'), ad = (k.description || '').toLocaleUpperCase('tr');
  const donel = /PIN|NUT|ROD|SCREW|SPACER|BORU|SHAFT|BEARING|YATAK|KONTRA|JACK BODY|STOPPER|BUSH|BURÇ|MİL|SOMUN/.test(ad);
  if (/talaşlı/.test(y)) return { tip: donel ? 'torna' : 'frez', tahmin: false };
  if (/lazer|büküm|kesim/.test(y)) return { tip: 'lazer', tahmin: false };
  return { tip: donel ? 'torna' : 'lazer', tahmin: true };
}
let sayac = 0;
const id = () => (Date.now() + sayac++).toString(16) + Math.random().toString(16).slice(2, 10);
const adimlar = (anahtarlar, q) => anahtarlar.map((k, i) => (k === 'ARA' || k === 'SON')
  ? { id: 'step_' + id(), type: 'quality', sequence: i + 1, notes: k === 'ARA' ? 'Ara kalite (örnek)' : 'Son kalite', qc_type: k === 'ARA' ? 'process' : 'final', gauge_required: false, gauges: [], tools_sent_to_contractor: false }
  : { id: 'step_' + id(), type: 'operation', sequence: i + 1, notes: '', step_quantity: String(q), gauge_required: false, gauges: [], tools_sent_to_contractor: false,
      operation_id: OP[k], operation_type_id: OP[k], duration_minutes: k === 'MM' || k === 'GKK' ? '15' : '30' });
const cocuk = (k) => sip.items.filter((x) => x.parent_line_number === k.line_number);
const yil = new Date().getFullYear();
const noRe = new RegExp('^WO-' + yil + '-(\\d+)$');
let sonNo = Math.max(0, ...d.workorder.map((w) => +((String(w.work_order_no || '').match(noRe) || [])[1] || 0)));
const ref = tum.find((w) => w.hall_id && w.wo_type === 'MAIN' && /^WO-2026-10343$/.test(w.work_order_no)) || tum.find((w) => w.hall_id) || {};
const geri = { olusan: [], adet: {} }, yeni = [], zaman = new Date().toISOString(), say = {};
const altlar = (ust) => d.workorder.concat(yeni).filter((w) => w.parent_work_order_id === ust._id);
function sonrakiAltNo(ust) {
  const re = new RegExp('^' + ust.work_order_no.replace(/[-]/g, '\\-') + '-(\\d+)$');
  return ust.work_order_no + '-' + (Math.max(0, ...altlar(ust).map((w) => +((w.work_order_no.match(re) || [])[1] || 0))) + 1);
}

function olustur(k, ust) {
  const alt = cocuk(k), imal = /^GE/i.test(k.part_number || ''), q = +k.quantity || 1;
  let tur, not;
  if (!ust) { tur = 'urun'; not = 'Ürün: Mekanik Montaj → Son Kalite (varsayım).'; }
  else if (!imal) { tur = 'alim'; not = 'Satın alınan parça: Giriş Kalite → Mekanik Montaj.'; }
  else if (alt.length) { tur = 'ara'; not = 'Ara montaj: ilk ve son adım Mekanik Montaj.'; }
  else {
    const t = imalTipi(k); tur = t.tip;
    not = `ÖRNEK ROTA (kullanıcı isteğiyle uyduruldu, gerçek değil${t.tahmin ? '; üretim yöntemi EBOM\'da yok, parça adından tahmini' : ''}): ` + ROTA[tur].map((x) => AD[x]).join(' → ') + '.';
  }
  say[tur] = (say[tur] || 0) + 1;
  const steps = adimlar(ROTA[tur], q), _id = id(), pn = k.part_number === '-' ? '' : k.part_number;
  const w = {
    is_active: true, _id, id: _id, created_at: zaman, updated_at: zaman, is_deleted: false, deleted_at: null,
    work_order_no: ust ? sonrakiAltNo(ust) : `WO-${yil}-${++sonNo}`, wo_type: ust ? 'SUB' : 'MAIN',
    parent_work_order_id: ust ? ust._id : null, parent_work_order_no: ust ? ust.work_order_no : null, parent_step_sequence: ust ? 1 : null,
    order_id: SIP, order_item_id: String(k.line_number), line_number: k.line_number,
    product_code: pn, part_code: pn, product_name: k.description || '', part_name: k.description || '', revision: k.revision || '',
    quantity: q, planned_quantity: q, completed_quantity: 0, scrap_quantity: 0, current_step_sequence: 1,
    priority: 'Normal', status: 'Planlamada', requires_fai: false, hall_id: ref.hall_id || '', hall_name: ref.hall_name || '',
    start_date: '', due_date: '', attachments: [], steps, route: JSON.parse(JSON.stringify(steps)),
    notes: not, olusturan: 'Claude (kullanıcı açıkça istedi: siparişin tüm iş emirleri)',
  };
  yeni.push(w); geri.olusan.push(_id);
  k.planned_quantity = (+k.planned_quantity || 0) + q; k.work_order_quantity = (+k.work_order_quantity || 0) + q;
  geri.adet[k.line_number] = (geri.adet[k.line_number] || 0) + q;
  return w;
}
function gez(k, ust) {
  let w = kalemWo(k);
  // gerçek veride alt iş emri üst kaleme bağlı olabilir (WO-2026-10097-x): aynı adlı alt iş emri varsa kalem karşılanmış say
  if (!w && ust) w = altlar(ust).find((x) => !yeni.includes(x) && (x.product_name || '').trim() === (k.description || '').trim());
  if (w) { say.atlanan = (say.atlanan || 0) + 1; } else w = olustur(k, ust);
  cocuk(k).forEach((c) => gez(c, w));
}
sip.items.filter((i) => !i.parent_line_number).forEach((k) => gez(k, null));
d.workorder.push(...yeni);
fs.writeFileSync(GERI, JSON.stringify(geri));
fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
for (const w of yeni.filter((x) => x.wo_type === 'MAIN')) console.log('ANA', w.work_order_no, w.product_code, w.product_name, '· alt iş emri:', yeni.filter((x) => x.work_order_no.startsWith(w.work_order_no + '-')).length);
const dis = yeni.filter((x) => x.wo_type === 'SUB' && !yeni.some((m) => m.wo_type === 'MAIN' && x.work_order_no.startsWith(m.work_order_no + '-')));
console.log('mevcut iş emirlerinin altına eklenen:', dis.length, dis.slice(0, 8).map((x) => x.work_order_no + ' ' + x.product_name).join(' | '));
console.log(`tamam: ${yeni.length} yeni iş emri ·`, JSON.stringify(say));
