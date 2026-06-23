from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# 한국어 폰트 등록 (Malgun Gothic - Windows 기본)
pdfmetrics.registerFont(TTFont("Malgun", "C:/Windows/Fonts/malgun.ttf"))
pdfmetrics.registerFont(TTFont("MalgunBold", "C:/Windows/Fonts/malgunbd.ttf"))

OUTPUT = "C:/Users/Hyunjun/Desktop/현준대학/지융디/블루투스 발표/발표대본.pdf"

doc = SimpleDocTemplate(
    OUTPUT,
    pagesize=A4,
    leftMargin=25*mm,
    rightMargin=25*mm,
    topMargin=25*mm,
    bottomMargin=20*mm,
)

W, H = A4

# ── 스타일 ──────────────────────────────────────────
def s(name, **kw):
    base = dict(fontName="Malgun", fontSize=10, leading=18, textColor=colors.black)
    base.update(kw)
    return ParagraphStyle(name, **base)

ST_TITLE     = s("title",    fontName="MalgunBold", fontSize=18, leading=26, spaceAfter=2*mm)
ST_SUBTITLE  = s("subtitle", fontSize=10, textColor=colors.HexColor("#555555"), spaceAfter=8*mm)
ST_SLIDE_HDR = s("slide_hdr", fontName="MalgunBold", fontSize=11, leading=18,
                 spaceBefore=6*mm, spaceAfter=2*mm)
ST_TIME      = s("time",     fontSize=9, textColor=colors.HexColor("#888888"), spaceAfter=3*mm)
ST_NOTE      = s("note",     fontSize=9, textColor=colors.HexColor("#888888"),
                 fontName="Malgun", spaceAfter=3*mm)
ST_BODY      = s("body",     fontSize=10, leading=20, spaceAfter=1*mm)
ST_BOLD_BODY = s("bold_body", fontName="MalgunBold", fontSize=10, leading=20)
ST_TABLE_H   = s("table_h",  fontName="MalgunBold", fontSize=9, leading=14, textColor=colors.black)
ST_TABLE_B   = s("table_b",  fontSize=9, leading=14)

def P(text, style=None):
    return Paragraph(text, style or ST_BODY)

def bold(text):
    return f'<font name="MalgunBold">{text}</font>'

# ── 내용 ──────────────────────────────────────────
story = []

# 제목
story.append(P("발표 대본", ST_TITLE))
story.append(P("블루투스란? (HC05 포함)", ST_SUBTITLE))
story.append(HRFlowable(width="100%", thickness=1, color=colors.black))
story.append(Spacer(1, 6*mm))

# ── 슬라이드 1
story.append(P("[ 슬라이드 1 — 표지 ]", ST_SLIDE_HDR))
story.append(P("발표 시작 전 표지 띄워 놓기", ST_NOTE))
story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc")))
story.append(Spacer(1, 4*mm))

# ── 슬라이드 2
story.append(P("[ 슬라이드 2 — 블루투스 개념 ]", ST_SLIDE_HDR))
story.append(P("0:00 ~ 0:45", ST_TIME))
story.append(P("선 없이 스마트폰으로 아두이노를 제어하고 싶을 때, 가장 먼저 떠오르는 게 블루투스입니다."))
story.append(Spacer(1, 3*mm))
story.append(P(f"블루투스는 {bold('2.4GHz ISM 대역')}을 사용하는 단거리 무선 통신 기술입니다."))
story.append(P("통신 범위는 보통 10m에서 최대 100m 정도이고,"))
story.append(P("우리가 매일 쓰는 무선 이어폰, 키보드, 스마트워치가 모두 이 방식으로 작동합니다."))
story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc")))
story.append(Spacer(1, 4*mm))

