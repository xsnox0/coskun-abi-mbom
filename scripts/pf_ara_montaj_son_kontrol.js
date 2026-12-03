// Claude'un açtığı, rotası tam olarak Mekanik Montaj → Mekanik Montaj olan iş emirlerinin (ara montajlar) arasına
// Son Kontrol (kalite, final) ekler: MM → Son Kontrol → MM — kullanıcı isteği 2026-12-03. YALNIZCA yerel test kopyası.
// 2. adımdaki örnek kartlar/olaylar 3. adıma kayar. Kullanım: up|down <test-veri.json>
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.ara-montaj-son-kontrol-geri.json', MM = '696f5d896b54de97e4f60d6e';
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const byId = (a) => new Map(a.map((x) => [x._id, x]));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  const W = byId(d.workorder), C = byId(d.board_card), E = byId(d.board_event);
  for (const [id, e] of Object.entries(g.wo)) Object.assign(W.get(id), e);
  for (const id of g.kart) C.get(id).step_sequence = 2;
  for (const id of g.olay) E.get(id).step_sequence = 2;
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2)); fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı:', Object.keys(g.wo).length, 'iş emri'); process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);
const hedef = d.workorder.filter((w) => String(w.olusturan || '').startsWith('Claude') && !w.is_deleted
  && (w.steps || []).length === 2 && w.steps.every((s) => s.type === 'operation' && s.operation_type_id === MM));
const ids = new Set(hedef.map((w) => w._id));
const geri = { wo: {}, kart: [], olay: [] };
let n = 0; const sid = () => 'step_' + (Date.now() + n++).toString(16) + Math.random().toString(16).slice(2, 8);
for (const w of hedef) {
  geri.wo[w._id] = { steps: w.steps, route: w.route, notes: w.notes };
  const [a, b] = w.steps;
  const steps = [a, { id: sid(), type: 'quality', sequence: 2, notes: 'Son kontrol', qc_type: 'final', gauge_required: false, gauges: [], tools_sent_to_contractor: false },
    { ...b, sequence: 3 }];
  w.steps = steps; w.route = JSON.parse(JSON.stringify(steps));
  w.notes = 'Ara montaj: Mekanik Montaj → Son Kontrol → Mekanik Montaj.';
}
for (const c of d.board_card) if (ids.has(c.work_order_id) && c.step_sequence === 2) { c.step_sequence = 3; geri.kart.push(c._id); }
for (const e of d.board_event) if (ids.has(e.work_order_id) && e.step_sequence === 2) { e.step_sequence = 3; geri.olay.push(e._id); }
fs.writeFileSync(GERI, JSON.stringify(geri)); fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${hedef.length} ara montaj iş emri · 3. adıma kayan kart ${geri.kart.length}, olay ${geri.olay.length}`);
console.log(hedef.slice(0, 6).map((w) => w.work_order_no + ' ' + w.product_name).join(' | '));
