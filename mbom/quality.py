"""EBOM veri kalitesi kontrolleri. Hem analiz raporu hem import hata raporu bunu kullanır."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from .ebom import EbomRow, build_tree, walk, derive_rm
from .normalize import key, pn_prefix
from .rules import classify, op_info, op_consistent


@dataclass
class Issue:
    product: str
    line: int | None
    find_no: str
    pn: str
    issue_type: str
    severity: str      # HATA (import'u etkiler) / UYARI (mühendislik düzeltmeli) / BILGI
    detail: str
    suggestion: str


def root_multiplier(roots: list[EbomRow]) -> float | None:
    """Kök çarpanı: seviye-1 satırlarında Toplam Adet / MİKT. oranının en sık değeri (ör. Tripod = 60)."""
    ratios = Counter()
    for r in roots:
        if r.qty and r.total_qty:
            ratios[r.total_qty / r.qty] += 1
    return ratios.most_common(1)[0][0] if ratios else None


def expected_totals(roots: list[EbomRow], mult: float) -> dict[str, float | None]:
    exp: dict[str, float | None] = {}

    def rec(r: EbomRow, factor: float | None):
        e = None if (factor is None or r.qty is None) else factor * r.qty
        exp[r.find_no] = e
        for c in r.children:
            rec(c, e)
    for r in roots:
        rec(r, mult)
    return exp


def check(product: str, rows: list[EbomRow], op_master: list[str]) -> list[Issue]:
    issues: list[Issue] = []
    add = lambda r, t, s, d, sug: issues.append(  # noqa: E731
        Issue(product, r.line if r else None, r.find_no if r else "", (r.pn or r.pn_raw) if r else "", t, s, d, sug))

    roots, tree_errors = build_tree(rows)
    for r, msg in tree_errors:
        add(r, "AGAC_HATASI", "HATA", msg, "ÖĞE NO. düzeltilmeli")

    master_keys = {key(o) for o in op_master}
    by_find = {r.find_no: r for r in rows}

    # --- Toplam Adet tutarlılığı
    mult = root_multiplier(roots) or 1.0
    exp = expected_totals(roots, mult)
    for r in rows:
        e = exp.get(r.find_no)
        if e is not None and r.total_qty is not None and abs(e - r.total_qty) > 1e-9:
            add(r, "TOPLAM_ADET_TUTARSIZ", "UYARI",
                f"Toplam Adet={r.total_qty_raw}, beklenen={e:g} (MİKT. zinciri × kök çarpanı {mult:g})",
                "Toplam Adet formülü/MİKT. kontrol edilmeli; MBOM MİKT. zincirinden hesaplanır")

    # --- PN tutarlılığı (aynı PN farklı tanım/rev/yapı)
    occ: dict[str, list[EbomRow]] = defaultdict(list)
    for r in rows:
        if r.pn:
            occ[r.pn].append(r)
    for pn, rs in occ.items():
        descs = {key(x.desc) for x in rs}
        if len(descs) > 1:
            for x in rs:
                add(x, "PN_TANIM_CELISKI", "HATA",
                    f"Aynı parça no farklı tanımlarla: {sorted({x.desc for x in rs})}",
                    "Mühendislik farklı parçalara ayrı parça no vermeli")
        revs = {x.rev for x in rs}
        if len(revs) > 1:
            for x in rs:
                add(x, "PN_REV_CELISKI", "HATA", f"Aynı parça no farklı revizyonlarla: {sorted(revs)}",
                    "Tek geçerli revizyon belirlenmeli")
        structs = {tuple(sorted((c.pn or c.desc, c.qty_raw) for c in x.children)) for x in rs if x.children}
        if len(structs) > 1:
            for x in rs:
                if x.children:
                    add(x, "MONTAJ_YAPI_FARKLI", "HATA", "Aynı montaj PN'si farklı alt yapılarla tekrar ediyor",
                        "Montaj içeriği tekilleştirilmeli; importer ilk yapıyı kullanır")

    # --- satır bazlı kontroller
    for r in rows:
        parent = by_find.get(r.parent_find_no) if r.parent_find_no else None
        c = classify(r.method, r.pn_raw, r.standard, r.special_process)

        # döngü: çocuk, atalarından biriyle aynı PN
        a = parent
        while a is not None:
            if r.pn and a.pn == r.pn:
                add(r, "DONGU", "HATA", f"Parça kendi üst montajı ({a.find_no}) ile aynı PN'ye sahip",
                    "Satır MBOM'a alınmaz; mühendislik alt parçaya ayrı PN vermeli")
                break
            a = by_find.get(a.parent_find_no) if a.parent_find_no else None

        if not r.method:
            add(r, "YONTEM_BOS", "HATA", "Üretim Yöntemi boş", "Yöntem girilmeli")
        elif c.unknown_tokens:
            add(r, "YONTEM_TANIMSIZ", "UYARI",
                f"Rota matrisinde karşılığı olmayan yöntem: {c.unknown_tokens}",
                "Rota master'a yeni rota eklenmeli ya da yöntem standart değere çevrilmeli; rota boş bırakıldı")

        # ön ek
        if not r.pn:
            add(r, "PN_BOS", "UYARI" if r.standard else "HATA",
                f"Parça no boş ('{r.pn_raw}')",
                "STD- kodu türetildi (Standart sütunundan)" if r.standard else "Parça no verilmeli")
        elif pn_prefix(r.pn) is None:
            add(r, "ONEK_UYUMSUZ", "UYARI", f"'{r.pn}' GE/SC/STD-/RM- kuralına uymuyor",
                "SC- (COTS) numarası verilmeli")
        elif pn_prefix(r.pn) == "GE" and c.make_buy == "BUY":
            add(r, "ONEK_UYUMSUZ", "UYARI", "GE- (şirket içi imalat) ön ekli parça COTS olarak satın alınıyor",
                "SC- numarası verilmeli ya da yöntem düzeltilmeli")
        elif pn_prefix(r.pn) == "SC" and c.make_buy == "MAKE" and not c.cots_raw:
            add(r, "ONEK_UYUMSUZ", "UYARI", "SC- (COTS) ön ekli parça imalat yöntemiyle", "Kontrol edilmeli")

        # revizyon
        if c.make_buy == "MAKE" and not r.rev:
            add(r, "REV_BOS", "UYARI", "İmalat parçasının revizyonu boş", "Revizyon girilmeli")

        # malzeme / tedarikçi
        is_asm = bool(r.children) or (set(c.routes) & {"R04", "R05"})
        if c.make_buy == "MAKE" and not is_asm and not r.material:
            add(r, "MALZEME_BOS", "UYARI", "İmalat parçasının malzemesi boş", "Malzeme girilmeli (sertifika takibi için gerekli)")
        if c.item_type == "COTS" or c.cots_raw:
            if not r.supplier:
                add(r, "TEDARIKCI_BOS", "UYARI", "COTS parçanın tedarikçisi boş", "Onaylı tedarikçi girilmeli")
        if c.make_buy == "MAKE" and not is_asm and not set(c.routes) & {"R09", "R10", "R11", "R12", "R13"} \
                and not c.cots_raw and r.material and derive_rm(r) is None:
            add(r, "RM_TANIMSIZ", "BILGI", "Hammadde ölçüsü EBOM'da yok (Açıklamalar'dan türetilemedi)",
                "Kesim listesi/stok ölçüsü mühendislikten alınmalı; RM satırı oluşturulmadı")

        # yapı
        if set(c.routes) & {"R04", "R05"} and not r.children:
            add(r, "MONTAJ_COCUKSUZ", "UYARI", f"'{r.method}' yöntemli kalemin alt parçası yok",
                "Alt parçalar EBOM'a eklenmeli ya da yöntem düzeltilmeli")
        if c.make_buy == "BUY" and r.children:
            add(r, "SATINALMA_ALTINDA_COCUK", "UYARI",
                "Satın alınan (COTS) kalemin altında parça var",
                "COTS montaj ise alt satırlar referans; MBOM'da phantom değil, BUY olarak tutulur, alt satırlar atlanır")

        # operasyonlar
        ops = r.ops_clean
        for o in ops:
            if key(o) not in master_keys:
                add(r, "OP_ANA_LISTEDE_YOK", "UYARI", f"'{o}' Operasyonlar listesinde yok", "Ana listeye eklenmeli")
            elif op_info(o)[0] == "?":
                add(r, "OP_TIPI_BELIRSIZ", "UYARI", f"'{o}' için tip/iş merkezi eşlemesi yok", "mapping_rules güncellenmeli")
        if [o for o in r.ops if key(o) == "bos birak"]:
            add(r, "OP_BOS_BIRAK", "BILGI", "Op sütunlarında 'Boş Bırak' yer tutucusu", "Yok sayıldı")
        if ops and parent is not None and parent.ops_clean == ops and c.make_buy == "MAKE":
            add(r, "OP_KOPYA_UST", "UYARI",
                f"Op zinciri üst montaj ({parent.find_no}) ile birebir aynı ({len(ops)} op)",
                "Kopyala-yapıştır şüphesi: EBOM op'ları yok sayılıp rota şablonu kullanıldı")
        if ops and c.make_buy == "MAKE":
            bad = [o for o in ops if not op_consistent(o, c.routes)]
            if bad:
                add(r, "OP_YONTEM_CELISKI", "UYARI",
                    f"Yöntem '{r.method}' (rota {'→'.join(c.routes) or '-'}) ile çelişen op'lar: {sorted(set(bad))}",
                    "EBOM op'ları yok sayıldı, rota şablonu kullanıldı; mühendislik op zincirini düzeltmeli")
        if c.make_buy == "BUY" and ops:
            extra = [o for o in ops if key(o) not in ("giris kontrol", "mekanik montaj")]
            if extra:
                add(r, "OP_SATINALMA_KALEMDE", "UYARI", f"Satın alma kaleminde beklenmeyen op'lar: {extra}",
                    "Kontrol edilmeli")
        if c.make_buy == "MAKE" and not ops:
            add(r, "OP_BOS", "BILGI", "İmalat kaleminin op zinciri boş", "Rota şablonundan üretildi")
    return issues
