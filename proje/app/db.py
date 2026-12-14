"""PostgreSQL erişimi."""
from __future__ import annotations

import json

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app import config
from app.preprocess import turkish_lower

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id                 BIGSERIAL PRIMARY KEY,
    title              TEXT NOT NULL,
    content            TEXT NOT NULL,
    title_norm         TEXT NOT NULL,
    content_norm       TEXT NOT NULL,
    category           TEXT NOT NULL,
    predicted_category TEXT,
    confidence         REAL,
    verified           BOOLEAN NOT NULL DEFAULT FALSE,
    source             TEXT NOT NULL DEFAULT 'yukleme',
    subtopic           TEXT,
    filename           TEXT,
    embedding          BYTEA,
    embedding_model    TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    search_vector      tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('turkish', title_norm), 'A') ||
        setweight(to_tsvector('turkish', content_norm), 'B')
    ) STORED
);
CREATE INDEX IF NOT EXISTS documents_search_idx ON documents USING GIN (search_vector);
CREATE INDEX IF NOT EXISTS documents_category_idx ON documents (category);

CREATE TABLE IF NOT EXISTS search_log (
    id          BIGSERIAL PRIMARY KEY,
    query       TEXT NOT NULL,
    method      TEXT NOT NULL,
    result_count INT NOT NULL,
    duration_ms REAL NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""

_pool: ConnectionPool | None = None


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            config.DATABASE_URL, min_size=1, max_size=8, kwargs={"row_factory": dict_row}, open=True
        )
        _pool.wait(timeout=15)
    return _pool


def close() -> None:
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def init_schema() -> None:
    with pool().connection() as conn:
        conn.execute(SCHEMA)


def fetch_all(sql: str, params=()) -> list[dict]:
    with pool().connection() as conn:
        return conn.execute(sql, params).fetchall()


def fetch_one(sql: str, params=()) -> dict | None:
    with pool().connection() as conn:
        return conn.execute(sql, params).fetchone()


def execute(sql: str, params=()) -> None:
    with pool().connection() as conn:
        conn.execute(sql, params)


INSERT_COLUMNS = (
    "title", "content", "title_norm", "content_norm", "category", "predicted_category",
    "confidence", "verified", "source", "subtopic", "filename", "embedding", "embedding_model",
)
_INSERT_SQL = (
    f"INSERT INTO documents ({', '.join(INSERT_COLUMNS)}) "
    f"VALUES ({', '.join(['%s'] * len(INSERT_COLUMNS))}) RETURNING id"
)


def _row(doc: dict) -> tuple:
    doc = {
        **doc,
        "title_norm": turkish_lower(doc["title"]),
        "content_norm": turkish_lower(doc["content"]),
    }
    doc.setdefault("verified", False)
    doc.setdefault("source", "yukleme")
    return tuple(doc.get(c) for c in INSERT_COLUMNS)


def insert_document(doc: dict) -> int:
    with pool().connection() as conn:
        return conn.execute(_INSERT_SQL, _row(doc)).fetchone()["id"]


def insert_many(docs: list[dict]) -> None:
    with pool().connection() as conn, conn.cursor() as cur:
        cur.executemany(_INSERT_SQL, [_row(d) for d in docs])


def log_search(query: str, method: str, count: int, duration_ms: float) -> None:
    execute(
        "INSERT INTO search_log (query, method, result_count, duration_ms) VALUES (%s, %s, %s, %s)",
        (query[:500], method, count, duration_ms),
    )


def to_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)
