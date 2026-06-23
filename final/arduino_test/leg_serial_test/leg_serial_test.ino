/*
 * leg_test.ino — Trotbot 다리(주행) 단독 테스트   [BT 없음 / 시리얼 제어]
 * ====================================================================
 * 하드웨어: FS5106R 연속회전 서보 2개
 *           좌측 다리 → D9,  우측 다리 → D8   (명세서 핀과 동일)
 *
 * ◆ 연속회전 서보란?
 *   writeMicroseconds(us) 로 "회전 속도 + 방향"을 준다 (각도가 아님!).
 *     1500us 부근 = 정지 / 값이 커지면 한 방향 / 작아지면 반대 방향.
 *     1500에서 멀어질수록 빠르게 돈다.
 *   ★ 진짜 정지값은 1500이 아닐 수 있다 → 캘리브레이션('c')으로 실측해
 *     멈추는 us 값을 찾고, 그 값을 최종 코드(final/arduino)에 박아 넣는다.
 *
 * ◆ 제어: USB 시리얼 모니터(9600 baud)에서 한 글자씩 전송.
 *   주행 명령은 최종 BT 프로토콜과 "같은 문자"(1/2/3/4/0)를 쓴다.
 *   → 여기서 검증한 동작이 그대로 실전 BT 코드로 이어진다.
 *
 * ◆ 전원: FS5106R는 전류가 크다(스톨 시 1A+). 외부 5~6V로 서보 전원을 주고,
 *         아두이노 GND와 외부전원 GND를 반드시 공통 접지할 것.
 *
 * ───────────────────────── 시리얼 명령 ─────────────────────────
 *   [주행 — BT 프로토콜과 동일]
 *     1 = 전진    2 = 후진    3 = 우회전    4 = 좌회전    0 = 정지
 *   [단독 서보 — 각 다리 회전 방향 확인]
 *     q / a = 좌측 다리 정 / 역      w / s = 우측 다리 정 / 역
 *   [캘리브레이션 — 정지값 us 찾기]
 *     c     = 대상 순환 (좌 → 우 → 나가기)
 *     - / = = ±2us  미세 조정        [ / ] = ±20us 거친 조정
 *     p     = 붙여넣기용 상수 출력
 *   [안전]
 *     space 또는 x = 전부 즉시 정지(비상)        ? = 메뉴 다시 보기
 * ====================================================================
 */

#include <Servo.h>

// ── 핀 (명세서와 동일) ──
const int PIN_LEG_L = 9;
const int PIN_LEG_R = 8;

// ── 연속회전 서보 펄스폭 (us) ──
int legL_stop = 1470;        // 캘리브 실측값 (좌측 다리 정지값 · 재캘리브 시 출발점)
int legR_stop = 1470;        // 캘리브 실측값 (우측 다리 정지값 · 재캘리브 시 출발점)
const int SPEED  = 200;      // 주행 속도 = 정지값 기준 ±이 값(us). 키우면 빨라짐
const int FINE   = 2;        // 캘리브 미세 조정폭 (us)
const int COARSE = 20;       // 캘리브 거친 조정폭 (us)

Servo motorL, motorR;

// 캘리브레이션 대상 상태
enum CalTarget { CAL_NONE, CAL_LEFT, CAL_RIGHT };
CalTarget cal = CAL_NONE;

// ── 저수준 구동: dir = +1(정) / 0(정지) / -1(역) ──
void legLeft(int dir)  { motorL.writeMicroseconds(legL_stop + dir * SPEED); }
void legRight(int dir) { motorR.writeMicroseconds(legR_stop + dir * SPEED); }

void stopAll() {
  motorL.writeMicroseconds(legL_stop);
  motorR.writeMicroseconds(legR_stop);
}

