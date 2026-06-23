"""발표 대본 → PDF 변환 (fpdf2 + Malgun Gothic)"""

from fpdf import FPDF
import pathlib, re

SRC  = pathlib.Path(__file__).parent / "발표_대본.md"
DEST = pathlib.Path(__file__).parent / "발표_대본.pdf"

FONT_REG  = "C:/Windows/Fonts/malgun.ttf"
FONT_BOLD = "C:/Windows/Fonts/malgunbd.ttf"

# ── 색상 토큰 ─────────────────────────────────────────────────
BLACK   = (0,   0,   0)
INK     = (29,  29,  31)
BLUE    = (0,   102, 204)
WHITE   = (255, 255, 255)
PARC    = (245, 245, 247)
MUTED   = (204, 204, 204)
M48     = (122, 122, 122)
HAIR    = (224, 224, 224)
DARK    = (39,  39,  41)
DRK_ROW = (30,  30,  32)

# ── 슬라이드 데이터 ────────────────────────────────────────────
SLIDES = [
    {
        "label": "Slide 1  표지",
        "time": None,
        "paras": [
            "안녕하세요. 지금부터 스텝모터의 기초와 동작 원리에 대해 발표하겠습니다.",
            "오늘 발표의 핵심 메시지는 하나입니다.\n\"펄스 수는 위치를, 펄스 주파수는 속도를 결정한다.\"",
            "이 문장의 의미를 이해하시면 스텝모터의 본질을 파악하신 겁니다.",
        ],
        "dark": True,
    },
    {
        "label": "Slide 2  스텝모터란?",
        "time": "약 40초",
        "paras": [
            "스텝모터는 입력된 전기 펄스에 맞춰 일정한 각도씩 움직이는 모터입니다.",
            "일반 DC나 AC 모터는 전압을 인가하면 계속해서 회전합니다.\n반면 스텝모터는 한 펄스마다 정해진 각도만큼 끊어서 회전합니다.\n이렇게 단계적으로 움직이기 때문에, 펄스의 개수를 세면 곧 회전한 위치를 알 수 있습니다.",
            "따라서 정상적인 부하 조건에서는 별도의 엔코더 없이도 위치 제어가 가능하다는 것이 스텝모터의 가장 큰 특징입니다.",
        ],
        "dark": False,
    },
    {
        "label": "Slide 3  펄스와 스텝각: 개념과 공식",
        "time": "약 30초",
        "paras": [
            "핵심 개념인 스텝각을 정의하겠습니다.\n스텝각이란 펄스 한 개당 회전하는 각도로, 단위는 도(°)/스텝입니다.",
            "이를 바탕으로 두 가지 공식이 도출됩니다.\n\n첫 번째, 회전 각도는 스텝각에 펄스 수를 곱한 값입니다.\n두 번째, RPM은 초당 펄스 수에 스텝각을 곱하고 360으로 나눈 뒤 60을 곱한 값입니다.",
            "여기서 PPS란 초당 입력 펄스 수를 의미합니다.",
        ],
        "dark": True,
    },
    {
        "label": "Slide 4  펄스와 스텝각: 수치 예시",
        "time": "약 30초",
        "paras": [
            "수치 예시로 확인해보겠습니다. 스텝각이 1.8도인 모터를 가정합니다.",
            "한 바퀴 360도를 1.8로 나누면, 1회전에 200번의 펄스가 필요합니다.",
            "초당 400펄스를 입력하면 어떻게 될까요?\n400 × 1.8을 360으로 나누고 60을 곱하면 120 RPM, 즉 1초에 2바퀴를 회전합니다.",
            "이처럼 펄스 수와 PPS만 알면 위치와 속도를 정밀하게 계산할 수 있습니다.",
        ],
        "dark": False,
    },
    {
        "label": "Slide 5  내부 구조와 동작 원리",
        "time": "약 50초",
        "paras": [
            "이번에는 스텝모터가 어떻게 이런 동작이 가능한지, 내부 구조를 통해 살펴보겠습니다.",
            "스텝모터 안에는 크게 두 가지 요소가 있습니다.\n코일이 감겨 있는 고정자, 그리고 자석이나 자성체로 이루어진 회전자입니다.",
            "동작 원리는 세 단계로 이루어집니다.\n먼저 여러 코일에 전류를 순서대로 인가합니다.\n그러면 자기장의 위치가 순차적으로 이동합니다.\n회전자는 그 자기장 방향을 따라 단계적으로 회전하게 됩니다.",
            "스텝모터의 종류는 PM형, VR형, HB형이 있습니다.\n이 중 실제 산업 현장에서 가장 널리 쓰이는 것은 HB형, 즉 하이브리드형입니다.\nPM형과 VR형의 장점을 결합해 정밀도와 토크가 모두 뛰어나기 때문입니다.",
        ],
        "dark": True,
    },
    {
        "label": "Slide 6  장점과 한계",
        "time": "약 50초",
        "paras": [
            "스텝모터의 장단점을 살펴보겠습니다.",
            "장점은 세 가지입니다.\n저속에서 큰 힘을 낼 수 있고, 정지 상태에서도 토크를 유지해 위치를 고정할 수 있습니다.\n무엇보다 엔코더 없이 오픈 루프로 제어할 수 있어 구조가 단순하고 비용이 낮습니다.",
            "반면 한계도 분명합니다.\n부하가 최대 토크를 초과하면 탈조가 발생해 실제 위치와 명령 위치가 어긋날 수 있습니다.\n또한 고속에서는 토크가 급격히 감소하고, 단계적 회전 특성상 진동과 소음이 발생합니다.",
            "이를 보완하는 대표적인 기법이 마이크로스테핑입니다.\n코일 전류를 세분화해 스텝각을 더 잘게 쪼갬으로써 진동과 소음을 크게 줄일 수 있습니다.",
        ],
        "dark": False,
    },
    {
        "label": "Slide 7  활용 사례",
        "time": "약 20초",
        "paras": [
            "스텝모터는 정해진 위치로 정확하게 이동해야 하는 모든 장치에 쓰입니다.",
            "3D 프린터의 X·Y·Z 축 이동, CNC 장비의 가공 헤드 제어,\n사무용 프린터의 용지 이송, 카메라의 렌즈 초점 조절,\n그리고 산업 자동화의 컨베이어와 로봇 관절 등 매우 다양한 분야에서 활용됩니다.",
        ],
        "dark": True,
    },
    {
        "label": "Slide 8  결론",
        "time": "약 20초",
        "paras": [
            "정리하겠습니다.",
            "스텝모터의 핵심은 단순합니다.\n펄스 수는 위치를, 펄스 주파수는 속도를 결정합니다.",
            "서보모터에 비해 구조가 단순하고 가격이 낮다는 장점이 있어,\n정밀한 저속 위치 제어가 필요한 모든 분야에서 폭넓게 활용됩니다.",
            "이상으로 발표를 마치겠습니다. 감사합니다.",
        ],
        "dark": False,
    },
]

