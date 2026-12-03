// ARM (GE070101001200) dalı için alt iş emirleri — kullanıcı isteği ve kuralı (2026-12-03). YALNIZCA yerel test kopyası.
// Kullanım: node pf_arm_alt_is_emri.js up|down <test-veri.json>
// Kural:
//  - Üstünde ve altında parça olan (ara montaj): rota İLK ve SON adım Mekanik Montaj.
//  - Sadece üstünde parça olan imal parça: yalnızca SON adım Mekanik Montaj (önceki imalat adımları bilinmiyor → boş, notta işaretli).
//  - Satın alınan parça (parça no GE ile başlamayan: SC…, "-"): Giriş Kalite Kontrol (GKK) → Mekanik Montaj.
// Yapı (gerçek veri düzeni gibi): wo_type SUB, numara = üst no + "-k" (ağaç sırasıyla), üstün 1. adımına (Mekanik Montaj) bağlı.
// Sipariş kalemlerinde planned_quantity / work_order_quantity artar. down: oluşturulanları siler, adetleri geri alır.
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.arm-alt-geri.json';
const SIP = '6a74262c7aa28bc0932ec7b4', ARM_PN = 'GE070101001200';
const OP_MM = '696f5d896b54de97e4f60d6e', OP_GKK = '696f5d896b54de97e4f60d71';
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const sip = d.order.find((o) => o._id === SIP);
const kalemNo = (n) => sip.items.find((i) => String(i.line_number) === String(n));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  d.workorder = d.workorder.filter((w) => !g.olusan.includes(w._id));
  for (const [line, q] of Object.entries(g.adet)) {
    const k = kalemNo(line);
    k.planned_quantity = (+k.planned_quantity || 0) - q;
    k.work_order_quantity = (+k.work_order_quantity || 0) - q;
  }
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı: silinen alt iş emri', g.olusan.length);
  process.exit(0);
}

if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);
const armKalem = sip.items.find((i) => i.part_number === ARM_PN);
const armWo = d.workorder.find((w) => w.order_id === SIP && String(w.order_item_id) === String(armKalem.line_number) && w.wo_type === 'MAIN' && !w.is_deleted);
if (!armWo) throw new Error('ARM ana iş emri bulunamadı — önce kullanıcı oluşturmalı');
if (d.workorder.some((w) => w.parent_work_order_id === armWo._id)) throw new Error(`${armWo.work_order_no} altında zaten alt iş emri var`);

let sayac = 0;
const id = () => (Date.now() + sayac++).toString(16) + Math.random().toString(16).slice(2, 10);
const adim = (seq, op, q) => ({
  id: 'step_' + id(), type: 'operation', sequence: seq, notes: '', step_quantity: String(q), gauge_required: false, gauges: [],
  tools_sent_to_contractor: false, operation_id: op, duration_minutes: '15', operation_type_id: op,
});
const cocuk = (k) => sip.items.filter((x) => x.parent_line_number === k.line_number);
const geri = { olusan: [], adet: {} };
const liste = [];
const zaman = new Date().toISOString();

function olustur(k, ust) {
  const alt = cocuk(k), imal = /^GE/i.test(k.part_number || ''), q = +k.quantity || 1;
  let tur, steps, not;
  if (!imal) { tur = 'satın alma'; steps = [adim(1, OP_GKK, q), adim(2, OP_MM, q)]; not = 'Satın alınan parça: Giriş Kalite → Mekanik Montaj.'; }
  else if (alt.length) { tur = 'ara montaj'; steps = [adim(1, OP_MM, q), adim(2, OP_MM, q)]; not = 'Ara montaj: ilk ve son adım Mekanik Montaj. Aradaki adımlar boş — eklenmeli.'; }
  else { tur = 'imal parça'; steps = [adim(1, OP_MM, q)]; not = 'İmal parça: son adım Mekanik Montaj. Önceki imalat adımları boş — eklenmeli.'; }
  const kardes = liste.filter((w) => w.parent_work_order_id === ust._id).length + d.workorder.filter((w) => w.parent_work_order_id === ust._id).length;
  const _id = id();
  const w = {
    is_active: true, _id, id: _id, created_at: zaman, updated_at: zaman, is_deleted: false, deleted_at: null,
    work_order_no: `${ust.work_order_no}-${kardes + 1}`, wo_type: 'SUB',
    parent_work_order_id: ust._id, parent_work_order_no: ust.work_order_no, parent_step_sequence: 1,
    order_id: SIP, order_item_id: String(k.line_number), line_number: k.line_number,
    product_code: k.part_number === '-' ? '' : k.part_number, part_code: k.part_number === '-' ? '' : k.part_number,
    product_name: k.description || '', part_name: k.description || '', revision: k.revision || '',
    quantity: q, planned_quantity: q, completed_quantity: 0, scrap_quantity: 0, current_step_sequence: 1,
    priority: 'Normal', status: 'Planlamada', requires_fai: false, hall_id: armWo.hall_id, hall_name: armWo.hall_name,
    start_date: '', due_date: '', attachments: [], steps, route: JSON.parse(JSON.stringify(steps)),
    notes: not, olusturan: 'Claude (kullanıcı isteği, ARM kuralı)',
  };
  liste.push(w); geri.olusan.push(_id);
  k.planned_quantity = (+k.planned_quantity || 0) + q; k.work_order_quantity = (+k.work_order_quantity || 0) + q;
  geri.adet[k.line_number] = (geri.adet[k.line_number] || 0) + q;
  console.log(`${w.work_order_no.padEnd(22)} ${(k.oge_no || '').padEnd(9)} ${(k.part_number || '').padEnd(15)} ${(k.description || '').slice(0, 24).padEnd(25)} ${String(q).padStart(3)} adet · ${tur}`);
  alt.forEach((c) => olustur(c, w));
}
cocuk(armKalem).forEach((c) => olustur(c, armWo));
d.workorder.push(...liste);
fs.writeFileSync(GERI, JSON.stringify(geri));
fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${armWo.work_order_no} altında ${liste.length} alt iş emri`);