# ── 슬라이드 3
story.append(P("[ 슬라이드 3 — HC05 모듈 ]", ST_SLIDE_HDR))
story.append(P("0:45 ~ 1:30", ST_TIME))
story.append(P("HC05는 블루투스 통신을 아두이노에 쉽게 붙일 수 있게 해주는 모듈입니다."))
story.append(Spacer(1, 3*mm))
story.append(P(f"아두이노와는 {bold('UART 방식')}, 즉 TX와 RX 핀으로 연결합니다."))
story.append(P("이때 아두이노의 TX는 HC05의 RX에, 아두이노의 RX는 HC05의 TX에 연결해야 합니다."))
story.append(P(f"{bold('교차 연결')}이 핵심입니다."))
story.append(Spacer(1, 3*mm))
story.append(P(f"스마트폰과 페어링할 때 기본 비밀번호는 {bold('1234')}입니다."))
story.append(P(f"또한 HC05는 {bold('마스터와 슬레이브 모드 전환')}이 가능해서,"))
story.append(P("모듈끼리 직접 통신하는 구성도 만들 수 있습니다."))
story.append(HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#cccccc")))
story.append(Spacer(1, 4*mm))

# ── 슬라이드 4
story.append(P("[ 슬라이드 4 — 활용 예시 + 클로징 ]", ST_SLIDE_HDR))
story.append(P("1:30 ~ 2:00", ST_TIME))
story.append(P("활용 예시로는, 스마트폰 앱에서 버튼을 누르면"))
story.append(P("문자열이 HC05를 거쳐 아두이노로 전달되고,"))
story.append(P("그 신호로 LED를 켜거나 모터를 제어할 수 있습니다."))
story.append(Spacer(1, 3*mm))
story.append(P("마지막으로 한 가지 팁을 드리면,"))
story.append(P(f"HC05를 처음 연결할 때 가장 흔한 실수가 {bold('TX/RX 교차 연결을 빠뜨리는 것')}입니다."))
story.append(P(f"아두이노 TX → HC05 RX, 반드시 기억해 두세요."))
story.append(Spacer(1, 3*mm))
story.append(P(f"{bold('이상입니다.')}"))
story.append(Spacer(1, 8*mm))

# ── 시간 배분 표
story.append(HRFlowable(width="100%", thickness=1, color=colors.black))
story.append(Spacer(1, 4*mm))
story.append(P("시간 배분 요약", ST_SLIDE_HDR))
story.append(Spacer(1, 2*mm))

table_data = [
    [P("구간", ST_TABLE_H), P("내용", ST_TABLE_H), P("시간", ST_TABLE_H)],
    [P("오프닝", ST_TABLE_B), P("문제 제시", ST_TABLE_B), P("0:00 ~ 0:15", ST_TABLE_B)],
    [P("블루투스 개념", ST_TABLE_B), P("2.4GHz, 활용 기기", ST_TABLE_B), P("0:15 ~ 0:45", ST_TABLE_B)],
    [P("HC05 설명", ST_TABLE_B), P("UART, 교차 연결, 1234, 마스터/슬레이브", ST_TABLE_B), P("0:45 ~ 1:30", ST_TABLE_B)],
    [P("활용 + 클로징", ST_TABLE_B), P("흐름 예시, TX/RX 팁", ST_TABLE_B), P("1:30 ~ 2:00", ST_TABLE_B)],
]

col_w = [(W - 50*mm) * r for r in [0.22, 0.52, 0.26]]
tbl = Table(table_data, colWidths=col_w)
tbl.setStyle(TableStyle([
    ("BACKGROUND",  (0,0), (-1,0), colors.black),
    ("TEXTCOLOR",   (0,0), (-1,0), colors.white),
    ("FONTNAME",    (0,0), (-1,0), "MalgunBold"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f5f5f5")]),
    ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#cccccc")),
    ("TOPPADDING",  (0,0), (-1,-1), 4),
    ("BOTTOMPADDING",(0,0), (-1,-1), 4),
    ("LEFTPADDING", (0,0), (-1,-1), 6),
]))
story.append(tbl)

doc.build(story)
print(f"PDF 생성 완료: {OUTPUT}")
