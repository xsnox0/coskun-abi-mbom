// PlanFlow test verisi: 19746202630 (26Y00066KE) siparişinden SAS 1 (GE070101045600 BEVEL GEAR BEARING) kalemini kaldır.
// Kullanım: node pf_kalem_kaldir.js up|down <test-veri.json>   — YALNIZCA yerel test kopyası.
// up: kalem sipariş kalemlerinden çıkarılır, aynen geri alma dosyasına yazılır. Bağlı iş emrine (WO-2026-9097) dokunulmaz.
// down: kalem eski yerine (listenin sonuna) geri konur.
const fs = require('fs');
const [, , yon, dosya] = process.argv;
if (!['up', 'down'].includes(yon) || !dosya) { console.error('kullanım: up|down <test-veri.json>'); process.exit(1); }
const GERI = dosya + '.kalem-kaldir-geri.json';
const ANA = '6a74262c7aa28bc0932ec7b4', LINE = 1, PN = 'GE070101045600';
const d = JSON.parse(fs.readFileSync(dosya, 'utf8'));
const s = d.order.find((o) => o._id === ANA);
if (!s) throw new Error('sipariş yok');
const sayilar = () => {
  s.item_count = s.items.length;
  if ('pending_items_count' in s) s.pending_items_count = s.items.filter((x) => x.delivery_status === 'pending').length;
};
if (yon === 'up') {
  if (fs.existsSync(GERI)) throw new Error('önceki geri alma dosyası duruyor');
  const i = s.items.findIndex((x) => x.line_number === LINE && x.part_number === PN && x.parent_line_number == null);
  if (i < 0) throw new Error('kalem bulunamadı (zaten kaldırılmış olabilir)');
  const kalem = s.items.splice(i, 1)[0];
  sayilar();
  fs.writeFileSync(GERI, JSON.stringify({ index: i, kalem }));
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  console.log(`kaldırıldı: SAS ${kalem.line_number} ${kalem.part_number} ${kalem.description} · kalan kalem=${s.items.length}`);
} else {
  const g = JSON.parse(fs.readFileSync(GERI, 'utf8'));
  if (s.items.some((x) => x.line_number === g.kalem.line_number)) throw new Error('kalem zaten var');
  s.items.splice(g.index, 0, g.kalem);
  sayilar();
  fs.writeFileSync(dosya, JSON.stringify(d, null, 2));
  fs.renameSync(GERI, GERI + '.kullanildi');
  console.log('geri kondu: SAS', g.kalem.line_number, g.kalem.part_number);
}
