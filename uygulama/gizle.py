"""Kişisel bilgileri maskeler. Mesaj kaydedilmeden ve dil modeline gitmeden önce çalışır."""
import re

KURALLAR = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[e-posta]"),
    (re.compile(r"\bTR\s?\d{2}(?:\s?\d){22}\b", re.I), "[iban]"),
    (re.compile(r"(?<!\d)(?:\d[ -]?){15}\d(?!\d)"), "[kart no]"),
    (re.compile(r"(?<!\d)(?:\+?90[ -]?|0)?\(?5\d{2}\)?[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)"), "[telefon]"),
    (re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)"), "[kimlik no]"),
]


def gizle(metin: str) -> str:
    for desen, yerine in KURALLAR:
        metin = desen.sub(yerine, metin)
    return metin
