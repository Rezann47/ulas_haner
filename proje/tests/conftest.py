"""Testler ayrı bir veritabanında çalışır: adı 'belge_test' (TEST_DATABASE_URL ile değişir).

Gerçek gömme modeli yerine küçük bir sahte model kullanılır; testler internetsiz ve hızlıdır.
"""
import os
import zlib
from urllib.parse import urlsplit, urlunsplit

import numpy as np
import pytest

from app import config

_base = urlsplit(config.DATABASE_URL)
TEST_URL = os.getenv("TEST_DATABASE_URL") or urlunsplit(_base._replace(path="/belge_test"))


class FakeEmbedder:
    name = "sahte-model"

    def passages(self, texts):
        out = np.zeros((len(texts), 64), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in text.lower().split():
                out[row, zlib.crc32(word[:5].encode()) % 64] += 1
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)

    def query(self, text):
        return self.passages([text])[0]


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    import psycopg
    from fastapi.testclient import TestClient

    if not urlsplit(TEST_URL).path.endswith("_test"):
        pytest.fail("Güvenlik için test veritabanının adı '_test' ile bitmelidir.")
    try:
        psycopg.connect(TEST_URL, connect_timeout=3).close()
    except psycopg.OperationalError:
        admin = urlunsplit(urlsplit(TEST_URL)._replace(path="/postgres"))
        try:
            with psycopg.connect(admin, autocommit=True, connect_timeout=3) as conn:
                conn.execute("CREATE DATABASE belge_test")
        except psycopg.Error as exc:
            pytest.skip(f"PostgreSQL yok: {exc}")

    from app import db, main, search
    from ml.train import fit_final, read_csv, save_model

    patch = pytest.MonkeyPatch()
    patch.setattr(config, "DATABASE_URL", TEST_URL)
    patch.setattr(search, "embedder", FakeEmbedder())
    patch.setattr(main, "embedder", search.embedder)

    # testler gerçek model dosyasının üzerine yazmasın
    artifacts = tmp_path_factory.mktemp("artifacts")
    patch.setattr(config, "ARTIFACT_DIR", artifacts)
    patch.setattr(config, "MODEL_PATH", artifacts / "classifier.joblib")
    texts, labels = read_csv("train.csv")
    best = {"stemmer": "snowball", "features": "kelime", "model": "LogisticRegression"}
    save_model(fit_final(best, texts, labels), dict(best, train_size=len(texts)))

    db.close()
    db.init_schema()
    db.execute("TRUNCATE documents, search_log RESTART IDENTITY")
    with TestClient(main.app) as test_client:
        yield test_client
    patch.undo()