TIME_TABLE = [
    ("Slide 1", "표지 / 오프닝",          "15초"),
    ("Slide 2", "스텝모터란?",             "40초"),
    ("Slide 3", "공식 개념",               "30초"),
    ("Slide 4", "수치 예시",               "30초"),
    ("Slide 5", "내부 구조와 동작 원리",   "50초"),
    ("Slide 6", "장점과 한계",             "50초"),
    ("Slide 7", "활용 사례",               "20초"),
    ("Slide 8", "결론",                    "20초"),
    ("합계",    "",                        "약 3분 55초"),
]

# ── FPDF 클래스 ────────────────────────────────────────────────
class ScriptPDF(FPDF):
    def header(self):
        pass  # 커스텀 헤더 직접 그림

    def footer(self):
        self.set_y(-14)
        self.set_font("Malgun", size=8)
        self.set_text_color(*M48)
        self.cell(0, 6, f"{self.page_no()} / {{nb}}", align="C")

# ── PDF 생성 ──────────────────────────────────────────────────
pdf = ScriptPDF(unit="mm", format="A4")
pdf.alias_nb_pages()
pdf.set_auto_page_break(True, margin=20)
pdf.set_margins(18, 18, 18)
pdf.add_font("Malgun", style="",  fname=FONT_REG)
pdf.add_font("Malgun", style="B", fname=FONT_BOLD)
pdf.add_page()

PAGE_W = 210
MARGIN = 18
TW = PAGE_W - MARGIN * 2   # 텍스트 영역 너비 = 174mm

# ── 문서 헤더 (검정 배경) ─────────────────────────────────────
HEADER_H = 32
pdf.set_fill_color(*BLACK)
pdf.rect(0, 0, PAGE_W, HEADER_H, style="F")

pdf.set_xy(MARGIN, 7)
pdf.set_font("Malgun", style="B", size=17)
pdf.set_text_color(*WHITE)
pdf.cell(TW, 8, "스텝모터의 기초와 동작 원리 — 발표 대본", ln=True)

pdf.set_x(MARGIN)
pdf.set_font("Malgun", size=9)
pdf.set_text_color(*MUTED)
pdf.cell(TW, 6, "총 발표 시간: 약 3분 55초  ·  슬라이드: 8장", ln=True)

pdf.set_y(HEADER_H + 4)

