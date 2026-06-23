/*
 * gripper_test_cn0023.ino — Trotbot 그리퍼 테스트  [리프트 = CN0023 위치서보 / jog]
 * ====================================================================
 * ◆ 이 스케치의 시나리오
 *   기존 gripper_test.ino 에서 "그리퍼 위·아래(리프트)" 모터만
 *   FS5106R(연속회전) → CN0023(위치 서보, 0~180°)으로 교체한 버전.
 *   나머지(잡기 서보·시리얼 명령·캘리브 워크플로우)는 동일.
 *
 * ◆ 왜 제어 방식이 바뀌나? (★ 핵심 — 명세서의 "연속 vs 위치" 경고 지점)
 *   · 기존 FS5106R = 연속회전 서보:
 *       writeMicroseconds(us). 1500≈정지, 값=속도+방향. "올리는 동안 계속 상승".
 *   · CN0023 = 위치 서보(잡기 SG90류와 같은 계열):
 *       write(deg). 출력축이 0~180°만 돎 → "특정 각도로 가서 멈춤".
 *       → 연속 상승이 불가능하므로 "jog(점진)"로 같은 조작감을 재현한다:
 *         7 한 번 = 위로 한 칸(step°), 8 한 번 = 아래로 한 칸, 9 = 현재 높이 유지.
 *         step을 작게 두면 사실상 연속처럼 "원하는 높이"에 멈출 수 있다.
 *
 * ◆ 덤 — 위치 서보라 "폭주(runaway)"가 없다.
 *   명령을 안 줘도 마지막 각도에서 가만히 있다 → 리프트엔 비상정지 부담이 사라짐.
 *   (이 스케치에선 잡기·리프트 둘 다 위치 서보라 폭주 위험 자체가 없음)
 *
 * ◆ 제어: USB 시리얼 모니터(9600 baud)에서 한 글자씩.
 *   명령 문자는 최종 BT 프로토콜과 동일(5/6=잡기, 7/8/9=리프트).
 *   → BT 앱은 프로토콜 그대로. "탭=한 칸"이면 앱 무수정, "누르면 스르륵"이면
 *     리프트 버튼만 hold 동안 7/8을 반복 전송하면 됨(국소 수정).
 *
 * ◆ 전원: 서보 전류가 크다. 외부 5~6V로 서보 전원,
 *         아두이노 GND와 외부전원 GND를 반드시 공통 접지.
 *
 * ◆ 캘리브레이션 목표값 (위치 서보라 'us 정지값'은 더 이상 없음)
 *   · 리프트 down 한계각(LIFT_MIN) — 가장 낮출 때의 각도(잡기 높이)
 *   · 리프트 up   한계각(LIFT_MAX) — 가장 올릴 때의 각도(운반 높이)
 *   · jog step  (LIFT_STEP)        — 한 번 누를 때 움직이는 각도
 *   · 잡기 open / close 각도        — 기존과 동일
 *
 * ───────────────────────── 시리얼 명령 ─────────────────────────
 *   [잡기 — 위치 서보, BT 프로토콜과 동일]
 *     5 = 닫기(잡기)     6 = 열기(놓기)
 *   [리프트 — 위치 서보 jog, BT 프로토콜과 동일]
 *     7 = 한 칸 올림     8 = 한 칸 내림     9 = 현재 높이 유지
 *   [캘리브레이션]
 *     c     = 대상 순환 (down한계 → up한계 → step → open각 → close각 → 나가기)
 *     - / = = 미세 조정      [ / ] = 거친 조정      p = 상수 출력
 *   [안전]
 *     space 또는 x = 현재 높이 유지(리프트 폭주 없음)   ? = 메뉴 다시 보기
 * ====================================================================
 */

#include <Servo.h>

// ── 핀 (명세서와 동일 / 테스트 배선이 곧 최종 배선) ──
const int PIN_LIFT = 5;      // CN0023 위치 서보 (위·아래)  ← 기존 FS5106R 자리
const int PIN_GRAB = 4;      // 위치 서보 (개폐)

