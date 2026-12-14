"""Sentetik, kişisel veri içermeyen Türkçe belge veri seti üretir.

Çıktılar:
  data/train.csv       eğitim      (cümle havuzunun ilk kısmı)
  data/validation.csv  doğrulama   (eğitimde hiç görülmeyen cümleler)
Not: data/test_el_yazimi.csv elle yazılmıştır, bu betik ona dokunmaz.

Kullanım:  python -m ml.generate_data
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

from ml.sentences import (
    BOLUMLER, DERSLER, DONEMLER, HEADERS, PETITION_CLOSINGS, PETITION_FILLERS,
    PETITION_INTROS, SUBTOPICS,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SEED = 42
ASCII_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def fill(text: str, rng: random.Random) -> str:
    return text.format(
        ders=rng.choice(DERSLER), bolum=rng.choice(BOLUMLER), donem=rng.choice(DONEMLER),
        sinif=rng.randint(1, 4), sayi=rng.randint(10000, 99999),
    )


def typo(text: str, rng: random.Random, rate: float) -> str:
    """Rastgele harf silme / yer değiştirme ile yazım hatası ekler."""
    words = text.split()
    for i, w in enumerate(words):
        if len(w) > 4 and w.isalpha() and rng.random() < rate:
            j = rng.randrange(1, len(w) - 2)
            words[i] = w[:j] + w[j + 1:] if rng.random() < 0.5 else w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)


def split_pool(items: list, n_train: int, split: str) -> list:
    return items[:n_train] if split == "train" else items[n_train:]


def make_document(category: str, subtopic: str, split: str, rng: random.Random) -> str:
    pool = SUBTOPICS[category][subtopic]
    situ = split_pool(pool["situ"], 4, split)
    req = split_pool(pool["req"], 3, split)

    kind = {"bilgi_islem": "it", "idari_yazisma": "official", "teknik_dokuman": "technical"}.get(category, "petition")
    parts = [rng.choice(HEADERS[kind])]

    if kind == "petition" or (kind == "it" and rng.random() < 0.4):
        parts.append(rng.choice(PETITION_INTROS))

    max_situ = 3 if kind in ("technical", "official") else 2
    parts += rng.sample(situ, rng.randint(1, min(max_situ, len(situ))))

    # Gürültü: başka bir kategoriden konu dışı bir cümle (gerçek metinlerde de olur)
    if rng.random() < 0.18:
        other = rng.choice([c for c in SUBTOPICS if c != category])
        other_sub = rng.choice(list(SUBTOPICS[other]))
        parts.append(rng.choice(split_pool(SUBTOPICS[other][other_sub]["situ"], 4, split)))

    if kind in ("petition", "it") and rng.random() < 0.5:
        parts.append(rng.choice(PETITION_FILLERS))
    if rng.random() < 0.9:
        parts.append(rng.choice(req))
    if kind in ("petition", "it"):
        parts.append(rng.choice(PETITION_CLOSINGS))

    text = " ".join(fill(p, rng) for p in parts if p)

    r = rng.random()
    if r < 0.08:            # Türkçe karakter kullanılmadan yazılmış metin
        text = text.translate(ASCII_MAP).lower()
    elif r < 0.13:          # tamamı küçük harf
        text = text.replace("İ", "i").replace("I", "ı").lower()
    elif r < 0.25:          # yazım hataları
        text = typo(text, rng, 0.08)
    return text


def build(split: str, per_category: int, rng: random.Random) -> list[dict]:
    rows, seen = [], set()
    for category, subs in SUBTOPICS.items():
        names = list(subs)
        count = attempts = 0
        while count < per_category and attempts < per_category * 30:
            attempts += 1
            sub = names[count % len(names)]
            text = make_document(category, sub, split, rng)
            if text in seen:
                continue
            seen.add(text)
            rows.append({"text": text, "category": category, "subtopic": sub})
            count += 1
    rng.shuffle(rows)
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "category", "subtopic"])
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    rng = random.Random(SEED)
    for split, name, n in (("train", "train.csv", 180), ("validation", "validation.csv", 50)):
        rows = build(split, n, rng)
        write_csv(DATA_DIR / name, rows)
        print(f"{name}: {len(rows)} belge")


if __name__ == "__main__":
    main()
