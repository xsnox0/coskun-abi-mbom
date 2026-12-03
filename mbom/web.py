"""Salt okunur yerel web arayüzü (yalnızca 127.0.0.1). Hiçbir sayfa veritabanına yazmaz.

Çalıştırma:  erp --db out/demo.db serve  →  http://127.0.0.1:8877
"""
from __future__ import annotations

import csv
import html
import sqlite3
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlencode

from .bom import explode, where_used, CycleError
from .mrp import run_mrp
from .sbom import shipping_list
from . import workorder

ROOT = Path(__file__).resolve().parent.parent
e = lambda x: html.escape("" if x is None else str(x))  # noqa: E731

CSS = """
*{box-sizing:border-box}body{font:14px/1.45 system-ui,Segoe UI,sans-serif;margin:0;color:#1d2330;background:#f5f6f8}
header{background:#1f3a5f;color:#fff;padding:10px 20px;display:flex;gap:18px;align-items:center;flex-wrap:wrap}
header b{font-size:16px;margin-right:10px}header a{color:#dbe6f5;text-decoration:none}header a:hover{color:#fff}
header form{margin-left:auto}header input{padding:5px 8px;border:0;border-radius:4px;width:230px}
main{padding:18px 22px;max-width:1500px}h1{font-size:20px;margin:4px 0 14px}h2{font-size:16px;margin:22px 0 8px}
table{border-collapse:collapse;background:#fff;width:100%;box-shadow:0 1px 2px #0001}
th,td{padding:5px 8px;border-bottom:1px solid #e6e8ec;text-align:left;vertical-align:top}th{background:#eef1f5;position:sticky;top:0}
tr:hover td{background:#f8fafc}a{color:#1f5fa8}.num{text-align:right;font-variant-numeric:tabular-nums}
.tag{display:inline-block;padding:1px 6px;border-radius:3px;font-size:11px;font-weight:600;background:#e3e7ee}
.FA{background:#1f3a5f;color:#fff}.SA{background:#d8e8fb}.COTS{background:#fde7c8}.STD{background:#eee}.RM{background:#d9f2df}
.DOC{background:#efe0fb}.PKG{background:#f9dede}.HATA{background:#c62828;color:#fff}.UYARI{background:#f0a500;color:#fff}.BILGI{background:#90a4ae;color:#fff}
.cards{display:flex;gap:12px;flex-wrap:wrap}.card{background:#fff;padding:12px 16px;border-radius:6px;box-shadow:0 1px 2px #0001;min-width:170px}
.card .v{font-size:24px;font-weight:600}.muted{color:#6b7380}.ctl{margin:0 0 12px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.ctl input,.ctl select{padding:4px 6px}.ctl button{padding:4px 12px}
details{margin-left:18px}details>summary{cursor:pointer;list-style:none}details>summary::before{content:'▸ ';color:#888}
details[open]>summary::before{content:'▾ '}.leaf{margin-left:18px;padding-left:14px}.row{display:inline-flex;gap:8px;align-items:center}
.step{margin:2px 0}.wo{border-left:3px solid #1f5fa8;padding:4px 10px;margin:6px 0 6px 6px;background:#fff}
.warn{background:#fff4e0;border:1px solid #f0c36d;padding:8px 12px;border-radius:5px;margin:8px 0}
"""

NAV = [("/", "Özet"), ("/tree?code=GE070101", "Ağaç: Vinç"), ("/tree?code=GE070102&qty=60", "Ağaç: Tripod"),
       ("/wo?code=GE070101000800", "İş emri"), ("/mrp?demand=GE070102%3D60", "MRP"), ("/ship?code=GE070101", "Sevkiyat"),
       ("/eco", "ECO"), ("/issues", "Veri sorunları")]


def page(title: str, body: str) -> bytes:
    nav = "".join(f'<a href="{h}">{t}</a>' for h, t in NAV)
    return (f"<!doctype html><html lang=tr><head><meta charset=utf-8><title>{e(title)} · MBOM</title>"
            f"<style>{CSS}</style></head><body><header><b>MBOM</b>{nav}"
            f'<form action="/item"><input name="code" placeholder="Kalem kodu ara (ör. SC11203100)"></form></header>'
            f"<main><h1>{e(title)}</h1>{body}</main></body></html>").encode("utf-8")


def tag(t):
    return f'<span class="tag {e(t)}">{e(t or "-")}</span>'


def ilink(code):
    return f'<a href="/item?{urlencode({"code": code})}">{e(code)}</a>'


