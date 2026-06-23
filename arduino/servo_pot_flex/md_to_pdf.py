# -*- coding: utf-8 -*-
"""Convert servo_pot_flex/report.md -> 아두이노 보고서.pdf using Playwright/Chromium."""
import os
import re
import sys
import markdown
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
MD_PATH = os.path.join(HERE, "report.md")
PDF_PATH = os.path.join(HERE, "아두이노 보고서.pdf")
HTML_PATH = os.path.join(HERE, "report.debug.html")

CSS = """
@import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.css');

@page {
  size: A4;
  margin: 11mm 12mm;
}
* { box-sizing: border-box; }
body {
  font-family: 'Pretendard', sans-serif;
  font-size: 8.7pt;
  line-height: 1.4;
  color: #000;
  margin: 0;
  font-weight: 400;
}
h1 {
  font-size: 15pt;
  font-weight: 700;
  margin: 0 0 6pt 0;
  border-bottom: 0.6pt solid #000;
  padding-bottom: 3pt;
  letter-spacing: -0.3pt;
}
h2 {
  font-size: 11pt;
  font-weight: 600;
  margin: 9pt 0 3pt 0;
  color: #000;
  page-break-after: avoid;
  letter-spacing: -0.2pt;
}
h3 {
  font-size: 9.5pt;
  font-weight: 600;
  margin: 5pt 0 2pt 0;
}
p  { margin: 2pt 0; }
hr { border: 0; border-top: 0.4pt solid #ccc; margin: 5pt 0; }
code {
  font-family: 'JetBrains Mono', Consolas, "Courier New", monospace;
  font-size: 7.8pt;
  background: #f5f5f5;
  padding: 0 2pt;
}
pre {
  background: #fafafa;
  border: 0.4pt solid #ddd;
  padding: 5pt 7pt;
  font-family: 'JetBrains Mono', Consolas, "Courier New", monospace;
  font-size: 7.6pt;
  line-height: 1.35;
  white-space: pre;
  margin: 3pt 0;
  overflow-x: auto;
  page-break-inside: avoid;
}
pre code {
  background: transparent;
  padding: 0;
  font-size: 7.6pt;
}
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 8pt;
  margin: 3pt 0;
  page-break-inside: avoid;
}
th, td {
  border: 0.4pt solid #999;
  padding: 3pt 5pt;
  vertical-align: top;
  text-align: left;
}
th {
  background: #f0f0f0;
  font-weight: 600;
}
img {
  width: 100%;
  max-width: 460pt;
  display: block;
  margin: 4pt auto;
  page-break-inside: avoid;
}
blockquote {
  margin: 3pt 0;
  padding: 2pt 8pt;
  border-left: 2pt solid #bbb;
  color: #333;
  background: #fafafa;
}
em {
  color: #666;
  font-size: 7.8pt;
  font-style: normal;
}
li { margin: 1.5pt 0; }
ul, ol { margin: 2pt 0 2pt 16pt; padding: 0; }
strong { font-weight: 700; color: #000; }
"""


def md_to_html_body(md_text: str) -> str:
    return markdown.markdown(md_text, extensions=["tables", "fenced_code"])


def make_paths_absolute(html: str) -> str:
    """Resize, JPEG-recompress, and embed as base64 data URIs.
    Skips images that are already data: URIs (e.g. inline base64 in source MD)."""
    import base64, io
    from PIL import Image
    MAX_WIDTH_PX = 1200  # Wiring diagram benefits from higher resolution
    JPEG_QUALITY = 80

    def replace(match):
        src = match.group(1)
        if src.startswith(("http://", "https://", "data:")):
            return match.group(0)
        abs_path = os.path.join(HERE, src) if not os.path.isabs(src) else src
        if not os.path.exists(abs_path):
            print(f"[WARN] image not found: {abs_path}")
            return match.group(0)
        img = Image.open(abs_path).convert("RGB")
        if img.width > MAX_WIDTH_PX:
            ratio = MAX_WIDTH_PX / img.width
            img = img.resize((MAX_WIDTH_PX, int(img.height * ratio)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f'src="data:image/jpeg;base64,{b64}"'
    return re.sub(r'src="([^"]+)"', replace, html)


def main() -> int:
    with open(MD_PATH, "r", encoding="utf-8") as f:
        md_text = f.read()

    html_body = md_to_html_body(md_text)
    html_body = make_paths_absolute(html_body)

    html = f"""<!DOCTYPE html>
<html lang="ko"><head>
<meta charset="utf-8">
<style>{CSS}</style>
</head><body>{html_body}</body></html>"""

    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        page.pdf(
            path=PDF_PATH,
            format="A4",
            print_background=True,
            margin={"top": "12mm", "bottom": "12mm", "left": "14mm", "right": "14mm"},
            prefer_css_page_size=True,
        )
        browser.close()

    print(f"[OK] {PDF_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
