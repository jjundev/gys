/*
 * trotbot.ino — Trotbot 통합 제어 (Bluetooth)   [최종 BT 제어 코드]
 * ====================================================================
 * 4족 보행(Klann) + 링키지 그리퍼를 HC-05 블루투스로 원격 제어한다.
 * Android 앱이 단일 문자(0~9)를 보내면 해당 서보를 구동하는 단방향 RC 구조.
 *
 * ◆ 서보 4개 — 제어 타입이 2종류! (혼동하면 반드시 버그)
 *   · 좌/우 다리   → FS5106R 연속회전 서보   (D9 / D8)
 *       writeMicroseconds(us): 1500 부근=정지, 값=속도+방향. "멈춰" 안 주면 계속 돈다.
 *   · 그리퍼 리프트 → CN0023 위치 서보        (D5)   ← 원래 FS5106R 쓰려다 부족해 대체
 *       write(deg): 0~180° 목표 각도로 가서 멈춤. jog(7/8 = ±step°)로 높이 제어. 폭주 없음.
 *   · 그리퍼 잡기   → 위치 서보(SG90류)       (D4)
 *       write(deg): 개폐 각도로 가서 유지.
 *
 * ◆ 통신: HC-05(SPP) ↔ SoftwareSerial(D2=RX, D3=TX), 9600 baud.
 *   D3(아두이노 TX) → HC-05 RX 는 분압(5V→3.3V) 권장.
 *
 * ◆ 전원: 다리 FS5106R 2개 + 리프트 CN0023은 전류가 크다(스톨 1A+).
 *   외부 5~6V로 서보 전원, 아두이노 GND와 외부전원 GND를 반드시 공통 접지.
 *
 * ◆ ★ 상수는 final/arduino_test 캘리브레이션('p' 출력)에서 추출해 교체한다.
 *   - 다리 정지 µs : leg_test              → LEG_L_STOP / LEG_R_STOP
 *   - 리프트 각도  : gripper_test_cn0023   → LIFT_MIN / LIFT_MAX / LIFT_STEP
 *   - 잡기 각도    : gripper_test_cn0023   → GRAB_OPEN / GRAB_CLOSE
 *
 * ───────────────────── BT 프로토콜 (단일 문자 · 앱과 동일) ─────────────────────
 *   주행  : 1 전진   2 후진   3 우회전   4 좌회전   0 다리 정지
 *   잡기  : 5 닫기(잡기)      6 열기(놓기)
 *   리프트: 7 올림(jog +step) 8 내림(jog −step)   9 위치 유지
 *   위상  : L 좌다리 넛지   R 우다리 넛지  (뒤처진 다리를 짧게 가속해 위상 정렬)
 * ====================================================================
 */

#include <SoftwareSerial.h>
#include <Servo.h>

SoftwareSerial BT(2, 3);     // D2=RX(←HC-05 TX), D3=TX(→HC-05 RX, 분압 권장)

Servo legL, legR;            // FS5106R 좌·우 다리 (연속회전)
Servo gripLift;              // CN0023 그리퍼 위아래 (위치 서보 jog)
Servo gripGrab;              // 위치 서보 — 잡기

// ── 핀 (명세서와 동일) ──
const int PIN_LEG_L = 9;
const int PIN_LEG_R = 8;
const int PIN_LIFT  = 5;
const int PIN_GRAB  = 4;

// ── 캘리브레이션 실측값 (arduino_test에서 추출해 교체) ──
const int LEG_L_STOP = 1470;   // 좌다리 정지 µs — 캘리브 실측 (leg_test)
const int LEG_R_STOP = 1470;   // 우다리 정지 µs — 캘리브 실측 (leg_test)
const int LEG_SPEED  = 200;    //   다리 속도 (정지값 기준 ±µs)

const int LIFT_MIN   = 30;     // ★ 리프트 down 한계각 (deg)  (gripper_test_cn0023)
const int LIFT_MAX   = 145;    // ★ 리프트 up   한계각 (deg) — gripper_bt_test와 통일(기구 한계 실측 후 재조정)
const int LIFT_STEP  = 5;      // ★ 리프트 jog 한 칸  (deg)

const int GRAB_OPEN  = 90;     // ★ 잡기 열림 각도 (deg)
const int GRAB_CLOSE = 40;     // ★ 잡기 파지 각도 (deg) — 스톨 여유 중간값, 실측 캘리브 권장

int lift_angle = (LIFT_MIN + LIFT_MAX) / 2;   // 리프트 현재 각도(런타임 상태)
int grab_angle = GRAB_OPEN;                   // 잡기 현재 각도(런타임 상태)

// UP/DOWN 방향별 독립 쓰로틀 — 연타·과속 방지, MAX 도달 후 즉각 DOWN 탈출 보장 (gripper_bt_test 이식)
const unsigned long LIFT_CMD_INTERVAL = 50;   // ms
unsigned long lastLiftUpCmd   = 0;
unsigned long lastLiftDownCmd = 0;

// ── 다리 런타임 상태 ──
int legL_dir = 0, legR_dir = 0;   // 베이스 방향(-1/0/+1) — 넛지 후 이 방향으로 복귀

// ── 순간 넛지(위상 정렬): 뒤처진 다리를 짧게 가속 ──
char          nudgeLeg    = 0;    // 0=없음, 'L'/'R' = 넛지 중인 다리
unsigned long nudgeStart  = 0;    // 넛지 시작 시각(ms)
const int           NUDGE_BOOST = 120;   // 넛지 동안 LEG_SPEED에 더하는 µs(가속량)  ← 튜닝
const unsigned long NUDGE_MS    = 350;   // 넛지 1회 지속시간(ms)                    ← 튜닝

