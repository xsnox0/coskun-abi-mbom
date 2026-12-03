// ARM dalındaki imal UÇ parçaların (yalnızca Mekanik Montaj adımı olan, Claude'un oluşturduğu WO-2026-10343-* alt iş emirleri)
// rotasına ÖRNEK imalat adımları ekler — kullanıcı isteği 2026-12-03 ("örnek olsun salla"). Gerçek rota DEĞİL; notta yazıyor.
// Gerçek/aktarılmış iş emirlerine dokunmaz. Kullanım: node pf_arm_ornek_rota.js up|down <test-veri.json>
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.arm-ornek-rota-geri.json';
const OP = {
  MM: '696f5d896b54de97e4f60d6e', SAC: '696f5d896b54de97e4f60d6a', TESVIYE: '69d3a59461ff75aefbc396cb',
  TORNA1: '696f5d896b54de97e4f60d5e', TORNA2: '696f5d896b54de97e4f60d5f',
  TAL1: '696f5d896b54de97e4f60d4e', TAL2: '696f5d896b54de97e4f60d4f',
};
const ROTA = {   // ara kalite = kalite adımı (qc_type process), son adım her zaman Mekanik Montaj
  lazer: ['SAC', 'TESVIYE', 'ARA', 'MM'],
  torna: ['TORNA1', 'TORNA2', 'TESVIYE', 'ARA', 'MM'],
  torna_frez: ['TORNA1', 'TAL1', 'TESVIYE', 'ARA', 'MM'],
  frez: ['TAL1', 'TAL2', 'TESVIYE', 'ARA', 'MM'],
};
const PARCA = {
  'WO-2026-10343-1-1': 'lazer', 'WO-2026-10343-1-2': 'lazer', 'WO-2026-10343-1-3': 'lazer', 'WO-2026-10343-1-4': 'lazer',
  'WO-2026-10343-1-5': 'torna', 'WO-2026-10343-1-6': 'lazer', 'WO-2026-10343-2-1': 'torna_frez', 'WO-2026-10343-2-4': 'torna',
  'WO-2026-10343-2-6-1': 'lazer', 'WO-2026-10343-2-6-2': 'lazer', 'WO-2026-10343-3': 'frez',
};
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const bul = (no) => d.workorder.find((w) => w.work_order_no === no && w.olusturan && w.olusturan.startsWith('Claude'));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  for (const [no, eski] of Object.entries(g)) Object.assign(bul(no), eski);
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı:', Object.keys(g).length);
  process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);
let sayac = 0;
const id = () => 'step_' + (Date.now() + sayac++).toString(16) + Math.random().toString(16).slice(2, 8);
const geri = {};
for (const [no, tip] of Object.entries(PARCA)) {
  const w = bul(no);
  if (!w) throw new Error('bulunamadı ya da Claude oluşturmamış: ' + no);
  if (w.steps.length !== 1 || w.steps[0].operation_type_id !== OP.MM) throw new Error('beklenmeyen rota: ' + no);
  geri[no] = { steps: w.steps, route: w.route, notes: w.notes };
  const q = w.quantity;
  const steps = ROTA[tip].map((k, i) => k === 'ARA'
    ? { id: id(), type: 'quality', sequence: i + 1, notes: 'Ara kalite (örnek)', qc_type: 'process', gauge_required: false, gauges: [], tools_sent_to_contractor: false }
    : { id: id(), type: 'operation', sequence: i + 1, notes: '', step_quantity: String(q), gauge_required: false, gauges: [], tools_sent_to_contractor: false,
        operation_id: OP[k], operation_type_id: OP[k], duration_minutes: k === 'MM' ? '15' : '30' });
  w.steps = steps; w.route = JSON.parse(JSON.stringify(steps));
  w.notes = 'ÖRNEK ROTA (kullanıcı isteğiyle uyduruldu, gerçek değil): ' + ROTA[tip].join(' → ').replace('ARA', 'Ara Kalite') + '. Son adım Mekanik Montaj.';
  console.log(no.padEnd(21), w.product_name.padEnd(20), ROTA[tip].join(' → '));
}
fs.writeFileSync(GERI, JSON.stringify(geri));
fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log('tamam:', Object.keys(PARCA).length, 'iş emri');
