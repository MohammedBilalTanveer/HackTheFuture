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
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    CondPageBreak,
    Image,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)

from report_parts import BODY, H1, H2, inline, table

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "SUBMISSION.md"
TARGET = ROOT / "docs" / "BriefReady_Round2_Report.pdf"
SCREENSHOT = ROOT / "docs" / "images" / "workspace.jpg"
FOOTER = "BriefReady - Team Gryffindors - HackTheFuture Round 2"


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
        elif (
            out and kind == out[-1][0] and kind in ("table", "para", "bullet", "number")
        ):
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
                img.drawWidth, img.drawHeight = (
                    width,
                    width * img.imageHeight / img.imageWidth,
                )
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
                    [
                        ListItem(Paragraph(inline(i), BODY), leftIndent=12)
                        for i in items
                    ],
                    bulletType="bullet" if kind == "bullet" else "1",
                    bulletFontSize=7 if kind == "bullet" else 8,
                    leftIndent=12,
                )
            )
    return flow


def footer(canvas: Canvas, doc: SimpleDocTemplate) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(doc.leftMargin, 10 * mm, FOOTER)
    canvas.drawRightString(A4[0] - doc.rightMargin, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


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
