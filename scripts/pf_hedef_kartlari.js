// 19746202630'daki test iş emirlerinden (Claude'un açtıkları + kullanıcının test sunucusunda açtığı ARM WO-2026-10343) HİÇ KARTI OLMAYANLARA
// Akış Tahtası'nda HEDEF adedi kadar ilk kart koyar: ilk adım, "üretime hazır" (bekliyor) — kullanıcı isteği 2026-12-03.
// Gerçek veriden gelen iş emirlerine (WO-2026-10097 vb.) dokunmaz. YALNIZCA yerel test kopyası. Kullanım: up|down <test-veri.json>
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.hedef-kartlari-geri.json', SIP = '6a74262c7aa28bc0932ec7b4';
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
if (yon === 'down') {
  const g = new Set(JSON.parse(fs.readFileSync(GERI, 'utf8')).kart);
  d.board_card = d.board_card.filter((c) => !g.has(c._id));
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2)); fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı: kart', g.size); process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);
const kartli = new Set(d.board_card.map((c) => c.work_order_id));
const hedef = d.workorder.filter((w) => w.order_id === SIP && !w.is_deleted && !kartli.has(w._id)
  && (String(w.olusturan || '').startsWith('Claude') || w.work_order_no === 'WO-2026-10343'));
let n = 0; const id = () => (Date.now() + n++).toString(16) + Math.random().toString(16).slice(2, 10);
const z = new Date().toISOString(), geri = { kart: [] }, say = {};
for (const w of hedef) {
  const q = +(w.planned_quantity ?? w.quantity ?? 0) || 0;
  const ilk = (w.steps || []).slice().sort((a, b) => (+a.sequence || 0) - (+b.sequence || 0))[0];
  if (!q || !ilk) continue;
  const _id = id();
  d.board_card.push({
    _id, id: _id, work_order_id: w._id, work_order_no: w.work_order_no, step_sequence: +ilk.sequence || 1, quantity: q,
    status: 'bekliyor', category: 'uretim', order: Date.now() + n, machine_id: null, machine_code: null, operator_id: null, operator_name: null,
    notes: '', created_at: z, updated_at: z, created_by: null, created_by_name: 'Sistem', created_source: 'sistem_hedef',
    source_card_id: null, source_step_sequence: null, diverged: false, divergence_type: null, divergence_explanation: null,
    is_fire: false, is_link: false, parti_ids: [],
  });
  geri.kart.push(_id);
  const t = w.wo_type === 'MAIN' ? 'ana' : (w.steps[0].operation_type_id === '696f5d896b54de97e4f60d71' ? 'satın alma' : 'üretim');
  say[t] = (say[t] || 0) + 1;
}
fs.writeFileSync(GERI, JSON.stringify(geri)); fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${geri.kart.length} iş emrine hedef kartı ·`, JSON.stringify(say));
