// Bir ürünün (varsayılan GE070101) bütün iş emri ağacını TEST verisinde "tamamlanmış" gösterir — kullanıcı isteği 2026-12-03
// ("GE070101 için hepsini tamamla bakalım nasıl gözükecek"). YALNIZCA yerel test kopyası, görsel deneme amaçlı.
// Kapsam: ürünün ANA iş emri (WO-2026-10344) + aynı ürünün altındaki kalemlere bağlı diğer ana iş emirleri (ARM WO-2026-10343)
// ve hepsinin alt iş emirleri. Yalnızca Claude'un açtıkları ve kullanıcının test sunucusunda açtığı WO-2026-10343; gerçek veriye dokunmaz.
// Her iş emri: eski kartları kaldırılır, son adıma hedef adedi kadar "hazır" tek kart konur; status Tamamlandı, completed_quantity = hedef.
// Adımlar (steps) DEĞİŞMEZ. Kullanım: up|down <test-veri.json> [ürün kodu]
const fs = require('fs');
const [, , yon, dosya, urun = 'GE070101'] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json> [ürün kodu]'); process.exit(1); }
const GERI = dosya + '.urun-tamamla-' + urun + '-geri.json', SIP = '6a74262c7aa28bc0932ec7b4';
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));

if (yon === 'down') {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  const yeniK = new Set(g.yeniKart), yeniO = new Set(g.yeniOlay);
  d.board_card = d.board_card.filter((c) => !yeniK.has(c._id)).concat(g.eskiKart);
  d.board_event = d.board_event.filter((e) => !yeniO.has(e._id));
  const W = new Map(d.workorder.map((w) => [w._id, w]));
  for (const [id, e] of Object.entries(g.wo)) Object.assign(W.get(id), e);
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2)); fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri alındı:', Object.keys(g.wo).length, 'iş emri,', g.eskiKart.length, 'kart'); process.exit(0);
}
if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor: ' + GERI);

const W = d.workorder.filter((w) => w.order_id === SIP && !w.is_deleted);
const sip = d.order.find((o) => o._id === SIP);
const kalem = new Map(sip.items.map((i) => [String(i.line_number), i]));
const urunAltinda = (w) => { let k = kalem.get(String(w.order_item_id)); while (k) { if (k.part_number === urun) return true; k = kalem.get(String(k.parent_line_number)); } return false; };
const izinli = (w) => String(w.olusturan || '').startsWith('Claude') || w.work_order_no === 'WO-2026-10343';
const cocuk = new Map();
for (const w of W) if (w.parent_work_order_id) (cocuk.get(w.parent_work_order_id) || cocuk.set(w.parent_work_order_id, []).get(w.parent_work_order_id)).push(w);
const kapsam = [];
const gez = (w) => { kapsam.push(w); (cocuk.get(w._id) || []).forEach(gez); };
W.filter((w) => !w.parent_work_order_id && urunAltinda(w)).forEach(gez);
const disari = kapsam.filter((w) => !izinli(w));
if (disari.length) throw new Error('gerçek iş emri kapsamda, durdu: ' + disari.map((w) => w.work_order_no).join(', '));
const ids = new Set(kapsam.map((w) => w._id));

const geri = { wo: {}, eskiKart: d.board_card.filter((c) => ids.has(c.work_order_id)), yeniKart: [], yeniOlay: [] };
d.board_card = d.board_card.filter((c) => !ids.has(c.work_order_id));
let n = 0; const id = () => (Date.now() + n++).toString(16) + Math.random().toString(16).slice(2, 10);
const z = new Date().toISOString();
for (const w of kapsam) {
  const q = +(w.target_quantity || w.planned_quantity || w.quantity) || 1;
  const son = (w.steps || []).map((s) => +s.sequence || 0).sort((a, b) => b - a)[0] || 1;
  geri.wo[w._id] = { status: w.status, completed_quantity: w.completed_quantity, current_step_sequence: w.current_step_sequence };
  w.status = 'Tamamlandı'; w.completed_quantity = q; w.current_step_sequence = son;
  const _id = id();
  d.board_card.push({ _id, id: _id, work_order_id: w._id, work_order_no: w.work_order_no, step_sequence: son, quantity: q, status: 'hazir',
    category: 'uretim', order: Date.now() + n, machine_id: null, machine_code: null, operator_id: null, operator_name: null,
    notes: 'Örnek: tamamlandı (görsel deneme)', created_at: z, updated_at: z, created_by: 'user_admin', created_by_name: 'Test Admin',
    created_source: 'kullanici', source_card_id: null, source_step_sequence: null, diverged: false, divergence_type: null,
    divergence_explanation: null, is_fire: false, is_link: false, parti_ids: [] });
  const e = { _id: id(), work_order_id: w._id, card_id: _id, step_sequence: son, event_type: 'kart_olustur', user_id: 'user_admin',
    user_name: 'Test Admin', occurred_at: z, payload: { adet: q, ornek: true }, diverged: false };
  d.board_event.push(e); geri.yeniKart.push(_id); geri.yeniOlay.push(e._id);
}
fs.writeFileSync(GERI, JSON.stringify(geri)); fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
console.log(`tamam: ${urun} · ${kapsam.length} iş emri tamamlandı · kaldırılan eski kart ${geri.eskiKart.length} (geri alınabilir)`);
console.log('ana iş emirleri:', kapsam.filter((w) => !w.parent_work_order_id).map((w) => w.work_order_no + ' ' + w.product_name).join(' | '));
