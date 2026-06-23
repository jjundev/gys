# -*- coding: utf-8 -*-
"""Render stepper_a4988_wiring.png from inline SVG via Playwright."""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PNG_PATH = os.path.join(HERE, "stepper_a4988_wiring.png")

W, H = 1100, 680

# Wire colors
W_RED12   = "#d9534f"  # +12V (thick)
W_BLACK   = "#1a1a1a"  # GND (motor / power return)
W_ORANGE  = "#f0a020"  # STEP
W_BLUE    = "#4a90d9"  # DIR
W_RED5V   = "#e85050"  # 5V logic
W_GRAY    = "#888"     # logic GND (dashed for common)
W_GREEN   = "#3aa14c"  # coil 1A (motor green)

SVG = f"""
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"
     font-family="Pretendard, 'Malgun Gothic', sans-serif">
  <defs>
    <style>
      .title  {{ font-size: 22px; font-weight: 700; fill: #111; }}
      .subt   {{ font-size: 13px; fill: #555; }}
      .meta   {{ font-size: 11px; fill: #888; }}
      .box-t  {{ font-size: 16px; font-weight: 700; fill: #111; }}
      .box-st {{ font-size: 11px; fill: #555; }}
      .pin    {{ font-size: 11px; font-weight: 600; fill: #111; }}
      .pin-s  {{ font-size: 10px; fill: #333; }}
      .lab    {{ font-size: 11px; fill: #111; }}
      .leg-t  {{ font-size: 13px; font-weight: 700; fill: #111; }}
      .leg    {{ font-size: 11px; fill: #222; }}
      .warn   {{ font-size: 11px; font-weight: 700; fill: #d9534f; }}
      .num    {{ font-size: 11px; font-weight: 700; fill: #fff; }}
    </style>
  </defs>

  <rect width="{W}" height="{H}" fill="#fafafa"/>

  <!-- ============== Title ============== -->
  <rect x="20" y="14" width="{W-40}" height="56" rx="8" fill="#fff" stroke="#ddd"/>
  <text class="title" x="{W/2}" y="40" text-anchor="middle">stepper_a4988 Arduino Uno 보드 연결도</text>
  <text class="subt"  x="{W/2}" y="58" text-anchor="middle">A4988 드라이버 + 17HS4401S NEMA 17 스텝모터 + 12V DC 외부 전원</text>
  <text class="meta"  x="{W-32}" y="66" text-anchor="end">stepper_a4988.ino / report.md</text>

  <!-- ============== Arduino Uno ============== -->
  <rect x="60" y="100" width="380" height="240" rx="14" fill="#cfe6ff" stroke="#4a90d9" stroke-width="2"/>
  <text class="box-t"  x="250" y="128" text-anchor="middle">Arduino Uno</text>
  <text class="box-st" x="250" y="146" text-anchor="middle">D2 = DIR 출력 · D3 = STEP 출력</text>

  <!-- power label -->
  <rect x="80" y="160" width="100" height="22" rx="4" fill="#fff" stroke="#bbb"/>
  <text class="pin-s" x="130" y="175" text-anchor="middle">전원 (POWER)</text>
  <!-- digital label -->
  <rect x="200" y="160" width="220" height="22" rx="4" fill="#fff" stroke="#bbb"/>
  <text class="pin-s" x="310" y="175" text-anchor="middle">디지털 (DIGITAL)</text>

  <!-- USB block -->
  <rect x="36" y="195" width="22" height="32" rx="2" fill="#aaa" stroke="#666"/>
  <text class="pin-s" x="47" y="215" text-anchor="middle" fill="#fff">USB</text>

  <!-- power pins (right side of POWER label, going right toward A4988) -->
  <circle cx="160" cy="210" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="172" y="214">5V</text>
  <circle cx="160" cy="234" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="172" y="238">GND</text>

  <!-- digital pins -->
  <circle cx="240" cy="280" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="240" y="304" text-anchor="middle">D2</text>
  <circle cx="290" cy="280" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="290" y="304" text-anchor="middle">D3</text>

  <!-- DC jack on Arduino (NOT used) -->
  <rect x="380" y="105" width="22" height="20" rx="2" fill="#000"/>
  <g>
    <line x1="377" y1="102" x2="405" y2="128" stroke="#d9534f" stroke-width="2"/>
    <line x1="405" y1="102" x2="377" y2="128" stroke="#d9534f" stroke-width="2"/>
  </g>
  <text class="warn" x="412" y="120">미사용</text>

  <!-- ============== A4988 driver ============== -->
  <rect x="600" y="100" width="220" height="240" rx="12" fill="#ffd6d6" stroke="#d9534f" stroke-width="2"/>
  <text class="box-t"  x="710" y="124" text-anchor="middle">A4988 드라이버</text>
  <text class="box-st" x="710" y="140" text-anchor="middle">VREF ≈ 0.5~0.7V (전류 제한)</text>

  <!-- A4988 LEFT pins (logic side) -->
  <circle cx="600" cy="170" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="610" y="174">VDD</text>
  <circle cx="600" cy="192" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="610" y="196">GND (로직)</text>
  <circle cx="600" cy="220" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="610" y="224">DIR</text>
  <circle cx="600" cy="242" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="610" y="246">STEP</text>

  <!-- RESET / SLEEP jumper -->
  <circle cx="600" cy="280" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin-s" x="610" y="284">RESET</text>
  <circle cx="600" cy="300" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin-s" x="610" y="304">SLEEP</text>
  <path d="M 595 280 Q 575 290, 595 300" stroke="#d9534f" stroke-width="2.5" fill="none"/>
  <text class="warn" x="555" y="294" text-anchor="end">단락</text>

  <!-- A4988 RIGHT pins (motor + VMOT) -->
  <circle cx="820" cy="170" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="810" y="174" text-anchor="end">VMOT</text>
  <circle cx="820" cy="192" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="810" y="196" text-anchor="end">GND (모터)</text>

  <circle cx="820" cy="234" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="810" y="238" text-anchor="end">2B</text>
  <circle cx="820" cy="254" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="810" y="258" text-anchor="end">2A</text>
  <circle cx="820" cy="278" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="810" y="282" text-anchor="end">1A</text>
  <circle cx="820" cy="300" r="5" fill="#fff" stroke="#444" stroke-width="1.5"/>
  <text class="pin" x="810" y="304" text-anchor="end">1B</text>

  <!-- ============== Motor 17HS4401S ============== -->
  <rect x="900" y="180" width="170" height="170" rx="14" fill="#fff3c4" stroke="#e0b020" stroke-width="2"/>
  <text class="box-t"  x="985" y="204" text-anchor="middle">17HS4401S</text>
  <text class="box-st" x="985" y="220" text-anchor="middle">NEMA 17 / 4선 바이폴라</text>

  <!-- shaft -->
  <circle cx="985" cy="290" r="22" fill="#fff" stroke="#e0b020" stroke-width="2"/>
  <line x1="985" y1="290" x2="1003" y2="278" stroke="#666" stroke-width="3"/>
  <text class="pin-s" x="985" y="335" text-anchor="middle">↻ 회전축</text>

  <!-- motor wire entry (left side) -->
  <circle cx="900" cy="234" r="4" fill="{W_BLUE}"/>
  <text class="pin-s" x="892" y="238" text-anchor="end">파</text>
  <circle cx="900" cy="254" r="4" fill="{W_RED12}"/>
  <text class="pin-s" x="892" y="258" text-anchor="end">빨</text>
  <circle cx="900" cy="278" r="4" fill="{W_GREEN}"/>
  <text class="pin-s" x="892" y="282" text-anchor="end">초</text>
  <circle cx="900" cy="300" r="4" fill="{W_BLACK}"/>
  <text class="pin-s" x="892" y="304" text-anchor="end">검</text>

  <!-- ============== DC adapter ============== -->
  <rect x="60" y="430" width="200" height="110" rx="10" fill="#d6f5d6" stroke="#4caf50" stroke-width="2"/>
  <text class="box-t"  x="160" y="455" text-anchor="middle">12V DC 어댑터</text>
  <text class="box-st" x="160" y="471" text-anchor="middle">+ DC 잭 터미널</text>
  <rect x="80" y="485" width="50" height="40" rx="4" fill="#fff" stroke="#666"/>
  <text class="pin-s" x="105" y="510" text-anchor="middle">DC 잭</text>
  <circle cx="180" cy="495" r="5" fill="{W_RED12}"/>
  <text class="pin" x="192" y="499">+ 12V</text>
  <circle cx="180" cy="520" r="5" fill="{W_BLACK}"/>
  <text class="pin" x="192" y="524">−  GND</text>

  <!-- ============== Capacitor ============== -->
  <rect x="370" y="430" width="220" height="110" rx="10" fill="#e8defc" stroke="#7e57c2" stroke-width="2"/>
  <text class="box-t"  x="480" y="455" text-anchor="middle">전해 커패시터</text>
  <text class="box-st" x="480" y="471" text-anchor="middle">100µF / 35V — VMOT 노이즈 흡수</text>
  <!-- cap body -->
  <rect x="440" y="490" width="80" height="40" rx="6" fill="#fff" stroke="#7e57c2"/>
  <text class="pin-s" x="450" y="514">+</text>
  <text class="pin-s" x="510" y="514" text-anchor="end">−</text>
  <line x1="510" y1="495" x2="510" y2="525" stroke="#888" stroke-width="2"/>
  <text class="pin-s" x="480" y="514" text-anchor="middle">CAP</text>
  <circle cx="400" cy="510" r="5" fill="{W_RED12}"/>
  <text class="pin" x="412" y="514">+</text>
  <circle cx="560" cy="510" r="5" fill="{W_BLACK}"/>
  <text class="pin" x="548" y="514" text-anchor="end">−</text>

  <!-- ============== WIRES ============== -->

  <!-- (3) Arduino 5V → A4988 VDD  (red logic, top routing) -->
  <path d="M 165 210 H 580 V 170 H 600" stroke="{W_RED5V}" stroke-width="2.5" fill="none"/>

  <!-- (4) Arduino GND(logic) → A4988 GND(logic) -->
  <path d="M 165 234 H 570 V 192 H 600" stroke="{W_GRAY}" stroke-width="2.5" fill="none"/>

  <!-- (1) D2 → DIR -->
  <path d="M 240 285 V 360 H 545 V 220 H 600" stroke="{W_BLUE}" stroke-width="2.5" fill="none"/>

  <!-- (2) D3 → STEP -->
  <path d="M 290 285 V 380 H 555 V 242 H 600" stroke="{W_ORANGE}" stroke-width="2.5" fill="none"/>

  <!-- (5) 12V (+) → 커패시터 (+) → A4988 VMOT  (red thick) -->
  <path d="M 185 495 H 400" stroke="{W_RED12}" stroke-width="3.5" fill="none"/>
  <path d="M 400 510 V 510 H 400" stroke="{W_RED12}" stroke-width="3.5" fill="none"/>
  <!-- cap (+) up to top rail then to VMOT -->
  <path d="M 400 510 V 410 H 850 V 170 H 820" stroke="{W_RED12}" stroke-width="3.5" fill="none"/>

  <!-- (6) DC잭 (−) → 커패시터 (−) → A4988 GND(motor)  (black thick) -->
  <path d="M 185 520 V 555 H 560" stroke="{W_BLACK}" stroke-width="3.5" fill="none"/>
  <path d="M 560 510 V 555" stroke="{W_BLACK}" stroke-width="3.5" fill="none"/>
  <!-- continue to VMOT GND -->
  <path d="M 560 555 H 870 V 192 H 820" stroke="{W_BLACK}" stroke-width="3.5" fill="none"/>

  <!-- (7) 공통 접지 (Arduino GND ↔ DC잭 GND) -->
  <path d="M 165 234 V 600 H 185 V 520" stroke="{W_GRAY}" stroke-width="2.5" fill="none" stroke-dasharray="6,4"/>

  <!-- (8) Motor coils -->
  <!-- 1B → 검 (black) -->
  <path d="M 824 300 H 900" stroke="{W_BLACK}" stroke-width="2.5" fill="none"/>
  <!-- 1A → 초 (green) -->
  <path d="M 824 278 H 900" stroke="{W_GREEN}" stroke-width="2.5" fill="none"/>
  <!-- 2A → 빨 (red) -->
  <path d="M 824 254 H 900" stroke="{W_RED12}" stroke-width="2.5" fill="none"/>
  <!-- 2B → 파 (blue) -->
  <path d="M 824 234 H 900" stroke="{W_BLUE}" stroke-width="2.5" fill="none"/>

  <!-- ============== Number badges ============== -->
  <g>
    <circle cx="450" cy="360" r="12" fill="#222"/><text class="num" x="450" y="364" text-anchor="middle">1</text>
    <circle cx="450" cy="380" r="12" fill="#222"/><text class="num" x="450" y="384" text-anchor="middle">2</text>
    <circle cx="380" cy="200" r="12" fill="#222"/><text class="num" x="380" y="204" text-anchor="middle">3</text>
    <circle cx="380" cy="244" r="12" fill="#222"/><text class="num" x="380" y="248" text-anchor="middle">4</text>
    <circle cx="300" cy="495" r="12" fill="#222"/><text class="num" x="300" y="499" text-anchor="middle">5</text>
    <circle cx="320" cy="555" r="12" fill="#222"/><text class="num" x="320" y="559" text-anchor="middle">6</text>
    <circle cx="155" cy="600" r="12" fill="#222"/><text class="num" x="155" y="604" text-anchor="middle">7</text>
    <circle cx="862" cy="266" r="12" fill="#222"/><text class="num" x="862" y="270" text-anchor="middle">8</text>
    <circle cx="565" cy="294" r="11" fill="#d9534f"/><text class="num" x="565" y="298" text-anchor="middle">!</text>
  </g>

  <!-- ============== Legend ============== -->
  <rect x="20" y="600" width="780" height="68" rx="8" fill="#f0f0f0" stroke="#ccc"/>
  <text class="leg-t" x="36" y="620">배선 범례</text>

  <g transform="translate(36,635)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">1</text>
    <text class="leg" x="22" y="10">D2 → A4988 DIR (방향)</text>
  </g>
  <g transform="translate(36,655)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">2</text>
    <text class="leg" x="22" y="10">D3 → A4988 STEP (펄스)</text>
  </g>

  <g transform="translate(220,635)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">3</text>
    <text class="leg" x="22" y="10">5V → A4988 VDD (로직)</text>
  </g>
  <g transform="translate(220,655)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">4</text>
    <text class="leg" x="22" y="10">Arduino GND → A4988 GND(로직)</text>
  </g>

  <g transform="translate(440,635)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">5</text>
    <text class="leg" x="22" y="10">12V (+) → 커패시터 (+) → VMOT</text>
  </g>
  <g transform="translate(440,655)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">6</text>
    <text class="leg" x="22" y="10">DC잭 (−) → 커패시터 (−) → GND(모터)</text>
  </g>

  <g transform="translate(640,635)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">7</text>
    <text class="leg" x="22" y="10">공통 접지 (점선)</text>
  </g>
  <g transform="translate(640,655)">
    <circle cx="6" cy="6" r="9" fill="#222"/><text class="num" x="6" y="10" text-anchor="middle">8</text>
    <text class="leg" x="22" y="10">모터 4선 → 1A/1B/2A/2B</text>
  </g>

  <!-- ============== Connection note ============== -->
  <rect x="810" y="600" width="270" height="68" rx="8" fill="#fff" stroke="#ccc"/>
  <text class="leg-t" x="826" y="620">연결 참고</text>
  <text class="leg"   x="826" y="638">• Arduino DC잭은 사용하지 않음.</text>
  <text class="leg"   x="826" y="652">• 12V는 별도 DC잭 터미널 → VMOT만.</text>
  <text class="warn"  x="826" y="666">• RESET ↔ SLEEP 단락 + 커패시터 극성 주의</text>
</svg>
"""

HTML = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<style>
  body {{ margin:0; padding:0; background: white; }}
  #wrap {{ width: {W}px; height: {H}px; }}
</style>
</head><body>
<div id="wrap">{SVG}</div>
</body></html>"""


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H},
                                device_scale_factor=2)
        page.set_content(HTML, wait_until="networkidle")
        page.locator("#wrap").screenshot(path=PNG_PATH, omit_background=False)
        browser.close()
    print(f"[OK] {PNG_PATH}")


if __name__ == "__main__":
    main()
