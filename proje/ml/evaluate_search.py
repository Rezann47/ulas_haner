"""Anahtar kelime ve anlamsal aramayı başarı ve hız açısından karşılaştırır.

Derlem : train.csv + validation.csv (her belgenin alt konusu biliniyor)
Sorgular: data/queries.json
          "anahtar"  -> belgelerdeki kelimeleri kullanan sorgular
          "anlamsal" -> aynı ihtiyacı farklı kelimelerle anlatan sorgular
İlgili belge = sorgu ile aynı alt konudaki belge.

PostgreSQL araması için geçici (TEMP) bir tablo kullanılır; uygulamanın verisine dokunulmaz.

Kullanım:  python -m ml.evaluate_search
"""
from __future__ import annotations

import csv
import json
import math
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import psycopg
from psycopg.rows import dict_row

from app import config
from app.preprocess import turkish_lower
from app.search import METHODS, MemoryIndex, embedder, keyword_search

METHOD_LABELS = {
    "anahtar": "Anahtar kelime (PostgreSQL)", "bm25": "BM25", "tfidf": "TF-IDF",
    "lsa": "LSA", "anlamsal": "Anlamsal (e5)", "hibrit": "Hibrit (BM25+e5)",
}
QUERY_TYPES = ("anahtar", "anlamsal")
SCALES = (500, 2000, 5000, 10000)


def load_corpus() -> list[dict]:
    docs = []
    for name in ("train.csv", "validation.csv"):
        with (config.DATA_DIR / name).open(encoding="utf-8") as f:
            docs += list(csv.DictReader(f))
    return docs


def temp_table(conn: psycopg.Connection, texts: list[str]) -> None:
    """public.documents tablosunu gölgeleyen, yalnızca bu oturuma ait tablo."""
    conn.execute("DROP TABLE IF EXISTS pg_temp.documents")
    conn.execute("""
        CREATE TEMP TABLE documents (
            id BIGINT PRIMARY KEY, category TEXT, content_norm TEXT,
            search_vector tsvector GENERATED ALWAYS AS (to_tsvector('turkish', content_norm)) STORED
        )""")
    with conn.cursor() as cur, cur.copy("COPY pg_temp.documents (id, category, content_norm) FROM STDIN") as copy:
        for i, text in enumerate(texts):
            copy.write_row((i, "", turkish_lower(text)))
    conn.execute("CREATE INDEX ON pg_temp.documents USING GIN (search_vector)")
    conn.execute("ANALYZE pg_temp.documents")


def metrics(ranked: list[int], relevant: set[int]) -> dict:
    hits = [1 if i in relevant else 0 for i in ranked[:10]]
    first = next((r for r, i in enumerate(ranked, 1) if i in relevant), None)
    dcg = sum(h / math.log2(r + 1) for r, h in enumerate(hits, 1))
    ideal = sum(1 / math.log2(r + 1) for r in range(1, min(10, len(relevant)) + 1))
    return {
        "p5": sum(hits[:5]) / 5,
        "p10": sum(hits) / 10,
        "mrr": 1 / first if first else 0.0,
        "ndcg10": dcg / ideal if ideal else 0.0,
    }


def run(method: str, index: MemoryIndex, conn, query: str) -> list[int]:
    if method == "anahtar":
        return [i for i, _ in keyword_search(query, 10, conn=conn)]
    return [i for i, _ in index.rank(method, query, 10)]


def latency(index, conn, queries: list[dict], repeats: int = 3) -> dict:
    """Sorgu başına süre (ms). Anlamsal yöntemlerde sorgunun vektörlenmesi de dahildir."""
    out = {}
    for method in METHODS:
        times = []
        for _ in range(repeats):
            for q in queries:
                start = time.perf_counter()
                run(method, index, conn, q["query"])
                times.append((time.perf_counter() - start) * 1000)
        out[method] = {"median_ms": round(float(np.median(times)), 2),
                       "p95_ms": round(float(np.percentile(times, 95)), 2)}
    return out


