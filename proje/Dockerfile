FROM python:3.13-slim
WORKDIR /uygulama
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/model-onbellek
# Yalnızca işlemci (CPU) sürümü: çok daha küçük indirme
RUN pip install --no-cache-dir torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "python kur.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
