"""Convert '1차 발표 대본 (수정본).md' -> compact 1-2 page PDF (Korean)."""

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame,
    Paragraph, Spacer, Table, TableStyle,
)


HERE = Path(__file__).parent
SRC = HERE / "1차 발표 대본 (수정본).md"
DST = HERE / "1차 발표 대본 (수정본).pdf"


# --- Fonts ---------------------------------------------------------------
pdfmetrics.registerFont(TTFont("Malgun", "C:/Windows/Fonts/malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBold", "C:/Windows/Fonts/malgunbd.ttf"))
registerFontFamily(
    "Malgun",
    normal="Malgun", bold="MalgunBold",
    italic="Malgun", boldItalic="MalgunBold",
)


# --- Compact styles ------------------------------------------------------
title_style = ParagraphStyle(
    "title", fontName="MalgunBold", fontSize=13, leading=16,
    alignment=1, spaceAfter=2, textColor=colors.HexColor("#111111"),
)
h2_style = ParagraphStyle(
    "h2", fontName="MalgunBold", fontSize=9.5, leading=12,
    spaceBefore=4, spaceAfter=2, textColor=colors.HexColor("#0b3d91"),
)
body_style = ParagraphStyle(
    "body", fontName="Malgun", fontSize=8, leading=11,
    spaceAfter=2, textColor=colors.HexColor("#1a1a1a"),
)
quote_style = ParagraphStyle(
    "quote", fontName="Malgun", fontSize=7.2, leading=10,
    leftIndent=4, spaceAfter=4, textColor=colors.HexColor("#555555"),
)
table_header_style = ParagraphStyle(
    "th", fontName="MalgunBold", fontSize=7.5, leading=9.5,
    alignment=1, textColor=colors.HexColor("#111111"),
)
table_cell_style = ParagraphStyle(
    "td", fontName="Malgun", fontSize=7.5, leading=9.5,
    textColor=colors.HexColor("#1a1a1a"),
)


# --- Inline transforms ---------------------------------------------------
def inline(text: str) -> str:
    text = (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;"))
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(
        r"\[([^\[\]\n]+)\]",
        r'<font color="#888888"><i>[\1]</i></font>',
        text,
    )
    text = re.sub(r"`([^`]+)`", r'<font color="#444444">\1</font>', text)
    return text


# --- Markdown -> Flowables ----------------------------------------------
SKIP_APPENDIX = True  # drop "부록." sections to save space


def parse(md: str):
    lines = md.splitlines()
    i = 0
    flow = []
    in_appendix = False

    while i < len(lines):
        stripped = lines[i].strip()

        # Detect appendix start to drop the rest
        if SKIP_APPENDIX and stripped.startswith("## 부록"):
            in_appendix = True
        if in_appendix:
            i += 1
            continue

        if stripped == "---":
            i += 1
            continue

        # H1: cover title (only first occurrence)
        if stripped.startswith("# ") and not stripped.startswith("## "):
            flow.append(Paragraph(inline(stripped[2:].strip()), title_style))
            i += 1
            continue

        # H2: section heading (NO page break — flow inline)
        if stripped.startswith("## "):
            flow.append(Paragraph(inline(stripped[3:].strip()), h2_style))
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            flow.append(Paragraph("<br/>".join(inline(b) for b in buf), quote_style))
            continue

        # Pipe table
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            flow.append(build_table(table_lines))
            continue

        if stripped == "":
            i += 1
            continue

        # Plain paragraph (gather contiguous lines)
        buf = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (nxt == "" or nxt == "---" or nxt.startswith("#")
                    or nxt.startswith(">") or nxt.startswith("|")):
                break
            buf.append(nxt)
            i += 1
        flow.append(Paragraph(inline(" ".join(buf)), body_style))

    return flow


def build_table(table_lines):
    rows = []
    for ln in table_lines:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        rows.append(cells)
    rows = [r for r in rows if not all(re.fullmatch(r":?-+:?", c or "-") for c in r)]
    if not rows:
        return Spacer(1, 0)

    header, *body = rows
    data = [[Paragraph(inline(c), table_header_style) for c in header]]
    for r in body:
        while len(r) < len(header):
            r.append("")
        data.append([Paragraph(inline(c), table_cell_style) for c in r])

    # Per-column width inside one column-frame (≈ 80mm)
    n = len(header)
    col_w = (80 * mm) / n
    tbl = Table(data, colWidths=[col_w] * n, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#9ca3af")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return tbl


# --- Page footer ---------------------------------------------------------
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Malgun", 7.5)
    canvas.setFillColor(colors.HexColor("#888888"))
    canvas.drawRightString(A4[0] - 10 * mm, 6 * mm, f"- {doc.page} -")
    canvas.drawString(10 * mm, 6 * mm,
                      "Trotbot 제작 일정 발표 — 1차 발표 대본 (수정본)")
    canvas.restoreState()


# --- Build ---------------------------------------------------------------
def main():
    md = SRC.read_text(encoding="utf-8")
    flow = parse(md)

    doc = BaseDocTemplate(
        str(DST), pagesize=A4,
        leftMargin=10 * mm, rightMargin=10 * mm,
        topMargin=10 * mm, bottomMargin=10 * mm,
        title="Trotbot 1차 발표 대본 (수정본)",
        author="지융디 3조",
    )
    # Two-column layout
    page_w, page_h = A4
    margin = 10 * mm
    gutter = 6 * mm
    col_w = (page_w - 2 * margin - gutter) / 2
    col_h = page_h - 2 * margin - 6 * mm  # leave room for footer
    frame_l = Frame(margin, margin + 6 * mm, col_w, col_h,
                    leftPadding=0, rightPadding=0,
                    topPadding=0, bottomPadding=0, id="left")
    frame_r = Frame(margin + col_w + gutter, margin + 6 * mm, col_w, col_h,
                    leftPadding=0, rightPadding=0,
                    topPadding=0, bottomPadding=0, id="right")
    doc.addPageTemplates([
        PageTemplate(id="2col", frames=[frame_l, frame_r], onPage=on_page),
    ])
    doc.build(flow)
    print(f"OK -> {DST}  ({DST.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
