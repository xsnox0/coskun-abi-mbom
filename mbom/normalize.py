"""Metin normalizasyonu: trim, boşluk, Türkçe karakter katlama, revizyon, ön ek."""
from __future__ import annotations

import re
import unicodedata

_TR_FOLD = str.maketrans({
    "ı": "i", "İ": "i", "I": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
    "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
})


def clean(s: str | None) -> str:
    """Trim + iç boşlukları (satır sonları dahil) tek boşluğa indir."""
    if s is None:
        return ""
    return re.sub(r"\s+", " ", str(s)).strip()


def key(s: str | None) -> str:
    """Karşılaştırma anahtarı: Türkçe karakterleri ASCII'ye katla, küçük harf.

    "KAYNAKLI MONTAJ", "Kaynaklı Montaj" ve "KAYNAKLİ MONTAJ" aynı anahtarı verir.
    Verideki İngilizce klavyeyle yazılmış "ÇELIK" ile "Çelik" de eşleşir.
    """
    s = clean(s).translate(_TR_FOLD)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower()


def tr_upper(s: str) -> str:
    """Türkçe kurallarıyla büyük harf (i->İ, ı->I)."""
    return clean(s).replace("i", "İ").replace("ı", "I").upper()


def slug(s: str) -> str:
    """Kod üretimi için ASCII, büyük harf, '-' ayraçlı."""
    k = key(s).upper()
    k = re.sub(r"[^A-Z0-9.]+", "-", k)
    return k.strip("-")


def normalize_rev(rev: str | None) -> str:
    """EBOM revizyonu: '+' -> 'A' (doküman kuralı), harfler büyük, boş -> ''."""
    r = clean(rev).upper()
    if r == "+":
        return "A"
    return r


def is_blank_pn(pn: str | None) -> bool:
    return clean(pn) in ("", "-", "—")


PREFIX_RULES = {
    "GE": "Şirket içi imalat",
    "SC": "COTS",
    "STD-": "Standart parça",
    "RM-": "Hammadde",
}


def pn_prefix(pn: str) -> str | None:
    pn = clean(pn).upper()
    if pn.startswith("STD-"):
        return "STD-"
    if pn.startswith("RM-"):
        return "RM-"
    if re.fullmatch(r"GE\d{12}", pn):
        return "GE"
    if re.fullmatch(r"SC\d{8}", pn):
        return "SC"
    return None


def to_num(s: str | None) -> float | None:
    s = clean(s).replace(",", ".")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None
