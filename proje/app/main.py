"""FastAPI uygulaması.

Çalıştırma:  python -m uvicorn app.main:app --port 8000
API belgeleri: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import logging
import threading
import time
from contextlib import asynccontextmanager
from pathlib import PurePath

import joblib
from fastapi import FastAPI, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config, db, report
from app.anonymize import anonymize
from app.classifier import predict
from app.extract import ExtractionError, extract_text
from app.preprocess import tokenize, turkish_lower
from app.search import METHODS, embedder, engine
from ml.sentences import CATEGORY_LABELS

log = logging.getLogger("belge")


class ModelStore:
    """Diskteki sınıflandırıcıyı tutar; yeniden eğitimden sonra yeniler."""

    def __init__(self) -> None:
        self.bundle = None
        self.train_lock = threading.Lock()

    def load(self) -> None:
        if config.MODEL_PATH.exists():
            self.bundle = joblib.load(config.MODEL_PATH)

    def predict(self, text: str) -> dict:
        if self.bundle is None:
            raise HTTPException(503, "Model bulunamadı. Önce 'python kur.py' çalıştırın.")
        result = predict(self.bundle["pipeline"], text)
        result["label"] = CATEGORY_LABELS[result["category"]]
        for alt in result["alternatives"]:
            alt["label"] = CATEGORY_LABELS[alt["category"]]
        result["low_confidence"] = result["confidence"] < config.CONFIDENCE_THRESHOLD
        return result


store = ModelStore()


def _warm_up() -> None:
    """İlk arama beklemesin diye gömme modeli ve indeks arka planda hazırlanır."""
    try:
        engine.index()
        embedder.query("hazırlık")
    except Exception:
        log.exception("Anlamsal arama hazırlanamadı (ilk kurulumda internet gerekir).")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_schema()
    store.load()
    threading.Thread(target=_warm_up, daemon=True).start()
    yield
    db.close()


app = FastAPI(title="Türkçe Akıllı Belge Sınıflandırma ve Arama Sistemi", version="1.0.0", lifespan=lifespan)


def _check_category(category: str) -> None:
    if category not in CATEGORY_LABELS:
        raise HTTPException(422, "Geçersiz kategori.")


def _snippet(content: str, query: str, width: int = 220) -> str:
    low = turkish_lower(content)
    positions = [low.find(t[:5]) for t in tokenize(query)]
    positions = [p for p in positions if p >= 0]
    start = max(0, min(positions) - 60) if positions else 0
    piece = content[start:start + width]
    return ("…" if start else "") + piece + ("…" if start + width < len(content) else "")


def _hits(ranking: list[tuple[int, float]], query: str) -> list[dict]:
    if not ranking:
        return []
    rows = db.fetch_all(
        "SELECT id, title, content, category, source FROM documents WHERE id = ANY(%s)",
        ([i for i, _ in ranking],),
    )
    by_id = {r["id"]: r for r in rows}
    return [
        {"id": i, "score": round(s, 4), "title": by_id[i]["title"], "category": by_id[i]["category"],
         "label": CATEGORY_LABELS.get(by_id[i]["category"]), "source": by_id[i]["source"],
         "snippet": _snippet(by_id[i]["content"], query)}
        for i, s in ranking if i in by_id
    ]


# ---------------------------------------------------------------- genel
@app.get("/", include_in_schema=False)
def index_page():
    return FileResponse(config.STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    db.fetch_one("SELECT 1 AS ok")
    return {"status": "ok", "model_loaded": store.bundle is not None}


@app.get("/api/categories")
def categories():
    return [{"id": k, "label": v} for k, v in CATEGORY_LABELS.items()]


# ---------------------------------------------------------------- belge işlemleri
@app.post("/api/analyze")
def analyze(file: UploadFile | None = File(None), text: str | None = Form(None)):
    """Dosya veya metni okur, kişisel verileri maskeler ve kategori önerir (kaydetmez)."""
    filename = None
    if file is not None and file.filename:
        limit = config.MAX_UPLOAD_MB * 1024 * 1024
        data = file.file.read(limit + 1)
        if len(data) > limit:
            raise HTTPException(413, f"Dosya en fazla {config.MAX_UPLOAD_MB} MB olabilir.")
        filename = PurePath(file.filename).name[:200]
        try:
            text = extract_text(filename, data)
        except ExtractionError as exc:
            raise HTTPException(422, str(exc)) from exc
    text = (text or "").strip()
    if len(text) < 10:
        raise HTTPException(422, "Metin çok kısa (en az 10 karakter).")
    if len(text) > config.MAX_CHARS:
        raise HTTPException(413, "Metin çok uzun.")
    clean, masked = anonymize(text)
    title = PurePath(filename).stem if filename else clean.split("\n")[0][:80]
    title = anonymize(title.replace("_", " "))[0]
    return {"title": title, "content": clean, "filename": filename, "masked": masked,
            "prediction": store.predict(clean)}


class NewDocument(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=10, max_length=config.MAX_CHARS)
    category: str | None = None
    filename: str | None = Field(None, max_length=200)


@app.post("/api/documents", status_code=201)
def create_document(doc: NewDocument):
    content, _ = anonymize(doc.content.replace("\x00", ""))
    title, _ = anonymize(doc.title.replace("\x00", ""))
    prediction = store.predict(content)
    category = doc.category or prediction["category"]
    _check_category(category)
    filename = anonymize(PurePath(doc.filename).name)[0] if doc.filename else None
    new_id = db.insert_document({
        "title": title, "content": content, "category": category,
        "predicted_category": prediction["category"], "confidence": prediction["confidence"],
        # kullanıcı kategoriyi kendisi seçtiyse onaylanmış sayılır
        "verified": doc.category is not None, "filename": filename,
    })
    return {"id": new_id, "category": category, "prediction": prediction}


@app.get("/api/documents")
def list_documents(category: str | None = None, source: str | None = None,
                   page: int = Query(1, ge=1, le=100000), size: int = Query(20, ge=1, le=100)):
    where, params = [], []
    if category:
        _check_category(category)
        where.append("category = %s")
        params.append(category)
    if source:
        where.append("source = %s")
        params.append(source)
    clause = f"WHERE {' AND '.join(where)}" if where else ""
    total = db.fetch_one(f"SELECT count(*) AS n FROM documents {clause}", params)["n"]
    rows = db.fetch_all(
        f"""SELECT id, title, category, predicted_category, confidence, verified, source, created_at
            FROM documents {clause} ORDER BY id DESC LIMIT %s OFFSET %s""",
        (*params, size, (page - 1) * size),
    )
    for r in rows:
        r["label"] = CATEGORY_LABELS.get(r["category"])
    return {"total": total, "page": page, "size": size, "items": rows}


def _get_document(doc_id: int) -> dict:
    row = db.fetch_one(
        """SELECT id, title, content, category, predicted_category, confidence, verified, source,
                  filename, created_at FROM documents WHERE id = %s""",
        (doc_id,),
    )
    if row is None:
        raise HTTPException(404, "Belge bulunamadı.")
    row["label"] = CATEGORY_LABELS.get(row["category"])
    return row


@app.get("/api/documents/{doc_id}")
def get_document(doc_id: int):
    return _get_document(doc_id)


class CategoryUpdate(BaseModel):
    category: str


@app.patch("/api/documents/{doc_id}")
def update_category(doc_id: int, update: CategoryUpdate):
    _check_category(update.category)
    _get_document(doc_id)
    db.execute("UPDATE documents SET category = %s, verified = TRUE, updated_at = now() WHERE id = %s",
               (update.category, doc_id))
    return _get_document(doc_id)


@app.delete("/api/documents/{doc_id}", status_code=204)
def delete_document(doc_id: int):
    _get_document(doc_id)
    db.execute("DELETE FROM documents WHERE id = %s", (doc_id,))


# ---------------------------------------------------------------- arama
@app.get("/api/search")
def search(q: str = Query(..., min_length=2, max_length=300), method: str = "hibrit",
           limit: int = Query(10, ge=1, le=50), category: str | None = None):
    if method not in METHODS:
        raise HTTPException(422, f"Yöntem şunlardan biri olmalı: {', '.join(METHODS)}")
    if category:
        _check_category(category)
    q = q.replace("\x00", "")
    if method != "anahtar":
        engine.index()  # indeks hazırlığı sorgu süresine sayılmaz
    start = time.perf_counter()
    ranking = engine.search(q, method, limit, category)
    duration = (time.perf_counter() - start) * 1000
    db.log_search(q, method, len(ranking), duration)
    return {"query": q, "method": method, "duration_ms": round(duration, 2), "results": _hits(ranking, q)}


@app.get("/api/compare")
def compare(q: str = Query(..., min_length=2, max_length=300), limit: int = Query(5, ge=1, le=20)):
    """Aynı sorguyu tüm yöntemlerle çalıştırır."""
    q = q.replace("\x00", "")
    engine.index()
    out = []
    for method in METHODS:
        start = time.perf_counter()
        ranking = engine.search(q, method, limit)
        duration = (time.perf_counter() - start) * 1000
        out.append({"method": method, "duration_ms": round(duration, 2), "results": _hits(ranking, q)})
    return out


# ---------------------------------------------------------------- raporlama ve model
@app.get("/api/reports/summary")
def report_summary():
    data = report.summary()
    for c in data["categories"]:
        c["label"] = CATEGORY_LABELS.get(c["category"], c["category"])
    return data


@app.get("/api/reports/model")
def report_model():
    data = report.load_json("model_metrics.json")
    if data is None:
        raise HTTPException(404, "Model ölçümü yok. 'python -m ml.train' çalıştırın.")
    return data


@app.get("/api/reports/search")
def report_search():
    data = report.load_json("search_metrics.json")
    if data is None:
        raise HTTPException(404, "Arama ölçümü yok. 'python -m ml.evaluate_search' çalıştırın.")
    data.pop("per_query", None)
    return data


@app.get("/api/reports/documents.csv")
def report_csv():
    return Response(report.documents_csv(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=belgeler.csv"})


@app.get("/api/reports/report.pdf")
def report_pdf():
    return Response(report.pdf_report(), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=rapor.pdf"})


@app.post("/api/model/retrain")
def retrain():
    """Onaylanmış kullanıcı belgelerini eğitim verisine ekleyip seçili modeli yeniden eğitir."""
    from ml.train import TEST_FILE, evaluate_final, fit_final, read_csv, save_model

    if store.bundle is None:
        raise HTTPException(503, "Model bulunamadı.")
    if not store.train_lock.acquire(blocking=False):
        raise HTTPException(409, "Eğitim zaten sürüyor.")
    try:
        train, val, test = read_csv("train.csv"), read_csv("validation.csv"), read_csv(TEST_FILE)
        extra = db.fetch_all("SELECT content, category FROM documents WHERE verified AND source = 'yukleme'")
        texts = train[0] + val[0] + [r["content"] for r in extra]
        labels = train[1] + val[1] + [r["category"] for r in extra]
        meta = dict(store.bundle["meta"])
        pipeline = fit_final(meta, texts, labels)
        scores = evaluate_final(pipeline, test)
        meta.update(train_size=len(texts), verified_added=len(extra),
                    trained_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        save_model(pipeline, meta)
        metrics = report.load_json("model_metrics.json") or {"comparison": []}
        metrics.update(selected=meta, final_test=scores)
        (config.ARTIFACT_DIR / "model_metrics.json").write_text(
            db.to_json(metrics), encoding="utf-8")
        store.load()
        return {"verified_added": len(extra), "train_size": len(texts),
                "accuracy": scores["accuracy"], "macro_f1": scores["macro_f1"]}
    finally:
        store.train_lock.release()


app.mount("/static", StaticFiles(directory=config.STATIC_DIR), name="static")


@app.get("/grafikler/{name}")
def chart_image(name: str):
    """Yalnızca grafik görsellerini sunar (model dosyası dışarı açılmaz)."""
    charts = ("karisiklik_matrisi.png", "model_karsilastirma.png", "arama_basari.png", "arama_hiz.png")
    if name not in charts or not (config.ARTIFACT_DIR / name).exists():
        raise HTTPException(404, "Grafik bulunamadı.")
    return FileResponse(config.ARTIFACT_DIR / name)
