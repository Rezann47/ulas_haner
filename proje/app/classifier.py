"""Sınıflandırma modeli: eğitim hattı kurma, tahmin ve açıklama."""
from __future__ import annotations

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from app.preprocess import TurkishAnalyzer, char_preprocess, tokenize

FEATURES = ("kelime", "karakter", "kelime+karakter")
MODELS = {
    "MultinomialNB": lambda: MultinomialNB(alpha=0.3),
    "ComplementNB": lambda: ComplementNB(alpha=0.3),
    "LogisticRegression": lambda: LogisticRegression(alpha=0.1, max_iter=2000),   # alpha = 1/C
    "LinearSVC": lambda: LinearSVC(C=1.0),
    "KNN": lambda: KNeighborsClassifier(n_neighbors=7, metric="cosine"),
    "RandomForest": lambda: RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1),
}


def build_vectorizer(stemmer: str, features: str):
    word = TfidfVectorizer(analyzer=TurkishAnalyzer(stemmer, ngram_max=2), sublinear_tf=True, min_df=2)
    char = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), preprocessor=char_preprocess, sublinear_tf=True, min_df=2
    )
    if features == "kelime":
        return word
    if features == "karakter":
        return char
    return FeatureUnion([("kelime", word), ("karakter", char)])


def build_pipeline(stemmer: str, features: str, model: str, calibrate: bool = False) -> Pipeline:
    estimator = MODELS[model]()
    if calibrate and model == "LinearSVC":  # olasılık üretebilmesi için kalibre edilir
        estimator = CalibratedClassifierCV(estimator, cv=5)
    return Pipeline([("vektor", build_vectorizer(stemmer, features)), ("model", estimator)])


def _class_weights(model) -> np.ndarray | None:
    """Her sınıf için özellik ağırlıkları (açıklama üretmek için)."""
    if isinstance(model, CalibratedClassifierCV):
        return np.mean([c.estimator.coef_ for c in model.calibrated_classifiers_], axis=0)
    if hasattr(model, "coef_"):
        return model.coef_
    if isinstance(model, ComplementNB):
        return model.feature_log_prob_ - model.feature_log_prob_.mean(axis=0)
    if isinstance(model, MultinomialNB):
        return model.feature_log_prob_ - model.feature_log_prob_.mean(axis=0)
    return None


def _top_words(vectorizer, x, weights: np.ndarray, text: str, limit: int) -> list[str]:
    """Karara en çok katkı veren kelimeler.

    Bir kelimenin katkısı, o kelimeden çıkan özelliklerin (kök veya karakter parçaları)
    belge vektöründeki değeri x sınıf ağırlığı toplamıdır; bu sayede karakter n-gram
    modellerinde de okunabilir açıklama üretilir.
    """
    if isinstance(vectorizer, FeatureUnion):
        parts, offset = [], 0
        for _, part in vectorizer.transformer_list:
            parts.append((part, offset))
            offset += len(part.vocabulary_)
    else:
        parts = [(vectorizer, 0)]
    analyzers = [(part.build_analyzer(), part.vocabulary_, offset) for part, offset in parts]
    values = x.toarray()[0]
    scored = {}
    for word in dict.fromkeys(tokenize(text)):
        columns = {offset + vocab[g] for analyze, vocab, offset in analyzers for g in analyze(word) if g in vocab}
        score = float(sum(values[c] * weights[c] for c in columns))
        if score > 0:
            scored[word] = score
    return sorted(scored, key=scored.get, reverse=True)[:limit]


def predict(pipeline: Pipeline, text: str, top_terms: int = 6) -> dict:
    """En olası kategoriler ve kararda en etkili kelimeler."""
    vectorizer, model = pipeline.named_steps["vektor"], pipeline.named_steps["model"]
    x = vectorizer.transform([text])
    proba = model.predict_proba(x)[0]
    order = np.argsort(proba)[::-1]
    classes = model.classes_
    ranking = [{"category": str(classes[i]), "score": round(float(proba[i]), 4)} for i in order[:3]]

    terms: list[str] = []
    if x.nnz == 0:  # metinde modelin tanıdığı hiçbir özellik yok
        ranking[0]["score"] = 0.0
    else:
        weights = _class_weights(model)
        if weights is not None:
            terms = _top_words(vectorizer, x, weights[order[0]], text, top_terms)
    return {
        "category": ranking[0]["category"],
        "confidence": ranking[0]["score"],
        "alternatives": ranking,
        "terms": terms,
    }
