/*
 * gripper_bt_test.ino — 그리퍼 단독 BT 테스트
 * ================================================
 * 다리 서보 없이 gripLift(D5) + gripGrab(D4)만 연결.
 * HC-05로 단일 문자 보내면 동작 확인.
 *
 * 배선:
 *   HC-05  VCC → 3.3V (또는 5V, 모듈에 따라 다름)
 *   HC-05  GND → GND
 *   HC-05  TXD → D2 (아두이노 RX)
 *   HC-05  RXD → D3 (아두이노 TX) ← 분압 권장: 1kΩ + 2kΩ
 *
 *   gripGrab(SG90)  신호선 → D4,  전원 → 5V, GND → GND
 *   gripLift(CN0023) 신호선 → D5,  전원 → 5V, GND → GND
 *
 * BT 명령 (trotbot 프로토콜 동일):
 *   5 → 잡기(CLOSE)   6 → 놓기(OPEN)
 *   7 → 리프트 올림   8 → 리프트 내림   9 → 현재 유지
 */

#include <SoftwareSerial.h>
#include <Servo.h>

SoftwareSerial BT(2, 3);

Servo gripLift;
Servo gripGrab;

const int PIN_LIFT = 5;
const int PIN_GRAB = 4;

// trotbot.ino 와 동일한 상수 — 캘리브레이션 후 맞추세요
const int LIFT_MIN  = 30;
// LIFT_MAX 조정 절차: 서보 커넥터 분리 → 암을 손으로 올려 기구 스톱 직전 각도 측정
//   → 그보다 5° 낮게 설정. 현재값 145는 기본 여유치; 기구 한계 확인 후 재조정.
const int LIFT_MAX  = 145;
const int LIFT_STEP = 5;
const int GRAB_OPEN  = 90;
const int GRAB_CLOSE = 60;   // stall 방지: 기구부 한계보다 여유 있게 시작, 실제 파지되면 낮춰가며 캘리브레이션

int lift_angle = (LIFT_MIN + LIFT_MAX) / 2;
int grab_angle = GRAB_OPEN;

// UP/DOWN 방향별 독립 쓰로틀 — MAX 도달 후 즉각 DOWN 탈출 보장
const unsigned long LIFT_CMD_INTERVAL = 50;  // ms
unsigned long lastLiftUpCmd   = 0;
unsigned long lastLiftDownCmd = 0;

void liftUp() {
  int next = min(lift_angle + LIFT_STEP, LIFT_MAX);
  if (next == lift_angle) return;  // 한계각 도달 시 반복 write 차단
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
  Serial.begin(9600);   // 시리얼 모니터 디버그용
  BT.begin(9600);

  gripLift.attach(PIN_LIFT);
  gripGrab.attach(PIN_GRAB);

  gripLift.write(lift_angle);
  gripGrab.write(GRAB_OPEN);

  Serial.println("Gripper BT test ready. Commands: 5=CLOSE 6=OPEN 7=UP 8=DOWN 9=HOLD");
}

void printStatus() {
  static unsigned long last = 0;
  if (millis() - last < 1000) return;
  last = millis();
  Serial.print("grab="); Serial.print(grab_angle);
  Serial.print("deg  lift="); Serial.print(lift_angle);
  Serial.println("deg");
}

void loop() {
  printStatus();
  if (!BT.available()) return;
  char cmd = BT.read();
  Serial.print("CMD: "); Serial.println(cmd);   // 시리얼 모니터에서 수신 확인

  switch (cmd) {
    case '5': grab_angle = GRAB_CLOSE; gripGrab.write(grab_angle); break;
    case '6': grab_angle = GRAB_OPEN;  gripGrab.write(grab_angle); break;
    case '7': {
      unsigned long now = millis();
      if (now - lastLiftUpCmd < LIFT_CMD_INTERVAL) break;
      lastLiftUpCmd = now;
      liftUp();
      Serial.print("LIFT UP -> "); Serial.println(lift_angle);
      break;
    }
    case '8': {
      unsigned long now = millis();
      if (now - lastLiftDownCmd < LIFT_CMD_INTERVAL) break;
      lastLiftDownCmd = now;
      liftDown();
      Serial.print("LIFT DOWN -> "); Serial.println(lift_angle);
      break;
    }
    case '9': gripLift.write(lift_angle); Serial.println("LIFT HOLD"); break;
  }
}
