// Bir sipariş kaleminin (parça no) ana iş emri altına, BOM ağacına göre alt iş emirleri + örnek rotalar — YALNIZCA yerel test kopyası.
// Kullanım: node pf_alt_is_emri.js up|down <test-veri.json> <PARÇA_NO>
// Ana iş emrini KULLANICI oluşturur; yoksa betik durur. Kural (kullanıcı, 2026-12-03; ARM'dan sonra GE070101000800 için de istendi):
//  - Ara montaj (üstünde ve altında parça var): Mekanik Montaj → Mekanik Montaj.
//  - İmal uç parça (sadece üstünde parça var): ÖRNEK imalat adımları → Tesviye → Ara Kalite → Mekanik Montaj.
//    Örnek adımlar EBOM "Üretim Yöntemi"nden seçilir; yöntem yazmıyorsa parça adından tahmin edilir (notta "tahmini" yazar).
//  - Satın alınan (parça no GE ile başlamayan): Giriş Kalite Kontrol → Mekanik Montaj.
// Numara: üst no + "-k" ağaç sırasıyla, üstün 1. adımına bağlı. Kalemlerin planned/work_order_quantity artar. down hepsini geri alır.
const fs = require('fs');
const [, , yon, dosya, PN, SECENEK] = process.argv;
const ANA_OLUSTUR = SECENEK === '--ana-olustur';   // yalnızca kullanıcı açıkça isterse (2026-12-03 GE070101000800: "sen yap")
if (!['up', 'down'].includes(yon) || !dosya || !PN) { console.error('kullanım: up|down <test-veri.json> <PARÇA_NO>'); process.exit(1); }
const GERI = `${dosya}.alt-${PN}-geri.json`;
const SIP = '6a74262c7aa28bc0932ec7b4';
const OP = {
  MM: '696f5d896b54de97e4f60d6e', GKK: '696f5d896b54de97e4f60d71', SAC: '696f5d896b54de97e4f60d6a', TESVIYE: '69d3a59461ff75aefbc396cb',
  TORNA1: '696f5d896b54de97e4f60d5e', TORNA2: '696f5d896b54de97e4f60d5f', TAL1: '696f5d896b54de97e4f60d4e', TAL2: '696f5d896b54de97e4f60d4f',
};
const AD = { MM: 'Mekanik Montaj', GKK: 'Giriş Kalite', SAC: 'Sac Kesim/Büküm', TESVIYE: 'Tesviye', TORNA1: 'Torna 1', TORNA2: 'Torna 2', TAL1: 'Talaşlı 3E 1.Op', TAL2: 'Talaşlı 3E 2.Op', ARA: 'Ara Kalite' };
const ROTA = {
  lazer: ['SAC', 'TESVIYE', 'ARA', 'MM'], torna: ['TORNA1', 'TORNA2', 'TESVIYE', 'ARA', 'MM'],
  frez: ['TAL1', 'TAL2', 'TESVIYE', 'ARA', 'MM'], ara: ['MM', 'MM'], alim: ['GKK', 'MM'],
};
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const sip = d.order.find((o) => o._id === SIP);
const kalemNo = (n) => sip.items.find((i) => String(i.line_number) === String(n));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  d.workorder = d.workorder.filter((w) => !g.olusan.includes(w._id));
  for (const [line, q] of Object.entries(g.adet)) {
    const k = kalemNo(line);
    k.planned_quantity = (+k.planned_quantity || 0) - q; k.work_order_quantity = (+k.work_order_quantity || 0) - q;
  }
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı: silinen alt iş emri', g.olusan.length);
  process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);
