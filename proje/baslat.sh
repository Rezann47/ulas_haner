#!/bin/sh
# macOS / Linux: kurar (ilk seferde) ve uygulamayı başlatır.
set -e
cd "$(dirname "$0")"

PY=""
for aday in python3.13 python3.12 python3; do
  if command -v "$aday" >/dev/null 2>&1 &&
     "$aday" -c 'import sys; sys.exit(not (3,12) <= sys.version_info[:2] <= (3,13))' 2>/dev/null; then
    PY="$aday"; break
  fi
done
[ -n "$PY" ] || { echo "Python 3.12 veya 3.13 bulunamadı. KURULUM.md dosyasına bakın."; exit 1; }

[ -d .venv ] || "$PY" -m venv .venv
. .venv/bin/activate
[ -f .env ] || { cp .env.example .env; echo ".env oluşturuldu (gerekirse veritabanı şifresini düzenleyin)."; }
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt
python kur.py
echo "Tarayıcıda açın: http://127.0.0.1:8000"
exec python -m uvicorn app.main:app --port 8000
