"""MBOM veritabanını PlanFlow Klon için tek bir JS veri dosyasına aktarır (salt okunur anlık görüntü).

Çıktı: `const MBOM_VERI = {...};`  → planflow-klon/mbom-veri.js
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from .bom import explode
from .rules import ROUTES, WORK_CENTERS

ROOT = Path(__file__).resolve().parent.parent


def build(conn) -> dict:
    items = {}
    for r in conn.execute("SELECT * FROM item ORDER BY code"):
        items[r["code"]] = {k: v for k, v in {
            "ad": r["description"], "tip": r["item_type"], "mb": r["make_buy"], "rev": r["revision"],
            "malz": r["material"], "std": r["standard"], "ozel": r["special_process"], "birim": r["uom"],
            "agirlik": r["weight"], "ted": r["supplier"], "tpn": r["supplier_pn"], "sure": r["lead_time_days"],
            "seri": r["serial_tracking"] if r["serial_tracking"] != "none" else None,
            "gk": 1 if r["incoming_inspection"] else None, "turetilmis": 1 if r["code_derived"] else None,
            "phantom": 1 if r["phantom_flag"] else None, "not": r["notes"],
        }.items() if v not in (None, "")}

    def lines(code, bt):
        return [[x["child"], x["qty_per"], x["uom"], x["find_no"]] for x in explode(conn, code, max_level=1, bom_type=bt)]

    mbom, sbom = {}, {}
    for (code, bt) in conn.execute("SELECT DISTINCT i.code, h.bom_type FROM bom_header h JOIN item i ON i.id=h.item_id "
                                   "WHERE h.status<>'Obsolete' ORDER BY i.code"):
        (mbom if bt == "MBOM" else sbom)[code] = lines(code, bt)
    notes = {}
    for r in conn.execute("SELECT i.code p, c.code c, l.note FROM bom_line l JOIN bom_header h ON h.id=l.header_id "
                          "JOIN item i ON i.id=h.item_id JOIN item c ON c.id=l.child_id WHERE h.bom_type='SBOM'"):
        notes[f"{r['p']}|{r['c']}"] = r["note"]
    for p, ls in sbom.items():
        for ln in ls:
            ln.append(notes.get(f"{p}|{ln[0]}") or "")

    rotalar = {}
    for r in conn.execute("SELECT i.code, r.id, r.route_chain, r.source FROM routing r JOIN item i ON i.id=r.item_id "
                          "AND r.revision=i.revision"):
        ops = [[o["op_no"], o["operation"], o["work_center"], o["route_code"], o["setup_min"], o["run_min"],
                o["is_inspection"], o["is_subcontract"]]
               for o in conn.execute("SELECT * FROM routing_operation WHERE routing_id=? ORDER BY op_no", (r["id"],))]
        rotalar[r["code"]] = {"zincir": r["route_chain"], "kaynak": r["source"], "ops": ops}

    ecolar = []
    for e in conn.execute("SELECT * FROM eco ORDER BY id"):
        ls = [[x["code"], x["old_revision"], x["new_revision"], x["change_summary"]] for x in conn.execute(
            "SELECT i.code, l.old_revision, l.new_revision, l.change_summary FROM eco_line l JOIN item i ON i.id=l.item_id "
            "WHERE l.eco_id=?", (e["id"],))]
        ecolar.append({"no": e["eco_no"], "durum": e["status"], "baslik": e["title"], "efektif": e["effective_date"],
                       "olusturma": e["created_at"], "satirlar": ls})

    sorunlar = []
    p = ROOT / "analysis" / "data_issues.csv"
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8-sig")):
            sorunlar.append([r["urun"], int(r["satir"] or 0), r["oge_no"], r["parca_no"], r["sorun_tipi"],
                             r["ciddiyet"], r["detay"], r["oneri"]])

    urunler = [{"kod": r["code"], "ad": r["description"]}
               for r in conn.execute("SELECT code, description FROM item WHERE item_type='FA' ORDER BY code")]
    return {
        "olusturma": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "kaynak": "EBOM (Google Sheets CSV, 2026-12-03) → mbom import",
        "urunler": urunler, "kalemler": items, "mbom": mbom, "sbom": sbom, "rotalar": rotalar,
        "rotaAdlari": {k: v["name"] for k, v in ROUTES.items()},
        "isMerkezleri": {k: v["name"] for k, v in WORK_CENTERS.items()},
        "ecolar": ecolar, "sorunlar": sorunlar,
    }


def write(conn, out: str) -> dict:
    data = build(conn)
    js = ("// OTOMATİK ÜRETİLDİ — elle düzenlemeyin. Üretici: `erp --db <db> export-js --out mbom-veri.js`\n"
          "// EBOM → MBOM/SBOM modülünün salt okunur anlık görüntüsü (kalemler, ağaçlar, rotalar, ECO, veri sorunları).\n"
          "const MBOM_VERI = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
    Path(out).write_text(js, encoding="utf-8")
    return {"kalem": len(data["kalemler"]), "mbom": len(data["mbom"]), "rota": len(data["rotalar"]),
            "sorun": len(data["sorunlar"]), "bayt": len(js.encode())}