const kokKalem = sip.items.filter((i) => i.part_number === PN);
if (kokKalem.length !== 1) throw new Error(`${PN} siparişte ${kokKalem.length} kez var (tam 1 olmalı)`);
let anaWo = d.workorder.find((w) => w.order_id === SIP && String(w.order_item_id) === String(kokKalem[0].line_number) && !w.is_deleted && !w.parent_work_order_id);
let anaYeni = null;
if (!anaWo && !ANA_OLUSTUR) throw new Error(`${PN} (SAS ${kokKalem[0].line_number}) için ana iş emri yok — önce kullanıcı oluşturmalı (ya da kullanıcı isterse --ana-olustur)`);
if (anaWo && ANA_OLUSTUR) throw new Error(`ana iş emri zaten var: ${anaWo.work_order_no}`);
if (d.workorder.some((w) => w.parent_work_order_id === anaWo._id)) throw new Error(`${anaWo.work_order_no} altında zaten alt iş emri var`);

const yontem = (k) => ((k.notes || '').match(/Üretim Yöntemi:\s*([^:]*?)(?= Açıklamalar| Tedarikçi|$)/) || [])[1] || '';
function imalTipi(k) {
  const y = yontem(k).toLocaleLowerCase('tr'), ad = (k.description || '').toLocaleUpperCase('tr');
  const donel = /PIN|NUT|ROD|SCREW|SPACER|BORU|SHAFT|BEARING|YATAK|KONTRA|JACK BODY|STOPPER/.test(ad);
  if (/talaşlı/.test(y)) return { tip: donel ? 'torna' : 'frez', tahmin: false };
  if (/lazer|büküm|kesim/.test(y)) return { tip: 'lazer', tahmin: false };
  return { tip: donel ? 'torna' : 'lazer', tahmin: true };
}
let sayac = 0;
const id = () => (Date.now() + sayac++).toString(16) + Math.random().toString(16).slice(2, 10);
const adimlar = (anahtarlar, q) => anahtarlar.map((k, i) => k === 'ARA'
  ? { id: 'step_' + id(), type: 'quality', sequence: i + 1, notes: 'Ara kalite (örnek)', qc_type: 'process', gauge_required: false, gauges: [], tools_sent_to_contractor: false }
  : { id: 'step_' + id(), type: 'operation', sequence: i + 1, notes: '', step_quantity: String(q), gauge_required: false, gauges: [], tools_sent_to_contractor: false,
      operation_id: OP[k], operation_type_id: OP[k], duration_minutes: k === 'MM' || k === 'GKK' ? '15' : '30' });
const cocuk = (k) => sip.items.filter((x) => x.parent_line_number === k.line_number);
if (!anaWo) {   // ana iş emri: kural gereği ara montaj → Mekanik Montaj → Mekanik Montaj
  const k = kokKalem[0], q = +k.quantity || 1, yil = new Date().getFullYear();
  const max = Math.max(0, ...d.workorder.map((w) => +((String(w.work_order_no || '').match(new RegExp(`^WO-${yil}-(\d+)$`)) || [])[1] || 0)));
  const ref = d.workorder.find((w) => w.order_id === SIP && w.work_order_no && w.hall_id && !w.parent_work_order_id) || {};
  const _id = id(), steps = adimlar(ROTA.ara, q), z = new Date().toISOString();
  anaWo = anaYeni = {
    is_active: true, _id, id: _id, created_at: z, updated_at: z, is_deleted: false, deleted_at: null,
    work_order_no: `WO-${yil}-${max + 1}`, wo_type: 'MAIN', parent_work_order_id: null, parent_work_order_no: null,
    order_id: SIP, order_item_id: String(k.line_number), line_number: k.line_number,
    product_code: k.part_number, part_code: k.part_number, product_name: k.description || '', part_name: k.description || '', revision: k.revision || '',
    quantity: q, planned_quantity: q, completed_quantity: 0, scrap_quantity: 0, current_step_sequence: 1,
    priority: 'Normal', status: 'Planlamada', requires_fai: false, hall_id: ref.hall_id || '', hall_name: ref.hall_name || '',
    start_date: '', due_date: '', attachments: [], steps, route: JSON.parse(JSON.stringify(steps)),
    notes: 'Ara montaj: ilk ve son adım Mekanik Montaj.', olusturan: 'Claude (kullanıcı açıkça istedi: ana iş emri)',
  };
  console.log(`ANA ${anaWo.work_order_no}  ${k.description}  ${q} · Mekanik Montaj → Mekanik Montaj`);
}
const geri = { olusan: [], adet: {} }, liste = [], zaman = new Date().toISOString(), say = {};

