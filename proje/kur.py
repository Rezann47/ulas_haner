"""Tek komutla kurulum: veritabanı, veri seti, model eğitimi, ölçümler, örnek belgeler.

Kullanım:  python kur.py           (eksik adımları tamamlar)
           python kur.py --bastan  (her şeyi yeniden üretir)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent


def step(title: str, module: str) -> None:
    print(f"\n=== {title} ===", flush=True)
    subprocess.run([sys.executable, "-m", module], cwd=ROOT, check=True)


def ensure_database() -> None:
    import psycopg

    from app import config

    try:
        psycopg.connect(config.DATABASE_URL, connect_timeout=5).close()
        return
    except psycopg.OperationalError as first_error:
        parts = urlsplit(config.DATABASE_URL)
        name = parts.path.lstrip("/")
        admin_url = urlunsplit(parts._replace(path="/postgres"))
        try:
            with psycopg.connect(admin_url, autocommit=True, connect_timeout=5) as conn:
                conn.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
            print(f"'{name}' veritabanı oluşturuldu.")
        except Exception:
            sys.exit(
                f"\nPostgreSQL'e bağlanılamadı: {first_error}\n"
                "1) PostgreSQL çalışıyor mu?  2) .env içindeki DATABASE_URL doğru mu?\n"
                "Ayrıntı: KURULUM.md dosyasındaki 'Sorun giderme' bölümü."
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bastan", action="store_true")
    args = parser.parse_args()
    artifacts = ROOT / "artifacts"

    ensure_database()
    if args.bastan or not (ROOT / "data" / "train.csv").exists():
        step("Veri seti üretiliyor", "ml.generate_data")
    if args.bastan or not (artifacts / "classifier.joblib").exists():
        step("Modeller eğitiliyor ve karşılaştırılıyor", "ml.train")
    if args.bastan or not (artifacts / "search_metrics.json").exists():
        step("Arama yöntemleri ölçülüyor", "ml.evaluate_search")

    from app import db

    db.init_schema()
    count = db.fetch_one("SELECT count(*) AS n FROM documents WHERE source = 'ornek'")["n"]
    db.close()
    if args.bastan or count == 0:
        step("Örnek belgeler yükleniyor", "ml.seed")
    print("\nKurulum tamam. Başlatmak için:  python -m uvicorn app.main:app --port 8000")


if __name__ == "__main__":
    main()