// ── 리프트(위치 서보) 각도 (deg) — jog 점진 제어 ──
int lift_min   = 30;         // ★ 캘리브 대상: down 한계각 (가장 낮은 위치)
int lift_max   = 150;        // ★ 캘리브 대상: up 한계각 (가장 높은 위치)
int lift_step  = 5;          // ★ 캘리브 대상: 한 번 누를 때 이동 각도(deg)
int lift_angle;              // 현재 리프트 각도(런타임 상태). setup()에서 시작 높이로 초기화.

// ── 잡기(위치 서보) 각도 (deg) ──
int grab_open  = 90;         // ★ 캘리브레이션 대상 (완전 열림)
int grab_close = 20;         // ★ 캘리브레이션 대상 (파지)

Servo gripLift, gripGrab;

// 캘리브레이션 대상 상태
enum CalTarget { CAL_NONE, CAL_LIFT_MIN, CAL_LIFT_MAX, CAL_STEP, CAL_OPEN, CAL_CLOSE };
CalTarget cal = CAL_NONE;

// ── 저수준 구동 ──
void liftApply()   { gripLift.write(constrain(lift_angle, lift_min, lift_max)); }
void liftUp()      { lift_angle = min(lift_angle + lift_step, lift_max); liftApply(); }  // 7: 한 칸 위
void liftDown()    { lift_angle = max(lift_angle - lift_step, lift_min); liftApply(); }  // 8: 한 칸 아래
void liftHold()    { liftApply(); }                                                      // 9: 현재 각도 유지(위치서보는 자동 유지)
void grab(int deg) { gripGrab.write(constrain(deg, 0, 180)); }

// ── 캘리브레이션: 대상 순환 ──
void calCycle() {
  switch (cal) {
    case CAL_NONE:
      cal = CAL_LIFT_MIN;  lift_angle = lift_min; liftApply();
      Serial.println(F("[CALIB] LIFT down-limit(deg) -> servo at lowest pos, adjust"));
      break;
    case CAL_LIFT_MIN:
      cal = CAL_LIFT_MAX;  lift_angle = lift_max; liftApply();
      Serial.println(F("[CALIB] LIFT up-limit(deg)   -> servo at highest pos, adjust"));
      break;
    case CAL_LIFT_MAX:
      cal = CAL_STEP;
      Serial.println(F("[CALIB] LIFT jog step(deg)   -> travel per 7/8 press"));
      break;
    case CAL_STEP:
      cal = CAL_OPEN;  grab(grab_open);
      Serial.println(F("[CALIB] GRAB open(deg)  -> adjust to max open w/o buzz"));
      break;
    case CAL_OPEN:
      cal = CAL_CLOSE; grab(grab_close);
      Serial.println(F("[CALIB] GRAB close(deg) -> adjust to grip w/o strain"));
      break;
    default:
      cal = CAL_NONE;  liftHold();
      Serial.println(F("[CALIB] exit"));
      break;
  }
}

// ── 캘리브레이션: 현재 대상 값 조정 (dir = +1/-1, coarse = 거친조정 여부) ──
void calAdjust(int dir, bool coarse) {
  switch (cal) {
    case CAL_LIFT_MIN:                                    // down한계 — up한계를 못 넘게
      lift_min = constrain(lift_min + dir * (coarse ? 5 : 1), 0, lift_max);
      lift_angle = lift_min; liftApply();
      Serial.print(F("lift_min = ")); Serial.println(lift_min);
      break;
    case CAL_LIFT_MAX:                                    // up한계 — down한계 밑으로 안 가게
      lift_max = constrain(lift_max + dir * (coarse ? 5 : 1), lift_min, 180);
      lift_angle = lift_max; liftApply();
      Serial.print(F("lift_max = ")); Serial.println(lift_max);
      break;
    case CAL_STEP:
      lift_step = constrain(lift_step + dir * (coarse ? 5 : 1), 1, 45);
      Serial.print(F("lift_step = ")); Serial.println(lift_step);
      break;
    case CAL_OPEN:
      grab_open = constrain(grab_open + dir * (coarse ? 5 : 1), 0, 180); grab(grab_open);
      Serial.print(F("grab_open = ")); Serial.println(grab_open);
      break;
    case CAL_CLOSE:
      grab_close = constrain(grab_close + dir * (coarse ? 5 : 1), 0, 180); grab(grab_close);
      Serial.print(F("grab_close = ")); Serial.println(grab_close);
      break;
    default:
      Serial.println(F("(press 'c' to enter calibration first)"));
      break;
  }
}

