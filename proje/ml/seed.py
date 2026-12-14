"""Örnek belgeleri veritabanına yükler (arayüzde hemen arama yapılabilsin diye).

Kullanım:  python -m ml.seed
Daha önce yüklenmiş örnek belgeler silinip yeniden eklenir; sizin yüklediklerinize dokunulmaz.
"""
from __future__ import annotations

import re

import joblib

from app import config, db
from app.search import embedder
from ml.evaluate_search import load_corpus


def title_of(text: str) -> str:
    first = re.split(r"(?<!\d)\.\s", text)[0].strip()   # "4. sınıf" bölünmez
    return first if len(first) <= 80 else first[:77].rsplit(" ", 1)[0] + "..."


def main() -> None:
    db.init_schema()
    bundle = joblib.load(config.MODEL_PATH)
    pipeline = bundle["pipeline"]
    docs = load_corpus()
    texts = [d["text"] for d in docs]
    proba = pipeline.predict_proba(texts)
    classes = pipeline.classes_
    print(f"{len(docs)} örnek belge vektörleniyor...")
    vectors = embedder.passages(texts)

    db.execute("DELETE FROM documents WHERE source = 'ornek'")
    db.insert_many([
        {
            "title": title_of(d["text"]), "content": d["text"], "category": d["category"],
            "predicted_category": str(classes[p.argmax()]), "confidence": float(p.max()),
            "source": "ornek", "subtopic": d["subtopic"], "embedding": v.tobytes(),
            "embedding_model": embedder.name,
        }
        for d, p, v in zip(docs, proba, vectors)
    ])
    db.close()
    print("Örnek belgeler yüklendi.")


if __name__ == "__main__":
    main()
