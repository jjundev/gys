"""안드로이드앱_서보제어_실습보고서_202220953_신현준.md → .pdf

Pipeline:
  1) Read markdown, preprocess pandoc-style image width attrs
  2) Render to HTML via python-markdown with table/fenced_code/attr_list extensions
  3) Wrap in HTML doc with Korean-friendly CSS + print page rules
  4) Drive Edge headless to print to PDF
"""
from __future__ import annotations
import re
import sys
import shutil
import subprocess
import urllib.parse
from pathlib import Path

import markdown
from PIL import Image

HERE = Path(__file__).resolve().parent
MD = HERE / "안드로이드앱_서보제어_실습보고서_202220953_신현준.md"
HTML = HERE / "_안드로이드앱_서보제어.html"
PDF = HERE / "안드로이드앱_서보제어_실습보고서_202220953_신현준.pdf"
IMG_BUILD = HERE / "_build_img"
MAX_IMG_WIDTH = 1400  # px — downscale source photos to keep PDF under ~5 MB

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
html, body {
  font-family: "Malgun Gothic", "맑은 고딕", "Noto Sans CJK KR", sans-serif;
  font-size: 10.5pt;
  line-height: 1.55;
  color: #1a1a1a;
}
body { max-width: 100%; margin: 0; padding: 0; }
h1 { font-size: 20pt; border-bottom: 2px solid #333; padding-bottom: 6px; margin-top: 0; }
h2 { font-size: 15pt; border-bottom: 1px solid #999; padding-bottom: 4px; margin-top: 22px; page-break-after: avoid; }
h3 { font-size: 12.5pt; margin-top: 16px; page-break-after: avoid; }
h4 { font-size: 11.5pt; margin-top: 12px; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; margin: 8px 0 14px 0; width: 100%; font-size: 9.8pt; page-break-inside: avoid; }
th, td { border: 1px solid #888; padding: 4px 8px; text-align: left; vertical-align: top; }
th { background: #f0f0f0; font-weight: 600; }
code { font-family: "Consolas", "D2Coding", monospace; font-size: 9.5pt; background: #f4f4f4; padding: 1px 4px; border-radius: 3px; }
pre { background: #f6f8fa; border: 1px solid #ddd; border-radius: 4px; padding: 8px 10px; overflow-x: auto; page-break-inside: avoid; }
pre code { background: transparent; padding: 0; }
blockquote { border-left: 4px solid #bbb; padding: 4px 12px; color: #444; margin: 10px 0; background: #fafafa; }
img { max-width: 100%; height: auto; display: block; margin: 6px auto; page-break-inside: avoid; }
em { color: #555; }
hr { border: none; border-top: 1px solid #ccc; margin: 18px 0; }
ul, ol { padding-left: 22px; }
.figcap { text-align: center; font-style: italic; color: #555; font-size: 9.8pt; margin-top: -2px; margin-bottom: 12px; }
"""

def downscale_image(src: Path, dst: Path, max_width: int = MAX_IMG_WIDTH) -> None:
    """Resize JPG to at most max_width px, keeping aspect ratio, re-encode at q=85."""
    with Image.open(src) as im:
        w, h = im.size
        if w <= max_width:
            shutil.copy2(src, dst)
            return
        new_h = int(h * (max_width / w))
        im_resized = im.resize((max_width, new_h), Image.LANCZOS)
        if im_resized.mode != "RGB":
            im_resized = im_resized.convert("RGB")
        im_resized.save(dst, "JPEG", quality=85, optimize=True)

def preprocess(text: str) -> str:
    # Prepare downscaled image cache
    IMG_BUILD.mkdir(exist_ok=True)

    def repl(m: re.Match) -> str:
        alt, src, width = m.group(1), m.group(2), m.group(3)
        # Decode percent-encoded source path to find the real file
        decoded = urllib.parse.unquote(src)
        src_file = HERE / decoded
        if src_file.exists() and src_file.suffix.lower() in (".jpg", ".jpeg", ".png"):
            dst_file = IMG_BUILD / src_file.name
            if (not dst_file.exists()) or dst_file.stat().st_mtime < src_file.stat().st_mtime:
                downscale_image(src_file, dst_file)
            rel = f"_build_img/{urllib.parse.quote(src_file.name)}"
            src = rel
        return f'<img alt="{alt}" src="{src}" style="width:{width}%;" />'
    text = re.sub(r'!\[([^\]]*)\]\(([^)]+)\)\{width=(\d+)%\}', repl, text)
    return text

def build_html(md_text: str) -> str:
    body = markdown.markdown(
        md_text,
        extensions=["tables", "fenced_code", "attr_list", "sane_lists"],
        output_format="html5",
    )
    # Promote the italic figure caption paragraphs (lines starting with "*그림 ...*") to a styled class.
    body = re.sub(
        r'<p><em>(그림 [^<]+)</em></p>',
        r'<p class="figcap"><em>\1</em></p>',
        body,
    )
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<title>실습보고서</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""

def main() -> int:
    md_text = MD.read_text(encoding="utf-8")
    html = build_html(preprocess(md_text))
    HTML.write_text(html, encoding="utf-8")
    print(f"[1/2] HTML written: {HTML}")

    file_url = HTML.as_uri()
    cmd = [
        EDGE,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF}",
        file_url,
    ]
    print(f"[2/2] Edge headless print -> {PDF}")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print("STDOUT:", r.stdout)
        print("STDERR:", r.stderr)
        return r.returncode
    # Edge writes via OS, give it a brief moment + use os.path.exists (Korean path safe).
    import os, time
    for _ in range(10):
        if os.path.exists(str(PDF)):
            size = os.path.getsize(str(PDF))
            print(f"OK: {PDF} ({size:,} bytes / {size/1024/1024:.2f} MB)")
            return 0
        time.sleep(0.3)
    print("ERR: PDF not found after Edge returned 0")
    return 1

if __name__ == "__main__":
    sys.exit(main())
