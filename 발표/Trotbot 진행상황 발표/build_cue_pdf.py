"""Convert '중간 진행상황 발표 대본.md' -> 1-page cue-card PDF (Korean, 1-column).

발표자가 손에 들고 읽는 컨닝페이퍼.
- 구두 문장(`>` 블록)을 크고 진하게 강조
- `[ ]` 행동/타이밍 메모는 작은 회색
- 슬라이드 헤딩의 "(약 N초)"는 회색 소형
- 상단 메타데이터 블록 / `## 부록` / `### 예상 질문`은 제외 (H1 제목은 유지)
"""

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
SRC = HERE / "중간 진행상황 발표 대본.md"
DST = HERE / "중간 진행상황 발표 대본 (컨닝페이퍼).pdf"
FOOTER = "Trotbot 중간 진행상황 발표 — 대본 (컨닝)"


# --- Fonts ---------------------------------------------------------------
pdfmetrics.registerFont(TTFont("Malgun", "C:/Windows/Fonts/malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBold", "C:/Windows/Fonts/malgunbd.ttf"))
registerFontFamily(
    "Malgun",
    normal="Malgun", bold="MalgunBold",
    italic="Malgun", boldItalic="MalgunBold",
)


# --- Cue-card styles (1-column, glanceable) ------------------------------
title_style = ParagraphStyle(
    "title", fontName="MalgunBold", fontSize=14, leading=17,
    alignment=1, spaceAfter=5, textColor=colors.HexColor("#111111"),
)
h2_style = ParagraphStyle(
    "h2", fontName="MalgunBold", fontSize=13, leading=15,
    spaceBefore=5, spaceAfter=2, textColor=colors.HexColor("#0b3d91"),
)
quote_style = ParagraphStyle(  # 발표자가 읽는 구두 문장 — 가장 크고 진하게
    "quote", fontName="Malgun", fontSize=12, leading=15,
    leftIndent=6, spaceAfter=4, textColor=colors.HexColor("#1a1a1a"),
)
body_style = ParagraphStyle(  # `[ ]` 행동/타이밍 메모 — 작은 회색
    "body", fontName="Malgun", fontSize=9, leading=11.5,
    spaceAfter=1, textColor=colors.HexColor("#888888"),
)
table_header_style = ParagraphStyle(
    "th", fontName="MalgunBold", fontSize=8.5, leading=11,
    alignment=1, textColor=colors.HexColor("#111111"),
)
table_cell_style = ParagraphStyle(
    "td", fontName="Malgun", fontSize=8.5, leading=11,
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
        r'<font color="#8a8a8a"><i>[\1]</i></font>',
        text,
    )
    text = re.sub(r"`([^`]+)`", r'<font color="#444444">\1</font>', text)
    return text


def heading_markup(text: str) -> str:
    """슬라이드 헤딩 말미의 '(약 N초)' 류를 회색 소형으로."""
    m = re.match(r"^(.*?)\s*(\([^)]*\))\s*$", text)
    if m and ("초" in m.group(2) or "가변" in m.group(2)):
        return (inline(m.group(1))
                + ' <font size="9" color="#8a8a8a">'
                + inline(m.group(2)) + "</font>")
    return inline(text)


# --- Markdown -> Flowables ----------------------------------------------
DROP_MARKERS = ("## 부록", "### 예상 질문")


def parse(md: str):
    lines = md.splitlines()
    i = 0
    flow = []
    in_drop = False          # 부록 / 예상질문 이후 전부 제외
    seen_first_slide = False  # 첫 '## 슬라이드' 전 메타데이터 제외 (H1은 유지)

    while i < len(lines):
        stripped = lines[i].strip()

        if any(stripped.startswith(m) for m in DROP_MARKERS):
            in_drop = True
        if in_drop:
            i += 1
            continue

        if stripped == "---":
            i += 1
            continue

        # H1: 표지 제목 (유지)
        if stripped.startswith("# ") and not stripped.startswith("## "):
            flow.append(Paragraph(inline(stripped[2:].strip()), title_style))
            i += 1
            continue

        # H2: 슬라이드 헤딩
        if stripped.startswith("## "):
            text = stripped[3:].strip()
            if text.startswith("슬라이드"):
                seen_first_slide = True
            flow.append(Paragraph(heading_markup(text), h2_style))
            i += 1
            continue

        # 첫 슬라이드 전(메타데이터 블록)의 인용/평문은 스킵
        if not seen_first_slide:
            i += 1
            continue

        # Blockquote: 구두 문장 (문장 사이 빈 줄은 접어 한 줄씩 — 한눈에 읽히게)
        if stripped.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                line = lines[i].strip().lstrip(">").strip()
                if line:
                    buf.append(line)
                i += 1
            flow.append(Paragraph("<br/>".join(inline(b) for b in buf), quote_style))
            continue

        # Pipe table (안전용 — 현재 유지 콘텐츠엔 없음)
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

        # Plain paragraph: `[ ]` 행동/타이밍 메모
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

    n = len(header)
    col_w = (180 * mm) / n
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
    canvas.setFont("Malgun", 8)
    canvas.setFillColor(colors.HexColor("#888888"))
    canvas.drawRightString(A4[0] - 15 * mm, 7 * mm, f"- {doc.page} -")
    canvas.drawString(15 * mm, 7 * mm, FOOTER)
    canvas.restoreState()


# --- Build ---------------------------------------------------------------
def main():
    md = SRC.read_text(encoding="utf-8")
    flow = parse(md)

    doc = BaseDocTemplate(
        str(DST), pagesize=A4,
        leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=14 * mm, bottomMargin=14 * mm,
        title="Trotbot 중간 진행상황 발표 대본 (컨닝)",
        author="지융디 3조",
    )
    page_w, page_h = A4
    margin = 15 * mm
    frame = Frame(
        margin, margin + 4 * mm,
        page_w - 2 * margin, page_h - 2 * margin - 6 * mm,
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="main",
    )
    doc.addPageTemplates([
        PageTemplate(id="1col", frames=[frame], onPage=on_page),
    ])
    doc.build(flow)
    print(f"OK -> {DST}  ({DST.stat().st_size:,} bytes), pages={doc.page}")


if __name__ == "__main__":
    main()