# ------------------------------------------------------------------ sayfalar
def p_home(conn, q):
    prods = conn.execute("SELECT * FROM item WHERE item_type='FA' ORDER BY code").fetchall()
    c = dict(conn.execute("SELECT item_type, COUNT(*) FROM item GROUP BY item_type").fetchall())
    cards = "".join(f'<div class="card"><div class="muted">{e(k)}</div><div class="v">{v}</div></div>'
                    for k, v in sorted(c.items(), key=lambda x: str(x[0])))
    rows = ""
    for p in prods:
        n = len(explode(conn, p["code"]))
        rows += (f"<tr><td>{ilink(p['code'])}</td><td>{e(p['description'])}</td><td class=num>{n}</td>"
                 f'<td><a href="/tree?code={e(p["code"])}">ağaç</a> · <a href="/ship?code={e(p["code"])}">sevkiyat</a> · '
                 f'<a href="/mrp?demand={e(p["code"])}%3D1">MRP</a> · <a href="/issues?product={e(p["code"])}">sorunlar</a></td></tr>')
    issues = _issues()
    sev = Counter((i["urun"], i["ciddiyet"]) for i in issues)
    srows = "".join(f"<tr><td>{e(p)}</td><td>{tag(s)}</td><td class=num>{n}</td></tr>"
                    for (p, s), n in sorted(sev.items()))
    return page("Özet", f"""<div class=cards>{cards}</div>
    <h2>Ürünler</h2><table><tr><th>Kod</th><th>Tanım</th><th class=num>MBOM satırı</th><th></th></tr>{rows}</table>
    <h2>Veri sorunları (analysis/data_issues.csv)</h2><table><tr><th>Ürün</th><th>Ciddiyet</th><th class=num>Adet</th></tr>{srows}</table>
    <p class=muted>Salt okunur görünüm. Veritabanı: {e(conn.execute('PRAGMA database_list').fetchone()[2])}</p>""")


def p_tree(conn, q):
    code = q.get("code", "GE070101")
    qty = float(q.get("qty", 1) or 1)
    lvl = int(q["level"]) if q.get("level") else None
    bt = q.get("bom", "MBOM")
    as_of = q.get("as_of") or None
    try:
        rows = explode(conn, code, qty=qty, max_level=lvl, bom_type=bt, as_of=as_of)
    except CycleError as ex:
        return page("Ağaç", f'<div class=warn>{e(ex)}</div>')
    it = conn.execute("SELECT * FROM item WHERE code=?", (code,)).fetchone()
    ctl = f"""<form class=ctl>Kod <input name=code value="{e(code)}"> Adet <input name=qty size=5 value="{qty:g}">
    Seviye <select name=level><option value="">tümü</option>{''.join(f'<option {"selected" if lvl == i else ""}>{i}</option>' for i in range(1, 6))}</select>
    Tip <select name=bom><option {'selected' if bt == 'MBOM' else ''}>MBOM</option><option {'selected' if bt == 'SBOM' else ''}>SBOM</option></select>
    Tarih <input name=as_of type=date value="{e(as_of or '')}"><button>Göster</button>
    <a href="/tree?{urlencode({**q, 'open': '1'})}">hepsini aç</a></form>"""
    opened = "open" if q.get("open") else ""

    def line(r):
        flags = ("S" if r["serial_tracking"] == "serial" else "L" if r["serial_tracking"] == "lot" else "")
        return (f'<span class=row><span class=muted>{e(r["find_no"])}</span> {ilink(r["child"])} {tag(r["item_type"])} '
                f'{e(r["description"])} <span class=muted>rev {e(r["revision"])} · ×{r["qty_per"]:g}</span> '
                f'<b>= {r["ext_qty"]:g} {e(r["uom"])}</b> {f"<span class=tag>{flags}</span>" if flags else ""}</span>')

    out, stack = [], []
    for i, r in enumerate(rows):
        while stack and stack[-1] >= r["level"]:
            out.append("</details>")
            stack.pop()
        has_kids = i + 1 < len(rows) and rows[i + 1]["level"] > r["level"]
        if has_kids:
            out.append(f"<details {opened if r['level'] > 1 else 'open'}><summary>{line(r)}</summary>")
            stack.append(r["level"])
        else:
            out.append(f'<div class=leaf>{line(r)}</div>')
    out += ["</details>"] * len(stack)
    head = f"{e(code)} — {e(it['description']) if it else '?'}"
    return page(f"{bt} ağacı", ctl + f"<p><b>{head}</b> · {len(rows)} satır · adet {qty:g}</p>" + "".join(out))


