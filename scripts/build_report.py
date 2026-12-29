"""Build docs/BriefReady_Round2_Report.pdf from docs/SUBMISSION.md.

    pip install reportlab
    python scripts/build_report.py

Renders the small Markdown subset SUBMISSION.md uses (headings, pipe tables, bullet and
numbered lists, paragraphs, **bold**, `code`, [links](...)), with the workspace screenshot
under the title. Keeping the generator here stops the PDF drifting from the Markdown.
"""

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    CondPageBreak,
    Image,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "SUBMISSION.md"
TARGET = ROOT / "docs" / "BriefReady_Round2_Report.pdf"
SCREENSHOT = ROOT / "docs" / "images" / "workspace.jpg"
FOOTER = "BriefReady - Team Gryffindors - HackTheFuture Round 2"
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


def blocks(lines: list[str]) -> list[tuple[str, list[str]]]:
    """Group Markdown lines into (kind, lines) blocks; wrapped lines join their item."""
    out: list[tuple[str, list[str]]] = []
    for line in lines:
        s = line.rstrip()
        kind = (
            "blank"
            if not s
            else "h1"
            if s.startswith("# ")
            else "h2"
            if s.startswith("## ")
            else "table"
            if s.startswith("|")
            else "bullet"
            if s.startswith("- ")
            else "number"
            if re.match(r"\d+\. ", s)
            else "cont"
            if s.startswith("  ") and out and out[-1][0] in ("bullet", "number")
            else "para"
        )
        if kind == "cont":
            out[-1][1][-1] += " " + s.strip()
        elif out and kind == out[-1][0] and kind in ("table", "para", "bullet", "number"):
            out[-1][1].append(s)
        else:
            out.append((kind, [s]))
    return out


def story(width: float) -> list[object]:
    flow: list[object] = []
    for kind, lines in blocks(SOURCE.read_text(encoding="utf-8").splitlines()):
        if kind == "h1":
            flow.append(Paragraph(inline(lines[0][2:]), H1))
            if SCREENSHOT.exists():
                img = Image(str(SCREENSHOT))
                img.drawWidth, img.drawHeight = width, width * img.imageHeight / img.imageWidth
                flow += [img, Spacer(1, 6)]
        elif kind == "h2":
            # Start a new page if less than ~4 cm is left, so a heading is never stranded.
            flow.append(CondPageBreak(40 * mm))
            flow.append(Paragraph(inline(lines[0][3:]), H2))
        elif kind == "table":
            rows = [[c.strip() for c in ln.strip("|").split("|")] for ln in lines]
            rows = [r for r in rows if not all(set(c) <= set("-: ") for c in r)]
            flow += [table(rows, width), Spacer(1, 6)]
        elif kind == "para":
            flow.append(Paragraph(inline(" ".join(lines)), BODY))
        elif kind in ("bullet", "number"):
            items = [re.sub(r"^(- |\d+\. )", "", ln) for ln in lines]
            flow.append(
                ListFlowable(
                    [ListItem(Paragraph(inline(i), BODY), leftIndent=12) for i in items],
                    bulletType="bullet" if kind == "bullet" else "1",
                    bulletFontSize=7 if kind == "bullet" else 8,
                    leftIndent=12,
                )
            )
    return flow


def footer(canvas: object, doc: SimpleDocTemplate) -> None:
    canvas.saveState()  # type: ignore[attr-defined]
    canvas.setFont("Helvetica", 7.5)  # type: ignore[attr-defined]
    canvas.setFillColor(colors.HexColor("#64748b"))  # type: ignore[attr-defined]
    canvas.drawString(doc.leftMargin, 10 * mm, FOOTER)  # type: ignore[attr-defined]
    canvas.drawRightString(  # type: ignore[attr-defined]
        A4[0] - doc.rightMargin, 10 * mm, f"Page {doc.page}"
    )
    canvas.restoreState()  # type: ignore[attr-defined]


def main() -> None:
    doc = SimpleDocTemplate(
        str(TARGET),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=18 * mm,
        title="BriefReady - Round 2 Report",
        author="Team Gryffindors",
    )
    doc.build(story(doc.width), onFirstPage=footer, onLaterPages=footer)
    print(f"Wrote {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
