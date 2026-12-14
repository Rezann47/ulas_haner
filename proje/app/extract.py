"""Yüklenen dosyalardan (TXT, PDF, DOCX) düz metin çıkarma."""
from __future__ import annotations

import io
import zipfile
from pathlib import PurePath

SUPPORTED = (".txt", ".pdf", ".docx")


class ExtractionError(ValueError):
    pass


def extract_text(filename: str, data: bytes) -> str:
    suffix = PurePath(filename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ExtractionError("Yalnızca TXT, PDF ve DOCX dosyaları desteklenir.")
    try:
        if suffix == ".txt":
            text = _decode(data)
        elif suffix == ".pdf":
            text = _pdf(data)
        else:
            text = _docx(data)
    except ExtractionError:
        raise
    except Exception as exc:  # bozuk dosya
        raise ExtractionError("Dosya okunamadı; bozuk veya şifreli olabilir.") from exc

    text = text.replace("\x00", "").strip()
    if not text:
        raise ExtractionError("Dosyada metin bulunamadı (taranmış görüntü PDF'ler desteklenmez).")
    return text


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1254", "iso-8859-9"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages[:200])


def _docx(data: bytes) -> str:
    from docx import Document

    # Küçük boyutlu ama açılınca çok büyüyen arşivlere karşı koruma
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        if sum(i.file_size for i in zf.infolist()) > 100 * 1024 * 1024:
            raise ExtractionError("DOCX içeriği çok büyük.")
    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        parts += [" ".join(cell.text for cell in row.cells) for row in table.rows]
    return "\n".join(parts)
