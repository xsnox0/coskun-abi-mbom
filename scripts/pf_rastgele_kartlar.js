// 19746202630'da Claude'un açtığı ÜRETİM iş emirlerine (GE imal parça ve ara montajlar; satın alma ve ürün ana iş emri HARİÇ)
// Akış Tahtası'nda rastgele adımlara ÖRNEK kartlar koyar — kullanıcı isteği 2026-12-03 ("kartlarını rastgele yerlerine koy,
// sadece üretim olacak olanlara"). YALNIZCA yerel test kopyası. Tekrarlanabilir (sabit tohumlu rastgele).
// Kullanım: node pf_rastgele_kartlar.js up|down <test-veri.json>
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.rastgele-kartlar-geri.json';
const SIP = '6a74262c7aa28bc0932ec7b4';
const OP_GKK = '696f5d896b54de97e4f60d71';
const CNC_OP = new Set(['696f5d896b54de97e4f60d5e', '696f5d896b54de97e4f60d5f', '696f5d896b54de97e4f60d4e', '696f5d896b54de97e4f60d4f']); // torna / talaşlı
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  const k = new Set(g.kart), e = new Set(g.olay);
  d.board_card = d.board_card.filter((x) => !k.has(x._id));
  d.board_event = d.board_event.filter((x) => !e.has(x._id));
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı: kart', k.size, 'olay', e.size);
  process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);

let tohum = 20261203;
const rnd = () => ((tohum = (tohum * 1103515245 + 12345) % 2147483648) / 2147483648);
const sec = (a) => a[Math.floor(rnd() * a.length)];
const cnc = d.machine.filter((m) => /^CNC-/.test(m.code || ''));
const hedef = d.workorder.filter((w) => w.order_id === SIP && !w.is_deleted && w.wo_type === 'SUB'
  && String(w.olusturan || '').startsWith('Claude') && /^GE/i.test(w.product_code || '')
  && !(w.steps || []).some((s) => s.operation_type_id === OP_GKK));
const varOlan = new Set(d.board_card.map((c) => c.work_order_id));
const geri = { kart: [], olay: [] }, say = { bekliyor: 0, devam_ediyor: 0, hazir: 0 };
let t0 = Date.now(), sayac = 0;
const id = () => (t0 + sayac++).toString(16) + Math.random().toString(16).slice(2, 10);
const zaman = new Date().toISOString();

function kart(w, adim, adet, durum) {
  const m = CNC_OP.has(adim.operation_type_id) ? sec(cnc) : null;
  const _id = id();
  const c = {
    _id, work_order_id: w._id, work_order_no: w.work_order_no, step_sequence: adim.sequence, quantity: adet, status: durum,
    category: 'uretim', order: t0 + sayac, machine_id: m ? m._id : null, machine_code: m ? m.code : null, operator_id: null, operator_name: null,
    notes: 'Örnek kart (rastgele yerleştirildi)', created_at: zaman, updated_at: zaman, created_by: 'user_admin', created_by_name: 'Test Admin',
    created_source: 'kullanici', source_card_id: null, source_step_sequence: null, diverged: false, divergence_type: null, divergence_explanation: null,
    is_fire: false, is_link: false, parti_ids: [], id: _id,
  };
  const e = { _id: id(), work_order_id: w._id, card_id: _id, step_sequence: adim.sequence, event_type: 'kart_olustur', user_id: 'user_admin',
    user_name: 'Test Admin', occurred_at: zaman, payload: { adet, ornek: true }, diverged: false };
  d.board_card.push(c); d.board_event.push(e); geri.kart.push(_id); geri.olay.push(e._id); say[durum]++;
}
let wSay = 0;
for (const w of hedef) {
  if (varOlan.has(w._id)) continue;   // elle kart konmuş iş emrine dokunma
  const ops = (w.steps || []).filter((s) => s.type === 'operation');
  if (!ops.length) continue;
  const q = +w.quantity || 1, i = Math.floor(rnd() * ops.length), durum = sec(['bekliyor', 'devam_ediyor', 'hazir']);
  if (q >= 2 && ops.length >= 2 && rnd() < 0.4) {          // partiyi ikiye böl: bir kısmı ileride, bir kısmı geride
    const a = 1 + Math.floor(rnd() * (q - 1)), j = i > 0 ? i - 1 : i + 1;
    kart(w, ops[Math.max(i, j)], a, durum);
    kart(w, ops[Math.min(i, j)], q - a, sec(['bekliyor', 'devam_ediyor']));
  } else kart(w, ops[i], q, durum);
  wSay++;
}
fs.writeFileSync(GERI, JSON.stringify(geri));
fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${wSay} üretim iş emrine ${geri.kart.length} kart ·`, JSON.stringify(say));