def plot_quality(quality: dict, path) -> None:
    x = np.arange(len(METHODS))
    fig, ax = plt.subplots(figsize=(10, 5))
    for offset, qtype, label, color in ((-0.2, "anahtar", "Kelimesi geçen sorgular", "#9DB4C0"),
                                        (0.2, "anlamsal", "Farklı kelimeli sorgular", "#C8553D")):
        bars = ax.bar(x + offset, [quality[m][qtype]["ndcg10"] for m in METHODS], 0.4, label=label, color=color)
        ax.bar_label(bars, fmt="%.2f", fontsize=8)
    ax.set_xticks(x, [METHOD_LABELS[m].replace(" (", "\n(") for m in METHODS])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("nDCG@10")
    ax.legend(frameon=False, ncols=2, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def plot_scaling(scaling: list[dict], path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    sizes = [s["size"] for s in scaling]
    colors = ("#1F4E5F", "#3C7A89", "#9DB4C0", "#8A6FB0", "#C8553D", "#E0A458")
    for method, color in zip(METHODS, colors):
        ax.plot(sizes, [s["latency"][method]["median_ms"] for s in scaling], marker="o",
                label=METHOD_LABELS[method], color=color)
    ax.set_xlabel("Belge sayısı")
    ax.set_ylabel("Ortanca sorgu süresi (ms)")
    ax.set_yscale("log")
    ax.legend(frameon=False, ncols=2, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main() -> None:
    docs = load_corpus()
    texts = [d["text"] for d in docs]
    queries = json.loads((config.DATA_DIR / "queries.json").read_text(encoding="utf-8"))
    relevant = {}
    for i, d in enumerate(docs):
        relevant.setdefault(d["subtopic"], set()).add(i)

    print(f"Derlem {len(docs)} belge, {len(queries)} sorgu. Belgeler vektörleniyor...")
    start = time.perf_counter()
    vectors = embedder.passages(texts)
    embed_seconds = time.perf_counter() - start
    start = time.perf_counter()
    index = MemoryIndex(list(range(len(docs))), texts, vectors)
    index_seconds = time.perf_counter() - start

    with psycopg.connect(config.DATABASE_URL, row_factory=dict_row, autocommit=True) as conn:
        temp_table(conn, texts)
        per_query = []
        for q in queries:
            for method in METHODS:
                m = metrics(run(method, index, conn, q["query"]), relevant[q["subtopic"]])
                per_query.append({**q, "method": method, **m})

        quality = {}
        for method in METHODS:
            quality[method] = {}
            for qtype in (*QUERY_TYPES, "tumu"):
                rows = [r for r in per_query if r["method"] == method and qtype in (r["type"], "tumu")]
                quality[method][qtype] = {k: round(float(np.mean([r[k] for r in rows])), 3)
                                          for k in ("p5", "p10", "mrr", "ndcg10")}

        base_latency = latency(index, conn, queries)
        print("\nÖlçek testi...")
        scaling = []
        for size in SCALES:
            reps = np.resize(np.arange(len(docs)), size)  # derlem çoğaltılır
            scaled = [texts[i] for i in reps]
            temp_table(conn, scaled)
            idx = MemoryIndex(list(range(size)), scaled, vectors[reps])
            scaling.append({"size": size, "latency": latency(idx, conn, queries[::3], repeats=2)})
            print(f"  {size} belge tamam")

    result = {
        "corpus_size": len(docs), "query_count": len(queries), "embedding_model": embedder.name,
        "embedding_seconds": round(embed_seconds, 1), "index_seconds": round(index_seconds, 2),
        "quality": quality, "latency": base_latency, "scaling": scaling, "labels": METHOD_LABELS,
        "per_query": per_query,
    }
    config.ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    (config.ARTIFACT_DIR / "search_metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    plot_quality(quality, config.ARTIFACT_DIR / "arama_basari.png")
    plot_scaling(scaling, config.ARTIFACT_DIR / "arama_hiz.png")

    print(f"\n{'Yöntem':30s} {'nDCG@10 kelime':>15s} {'nDCG@10 anlam':>15s} {'P@10':>6s} {'MRR':>6s} {'ms':>8s}")
    for m in METHODS:
        print(f"{METHOD_LABELS[m]:30s} {quality[m]['anahtar']['ndcg10']:15.3f} {quality[m]['anlamsal']['ndcg10']:15.3f} "
              f"{quality[m]['tumu']['p10']:6.3f} {quality[m]['tumu']['mrr']:6.3f} {base_latency[m]['median_ms']:8.2f}")


if __name__ == "__main__":
    main()