function olustur(k, ust) {
  const alt = cocuk(k), imal = /^GE/i.test(k.part_number || ''), q = +k.quantity || 1;
  let tur, not;
  if (!imal) { tur = 'alim'; not = 'Satın alınan parça: Giriş Kalite → Mekanik Montaj.'; }
  else if (alt.length) { tur = 'ara'; not = 'Ara montaj: ilk ve son adım Mekanik Montaj.'; }
  else {
    const t = imalTipi(k); tur = t.tip;
    not = `ÖRNEK ROTA (kullanıcı isteğiyle uyduruldu, gerçek değil${t.tahmin ? '; üretim yöntemi EBOM\'da yok, parça adından tahmini' : ''}): ` + ROTA[tur].map((x) => AD[x]).join(' → ') + '.';
  }
  say[tur] = (say[tur] || 0) + 1;
  const steps = adimlar(ROTA[tur], q);
  const kardes = liste.filter((w) => w.parent_work_order_id === ust._id).length;
  const _id = id(), pn = k.part_number === '-' ? '' : k.part_number;
  const w = {
    is_active: true, _id, id: _id, created_at: zaman, updated_at: zaman, is_deleted: false, deleted_at: null,
    work_order_no: `${ust.work_order_no}-${kardes + 1}`, wo_type: 'SUB',
    parent_work_order_id: ust._id, parent_work_order_no: ust.work_order_no, parent_step_sequence: 1,
    order_id: SIP, order_item_id: String(k.line_number), line_number: k.line_number,
    product_code: pn, part_code: pn, product_name: k.description || '', part_name: k.description || '', revision: k.revision || '',
    quantity: q, planned_quantity: q, completed_quantity: 0, scrap_quantity: 0, current_step_sequence: 1,
    priority: 'Normal', status: 'Planlamada', requires_fai: false, hall_id: anaWo.hall_id, hall_name: anaWo.hall_name,
    start_date: '', due_date: '', attachments: [], steps, route: JSON.parse(JSON.stringify(steps)),
    notes: not, olusturan: 'Claude (kullanıcı isteği, alt iş emri kuralı)',
  };
  liste.push(w); geri.olusan.push(_id);
  k.planned_quantity = (+k.planned_quantity || 0) + q; k.work_order_quantity = (+k.work_order_quantity || 0) + q;
  geri.adet[k.line_number] = (geri.adet[k.line_number] || 0) + q;
  console.log(`${w.work_order_no.padEnd(24)} ${(k.oge_no || '').padEnd(9)} ${(k.description || '').slice(0, 26).padEnd(27)} ${String(q).padStart(3)} · ${ROTA[tur].map((x) => AD[x]).join(' → ')}`);
  alt.forEach((c) => olustur(c, w));
}
if (anaYeni) {
  const k = kokKalem[0], q = anaYeni.quantity;
  geri.olusan.push(anaYeni._id); geri.adet[k.line_number] = q;
  k.planned_quantity = (+k.planned_quantity || 0) + q; k.work_order_quantity = (+k.work_order_quantity || 0) + q;
  d.workorder.push(anaYeni);
}
cocuk(kokKalem[0]).forEach((c) => olustur(c, anaWo));
d.workorder.push(...liste);
fs.writeFileSync(GERI, JSON.stringify(geri));
fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${anaWo.work_order_no} altında ${liste.length} alt iş emri ·`, JSON.stringify(say));
