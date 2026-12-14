# Kurulum ve Çalıştırma Kılavuzu

## Klasörde ne var?

| Yol | İçerik |
|---|---|
| `proje/` | Uygulamanın tüm kaynak kodu, veri seti, eğitilmiş model ve ölçümler |
| `sunum/Ulas_Haner_Bitirme_Sunumu.pptx` | Sunum (17 slayt, konuşmacı notlarıyla) |
| `sunum/juri_hazirlik.md` | Demo akışı ve olası jüri soruları |
| `rapor/Ulas_Haner_Bitirme_Raporu.docx` | Bitirme raporu |
| `KURULUM.md` | Bu dosya |

**Başka bilgisayara taşırken** `ulas_haner` klasörünün tamamını kopyalayın. `proje/.venv` klasörü oluşmuşsa onu **kopyalamayın** (o bilgisayara özeldir, yeniden oluşturulur). `proje/.env` içinde veritabanı şifreniz bulunur; yeni bilgisayarda yeniden yazın.

**İlk kurulumda internet gerekir:** Python paketleri ve anlamsal arama modeli (yaklaşık 500 MB) indirilir. Sonraki çalıştırmalar internetsiz de olur.

**"Derleme" hakkında:** Python ve JavaScript derlenmez; ayrı bir derleme adımı yoktur. Paketleri kurup çalıştırmak yeterlidir. Docker kullanırsanız `--build` seçeneği uygulama imajını hazırlar.

Hangi yolu seçmeli? Emin değilseniz **Yol A (Docker)**: Python ve PostgreSQL kurmanız gerekmez.

---

## Windows'ta GitHub'dan indirmek

