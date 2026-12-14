"""Arama yöntemleri.

anahtar : PostgreSQL tam metin araması (Türkçe sözlük, GIN indeksi)
bm25    : BM25 sıralaması (Snowball kökleri)
tfidf   : TF-IDF kosinüs benzerliği
lsa     : Gizli anlam analizi (TF-IDF + SVD) - hafif anlamsal yöntem
anlamsal: Çok dilli cümle gömme modeli (multilingual-e5)
hibrit  : BM25 ve anlamsal sıralamaların Reciprocal Rank Fusion ile birleşimi
"""
from __future__ import annotations

import threading

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
from sklearn.preprocessing import normalize

from app import config, db
from app.preprocess import TurkishAnalyzer, turkish_lower

METHODS = ("anahtar", "bm25", "tfidf", "lsa", "anlamsal", "hibrit")


# ---------------------------------------------------------------- gömme modeli
class Embedder:
    """Gömme modeli ilk kullanımda yüklenir."""

    def __init__(self, name: str = config.EMBEDDING_MODEL):
        self.name = name
        self._model = None
        self._lock = threading.Lock()
        self._e5 = "e5" in name.lower()

    def _load(self):
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                try:  # önce yerel önbellek (internet yokken de çalışır)
                    self._model = SentenceTransformer(self.name, device="cpu", local_files_only=True)
                except Exception:
                    self._model = SentenceTransformer(self.name, device="cpu")
        return self._model

    def _encode(self, texts: list[str], prefix: str) -> np.ndarray:
        model = self._load()
        if self._e5:  # e5 modelleri "query:" / "passage:" ön eki ister
            texts = [f"{prefix}: {t}" for t in texts]
        return model.encode(
            texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False, convert_to_numpy=True
        ).astype(np.float32)

    def passages(self, texts: list[str]) -> np.ndarray:
        return self._encode(texts, "passage")

    def query(self, text: str) -> np.ndarray:
        return self._encode([text], "query")[0]


embedder = Embedder()


# ---------------------------------------------------------------- bellek içi indeks
class MemoryIndex:
    """Bir belge kümesi üzerinde BM25, TF-IDF, LSA ve gömme indeksleri."""

    def __init__(self, ids: list[int], texts: list[str], embeddings: np.ndarray | None,
                 k1: float = 1.5, b: float = 0.75, lsa_dim: int = 200):
        self.ids = np.asarray(ids, dtype=np.int64)
        self.embeddings = embeddings
        self.analyzer = TurkishAnalyzer("snowball", ngram_max=1, fold_ascii=True)
        self.counter = CountVectorizer(analyzer=self.analyzer)
        self.empty = True
        self.svd = None
        if not texts:
            return
        try:
            tf = self.counter.fit_transform(texts).tocsr().astype(np.float32)
        except ValueError:  # hiçbir belgede kelime yok
            return
        self.empty = False

        # BM25 ağırlık matrisi (belge x terim) önceden hesaplanır
        n_docs = tf.shape[0]
        df = np.bincount(tf.indices, minlength=tf.shape[1])
        idf = np.log(1 + (n_docs - df + 0.5) / (df + 0.5)).astype(np.float32)
        lengths = np.asarray(tf.sum(axis=1)).ravel()
        norm = k1 * (1 - b + b * lengths / max(lengths.mean(), 1e-9))
        bm25 = tf.copy()
        rows = np.repeat(np.arange(n_docs), np.diff(tf.indptr))
        bm25.data = idf[tf.indices] * tf.data * (k1 + 1) / (tf.data + norm[rows])
        self.bm25_matrix = bm25.tocsc()

        self.tfidf = TfidfTransformer(sublinear_tf=True)
        self.tfidf_matrix = self.tfidf.fit_transform(tf)

        dim = min(lsa_dim, min(self.tfidf_matrix.shape) - 1)
        if dim >= 2:
            self.svd = TruncatedSVD(n_components=dim, random_state=42)
            self.lsa_matrix = normalize(self.svd.fit_transform(self.tfidf_matrix))

    def scores(self, method: str, query: str, query_vector: np.ndarray | None = None) -> np.ndarray:
        n = len(self.ids)
        if method == "anlamsal":
            if self.embeddings is None or n == 0:
                return np.zeros(n)
            vec = query_vector if query_vector is not None else embedder.query(query)
            return self.embeddings @ vec
        if self.empty:
            return np.zeros(n)
        q = self.counter.transform([query])
        if q.nnz == 0:
            return np.zeros(n)
        if method == "bm25":
            return np.asarray(self.bm25_matrix[:, q.indices].sum(axis=1)).ravel()
        qt = self.tfidf.transform(q)
        if method == "tfidf" or (method == "lsa" and self.svd is None):
            # çok küçük derlemde LSA boyutu kurulamaz, TF-IDF kullanılır
            return np.asarray((self.tfidf_matrix @ qt.T).todense()).ravel()
        if method == "lsa":
            return self.lsa_matrix @ normalize(self.svd.transform(qt))[0]
        raise ValueError(f"Bilinmeyen yöntem: {method}")

    def rank(self, method: str, query: str, limit: int = 10,
             query_vector: np.ndarray | None = None) -> list[tuple[int, float]]:
        if method == "hibrit":
            return reciprocal_rank_fusion(
                [self.rank("bm25", query, max(100, limit)),
                 self.rank("anlamsal", query, max(100, limit), query_vector)], limit
            )
        scores = self.scores(method, query, query_vector)
        if scores.size == 0:
            return []
        k = min(limit, scores.size)
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.argsort(-scores[top], kind="stable")]
        return [(int(self.ids[i]), float(scores[i])) for i in top if scores[i] > 1e-9]


