"""Styles and rendering helpers for the Round 2 report (used by build_report.py)."""

import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, Table, TableStyle

TEAL = colors.HexColor("#0f766e")
# Characters the built-in Helvetica cannot draw.
GLYPHS = {"→": "->", "≠": "!=", "≤": "<=", "≥": ">="}

base = getSampleStyleSheet()
BODY = ParagraphStyle(
    "body",
    parent=base["BodyText"],
    fontName="Helvetica",
    fontSize=9.5,
    leading=13,
    alignment=TA_LEFT,
    spaceAfter=4,
)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.5, leading=11, spaceAfter=0)
H1 = ParagraphStyle(
    "h1",
    parent=base["Title"],
    fontName="Helvetica-Bold",
    fontSize=18,
    leading=22,
    alignment=TA_LEFT,
    spaceAfter=8,
)
H2 = ParagraphStyle(
    "h2",
    parent=base["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=12.5,
    leading=16,
    textColor=TEAL,
    spaceBefore=8,
    spaceAfter=4,
)


def inline(text: str) -> str:
    for src, dst in GLYPHS.items():
        text = text.replace(src, dst)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"`([^`]+)`", r'<font face="Courier">\1</font>', text)


def table(rows: list[list[str]], width: float) -> Table:
    data = [[Paragraph(inline(c), CELL) for c in row] for row in rows]
    cols = len(rows[0])
    widths = [width * 0.35, width * 0.65] if cols == 2 else [width / cols] * cols
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#94a3b8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return t