# ── 슬라이드 섹션 출력 ────────────────────────────────────────
for idx, slide in enumerate(SLIDES):
    is_dark = slide["dark"]
    bg      = DARK if is_dark else (PARC if idx % 2 == 0 else WHITE)
    fg      = WHITE if is_dark else INK
    lbl_fg  = (180, 210, 255) if is_dark else BLUE

    # 섹션 배경 — 높이를 미리 추정해서 페이지 넘김 확인
    start_y = pdf.get_y()
    if start_y > 250:
        pdf.add_page()
        start_y = pdf.get_y()

    # ── 슬라이드 레이블 바 ─────────────────────────────────
    BAR_H = 9
    pdf.set_fill_color(*BLUE)
    pdf.rect(MARGIN, start_y, TW, BAR_H, style="F")
    pdf.set_xy(MARGIN + 3, start_y + 1.2)
    pdf.set_font("Malgun", style="B", size=9)
    pdf.set_text_color(*WHITE)
    lbl_text = slide["label"]
    if slide["time"]:
        lbl_text += f"  ({slide['time']})"
    pdf.cell(TW - 3, 6.5, lbl_text, ln=False)
    pdf.set_y(start_y + BAR_H)

    # ── 단락 출력 ──────────────────────────────────────────
    PARA_PAD = 4   # 섹션 상하 여백
    pdf.set_x(MARGIN)
    pdf.set_fill_color(*bg)

    # 배경 블록 (페이지 넘김 전까지 실제 높이로 그림)
    body_start_y = pdf.get_y()

    pdf.set_font("Malgun", size=10.5)
    pdf.set_text_color(*fg)

    para_y = body_start_y + PARA_PAD
    for i, para in enumerate(slide["paras"]):
        pdf.set_xy(MARGIN + 3, para_y)
        # multi_cell로 줄바꿈 처리
        lines_before = pdf.get_y()
        # 배경 먼저 칠하고 텍스트 올리기 위해 직접 그리기
        pdf.set_x(MARGIN + 3)
        pdf.multi_cell(TW - 6, 5.8, para, align="L")
        para_y = pdf.get_y() + (4 if i < len(slide["paras"]) - 1 else 0)

    body_end_y = para_y + PARA_PAD

    # 배경 사각형 소급 적용
    pdf.set_fill_color(*bg)
    pdf.rect(MARGIN, body_start_y, TW, body_end_y - body_start_y, style="F")

    # 텍스트를 배경 위에 다시 출력
    pdf.set_font("Malgun", size=10.5)
    pdf.set_text_color(*fg)
    para_y = body_start_y + PARA_PAD
    for i, para in enumerate(slide["paras"]):
        pdf.set_xy(MARGIN + 3, para_y)
        pdf.multi_cell(TW - 6, 5.8, para, align="L")
        para_y = pdf.get_y() + (4 if i < len(slide["paras"]) - 1 else 0)

    # 하단 구분선
    pdf.set_draw_color(*HAIR)
    pdf.line(MARGIN, body_end_y, MARGIN + TW, body_end_y)
    pdf.set_y(body_end_y + 3)

# ── 발표 시간 테이블 ─────────────────────────────────────────
if pdf.get_y() > 220:
    pdf.add_page()

pdf.set_y(pdf.get_y() + 4)
pdf.set_x(MARGIN)
pdf.set_font("Malgun", style="B", size=10)
pdf.set_text_color(*INK)
pdf.cell(TW, 6, "발표 시간 정리", ln=True)
pdf.set_y(pdf.get_y() + 2)

COL = [TW * 0.22, TW * 0.52, TW * 0.26]
HEADER_ROW_H = 7
ROW_H = 6.5

# 헤더
pdf.set_fill_color(*BLUE)
pdf.set_text_color(*WHITE)
pdf.set_font("Malgun", style="B", size=9)
pdf.set_x(MARGIN)
for i, hdr in enumerate(["슬라이드", "내용", "시간"]):
    pdf.cell(COL[i], HEADER_ROW_H, hdr, border=0, fill=True, align="C")
pdf.ln(HEADER_ROW_H)

# 데이터 행
for ri, row in enumerate(TIME_TABLE):
    is_last = ri == len(TIME_TABLE) - 1
    if is_last:
        pdf.set_fill_color(*DARK)
        pdf.set_text_color(*WHITE)
        pdf.set_font("Malgun", style="B", size=9)
    elif ri % 2 == 0:
        pdf.set_fill_color(*WHITE)
        pdf.set_text_color(*INK)
        pdf.set_font("Malgun", size=9)
    else:
        pdf.set_fill_color(*PARC)
        pdf.set_text_color(*INK)
        pdf.set_font("Malgun", size=9)

    pdf.set_x(MARGIN)
    pdf.cell(COL[0], ROW_H, row[0], border=0, fill=True, align="C")
    pdf.cell(COL[1], ROW_H, row[1], border=0, fill=True, align="L")
    pdf.cell(COL[2], ROW_H, row[2], border=0, fill=True, align="C")
    pdf.ln(ROW_H)

# ── 저장 ─────────────────────────────────────────────────────
pdf.output(str(DEST))
print("SUCCESS:", DEST)
