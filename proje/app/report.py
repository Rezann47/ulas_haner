"""Raporlama: özet istatistikler, CSV ve PDF dışa aktarma."""
from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import config, db
from ml.sentences import CATEGORY_LABELS

# Türkçe karakterleri içeren yazı tipi (matplotlib ile birlikte gelir)
_FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"


def load_json(name: str) -> dict | None:
    path = config.ARTIFACT_DIR / name
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def summary() -> dict:
    totals = db.fetch_one("""
        SELECT count(*) AS total,
               count(*) FILTER (WHERE source = 'yukleme') AS uploaded,
               count(*) FILTER (WHERE verified) AS verified,
               count(*) FILTER (WHERE verified AND category = predicted_category) AS accepted,
               count(*) FILTER (WHERE source = 'yukleme' AND confidence < %s) AS low_confidence
        FROM documents""", (config.CONFIDENCE_THRESHOLD,))
    categories = db.fetch_all("""
        SELECT category, count(*) AS n, round(avg(confidence)::numeric, 3)::float AS avg_confidence
        FROM documents GROUP BY category ORDER BY n DESC, category""")
    searches = db.fetch_all("""
        SELECT method, count(*) AS n, round(avg(duration_ms)::numeric, 2)::float AS avg_ms,
               count(*) FILTER (WHERE result_count = 0) AS empty
        FROM search_log GROUP BY method ORDER BY method""")
    return {**totals, "categories": categories, "searches": searches}


def _safe_cell(value) -> str:
    """Excel'de formül olarak çalışabilecek hücreleri etkisizleştirir."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def documents_csv() -> bytes:
    rows = db.fetch_all("""
        SELECT id, title, category, predicted_category, confidence, verified, source, created_at
        FROM documents ORDER BY id""")
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    writer.writerow(["No", "Başlık", "Kategori", "Önerilen kategori", "Güven", "Onaylı", "Kaynak", "Tarih"])
    for r in rows:
        writer.writerow([
            r["id"], _safe_cell(r["title"]), CATEGORY_LABELS.get(r["category"], r["category"]),
            CATEGORY_LABELS.get(r["predicted_category"], ""),
            f"{r['confidence']:.3f}".replace(".", ",") if r["confidence"] is not None else "",
            "Evet" if r["verified"] else "Hayır", r["source"], r["created_at"].strftime("%d.%m.%Y %H:%M"),
        ])
    return out.getvalue().encode("utf-8-sig")  # Excel Türkçe karakterleri doğru açsın


def _fonts() -> None:
    if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("DejaVu", str(_FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(_FONT_DIR / "DejaVuSans-Bold.ttf")))
        pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")


def pdf_report() -> bytes:
    _fonts()
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        if hasattr(style, "fontName"):
            style.fontName = "DejaVu-Bold" if style.name.startswith(("Title", "Heading")) else "DejaVu"

    def table(data, widths):
        t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
        t.setStyle(TableStyle([
            ("FONT", (0, 0), (-1, -1), "DejaVu", 8.5),
            ("FONT", (0, 0), (-1, 0), "DejaVu-Bold", 8.5),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E5F")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D3D8")),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ]))
        return t

    data = summary()
    story = [
        Paragraph("Belge Sınıflandırma ve Arama Sistemi Raporu", styles["Title"]),
        Paragraph(f"Oluşturma tarihi: {datetime.now():%d.%m.%Y %H:%M}", styles["Normal"]),
        Spacer(1, 0.5 * cm),
        Paragraph("Genel durum", styles["Heading2"]),
        table([["Ölçü", "Değer"], ["Toplam belge", data["total"]], ["Kullanıcı yüklemesi", data["uploaded"]],
               ["Onaylanan belge", data["verified"]], ["Onayda öneri kabul edilen", data["accepted"]],
               ["Düşük güvenli yükleme", data["low_confidence"]]], [9, 3]),
        Spacer(1, 0.4 * cm),
        Paragraph("Kategori dağılımı", styles["Heading2"]),
        table([["Kategori", "Belge", "Ortalama güven"]] + [
            [CATEGORY_LABELS.get(c["category"], c["category"]), c["n"],
             "-" if c["avg_confidence"] is None else f"{c['avg_confidence']:.2f}"] for c in data["categories"]
        ], [8, 3, 4]),
    ]

    model = load_json("model_metrics.json")
    if model:
        final, sel = model["final_test"], model["selected"]
        story += [
            Spacer(1, 0.4 * cm), Paragraph("Sınıflandırma başarımı", styles["Heading2"]),
            Paragraph(escape(
                f"Model: {sel['model']} | özellik: {sel['features']} | kök bulucu: {sel['stemmer']}. "
                f"Elle yazılmış test setinde doğruluk {final['accuracy']:.3f}, makro F1 {final['macro_f1']:.3f}."
            ), styles["Normal"]),
            Spacer(1, 0.2 * cm),
            table([["Kategori", "Kesinlik", "Duyarlılık", "F1", "Örnek"]] + [
                [CATEGORY_LABELS[p["category"]], f"{p['precision']:.2f}", f"{p['recall']:.2f}",
                 f"{p['f1']:.2f}", p["support"]] for p in final["per_class"]
            ], [6.5, 2.3, 2.3, 2, 1.7]),
        ]

    search = load_json("search_metrics.json")
    if search:
        story += [
            Spacer(1, 0.4 * cm), Paragraph("Arama yöntemlerinin karşılaştırması", styles["Heading2"]),
            table([["Yöntem", "nDCG@10 (kelime)", "nDCG@10 (anlam)", "P@10", "Süre (ms)"]] + [
                [search["labels"][m], f"{q['anahtar']['ndcg10']:.3f}", f"{q['anlamsal']['ndcg10']:.3f}",
                 f"{q['tumu']['p10']:.3f}", f"{search['latency'][m]['median_ms']:.2f}"]
                for m, q in search["quality"].items()
            ], [6, 3, 3, 1.8, 2.2]),
        ]
        chart = config.ARTIFACT_DIR / "arama_basari.png"
        if chart.exists():
            story += [Spacer(1, 0.3 * cm), Image(str(chart), width=16 * cm, height=8 * cm)]

    buffer = io.BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, title="Belge Sistemi Raporu").build(story)
    return buffer.getvalue()
