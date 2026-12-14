"""Sınıflandırıcıları eğitir, karşılaştırır ve en iyisini kaydeder.

1. Her (kök bulucu x özellik x model) birleşimi train.csv ile eğitilir.
2. En iyi birleşim YALNIZCA validation.csv sonucuna göre seçilir.
3. Seçilen model train + validation ile yeniden eğitilir.
4. Elle yazılmış test seti (seçimde hiç kullanılmadı) ile ölçülür.

Kullanım:  python -m ml.train            (tam karşılaştırma)
           python -m ml.train --hizli    (kök bulucu olarak yalnızca snowball)
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import datetime

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

from app import config
from app.classifier import FEATURES, MODELS, build_pipeline, build_vectorizer
from app.preprocess import STEMMERS
from ml.sentences import CATEGORY_LABELS

TEST_FILE = "test_el_yazimi.csv"


def read_csv(name: str) -> tuple[list[str], list[str]]:
    with (config.DATA_DIR / name).open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r["text"] for r in rows], [r["category"] for r in rows]


def scores(y_true, y_pred) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
    }


def compare(stemmers: list[str], train, val, test) -> list[dict]:
    results = []
    combos = [(s, "kelime") for s in stemmers]
    combos += [("-", "karakter")]
    combos += [(s, "kelime+karakter") for s in stemmers]
    for stemmer, features in combos:
        vectorizer = build_vectorizer("yok" if stemmer == "-" else stemmer, features)
        start = time.perf_counter()
        x_train = vectorizer.fit_transform(train[0])
        vector_time = time.perf_counter() - start
        x_val, x_test = vectorizer.transform(val[0]), vectorizer.transform(test[0])
        for model_name, factory in MODELS.items():
            model = factory()
            start = time.perf_counter()
            model.fit(x_train, train[1])
            fit_time = vector_time + time.perf_counter() - start
            start = time.perf_counter()
            pred_val = model.predict(x_val)
            predict_ms = (time.perf_counter() - start) / len(val[0]) * 1000
            row = {
                "stemmer": stemmer, "features": features, "model": model_name,
                "validation": scores(val[1], pred_val),
                "test": scores(test[1], model.predict(x_test)),
                "fit_seconds": round(fit_time, 3), "predict_ms": round(predict_ms, 3),
            }
            results.append(row)
            print(f"{stemmer:9s} {features:16s} {model_name:19s} "
                  f"doğrulama F1={row['validation']['macro_f1']:.4f}  test F1={row['test']['macro_f1']:.4f}")
    return results


def embedding_baseline(train, val, test) -> dict | None:
    """Gömme vektörü + Lojistik Regresyon (karşılaştırma amaçlı)."""
    try:
        from app.search import embedder

        x_train, x_val, x_test = (embedder.passages(d[0]) for d in (train, val, test))
    except Exception as exc:
        print(f"Gömme modeli yüklenemedi, anlamsal sınıflandırıcı atlandı: {exc}")
        return None
    model = LogisticRegression(alpha=0.1, max_iter=2000).fit(x_train, train[1])
    return {
        "stemmer": "-", "features": "gömme (e5)", "model": "LogisticRegression",
        "validation": scores(val[1], model.predict(x_val)),
        "test": scores(test[1], model.predict(x_test)),
    }


def plot_confusion(matrix: np.ndarray, labels: list[str], path) -> None:
    fig, ax = plt.subplots(figsize=(9, 8))
    ax.imshow(matrix, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set_xlabel("Tahmin edilen")
    ax.set_ylabel("Gerçek")
    ax.set_title("Karışıklık matrisi (elle yazılmış test seti)")
    for i in range(len(labels)):
        for j in range(len(labels)):
            if matrix[i, j]:
                ax.text(j, i, matrix[i, j], ha="center", va="center",
                        color="white" if matrix[i, j] > matrix.max() / 2 else "black")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_models(results: list[dict], path) -> None:
    names = list(MODELS)
    best = {
        split: [max(r[split]["macro_f1"] for r in results if r["model"] == n and "gömme" not in r["features"])
                for n in names]
        for split in ("validation", "test")
    }
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(10, 5))
    for offset, split, label, color in ((-0.2, "validation", "Doğrulama", "#9DB4C0"),
                                        (0.2, "test", "El yazımı test", "#1F4E5F")):
        bars = ax.bar(x + offset, best[split], 0.4, label=label, color=color)
        ax.bar_label(bars, fmt="%.2f", fontsize=8)
    ax.set_xticks(x, names)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("Makro F1 (modelin en iyi ayarı)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fit_final(best: dict, texts: list[str], labels: list[str]):
    stemmer = "yok" if best["stemmer"] == "-" else best["stemmer"]
    pipeline = build_pipeline(stemmer, best["features"], best["model"], calibrate=True)
    return pipeline.fit(texts, labels)


def evaluate_final(pipeline, test) -> dict:
    pred = pipeline.predict(test[0])
    labels = list(CATEGORY_LABELS)
    p, r, f, s = precision_recall_fscore_support(test[1], pred, labels=labels, average=None, zero_division=0)
    return {
        **scores(test[1], pred),
        "per_class": [
            {"category": c, "precision": round(float(p[i]), 3), "recall": round(float(r[i]), 3),
             "f1": round(float(f[i]), 3), "support": int(s[i])}
            for i, c in enumerate(labels)
        ],
        "labels": labels,
        "confusion": confusion_matrix(test[1], pred, labels=labels).tolist(),
    }


def save_model(pipeline, meta: dict) -> None:
    config.ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = config.MODEL_PATH.with_suffix(".tmp")
    joblib.dump({"pipeline": pipeline, "meta": meta}, tmp)
    tmp.replace(config.MODEL_PATH)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hizli", action="store_true", help="yalnızca snowball kök bulucu")
    args = parser.parse_args()

    train, val, test = read_csv("train.csv"), read_csv("validation.csv"), read_csv(TEST_FILE)
    print(f"Eğitim {len(train[0])}, doğrulama {len(val[0])}, el yazımı test {len(test[0])} belge\n")

    stemmers = ["snowball"] if args.hizli else list(STEMMERS)
    results = compare(stemmers, train, val, test)

    # Seçim: doğrulama F1 -> (eşitlikte) doğrulama doğruluğu -> en hızlı tahmin
    best = max(results, key=lambda r: (r["validation"]["macro_f1"], r["validation"]["accuracy"], -r["predict_ms"]))
    print(f"\nSeçilen: {best['model']} | {best['features']} | kök: {best['stemmer']}")

    baseline = embedding_baseline(train, val, test)
    if baseline:
        results.append(baseline)

    texts, labels = train[0] + val[0], train[1] + val[1]
    pipeline = fit_final(best, texts, labels)
    final = evaluate_final(pipeline, test)
    print(f"Son model el yazımı testte: doğruluk={final['accuracy']:.4f}  makro F1={final['macro_f1']:.4f}")

    meta = {
        "stemmer": best["stemmer"], "features": best["features"], "model": best["model"],
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "train_size": len(texts), "test_size": len(test[0]), "verified_added": 0,
    }
    save_model(pipeline, meta)
    metrics = {"selected": meta, "final_test": final, "comparison": results}
    (config.ARTIFACT_DIR / "model_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    plot_confusion(np.array(final["confusion"]), [CATEGORY_LABELS[c] for c in final["labels"]],
                   config.ARTIFACT_DIR / "karisiklik_matrisi.png")
    plot_models(results, config.ARTIFACT_DIR / "model_karsilastirma.png")


if __name__ == "__main__":
    main()
