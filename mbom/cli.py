"""`erp` komut satırı. Kullanım: python -m mbom <komut> ...  (ya da .venv/Scripts/erp)

Hiçbir komut ERP'ye ya da canlı veritabanına yazmaz. Tüm yazmalar yerel SQLite dosyasına (--db) yapılır.
İş emri ve satın alma çıktıları TASLAKTIR; onay ayrı bir komuttur (kullanıcı adı zorunlu).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import db


def _p(*a):
    print(*a)


def cmd_migrate(a):
    conn = db.connect(a.db)
    if a.down is not None:
        _p("down:", db.migrate_down(conn, a.down))
    else:
        _p("up:", db.migrate_up(conn) or "güncel")


def cmd_analyze(a):
    from .analysis import run
    s = run(Path(a.base), Path(a.out))
    _p(json.dumps({k: v for k, v in s.items() if k != "issues"}, ensure_ascii=False, indent=1))


def cmd_import(a):
    from .importer import import_ebom
    conn = db.init(a.db)
    rd = a.report_dir or f"out/import_{Path(a.source).stem if not a.source.startswith('http') else 'sheets'}"
    res = import_ebom(conn, a.source, a.product, a.ops, dry_run=a.dry_run, report_dir=rd)
    from .importer import _summary
    _p(f"Ürün {res.product} | {'DRY-RUN' if res.dry_run else 'UYGULANDI'} | ECO: {res.eco_no or '-'}")
    for k, v in _summary(res.changes).items():
        _p(f"  {k:28} {v}")
    hata = sum(1 for i in res.issues if i.severity == "HATA")
    _p(f"Sorun: {len(res.issues)} (HATA {hata}). Rapor: {rd}/summary.md, diff.csv, errors.csv")


def cmd_tree(a):
    from .bom import explode, where_used
    conn = db.connect(a.db)
    if a.where_used:
        for r in where_used(conn, a.code, as_of=a.as_of):
            _p(f"{'  ' * (r['level'] - 1)}↑ {r['parent']:<28} {r['parent_description'][:40]:<40} ×{r['qty']:g}")
        return
    rows = explode(conn, a.code, qty=a.qty, as_of=a.as_of, max_level=a.level,
                   bom_type=a.bom_type, released_only=a.released_only)
    _p(f"{a.code}  ({a.bom_type}, adet {a.qty:g})")
    for r in rows:
        flags = "".join(["P" if r["phantom_flag"] else "", "S" if r["serial_tracking"] == "serial" else
                         "L" if r["serial_tracking"] == "lot" else ""])
        _p(f"{'  ' * r['level']}{r['find_no'] or '':<10} {r['child']:<34} {(r['description'] or '')[:38]:<38} "
           f"{r['item_type'] or '-':<5} {r['make_buy'] or '-':<4} rev {r['revision']:<2} "
           f"×{r['qty_per']:g} = {r['ext_qty']:g} {r['uom']} {flags}")


def cmd_cost(a):
    from .cost import rollup, load_params
    conn = db.connect(a.db)
    res = rollup(conn, a.code, load_params(a.params), lot_size=a.lot, save=a.save)
    _p(json.dumps(res["summary"], ensure_ascii=False, indent=1))
    if res["missing"]:
        _p(f"Eksik veri: {len(res['missing'])} kalem (ilk 15):")
        for m in res["missing"][:15]:
            _p("  ", m)


def cmd_wo(a):
    from .workorder import propose, approve, render
    conn = db.connect(a.db)
    if a.approve:
        approve(conn, a.approve, a.user)
        _p(f"{a.approve} onaylandı ({a.user}). ERP'ye aktarım: export dosyası kullanıcı tarafından yüklenir.")
        return
    wo = propose(conn, a.code, a.qty, save=a.save)
    _p(render(wo))
    if not a.save:
        _p("\n(Önizleme. Taslağı kaydetmek için --save; onay için --approve <wo_no> --user <ad>)")


def cmd_mrp(a):
    from .mrp import run_mrp, load_stock
    conn = db.connect(a.db)
    demand = [(d.split("=")[0], float(d.split("=")[1])) for d in a.demand]
    res = run_mrp(conn, demand, load_stock(a.stock) if a.stock else {}, as_of=a.as_of)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    import csv
    with out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(res[0].keys()) if res else ["code"])
        w.writeheader()
        w.writerows(res)
    buy = sum(1 for r in res if r["action"] == "BUY" and r["net"] > 0)
    make = sum(1 for r in res if r["action"] == "MAKE" and r["net"] > 0)
    _p(f"MRP: {len(res)} kalem, satın alma önerisi {buy}, imalat önerisi {make}. Öneriler taslaktır → {out}")


def cmd_eco(a):
    from . import eco
    conn = db.connect(a.db)
    if a.action == "list":
        for r in eco.list_ecos(conn):
            _p(f"{r['eco_no']:<22} {r['status']:<9} {r['effective_date'] or '-':<11} {r['lines']:>4} satır  {r['title']}")
    elif a.action == "show":
        _p(json.dumps(eco.show(conn, a.eco_no), ensure_ascii=False, indent=1, default=str))
    else:
        eco.transition(conn, a.eco_no, a.action.capitalize(), a.user, effective_date=a.effective)
        _p(f"{a.eco_no} → {a.action.capitalize()}")


def cmd_serial(a):
    from . import serial
    conn = db.connect(a.db)
    if a.action == "create":
        _p(serial.create(conn, a.code, a.serial, a.wo))
    elif a.action == "install":
        serial.install(conn, a.parent, a.child, a.qty)
        _p("ok")
    elif a.action == "trace":
        _p(json.dumps(serial.trace(conn, a.serial_no), ensure_ascii=False, indent=1))


def cmd_ship(a):
    from .sbom import shipping_list
    conn = db.connect(a.db)
    res = shipping_list(conn, a.code, a.serial, a.qty)
    _p(json.dumps(res, ensure_ascii=False, indent=1))


def cmd_export_js(a):
    from .export_js import write
    _p(write(db.connect(a.db), a.out))


def cmd_serve(a):
    from .web import serve
    serve(a.db, a.port)


def main(argv=None):
    p = argparse.ArgumentParser(prog="erp", description="EBOM→MBOM/SBOM servisi (yerel; ERP'ye yazmaz)")
    p.add_argument("--db", default=db.DEFAULT_DB, help="yerel SQLite dosyası (varsayılan mbom.db)")
    sp = p.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("migrate"); s.add_argument("--down", type=int, help="geri alınacak adım (0=hepsi)")
    s.set_defaults(f=cmd_migrate)
    s = sp.add_parser("analyze"); s.add_argument("--base", default="."); s.add_argument("--out", default="analysis")
    s.set_defaults(f=cmd_analyze)
    s = sp.add_parser("import-ebom", help="EBOM içe aktar")
    s.add_argument("--source", required=True, help="csv | xlsx | Google Sheets URL")
    s.add_argument("--product"); s.add_argument("--ops", help="Operasyonlar sekmesi (csv/xlsx)")
    s.add_argument("--dry-run", action="store_true"); s.add_argument("--report-dir")
    s.set_defaults(f=cmd_import)
    s = sp.add_parser("tree", help="BOM ağacı / where-used")
    s.add_argument("code"); s.add_argument("--qty", type=float, default=1); s.add_argument("--level", type=int)
    s.add_argument("--as-of"); s.add_argument("--where-used", action="store_true")
    s.add_argument("--bom-type", default="MBOM", choices=["MBOM", "SBOM"]); s.add_argument("--released-only", action="store_true")
    s.set_defaults(f=cmd_tree)
    s = sp.add_parser("cost", help="maliyet roll-up")
    s.add_argument("code"); s.add_argument("--params", default="config/cost_params.json")
    s.add_argument("--lot", type=float); s.add_argument("--save", action="store_true")
    s.set_defaults(f=cmd_cost)
    s = sp.add_parser("wo", help="iş emri taslağı")
    s.add_argument("code", nargs="?"); s.add_argument("--qty", type=float, default=1)
    s.add_argument("--save", action="store_true"); s.add_argument("--approve"); s.add_argument("--user")
    s.set_defaults(f=cmd_wo)
    s = sp.add_parser("mrp", help="basit MRP")
    s.add_argument("--demand", nargs="+", required=True, help="KOD=ADET ...")
    s.add_argument("--stock", help="stok csv (code,qty)"); s.add_argument("--as-of")
    s.add_argument("--out", default="out/mrp.csv")
    s.set_defaults(f=cmd_mrp)
    s = sp.add_parser("eco", help="ECO akışı")
    s.add_argument("action", choices=["list", "show", "review", "approved", "released", "obsolete"])
    s.add_argument("eco_no", nargs="?"); s.add_argument("--user"); s.add_argument("--effective")
    s.set_defaults(f=cmd_eco)
    s = sp.add_parser("serial", help="seri/lot")
    s.add_argument("action", choices=["create", "install", "trace"])
    s.add_argument("--code"); s.add_argument("--serial"); s.add_argument("--wo")
    s.add_argument("--parent"); s.add_argument("--child"); s.add_argument("--qty", type=float, default=1)
    s.add_argument("--serial-no")
    s.set_defaults(f=cmd_serial)
    s = sp.add_parser("ship", help="SBOM sevkiyat listesi + etiket verisi")
    s.add_argument("code"); s.add_argument("--serial"); s.add_argument("--qty", type=float, default=1)
    s.set_defaults(f=cmd_ship)

    s = sp.add_parser("export-js", help="PlanFlow Klon için JS veri dosyası üret")
    s.add_argument("--out", default="planflow-klon/mbom-veri.js")
    s.set_defaults(f=cmd_export_js)
    s = sp.add_parser("serve", help="salt okunur web arayüzü (127.0.0.1)")
    s.add_argument("--port", type=int, default=8877)
    s.set_defaults(f=cmd_serve)

    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a.f(a)


if __name__ == "__main__":
    main()