void printConstants() {
  Serial.println(F("---- paste into final/arduino (CN0023 lift) ----"));
  Serial.print(F("const int LIFT_MIN   = ")); Serial.print(lift_min);   Serial.println(F(";  // down limit (deg)"));
  Serial.print(F("const int LIFT_MAX   = ")); Serial.print(lift_max);   Serial.println(F(";  // up limit (deg)"));
  Serial.print(F("const int LIFT_STEP  = ")); Serial.print(lift_step);  Serial.println(F(";  // jog per press (deg)"));
  Serial.print(F("const int GRAB_OPEN  = ")); Serial.print(grab_open);  Serial.println(F(";"));
  Serial.print(F("const int GRAB_CLOSE = ")); Serial.print(grab_close); Serial.println(F(";"));
  Serial.println(F("------------------------------------------------"));
}

void printMenu() {
  Serial.println(F("=== Trotbot GRIPPER test  (LIFT = CN0023 position servo, jog) ==="));
  Serial.println(F(" GRAB : 5 close   6 open                  (position servo, deg)"));
  Serial.println(F(" LIFT : 7 up-step   8 down-step   9 hold  (position servo, jog deg)"));
  Serial.println(F(" CALIB: c next(min/max/step/open/close)  -/= fine  [/] coarse  p print"));
  Serial.println(F(" SAFE : space or x = hold lift (no runaway)    ? menu"));
}

void handleChar(char c) {
  switch (c) {
    // 잡기 (위치 서보) — BT 프로토콜과 동일
    case '5': grab(grab_close); Serial.println(F("GRAB close")); break;
    case '6': grab(grab_open);  Serial.println(F("GRAB open"));  break;
    // 리프트 (위치 서보 jog) — BT 프로토콜과 동일
    case '7': liftUp();   Serial.print(F("LIFT up   -> ")); Serial.println(lift_angle); break;
    case '8': liftDown(); Serial.print(F("LIFT down -> ")); Serial.println(lift_angle); break;
    case '9': liftHold(); Serial.print(F("LIFT hold -> ")); Serial.println(lift_angle); break;
    // 캘리브레이션
    case 'c': calCycle();              break;
    case '+': case '=': calAdjust(+1, false); break;   // '='는 shift 없이 누르기용
    case '-': case '_': calAdjust(-1, false); break;
    case ']': calAdjust(+1, true);     break;
    case '[': calAdjust(-1, true);     break;
    case 'p': printConstants();        break;
    // 안전 — 위치 서보라 폭주 없음. 현재 높이 유지 + 캘리브 종료.
    case ' ': case 'x': case 'X':
      liftHold(); cal = CAL_NONE;
      Serial.println(F("*** HOLD lift (position servo: no runaway) ***"));
      break;
    case '?': case 'h': printMenu(); break;
    case '\n': case '\r': break;       // 줄바꿈 무시
    default:
      Serial.print(F("unknown: ")); Serial.println(c);
      break;
  }
}

void setup() {
  Serial.begin(9600);
  gripLift.attach(PIN_LIFT);
  gripGrab.attach(PIN_GRAB);
  lift_angle = constrain((lift_min + lift_max) / 2, lift_min, lift_max);  // 중간 높이에서 시작
  liftApply();         // 리프트를 시작 높이로
  grab(grab_open);     // 그리퍼 열림으로 시작 (안전: 물려 있지 않음)
  delay(300);
  Serial.println(F("Trotbot gripper_test (CN0023 lift, jog) ready  [external 5~6V + common GND!]"));
  printMenu();
}

void loop() {
  if (Serial.available()) handleChar((char)Serial.read());
}
