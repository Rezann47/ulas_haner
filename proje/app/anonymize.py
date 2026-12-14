"""Kişisel verilerin maskelenmesi (KVKK uyumu için ilk savunma hattı).

Kural tabanlıdır; TC kimlik no, telefon, e-posta, IBAN, öğrenci numarası ve etiketli/unvanlı
kişi adlarını yakalar. Serbest metin içinde geçen her adı yakalayamaz; gerçek belgeler
sisteme alınmadan önce ayrıca gözle kontrol edilmelidir.
"""
from __future__ import annotations

import re

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
_PHONE = re.compile(r"(?<!\d)(?:\+90|0090|0)?[\s.-]?\(?5\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)")
_TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
_STUDENT_NO = re.compile(
    r"((?:öğrenci|okul|ogrenci)\s*(?:no|numara(?:m|sı)?)\s*[:.]?\s*)(\d{6,12})", re.IGNORECASE
)
_STUDENT_NO_AFTER = re.compile(r"(?<!\d)\d{6,12}(?=\s*(?:numaralı|nolu|no['’]lu))", re.IGNORECASE)

_NAME_WORD = r"[A-ZÇĞİÖŞÜ][a-zçğıöşüâîû]+|[A-ZÇĞİÖŞÜ]{2,}"
_NAME = rf"(?:{_NAME_WORD})(?:[ \t]+(?:{_NAME_WORD})){{1,3}}"
_LABELED_NAME = re.compile(
    rf"((?i:ad[ıi]?[ \t]*(?:ve[ \t]*)?soyad[ıi]?|ad-soyad|isim|imza)[ \t]*[:\-][ \t]*)({_NAME})"
)
_TITLED_NAME = re.compile(rf"\b((?:Prof|Doç|Dr|Öğr|Arş)\.(?:[ \t]*(?:Dr|Gör|Üyesi)\.?)*[ \t]+)({_NAME})")
_SELF_NAME = re.compile(rf"\b(Ben[ \t]+)({_NAME})")


def _valid_tckn(number: str) -> bool:
    d = [int(c) for c in number]
    tenth = (sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10
    return tenth == d[9] and sum(d[:10]) % 10 == d[10]


def anonymize(text: str) -> tuple[str, dict[str, int]]:
    """Maskelenmiş metni ve tür başına maskelenen öğe sayısını döndürür."""
    counts: dict[str, int] = {}

    def sub(pattern: re.Pattern, repl, label: str, value: str) -> str:
        def _replace(m: re.Match) -> str:
            new = repl(m)
            if new != m.group(0):
                counts[label] = counts.get(label, 0) + 1
            return new

        return pattern.sub(_replace, value)

    text = sub(_EMAIL, lambda m: "[E-POSTA]", "e-posta", text)
    text = sub(_IBAN, lambda m: "[IBAN]", "IBAN", text)
    text = sub(_PHONE, lambda m: " [TELEFON]" if m.group(0)[0] in " .-" else "[TELEFON]", "telefon", text)
    text = sub(_STUDENT_NO, lambda m: m.group(1) + "[ÖĞRENCİ NO]", "öğrenci no", text)
    text = sub(_STUDENT_NO_AFTER, lambda m: "[ÖĞRENCİ NO]", "öğrenci no", text)
    text = sub(_TCKN, lambda m: "[TC KİMLİK]" if _valid_tckn(m.group(0)) else m.group(0), "TC kimlik", text)
    for pattern in (_LABELED_NAME, _TITLED_NAME, _SELF_NAME):
        text = sub(pattern, lambda m: m.group(1) + "[AD SOYAD]", "ad soyad", text)
    return text, counts