def p_item(conn, q):
    code = (q.get("code") or "").strip().upper()
    it = conn.execute("SELECT * FROM item WHERE code=?", (code,)).fetchone()
    if not it:
        like = conn.execute("SELECT code, description FROM item WHERE code LIKE ? OR description LIKE ? LIMIT 50",
                            (f"%{code}%", f"%{code}%")).fetchall()
        return page("Arama", "<table>" + "".join(f"<tr><td>{ilink(r[0])}</td><td>{e(r[1])}</td></tr>" for r in like)
                    + "</table>" if like else f"<p>{e(code)} bulunamadı.</p>")
    attrs = "".join(f"<tr><th>{e(k)}</th><td>{e(it[k])}</td></tr>" for k in it.keys() if k not in ("id",))
    ops = conn.execute("SELECT r.route_chain, r.source, ro.* FROM routing r JOIN routing_operation ro ON ro.routing_id=r.id "
                       "WHERE r.item_id=? AND r.revision=? ORDER BY op_no", (it["id"], it["revision"])).fetchall()
    orows = "".join(f"<tr><td>{o['op_no']}</td><td>{e(o['operation'])}</td><td>{e(o['work_center'])}</td>"
                    f"<td>{e(o['route_code'])}</td><td>{e(o['setup_min'])}</td><td>{e(o['run_min'])}</td>"
                    f"<td>{'✔' if o['is_inspection'] else ''}</td><td>{'✔' if o['is_subcontract'] else ''}</td></tr>" for o in ops)
    kids = explode(conn, code, max_level=1)
    krows = "".join(f"<tr><td>{e(k['find_no'])}</td><td>{ilink(k['child'])}</td><td>{tag(k['item_type'])}</td>"
                    f"<td>{e(k['description'])}</td><td class=num>{k['qty_per']:g} {e(k['uom'])}</td></tr>" for k in kids)
    wu = where_used(conn, code)
    wrows = "".join(f"<tr><td>{r['level']}</td><td>{ilink(r['parent'])}</td><td>{e(r['parent_description'])}</td>"
                    f"<td class=num>{r['qty']:g}</td></tr>" for r in wu)
    certs = conn.execute("SELECT cert_type FROM material_cert WHERE item_id=? AND lot_serial_id IS NULL", (it["id"],)).fetchall()
    return page(f"{code} — {it['description']}", f"""
    <p>{tag(it['item_type'])} {e(it['make_buy'])} · rev {e(it['revision'])} ·
    <a href="/tree?code={e(code)}">ağaç</a> · <a href="/wo?code={e(code)}">iş emri</a>
    {' · sertifika: ' + ', '.join(e(c[0]) for c in certs) if certs else ''}</p>
    <h2>Rota {e(ops[0]['route_chain']) if ops else '(yok)'} {('· kaynak ' + e(ops[0]['source'])) if ops else ''}</h2>
    {'<table><tr><th>Op</th><th>Operasyon</th><th>İş merkezi</th><th>Rota</th><th>Setup dk</th><th>Run dk</th><th>Kalite</th><th>Alt yük.</th></tr>' + orows + '</table>' if ops else '<p class=muted>Rota yok.</p>'}
    <h2>Alt kalemler (1 seviye)</h2>{'<table><tr><th>Öğe</th><th>Kod</th><th>Tip</th><th>Tanım</th><th class=num>Miktar</th></tr>' + krows + '</table>' if kids else '<p class=muted>Yok.</p>'}
    <h2>Nerede kullanılıyor</h2>{'<table><tr><th>Seviye</th><th>Üst kalem</th><th>Tanım</th><th class=num>Miktar</th></tr>' + wrows + '</table>' if wu else '<p class=muted>Üst kalem yok.</p>'}
    <h2>Öznitelikler</h2><table>{attrs}</table>""")