// ── 캘리브레이션: 대상 순환 ──
void calCycle() {
  stopAll();
  switch (cal) {
    case CAL_NONE:
      cal = CAL_LEFT;  motorL.writeMicroseconds(legL_stop);
      Serial.println(F("[CALIB] LEFT leg  -> adjust until it STOPS rotating"));
      break;
    case CAL_LEFT:
      cal = CAL_RIGHT; motorR.writeMicroseconds(legR_stop);
      Serial.println(F("[CALIB] RIGHT leg -> adjust until it STOPS rotating"));
      break;
    default:
      cal = CAL_NONE;
      Serial.println(F("[CALIB] exit"));
      break;
  }
}

// ── 캘리브레이션: 현재 대상 값 조정 ──
void calAdjust(int delta) {
  if (cal == CAL_LEFT) {
    legL_stop += delta; motorL.writeMicroseconds(legL_stop);
    Serial.print(F("legL_stop = ")); Serial.println(legL_stop);
  } else if (cal == CAL_RIGHT) {
    legR_stop += delta; motorR.writeMicroseconds(legR_stop);
    Serial.print(F("legR_stop = ")); Serial.println(legR_stop);
  } else {
    Serial.println(F("(press 'c' to enter calibration first)"));
  }
}

void printConstants() {
  Serial.println(F("---- paste into final/arduino ----"));
  Serial.print(F("const int LEG_L_STOP = ")); Serial.print(legL_stop); Serial.println(F(";"));
  Serial.print(F("const int LEG_R_STOP = ")); Serial.print(legR_stop); Serial.println(F(";"));
  Serial.println(F("----------------------------------"));
}

void printMenu() {
  Serial.println(F("=== Trotbot LEG test ==="));
  Serial.println(F(" DRIVE: 1 fwd  2 back  3 turnR  4 turnL  0 stop"));
  Serial.println(F(" SOLO : q/a left f/r    w/s right f/r"));
  Serial.println(F(" CALIB: c next   -/= fine(2us)   [/] coarse(20us)   p print"));
  Serial.println(F(" SAFE : space or x = STOP ALL    ? menu"));
  Serial.println(F(" (continuous servo: ~1500us=stop; calibrate the TRUE stop!)"));
}

void handleChar(char c) {
  switch (c) {
    // 주행 (BT 프로토콜과 동일) — 좌우 미러배치라 전진은 서로 반대 방향
    case '1': legLeft(+1); legRight(-1); Serial.println(F("FORWARD"));    break;
    case '2': legLeft(-1); legRight(+1); Serial.println(F("BACKWARD"));   break;
    case '3': legLeft(+1); legRight(+1); Serial.println(F("TURN RIGHT")); break;
    case '4': legLeft(-1); legRight(-1); Serial.println(F("TURN LEFT"));  break;
    case '0': stopAll();                 Serial.println(F("STOP"));       break;
    // 단독 서보
    case 'q': legLeft(+1);  Serial.println(F("left fwd"));  break;
    case 'a': legLeft(-1);  Serial.println(F("left rev"));  break;
    case 'w': legRight(+1); Serial.println(F("right fwd")); break;
    case 's': legRight(-1); Serial.println(F("right rev")); break;
    // 캘리브레이션
    case 'c': calCycle();          break;
    case '+': case '=': calAdjust(+FINE);   break;   // '='는 shift 없이 누르기용
    case '-': case '_': calAdjust(-FINE);   break;
    case ']': calAdjust(+COARSE);  break;
    case '[': calAdjust(-COARSE);  break;
    case 'p': printConstants();    break;
    // 안전
    case ' ': case 'x': case 'X':
      stopAll(); cal = CAL_NONE;
      Serial.println(F("*** EMERGENCY STOP ***"));
      break;
    case '?': case 'h': printMenu(); break;
    case '\n': case '\r': break;     // 줄바꿈 무시
    default:
      Serial.print(F("unknown: ")); Serial.println(c);
      break;
  }
}

void setup() {
  Serial.begin(9600);
  motorL.attach(PIN_LEG_L);
  motorR.attach(PIN_LEG_R);
  stopAll();              // 부팅 시 정지 상태로 시작 (안전)
  delay(300);
  Serial.println(F("Trotbot leg_test ready (external 5~6V + common GND!)"));
  printMenu();
}

void loop() {
  if (Serial.available()) handleChar((char)Serial.read());
}
