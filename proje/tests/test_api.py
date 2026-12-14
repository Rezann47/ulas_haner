"""Uçtan uca API testleri (PostgreSQL gerekir). Testler sırayla birbirinin verisini kullanır."""
TEXT = ("Adı Soyadı: Mehmet Yılmaz. Yaz stajım için SGK sigorta girişimin yapılmasını ve "
        "staj sigortası belgemin verilmesini arz ederim.")


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "model_loaded": True}


def test_analyze_masks_and_suggests(client):
    data = client.post("/api/analyze", data={"text": TEXT}).json()
    assert "Mehmet" not in data["content"]
    assert data["prediction"]["category"] == "staj"
    assert data["prediction"]["terms"]


def test_analyze_file_upload(client):
    res = client.post("/api/analyze", files={"file": ("staj_formu.txt", TEXT.encode())})
    assert res.status_code == 200 and res.json()["title"] == "staj formu"


def test_analyze_rejects_bad_input(client):
    assert client.post("/api/analyze", data={"text": "kısa"}).status_code == 422
    assert client.post("/api/analyze", files={"file": ("a.exe", b"MZ" * 50)}).status_code == 422


def test_create_list_update(client):
    created = client.post("/api/documents", json={"title": "Staj sigortası", "content": TEXT}).json()
    doc = client.get(f"/api/documents/{created['id']}").json()
    assert doc["category"] == "staj" and doc["verified"] is False and "Mehmet" not in doc["content"]

    client.post("/api/documents", json={"title": "Yazıcı", "content": "Sekreterlikteki yazıcı bozuldu, teknisyen istiyoruz."})
    assert client.get("/api/documents").json()["total"] == 2

    updated = client.patch(f"/api/documents/{created['id']}", json={"category": "staj"}).json()
    assert updated["verified"] is True
    assert client.patch(f"/api/documents/{created['id']}", json={"category": "yok"}).status_code == 422


def test_every_search_method(client):
    for method in ("anahtar", "bm25", "tfidf", "lsa", "anlamsal", "hibrit"):
        data = client.get("/api/search", params={"q": "staj sigortası", "method": method}).json()
        assert data["results"][0]["title"] == "Staj sigortası", method


def test_search_filters_and_errors(client):
    data = client.get("/api/search", params={"q": "staj sigortası", "category": "bilgi_islem"}).json()
    assert all(r["category"] == "bilgi_islem" for r in data["results"])
    assert client.get("/api/search", params={"q": "staj", "method": "x"}).status_code == 422
    assert client.get("/api/search", params={"q": "'; DROP TABLE documents; --", "method": "anahtar"}).status_code == 200
    assert client.get("/api/documents").json()["total"] == 2


def test_compare(client):
    assert len(client.get("/api/compare", params={"q": "yazıcı"}).json()) == 6


def test_reports(client):
    assert client.get("/api/reports/summary").json()["total"] == 2
    assert client.get("/api/reports/documents.csv").content.startswith(b"\xef\xbb\xbf")
    assert client.get("/api/reports/report.pdf").content.startswith(b"%PDF")
    assert client.get("/grafikler/classifier.joblib").status_code == 404


def test_retrain_uses_verified_documents(client):
    data = client.post("/api/model/retrain").json()
    assert data["verified_added"] == 1


def test_delete(client):
    first = client.get("/api/documents").json()["items"][0]["id"]
    assert client.delete(f"/api/documents/{first}").status_code == 204
    assert client.get(f"/api/documents/{first}").status_code == 404
    results = client.get("/api/search", params={"q": "yazıcı", "method": "bm25"}).json()["results"]
    assert first not in [r["id"] for r in results]


def test_index_page(client):
    assert "Akıllı Belge" in client.get("/").text