def reciprocal_rank_fusion(rankings: list[list[tuple[int, float]]], limit: int, k: int = 60):
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, (doc_id, _) in enumerate(ranking, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(fused.items(), key=lambda x: (-x[1], x[0]))[:limit]


# ---------------------------------------------------------------- PostgreSQL araması
def keyword_search(query: str, limit: int = 10, category: str | None = None,
                   conn=None) -> list[tuple[int, float]]:
    """Önce tüm kelimeler (VE) aranır; sonuç yoksa herhangi biri (VEYA)."""
    q = turkish_lower(query)
    for tsquery in (
        "websearch_to_tsquery('turkish', %(q)s)",
        "replace(plainto_tsquery('turkish', %(q)s)::text, '&', '|')::tsquery",
    ):
        sql = (
            f"""
            SELECT id, ts_rank_cd(search_vector, query) AS score
            FROM documents, (SELECT {tsquery} AS query) AS sorgu
            WHERE search_vector @@ query
              AND (%(category)s::text IS NULL OR category = %(category)s)
            ORDER BY score DESC, id
            LIMIT %(limit)s
            """
        )
        params = {"q": q, "limit": limit, "category": category}
        rows = conn.execute(sql, params).fetchall() if conn else db.fetch_all(sql, params)
        if rows:
            return [(r["id"], float(r["score"])) for r in rows]
    return []


# ---------------------------------------------------------------- arama motoru
class SearchEngine:
    """Veritabanındaki belgeleri indeksler; veri değişince indeksi yeniler."""

    def __init__(self) -> None:
        self._index: MemoryIndex | None = None
        self._signature = None
        self._categories: dict[int, str] = {}
        self._lock = threading.Lock()

    def index(self) -> MemoryIndex:
        signature = tuple(db.fetch_one(
            "SELECT count(*) AS n, max(updated_at) AS m, max(id) AS i FROM documents"
        ).values())
        with self._lock:
            if self._index is None or signature != self._signature:
                self._build()
                self._signature = signature
            return self._index

    def _build(self) -> None:
        self._embed_missing()
        rows = db.fetch_all("SELECT id, title, content, category, embedding FROM documents ORDER BY id")
        vectors = (
            np.vstack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows]) if rows else None
        )
        self._categories = {r["id"]: r["category"] for r in rows}
        self._index = MemoryIndex(
            [r["id"] for r in rows], [f"{r['title']}\n{r['content']}" for r in rows], vectors
        )

    def _embed_missing(self) -> None:
        rows = db.fetch_all(
            "SELECT id, content FROM documents WHERE embedding IS NULL OR embedding_model IS DISTINCT FROM %s",
            (embedder.name,),
        )
        if not rows:
            return
        vectors = embedder.passages([r["content"] for r in rows])
        with db.pool().connection() as conn, conn.cursor() as cur:
            cur.executemany(
                "UPDATE documents SET embedding = %s, embedding_model = %s WHERE id = %s",
                [(v.tobytes(), embedder.name, r["id"]) for r, v in zip(rows, vectors)],
            )

    def search(self, query: str, method: str = "hibrit", limit: int = 10,
               category: str | None = None) -> list[tuple[int, float]]:
        if method not in METHODS:
            raise ValueError(f"Bilinmeyen yöntem: {method}")
        if method == "anahtar":
            return keyword_search(query, limit, category)
        index = self.index()
        # Kategori süzgeci varsa önce geniş sıralama alınır, sonra süzülür
        wide = len(index.ids) if category else limit
        ranking = index.rank(method, query, max(wide, 1))
        if category:
            ranking = [(i, s) for i, s in ranking if self._categories.get(i) == category]
        return ranking[:limit]


engine = SearchEngine()