// ── 저수준 구동 ──
// 베이스 방향(legL_dir/legR_dir)에 넛지 가속을 얹어 두 다리에 한 번에 적용한다.
// 좌다리는 장착방향 보정으로 부호 반전(−), 우다리는 정상(+). dir=0이면 정지값 그대로.
void applyLegs() {
  int dirL = legL_dir, spdL = LEG_SPEED;
  int dirR = legR_dir, spdR = LEG_SPEED;

  // 넛지는 "이미 도는 다리"에만 가속을 얹는다. 정지(dir==0) 중엔 무시 —
  // 파지 직전 등 정밀 정지 상황에서 넛지 탭이 0.35s 전진 lurch를 내는 footgun 차단.
  if (nudgeLeg == 'L' && dirL != 0) spdL += NUDGE_BOOST;
  if (nudgeLeg == 'R' && dirR != 0) spdR += NUDGE_BOOST;

  legL.writeMicroseconds(LEG_L_STOP - dirL * spdL);   // 좌: 부호 반전 보정 (leg_bt_test 검증)
  legR.writeMicroseconds(LEG_R_STOP + dirR * spdR);   // 우: 정상
}

// 넛지 시작 — leg = 'L' 또는 'R'. 재호출 시 타이머 갱신·대상 교체(한 번에 한쪽만).
void startNudge(char leg) {
  nudgeLeg   = leg;
  nudgeStart = millis();
  applyLegs();
}

// 넛지 종료 체크(논블로킹) — 매 loop 호출. millis() 오버플로 안전(빼기 비교).
void updateNudge() {
  if (nudgeLeg && (millis() - nudgeStart >= NUDGE_MS)) {
    nudgeLeg = 0;
    applyLegs();                     // 베이스 방향(정상 속도)으로 복귀
  }
}

// 위치서보(리프트) jog: 현재 각도에서 ±step, 한계 내로 clamp 후 적용
// 한계각 도달 시 같은 각도 반복 write 차단 (gripper_bt_test 이식)
void liftUp() {
  int next = min(lift_angle + LIFT_STEP, LIFT_MAX);
  if (next == lift_angle) return;
  lift_angle = next;
  gripLift.write(lift_angle);
}
void liftDown() {
  int next = max(lift_angle - LIFT_STEP, LIFT_MIN);
  if (next == lift_angle) return;
  lift_angle = next;
  gripLift.write(lift_angle);
}

void setup() {
  BT.begin(9600);
  legL.attach(PIN_LEG_L);
  legR.attach(PIN_LEG_R);
  gripLift.attach(PIN_LIFT);
  gripGrab.attach(PIN_GRAB);

  legL_dir = 0; legR_dir = 0;     // 다리 정지로 시작
  applyLegs();
  gripLift.write(lift_angle);     // 리프트 시작 높이(중간)
  gripGrab.write(GRAB_OPEN);      // 그리퍼 열림으로 시작 (안전: 물려 있지 않음)
}

void loop() {
  updateNudge();                  // 넛지 만료 체크(BT 없어도 매 루프) — 논블로킹

  if (!BT.available()) return;
  switch (BT.read()) {
    // 주행 — 좌우 미러배치라 전진은 두 서보가 서로 반대 방향
    case '1': legL_dir=+1; legR_dir=-1; applyLegs(); break;  // 전진
    case '2': legL_dir=-1; legR_dir=+1; applyLegs(); break;  // 후진
    case '3': legL_dir=+1; legR_dir=+1; applyLegs(); break;  // 우회전 (제자리 차동)
    case '4': legL_dir=-1; legR_dir=-1; applyLegs(); break;  // 좌회전 (제자리 차동)
    case '0': legL_dir=0;  legR_dir=0;  nudgeLeg=0; applyLegs(); break;  // 정지(넛지보다 우선)

    // 그리퍼 잡기 (위치 서보) — 탭, 위치 유지
    case '5': grab_angle = GRAB_CLOSE; gripGrab.write(grab_angle); break;  // 잡기
    case '6': grab_angle = GRAB_OPEN;  gripGrab.write(grab_angle); break;  // 놓기

    // 리프트 (CN0023 위치 서보 jog) — 폭주 없음, UP/DOWN 독립 쓰로틀 (gripper_bt_test 이식)
    case '7': {                                   // 한 칸 올림 (앱: 누르는 동안 반복 → 스르륵)
      unsigned long now = millis();
      if (now - lastLiftUpCmd < LIFT_CMD_INTERVAL) break;
      lastLiftUpCmd = now;
      liftUp();
      break;
    }
    case '8': {                                   // 한 칸 내림
      unsigned long now = millis();
      if (now - lastLiftDownCmd < LIFT_CMD_INTERVAL) break;
      lastLiftDownCmd = now;
      liftDown();
      break;
    }
    case '9': gripLift.write(lift_angle); break;  // 현재 위치 유지

    // 순간 넛지(위상 정렬) — 뒤처진 다리를 NUDGE_MS 동안 가속 후 자동 복귀
    case 'L': startNudge('L'); break;             // 좌다리 따라잡기
    case 'R': startNudge('R'); break;             // 우다리 따라잡기
  }
}
