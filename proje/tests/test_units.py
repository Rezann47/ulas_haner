"""Veritabanı gerektirmeyen birim testleri."""
import io

import numpy as np
import pytest
from docx import Document

from app.anonymize import anonymize
from app.extract import ExtractionError, extract_text
from app.preprocess import STEMMERS, TurkishAnalyzer, tokenize, turkish_lower
from app.report import _safe_cell
from app.search import MemoryIndex, reciprocal_rank_fusion


def test_turkish_lower():
    assert turkish_lower("IŞIK İĞNE") == "ışık iğne"


def test_tokenize_drops_noise():
    tokens = tokenize("Sayın [AD SOYAD], ali@ornek.com adresi ve 12345 için Erzurum'a gidiyorum.")
    assert "erzurum" in tokens
    assert not {"soyad", "ornek", "12345", "ve", "için", "a"} & set(tokens)


@pytest.mark.parametrize("stemmer", STEMMERS)
def test_every_stemmer_runs(stemmer):
    assert TurkishAnalyzer(stemmer)("Sınavlarımdan aldığım notlar qwxz")


def test_stemming_joins_inflections():
    analyzer = TurkishAnalyzer("snowball", ngram_max=1)
    assert analyzer.words("dilekçeler") == analyzer.words("dilekçe")


def test_anonymize_masks_personal_data():
    raw = ("Adı Soyadı: Mehmet Yılmaz\nÖğrenci No: 201812345, TC 10000000146\n"
           "Tel: 0532 123 45 67 e-posta: m.yilmaz@ornek.edu.tr\n"
           "IBAN TR33 0006 1005 1978 6457 8413 26 Danışman: Prof. Dr. Ayşe Demir")
    clean, counts = anonymize(raw)
    for secret in ("Mehmet", "Yılmaz", "201812345", "10000000146", "123 45 67", "ornek.edu", "6457", "Demir"):
        assert secret not in clean
    assert counts["TC kimlik"] == 1 and counts["ad soyad"] == 2


def test_anonymize_keeps_ordinary_text():
    text = "Ben geçen hafta Veri Yapıları sınavına 2024 yılında girdim, sayı 12345678901."
    assert anonymize(text)[0] == text


def test_extract_txt_with_windows_encoding():
    assert extract_text("a.txt", "şğİ dilekçe".encode("cp1254")) == "şğİ dilekçe"


def test_extract_docx():
    buffer = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Staj başvurusu")
    doc.save(buffer)
    assert "Staj başvurusu" in extract_text("x.docx", buffer.getvalue())


@pytest.mark.parametrize("name,data", [("a.exe", b"x"), ("a.pdf", b"bozuk"), ("a.txt", b"   ")])
def test_extract_rejects_bad_files(name, data):
    with pytest.raises(ExtractionError):
        extract_text(name, data)


def test_csv_formula_injection_is_neutralised():
    assert _safe_cell("=HYPERLINK(1)").startswith("'")
    assert _safe_cell("Normal") == "Normal"


def test_bm25_and_tfidf_rank_relevant_first():
    index = MemoryIndex([1, 2, 3], ["staj sigortası başvurusu", "burs başvurusu", "yazıcı arızası"], None)
    for method in ("bm25", "tfidf"):
        assert index.rank(method, "yazıcı arızalandı")[0][0] == 3
    assert index.rank("bm25", "zzzz") == []


def test_empty_index_returns_nothing():
    index = MemoryIndex([], [], np.zeros((0, 4)))
    assert index.rank("bm25", "staj") == []


def test_rank_fusion_prefers_agreement():
    fused = reciprocal_rank_fusion([[(1, 9.0), (2, 8.0)], [(2, 0.9), (3, 0.8)]], limit=3)
    assert fused[0][0] == 2
