@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"

set PY=
py -3.13 -c "pass" >nul 2>&1 && set PY=py -3.13
if not defined PY py -3.12 -c "pass" >nul 2>&1 && set PY=py -3.12
if not defined PY (
  echo Python 3.12 veya 3.13 bulunamadı. KURULUM.md dosyasına bakın.
  pause
  exit /b 1
)

if not exist .venv %PY% -m venv .venv
call .venv\Scripts\activate.bat
if not exist .env (
  copy .env.example .env >nul
  echo .env oluşturuldu. PostgreSQL şifrenizi yazıp bu dosyayı yeniden çalıştırın.
  notepad .env
)
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt || goto hata
python kur.py || goto hata
start "" http://127.0.0.1:8000
python -m uvicorn app.main:app --port 8000
goto :eof

:hata
echo Kurulum başarısız oldu. Yukarıdaki hata mesajına bakın.
pause
exit /b 1
