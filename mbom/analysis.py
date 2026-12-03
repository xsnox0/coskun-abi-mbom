"""Aşama 1: EBOM profili ve veri kalitesi raporu üretimi."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from .ebom import parse, read_raw, build_tree, walk, assign_codes, derive_rm
from .normalize import key, clean
from .quality import check, root_multiplier, expected_totals, Issue
from .rules import classify, op_info

PRODUCTS = {
    "GE070101": {"name": "Mobile Aircraft Maintenance Hoisting (Portatif Vinç)",
                 "ebom": "data/raw/GE070101_Sayfa1.csv", "ops": "data/raw/GE070101_Operasyonlar.csv"},
    "GE070102": {"name": "Aircraft Tripod Jack",
                 "ebom": "data/raw/GE070102_Sayfa1.csv", "ops": "data/raw/GE070102_Operasyonlar.csv"},
}


def load_op_master(path: str) -> list[str]:
    raw, _ = read_raw(path)
    return [clean(r[0]) for r in raw if r and clean(r[0])]


def pct(n, d):
    return f"{(100 * n / d):.0f}%" if d else "-"


def profile(product: str, rows, op_master) -> dict:
    roots, _ = build_tree(rows)
    assign_codes(rows, product)
    p: dict = {"product": product, "rows": len(rows)}
    lv = Counter(r.level for r in rows)
    p["max_depth"] = max(lv)
    p["per_level"] = dict(sorted(lv.items()))
    p["level1"] = [(r.find_no, r.pn, r.desc, r.qty_raw, r.method) for r in roots]

    pns = Counter(r.pn for r in rows if r.pn)
    p["unique_pn"] = len(pns)
    p["blank_pn_rows"] = sum(1 for r in rows if not r.pn)
    p["unique_codes"] = len({r.code for r in rows})
    parents_of = defaultdict(set)
    for r in rows:
        if r.pn:
            parents_of[r.pn].add(r.parent_find_no or "0")
    p["repeated_pn"] = sorted(
        [(pn, n, len(parents_of[pn]), next(r.desc for r in rows if r.pn == pn)) for pn, n in pns.items() if n > 1],
        key=lambda x: -x[1])

    # Üretim yöntemi: büyük/küçük harf normalize
    groups: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        groups[key(r.method)][r.method] += 1
    p["methods"] = sorted(((sum(c.values()), dict(c)) for c in groups.values()), key=lambda x: -x[0])

    p["rev"] = dict(Counter(r.rev_raw or "(boş)" for r in rows).most_common())
    p["rev_by_class"] = {}
    for r in rows:
        c = classify(r.method, r.pn_raw, r.standard, r.special_process)
        p["rev_by_class"].setdefault(c.make_buy or "?", Counter())[r.rev_raw or "(boş)"] += 1
    p["rev_by_class"] = {k: dict(v) for k, v in p["rev_by_class"].items()}

    cls = [classify(r.method, r.pn_raw, r.standard, r.special_process) for r in rows]
    make = [r for r, c in zip(rows, cls) if c.make_buy == "MAKE"]
    cots = [r for r, c in zip(rows, cls) if c.item_type == "COTS" or c.cots_raw]
    p["fill"] = {
        "Malzeme (tüm)": (sum(1 for r in rows if r.material), len(rows)),
        "Malzeme (imalat)": (sum(1 for r in make if r.material), len(make)),
        "Özel İşlem (tüm)": (sum(1 for r in rows if r.special_process), len(rows)),
        "Tedarikçi (tüm)": (sum(1 for r in rows if r.supplier), len(rows)),
        "Tedarikçi (COTS + COTS-RAW)": (sum(1 for r in cots if r.supplier), len(cots)),
        "Tedarikçi P/N (COTS + COTS-RAW)": (sum(1 for r in cots if r.supplier_pn), len(cots)),
        "Tedarik Süresi (tüm)": (sum(1 for r in rows if r.lead_time), len(rows)),
        "Ağırlık (tüm)": (sum(1 for r in rows if r.weight), len(rows)),
    }
    p["class_counts"] = dict(Counter(
        ("COTS-RAW açılımı" if c.cots_raw else (c.item_type or "?")) for c in cls))

    mult = root_multiplier(roots) or 1.0
    exp = expected_totals(roots, mult)
    bad = [(r.find_no, r.pn or r.desc, r.qty_raw, r.total_qty_raw, exp[r.find_no]) for r in rows
           if exp.get(r.find_no) is not None and r.total_qty is not None and abs(exp[r.find_no] - r.total_qty) > 1e-9]
    p["total_check"] = {"multiplier": mult, "ok": len(rows) - len(bad), "bad": bad}

    used = Counter(o for r in rows for o in (clean(x) for x in r.ops) if o)
    mk = {key(o) for o in op_master}
    p["ops_used"] = [(o, n, key(o) in mk, op_info(o)[0], op_info(o)[1]) for o, n in used.most_common()]
    p["ops_not_in_master"] = [o for o in used if key(o) not in mk]
    p["rows_with_ops"] = sum(1 for r in rows if r.ops_clean)
    p["make_rows_with_ops"] = sum(1 for r in make if r.ops_clean)
    p["make_rows"] = len(make)
    p["op_master_size"] = len(op_master)
    p["rm_derived"] = sorted({d.code for r in make if (d := derive_rm(r))})
    return p


def render_profile(ps: list[dict]) -> str:
    out = ["# EBOM Veri Profili", "",
           "Kaynak: `data/raw/*.csv` (Google Sheets CSV export, 2026-12-03). Üretici: `python -m mbom analyze`.", ""]
    for p in ps:
        out += [f"## {p['product']} — {PRODUCTS[p['product']]['name']}", ""]
        out += [f"- Veri satırı: **{p['rows']}**",
                f"- Maksimum seviye derinliği (ÖĞE NO.): **{p['max_depth']}** (ürünün kendisi = seviye 0 olarak EBOM'da satır değil)",
                f"- Seviye başına satır: " + ", ".join(f"L{k}={v}" for k, v in p["per_level"].items()),
                f"- Tekil Parça No: **{p['unique_pn']}** (Parça No boş/'-' olan satır: {p['blank_pn_rows']})",
                f"- Boş PN'lere STD-/TBD- kodu türetildikten sonra tekil kalem: **{p['unique_codes']}**",
                f"- Sınıf dağılımı (satır): " + ", ".join(f"{k}={v}" for k, v in sorted(p["class_counts"].items())),
                ""]
        out += ["### Seviye 1 (ana montaj / doğrudan ürün altı)", "", "| ÖĞE NO. | Parça No | Tanım | MİKT. | Yöntem |", "|---|---|---|---|---|"]
        out += [f"| {a} | {b or '-'} | {c} | {d} | {e} |" for a, b, c, d, e in p["level1"]]
        out += ["", "### Tekrar eden parça numaraları", "",
                "| Parça No | Tanım | Satır sayısı | Farklı üst montaj |", "|---|---|---|---|"]
        out += [f"| {pn} | {d} | {n} | {np_} |" for pn, n, np_, d in p["repeated_pn"]] or ["| — | | | |"]
        out += ["", "### Üretim Yöntemi (büyük/küçük harf normalize)", "",
                "| Adet | Normalize değer (görülen yazımlar) |", "|---|---|"]
        for n, variants in p["methods"]:
            out.append(f"| {n} | " + " / ".join(f"`{v or '(boş)'}`×{c}" for v, c in variants.items()) + " |")
        out += ["", "### Rev dağılımı", "",
                "Tüm satırlar: " + ", ".join(f"`{k}`={v}" for k, v in p["rev"].items()), ""]
        for k, v in p["rev_by_class"].items():
            out.append(f"- {k}: " + ", ".join(f"`{a}`={b}" for a, b in v.items()))
        out += ["", "### Doluluk oranları", "", "| Alan | Dolu | Toplam | Oran |", "|---|---|---|---|"]
        for k, (n, d) in p["fill"].items():
            out.append(f"| {k} | {n} | {d} | {pct(n, d)} |")
        tc = p["total_check"]
        out += ["", "### MİKT. × üst montaj MİKT. = Toplam Adet kontrolü", "",
                f"Kök çarpanı (seviye-1 Toplam/MİKT. modu): **{tc['multiplier']:g}**. "
                f"Tutarlı: **{tc['ok']}**, tutarsız: **{len(tc['bad'])}**.", ""]
        if tc["bad"]:
            out += ["| ÖĞE NO. | Parça | MİKT. | Toplam Adet (EBOM) | Beklenen |", "|---|---|---|---|---|"]
            out += [f"| {a} | {b} | {c} | {d} | {e:g} |" for a, b, c, d, e in tc["bad"]]
        out += ["", "### Op 1…Op 20 kullanımı", "",
                f"Op dolu satır: {p['rows_with_ops']} / {p['rows']}; imalat (MAKE) satırlarında op dolu: "
                f"{p['make_rows_with_ops']} / {p['make_rows']}. Ana liste ({p['op_master_size']} değer) ile eşleşme:", "",
                "| Operasyon | Kullanım | Ana listede | Tip | İş merkezi |", "|---|---|---|---|---|"]
        out += [f"| {o} | {n} | {'evet' if m else '**HAYIR**'} | {t} | {w or '-'} |" for o, n, m, t, w in p["ops_used"]]
        out += ["", "Ana listede olmayan değerler: " + (", ".join(f"`{o}`" for o in p["ops_not_in_master"]) or "yok")
                + ". Ana listedeki `Boş Bırak` bir operasyon değil yer tutucudur; yok sayılır.", ""]
        out += ["### Açıklamalar'dan türetilebilen hammaddeler", "",
                f"{len(p['rm_derived'])} adet: " + (", ".join(f"`{c}`" for c in p["rm_derived"]) or "yok"), ""]
    return "\n".join(out)


def write_issues(issues: list[Issue], path: Path) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["urun", "satir", "oge_no", "parca_no", "sorun_tipi", "ciddiyet", "detay", "oneri"])
        for i in issues:
            w.writerow([i.product, i.line, i.find_no, i.pn, i.issue_type, i.severity, i.detail, i.suggestion])


def run(base: Path, outdir: Path) -> dict:
    outdir.mkdir(parents=True, exist_ok=True)
    ps, all_issues = [], []
    for prod, meta in PRODUCTS.items():
        raw, _ = read_raw(str(base / meta["ebom"]))
        rows = parse(raw)
        om = load_op_master(str(base / meta["ops"]))
        ps.append(profile(prod, rows, om))
        all_issues += check(prod, parse(raw), om)
    (outdir / "ebom_profile.md").write_text(render_profile(ps), encoding="utf-8")
    write_issues(all_issues, outdir / "data_issues.csv")
    summary = {
        p["product"]: {"rows": p["rows"], "max_depth": p["max_depth"], "unique_pn": p["unique_pn"],
                       "unique_codes": p["unique_codes"], "class_counts": p["class_counts"],
                       "level1": len(p["level1"]), "rm": len(p["rm_derived"]),
                       "total_bad": len(p["total_check"]["bad"]), "mult": p["total_check"]["multiplier"]}
        for p in ps}
    summary["issues"] = {f"{a}|{b}|{c}": n for (a, b, c), n in
                         sorted(Counter((i.product, i.issue_type, i.severity) for i in all_issues).items())}
    (outdir / "stats.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary
