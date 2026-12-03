"""Kalem rotası üretimi: rota şablonlarından ya da (geçerliyse) EBOM op zincirinden."""
from __future__ import annotations

from dataclasses import dataclass

from .normalize import key
from .rules import ROUTE_TEMPLATES, ROUTES, op_info, op_consistent


@dataclass
class Op:
    op_no: int
    operation: str
    work_center: str | None
    route_code: str | None
    setup_min: float | None
    run_min: float | None
    is_inspection: bool
    is_subcontract: bool

    def as_tuple(self):
        return (self.op_no, self.operation, self.work_center, self.route_code, self.setup_min, self.run_min,
                int(self.is_inspection), int(self.is_subcontract))


def from_template(chain: list[str]) -> list[Op]:
    """Rota zinciri -> op listesi. Alt yüklenici bloğundan sonra Giriş Kontrol, en sonda Son Kontrol."""
    ops: list[Op] = []
    n = 0

    def add(*a):
        nonlocal n
        n += 10
        ops.append(Op(n, *a))

    for code in chain:
        for _, name, wc, setup, run, insp, sub in ROUTE_TEMPLATES[code]:
            add(name, wc, code, setup, run, insp, sub)
        if ROUTES[code]["subcontract"]:
            add("Giriş Kontrol", "KALITE", None, None, None, True, False)
    if chain:
        add("Son Kontrol", "KALITE", None, None, None, True, False)
    return ops


def ebom_ops_usable(ops: list[str], parent_ops: list[str] | None, chain: list[str]) -> bool:
    if not ops:
        return False
    if parent_ops is not None and parent_ops == ops:
        return False                      # kopyala-yapıştır şüphesi
    if any(op_info(o)[0] == "?" for o in ops):
        return False
    return all(op_consistent(o, chain) for o in ops)


def from_ebom(ops: list[str]) -> list[Op]:
    out, n = [], 0
    for o in ops:
        typ, wc, route = op_info(o)
        if typ == "YOK":
            continue
        n += 10
        out.append(Op(n, o, wc, route, None, None, typ == "KALITE", typ == "ALT_YUKLENICI"))
    return out


def build(chain: list[str], ebom_ops: list[str], parent_ops: list[str] | None) -> tuple[list[Op], str]:
    if ebom_ops_usable(ebom_ops, parent_ops, chain):
        return from_ebom(ebom_ops), "EBOM_OPS"
    return from_template(chain), "TEMPLATE"