def p_wo(conn, q):
    code = q.get("code", "GE070101000800")
    qty = float(q.get("qty", 1) or 1)
    wo = workorder.propose(conn, code, qty, save=False)

    def render(w):
        steps = ""
        for i, s in enumerate(w["steps"], 1):
            if s["child"]:
                steps += f'<div class=step>{i}. <b>Alt İş Emri</b></div>{render(s["child"])}'
            else:
                t = {"Kalite Kontrol": "BILGI", "Alt Yüklenici": "UYARI"}.get(s["type"], "SA")
                steps += f'<div class=step>{i}. {tag(s["type"]).replace("tag " + s["type"], "tag " + t)} {e(s["desc"])} <span class=muted>{e(s["wc"] or "")}</span></div>'
        mats = (f'<div class="step muted">Malzeme: ' + ", ".join(f"{ilink(m['code'])}×{m['qty']:g}" for m in w["materials"]) + "</div>") if w["materials"] else ""
        return (f'<details open class=wo><summary><b>{e(w["wo_no"])}</b> {ilink(w["code"])} rev {e(w["revision"])} — '
                f'{e(w["description"])} <b>×{w["qty"]:g}</b> <span class=tag>Draft</span></summary>{steps}{mats}</details>')

    ctl = f'<form class=ctl>Kod <input name=code value="{e(code)}"> Adet <input name=qty size=5 value="{qty:g}"><button>Önizle</button></form>'
    return page("İş emri taslağı (önizleme, kaydedilmez)",
                ctl + '<div class=warn>Bu sayfa yalnızca önizlemedir. İş emri oluşturulmaz, onay CLI\'da kullanıcı adıyla yapılır.</div>' + render(wo))


def p_mrp(conn, q):
    dem = q.get("demand", "GE070102=60")
    demand = [(d.split("=")[0].strip(), float(d.split("=")[1])) for d in dem.split(",") if "=" in d]
    rows = run_mrp(conn, demand, {})
    f = q.get("f", "")
    if f in ("BUY", "MAKE"):
        rows = [r for r in rows if r["action"] == f]
    t = "".join(f"<tr><td class=num>{r['llc']}</td><td>{ilink(r['code'])}</td><td>{e(r['description'])}</td><td>{tag(r['item_type'])}</td>"
                f"<td><b>{r['action']}</b></td><td class=num>{r['gross']:g}</td><td class=num>{r['stock']:g}</td>"
                f"<td class=num><b>{r['net']:g}</b></td><td>{e(r['uom'])}</td><td>{e(r['supplier'])}</td><td>{e(r['note'])}</td></tr>" for r in rows)
    ctl = (f'<form class=ctl>Talep <input name=demand size=40 value="{e(dem)}"> <select name=f><option value="">hepsi</option>'
           f'<option {"selected" if f == "BUY" else ""}>BUY</option><option {"selected" if f == "MAKE" else ""}>MAKE</option></select>'
           f'<button>Çalıştır</button> <span class=muted>ör. GE070101=2,GE070102=60 · stok yok varsayımı</span></form>')
    return page("MRP önerisi (taslak)", ctl + f"<p>{len(rows)} kalem</p><table><tr><th>LLC</th><th>Kod</th><th>Tanım</th><th>Tip</th>"
                "<th>Öneri</th><th class=num>Brüt</th><th class=num>Stok</th><th class=num>Net</th><th>Birim</th><th>Tedarikçi</th><th>Not</th></tr>" + t + "</table>")


def p_ship(conn, q):
    code = q.get("code", "GE070101")
    s = shipping_list(conn, code, q.get("serial") or None, float(q.get("qty", 1) or 1))
    t = "".join(f"<tr><td>{l['line']}</td><td>{ilink(l['code'])}</td><td>{e(l['description'])}</td><td class=num>{l['qty']:g}</td>"
                f"<td>{tag(l['type'])}</td><td>{e(l['note'])}</td></tr>" for l in s["lines"])
    lb = "".join(f"<tr><th>{e(k)}</th><td>{e(v)}</td></tr>" for k, v in s["label"].items())
    ctl = (f'<form class=ctl>Ürün <select name=code>' + "".join(f'<option {"selected" if c == code else ""}>{c}</option>' for c in ("GE070101", "GE070102"))
           + f'</select> Seri <input name=serial value="{e(q.get("serial", ""))}"> Adet <input name=qty size=4 value="{e(q.get("qty", 1))}"><button>Göster</button></form>')
    return page("Sevkiyat listesi (SBOM)", ctl + "<table><tr><th>Satır</th><th>Kod</th><th>Tanım</th><th class=num>Adet</th><th>Tip</th><th>Not</th></tr>"
                + t + "</table><h2>Etiket verisi</h2><table>" + lb + "</table>")


