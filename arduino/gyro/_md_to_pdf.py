"""
자이로 실습 보고서 MD → PDF 변환 스크립트.
1. markdown 패키지로 HTML 생성
2. CSS 로 한글 폰트(Malgun Gothic) + 표 / 코드 / 헤딩 스타일 적용
3. MathJax CDN 으로 수식 렌더링
4. Chrome headless 로 PDF 출력
"""
import subprocess
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
MD_FILE = HERE / "자이로센서_실습보고서_202220953_신현준.md"
HTML_FILE = HERE / "_report_tmp.html"
PDF_FILE = HERE / "자이로센서_실습보고서_202220953_신현준.pdf"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

CSS = """
@page {
  size: A4;
  margin: 20mm 18mm 22mm 18mm;
}
html, body {
  font-family: "Malgun Gothic", "맑은 고딕", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
  font-size: 10.5pt;
  line-height: 1.55;
  color: #222;
}
h1 { font-size: 20pt; border-bottom: 2px solid #333; padding-bottom: 6px; margin-top: 0; }
h2 { font-size: 14.5pt; border-bottom: 1px solid #aaa; padding-bottom: 4px; margin-top: 24px; }
h3 { font-size: 12pt; margin-top: 18px; }
h4 { font-size: 11pt; margin-top: 14px; }
p { margin: 8px 0; }
table { border-collapse: collapse; margin: 10px 0; width: 100%; font-size: 9.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #999; padding: 4px 8px; text-align: left; vertical-align: top; }
th { background: #f0f0f0; font-weight: bold; }
code { font-family: "Consolas", "D2Coding", monospace; background: #f4f4f4; padding: 1px 4px; border-radius: 3px; font-size: 9.5pt; }
pre { background: #f6f6f6; border: 1px solid #ddd; border-radius: 4px; padding: 8px 10px; overflow-x: auto; font-size: 9pt; page-break-inside: avoid; }
pre code { background: none; padding: 0; font-size: 9pt; }
blockquote { border-left: 4px solid #bbb; margin: 10px 0; padding: 4px 12px; color: #555; background: #fafafa; }
img { max-width: 80%; height: auto; display: block; margin: 8px auto; }
ul, ol { margin: 6px 0; padding-left: 24px; }
li { margin: 3px 0; }
hr { border: none; border-top: 1px solid #aaa; margin: 18px 0; }
em { color: #555; }
"""

MATHJAX = """
<script>
window.MathJax = {
  tex: { inlineMath: [['$','$']], displayMath: [['$$','$$']] },
  startup: { typeset: true }
};
</script>
<script src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
"""

def main():
    md_text = MD_FILE.read_text(encoding="utf-8")
    html_body = markdown.markdown(
        md_text,
        extensions=["tables", "fenced_code", "sane_lists"],
    )
    html = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>자이로센서 실습 보고서</title>
<style>{CSS}</style>
{MATHJAX}
</head>
<body>
{html_body}
</body>
</html>"""
    HTML_FILE.write_text(html, encoding="utf-8")

    # Chrome headless → PDF
    file_url = HTML_FILE.as_uri()
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        "--virtual-time-budget=10000",  # MathJax 렌더링 대기
        f"--print-to-pdf={PDF_FILE}",
        file_url,
    ]
    print("Running Chrome:", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True)
    print("stdout:", result.stdout)
    print("stderr:", result.stderr)
    print("return code:", result.returncode)

    if PDF_FILE.exists():
        size_kb = PDF_FILE.stat().st_size / 1024
        print(f"\nOK: {PDF_FILE.name}  ({size_kb:.1f} KB)")
    else:
        print("\nFAIL: PDF not generated")
        sys.exit(1)

    # 임시 HTML 정리
    HTML_FILE.unlink(missing_ok=True)

if __name__ == "__main__":
    main()
