/*
 * leg_bt_test.ino — 다리(주행) 단독 BT 테스트
 * ================================================
 * 그리퍼 서보 없이 좌측 다리(D9) + 우측 다리(D8)만 연결.
 * HC-05로 단일 문자(1/2/3/4/0)를 보내 주행 동작을 확인한다.
 * leg_serial_test.ino(시리얼판)의 검증된 구동을 BT 입력으로 옮긴 버전 —
 * gripper_serial_test → gripper_bt_test 와 동일한 변환이다.
 *
 * ◆ 연속회전 서보(FS5106R) 주의
 *   writeMicroseconds(us): 1500 부근=정지, 값=속도+방향. "멈춰" 안 주면 계속 돈다.
 *   ★ 진짜 정지값은 1500이 아닐 수 있다 → leg_serial_test의 캘리브('c'→'p')로
 *     실측한 LEG_L_STOP / LEG_R_STOP 을 아래에 박아 넣는다(현재는 placeholder).
 *
 * ◆ 정지(폭주 방지)는 앱이 담당한다 — 펌웨어 watchdog는 의도적으로 없음.
 *   앱은 버튼 누름=동작문자, 손 뗌/ACTION_CANCEL/onPause 에서 '0'(정지)을 보낸다.
 *   → 최종 trotbot.ino 와 동일한 "래치드(latched)" 모델. 여기에 watchdog를 더하면
 *     앱이 보내는 정지 프로토콜과 어긋나므로 두지 않는다.
 *
 * 배선:
 *   HC-05  VCC → 5V (소비전류 작음),  GND → GND
 *   HC-05  TXD → D2 (아두이노 RX)
 *   HC-05  RXD → D3 (아두이노 TX) ← 분압 권장: 1kΩ + 2kΩ (5V→3.3V)
 *
 *   좌측 다리 FS5106R 신호선 → D9
 *   우측 다리 FS5106R 신호선 → D8
 *   ※ 서보 전원은 아두이노 5V핀 금지! 외부 5~6V + 아두이노와 공통 접지(스톨 1A+).
 *
 * BT 명령 (trotbot 프로토콜 동일):
 *   1 → 전진   2 → 후진   3 → 우회전   4 → 좌회전   0 → 정지
 */

#include <SoftwareSerial.h>
#include <Servo.h>

SoftwareSerial BT(2, 3);   // D2=RX(←HC-05 TX), D3=TX(→HC-05 RX, 분압 권장)

Servo motorL, motorR;      // FS5106R 좌·우 다리 (연속회전)

const int PIN_LEG_L = 9;   // 좌측 다리 (명세서 핀)
const int PIN_LEG_R = 8;   // 우측 다리

// trotbot.ino 와 동일한 상수 — leg_serial_test 캘리브('p') 출력값으로 교체
const int LEG_L_STOP = 1470;   // 좌다리 정지 us — 캘리브 실측값
const int LEG_R_STOP = 1470;   // 우다리 정지 us — 캘리브 실측값
const int LEG_SPEED  = 200;    //   주행 속도 = 정지값 기준 ±이 값(us)

const char* motion = "STOP";   // 현재 주행 상태(printStatus 표시용)

// ── 저수준 구동: dir = +1(정) / 0(정지) / -1(역) ──
void legLeft(int dir)  { motorL.writeMicroseconds(LEG_L_STOP - dir * LEG_SPEED); }  // 좌다리 장착방향 반전 보정(부호 뒤집음)
void legRight(int dir) { motorR.writeMicroseconds(LEG_R_STOP + dir * LEG_SPEED); }

void stopAll() {
  motorL.writeMicroseconds(LEG_L_STOP);
  motorR.writeMicroseconds(LEG_R_STOP);
}

void setup() {
  Serial.begin(9600);   // 시리얼 모니터 디버그용
  BT.begin(9600);

  motorL.attach(PIN_LEG_L);
  motorR.attach(PIN_LEG_R);

  stopAll();            // ★ 부팅 즉시 정지 (연속서보 폭주 방지)
  delay(300);

  Serial.println("Leg BT test ready. 1=FWD 2=BACK 3=R 4=L 0=STOP");
}

void printStatus() {
  static unsigned long last = 0;
  if (millis() - last < 1000) return;
  last = millis();
  Serial.print("motion="); Serial.println(motion);
}

void loop() {
  printStatus();
  if (!BT.available()) return;

  char cmd = BT.read();
  Serial.print("CMD: "); Serial.println(cmd);   // 시리얼 모니터에서 수신 확인

  switch (cmd) {
    // 주행 — 좌우 미러배치라 전진은 두 서보가 서로 반대 방향
    case '1': legLeft(+1); legRight(-1); motion = "FORWARD";    break;
    case '2': legLeft(-1); legRight(+1); motion = "BACKWARD";   break;
    case '3': legLeft(+1); legRight(+1); motion = "TURN RIGHT"; break;
    case '4': legLeft(-1); legRight(-1); motion = "TURN LEFT";  break;
    case '0': stopAll();                 motion = "STOP";       break;
  }
}