def p_eco(conn, q):
    rows = conn.execute("SELECT e.*, (SELECT COUNT(*) FROM eco_line l WHERE l.eco_id=e.id) n FROM eco e ORDER BY id").fetchall()
    t = "".join(f'<tr><td><a href="/eco?no={e(r["eco_no"])}">{e(r["eco_no"])}</a></td><td>{e(r["status"])}</td><td>{e(r["title"])}</td>'
                f"<td>{e(r['effective_date'])}</td><td class=num>{r['n']}</td></tr>" for r in rows)
    det = ""
    if q.get("no"):
        ls = conn.execute("SELECT i.code, i.description, l.old_revision, l.new_revision, l.change_summary, h.status FROM eco_line l "
                          "JOIN eco x ON x.id=l.eco_id JOIN item i ON i.id=l.item_id LEFT JOIN bom_header h ON h.id=l.new_header_id "
                          "WHERE x.eco_no=?", (q["no"],)).fetchall()
        det = (f"<h2>{e(q['no'])}</h2><table><tr><th>Kalem</th><th>Tanım</th><th>Eski rev</th><th>Yeni rev</th><th>Değişiklik</th><th>BOM durumu</th></tr>"
               + "".join(f"<tr><td>{ilink(l[0])}</td><td>{e(l[1])}</td><td>{e(l[2])}</td><td>{e(l[3])}</td><td>{e(l[4])}</td><td>{e(l[5])}</td></tr>" for l in ls)
               + "</table>")
    return page("ECO", "<table><tr><th>No</th><th>Durum</th><th>Başlık</th><th>Efektif</th><th class=num>Satır</th></tr>" + t + "</table>" + det
                + '<p class=muted>Geçişler (Review/Approved/Released) CLI ile kullanıcı adıyla yapılır.</p>')


def _issues():
    p = ROOT / "analysis" / "data_issues.csv"
    return list(csv.DictReader(p.open(encoding="utf-8-sig"))) if p.exists() else []


def p_issues(conn, q):
    rows = _issues()
    prod, sev, typ = q.get("product", ""), q.get("sev", ""), q.get("type", "")
    types = sorted({r["sorun_tipi"] for r in rows})
    if prod:
        rows = [r for r in rows if r["urun"] == prod]
    if sev:
        rows = [r for r in rows if r["ciddiyet"] == sev]
    elif not typ:
        rows = [r for r in rows if r["ciddiyet"] != "BILGI"]
    if typ:
        rows = [r for r in rows if r["sorun_tipi"] == typ]
    sel = lambda name, opts, cur: f'<select name={name}><option value="">hepsi</option>' + "".join(  # noqa: E731
        f'<option {"selected" if o == cur else ""}>{o}</option>' for o in opts) + "</select>"
    ctl = (f'<form class=ctl>Ürün {sel("product", ["GE070101", "GE070102"], prod)} Ciddiyet {sel("sev", ["HATA", "UYARI", "BILGI"], sev)} '
           f'Tip {sel("type", types, typ)}<button>Filtrele</button> <span class=muted>(varsayılan: BİLGİ gizli)</span></form>')
    t = "".join(f"<tr><td>{e(r['urun'])}</td><td>{e(r['satir'])}</td><td>{e(r['oge_no'])}</td><td>{ilink(r['parca_no']) if r['parca_no'] else ''}</td>"
                f"<td>{e(r['sorun_tipi'])}</td><td>{tag(r['ciddiyet'])}</td><td>{e(r['detay'])}</td><td class=muted>{e(r['oneri'])}</td></tr>" for r in rows)
    return page("Veri sorunları", ctl + f"<p>{len(rows)} kayıt</p><table><tr><th>Ürün</th><th>Satır</th><th>Öğe</th><th>Parça</th><th>Tip</th>"
                "<th>Ciddiyet</th><th>Detay</th><th>Öneri</th></tr>" + t + "</table>")


ROUTES_ = {"/": p_home, "/tree": p_tree, "/item": p_item, "/wo": p_wo, "/mrp": p_mrp, "/ship": p_ship,
           "/eco": p_eco, "/issues": p_issues}


def serve(db_path: str, port: int = 8877):
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urlparse(self.path)
            fn = ROUTES_.get(u.path)
            if fn is None:
                self.send_error(404)
                return
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            conn = sqlite3.connect(uri, uri=True)
            conn.row_factory = sqlite3.Row
            try:
                body, code = fn(conn, q), 200
            except Exception as ex:  # noqa: BLE001
                body, code = page("Hata", f"<div class=warn>{e(type(ex).__name__)}: {e(ex)}</div>"), 500
            finally:
                conn.close()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    class Srv(ThreadingHTTPServer):
        allow_reuse_address = False          # dolu porta sessizce bağlanma

        def server_bind(self):
            import socket
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):   # Windows: başka uygulamanın portunu paylaşma
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            super().server_bind()

    srv = Srv(("127.0.0.1", port), H)
    print(f"MBOM arayüzü: http://127.0.0.1:{port}  (salt okunur, {db_path})  — durdurmak için Ctrl+C")
    srv.serve_forever()