1. [Git for Windows](https://git-scm.com/download/win) kurun.
2. PowerShell açıp şunları yazın (depo gizli olduğu için açılan pencerede GitHub hesabınızla giriş yapın):

```powershell
cd $HOME\Desktop
git clone https://github.com/Rezann47/ulas_haner.git
cd ulas_haner\proje
```

3. Ardından aşağıdaki **Yol A** (Docker: `docker compose up --build`) veya **Yol B** (`.\baslat.bat`) ile devam edin.

Sonradan yapılan güncellemeleri almak için `ulas_haner` klasöründe `git pull` yazın.
Bu yolla indirdiyseniz aşağıdaki `cd Desktop/ulas_haner/proje` adımı için zaten doğru klasördesiniz.

---

## Yol A: Docker (Windows, macOS, Linux)

1. [Docker Desktop](https://www.docker.com/products/docker-desktop/) kurup açın.
2. Terminal (Windows'ta PowerShell) açıp proje klasörüne girin:

```bash
cd Desktop/ulas_haner/proje
docker compose up --build
```

3. İlk seferde birkaç GB indirilir ve kurulum yapılır. Ekranda `Uvicorn running on http://0.0.0.0:8000` yazınca tarayıcıda **http://127.0.0.1:8000** adresini açın.

| İş | Komut |
|---|---|
| Durdurmak | `Ctrl+C`, ardından `docker compose down` |
| Tekrar başlatmak | `docker compose up` |
| Kod değiştirdikten sonra | `docker compose up --build` |
| Veritabanını sıfırlamak (yüklenen belgeler silinir) | `docker compose down -v` |

---

## Yol B: Windows (Docker olmadan)

1. **Python 3.13** kurun ([python.org](https://www.python.org/downloads/)). Kurulumda *Add python.exe to PATH* ve *py launcher* seçili olsun. Python 3.14 ve üstü bu paket sürümleriyle desteklenmez.
2. **PostgreSQL 16** kurun ([postgresql.org](https://www.postgresql.org/download/windows/)). Kurulumda belirlediğiniz `postgres` şifresini not edin.
3. `proje` klasöründeki **`baslat.bat`** dosyasına çift tıklayın.
4. İlk çalıştırmada Not Defteri'nde `.env` açılır. Şifrenizi yazıp kaydedin ve kapatın:

```
DATABASE_URL=postgresql://postgres:SIFRENIZ@127.0.0.1:5432/belge
```

Şifrede `@ : / #` gibi karakterler varsa URL biçiminde yazılmalıdır (`@` yerine `%40`, `#` yerine `%23`).

5. Kurulum bitince tarayıcı açılır. Sonraki seferlerde yine `baslat.bat` yeterlidir.

`torch` yüklenirken DLL hatası alırsanız *Microsoft Visual C++ Redistributable (x64)* kurun.

> Not: `baslat.bat` Windows üzerinde denenmedi; yalnızca paketlerin Windows için hazır sürümleri olduğu doğrulandı. Sorun çıkarsa aşağıdaki "Elle kurulum" adımlarını uygulayın.

---

## Yol C: macOS (Docker olmadan)

```bash
brew install python@3.13 postgresql@16
brew services start postgresql@16
cd ~/Desktop/ulas_haner/proje
echo "DATABASE_URL=postgresql://$(whoami)@127.0.0.1:5432/belge" > .env
./baslat.sh
```

PostgreSQL'in başka bir sürümü zaten kuruluysa (ör. `postgresql@14`) onu başlatmanız yeterlidir: `brew services start postgresql@14`.

`permission denied` hatasında: `sh baslat.sh`.

Intel işlemcili Mac'lerde bu `torch` sürümü bulunmaz; **Yol A**'yı kullanın.

---

## Yol D: Linux (Ubuntu 24.04)

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv postgresql
sudo -u postgres psql -c "CREATE USER belge WITH PASSWORD 'belge' CREATEDB;"
cd ~/Desktop/ulas_haner/proje
echo "DATABASE_URL=postgresql://belge:belge@127.0.0.1:5432/belge" > .env
sh baslat.sh
```

---

## Elle kurulum (adım adım)

```bash
cd proje
python3.13 -m venv .venv                 # Windows: py -3.13 -m venv .venv
source .venv/bin/activate                # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                     # Windows: copy .env.example .env   (sonra düzenleyin)
python kur.py                            # veritabanı + model + ölçümler + örnek belgeler
python -m uvicorn app.main:app --port 8000
```

`kur.py` yalnızca eksik adımları yapar. Adımları ayrı ayrı çalıştırmak için:

| Komut | Ne yapar? |
|---|---|
| `python -m ml.generate_data` | Eğitim ve doğrulama verisini üretir |
| `python -m ml.train` | Modelleri karşılaştırır, en iyisini kaydeder |
| `python -m ml.evaluate_search` | Arama yöntemlerinin başarı ve hızını ölçer |
| `python -m ml.seed` | Örnek belgeleri veritabanına yükler |
| `python kur.py --bastan` | Hepsini sıfırdan yapar (yüklediğiniz belgeler silinmez) |

Testler:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Testler `belge_test` adlı ayrı bir veritabanı kullanır ve yoksa oluşturur.

API belgeleri (Swagger): **http://127.0.0.1:8000/docs**

---

## Gerçek belgelerle kullanmak

1. Kurum izni alın. Sistem kişisel verileri maskeler ama her adı yakalayamaz; belgeleri ayrıca gözle kontrol edin.
2. Arayüzden yükleyip doğru kategoriyi onaylayın, sonra **Raporlar → Onaylı belgelerle yeniden eğit**.
3. Toplu eğitim için `data/train.csv` ve `data/validation.csv` dosyalarını aynı sütunlarla (`text,category,subtopic`) kendi verinizle değiştirip `python -m ml.train` çalıştırın. Bu durumda `generate_data` çalıştırmayın (üzerine yazar); `kur.py --bastan` da çalıştırmayın.
4. Gerçek başarıyı ölçmek için `data/test_el_yazimi.csv` dosyasına eğitimde kullanılmayan gerçek örnekler koyun.

Yeni kategori eklemek için `ml/sentences.py` içindeki `CATEGORY_LABELS` sözlüğüne ekleyin ve o kategori için veri sağlayın.

---

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| `PostgreSQL'e bağlanılamadı` | PostgreSQL çalışıyor mu? `.env` içindeki kullanıcı, şifre ve port doğru mu? |
| `address already in use` (8000) | Başka bir program 8000 portunda. `--port 8001` kullanın; Docker'da `docker-compose.yml` içinde `"127.0.0.1:8001:8000"` yapın. |
| Docker'da 5433 portu dolu | `docker-compose.yml` içindeki `5433` değerini değiştirin. |
| `No matching distribution found for numpy/torch` | Python sürümü uygun değil. `python --version` 3.12 veya 3.13 olmalı. `.venv` klasörünü silip yeniden deneyin. |
| `Model bulunamadı` | `python kur.py` çalıştırın. |
| Model açılırken sürüm uyarısı/hatası | `python -m ml.train` ile bu bilgisayarda yeniden eğitin. |
| Anlamsal arama ilk seferde yavaş | Model belleğe yükleniyor; birkaç saniye sonra hızlanır. |
| Model indirilemiyor | İnternet bağlantısını ve kurum güvenlik duvarını (huggingface.co) kontrol edin. |

**Güvenlik:** Uygulamada kullanıcı girişi yoktur ve yalnızca bu bilgisayardan erişilir. `--host 0.0.0.0` ile ağa açmayın.
