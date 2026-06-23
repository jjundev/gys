// 플랙스(flex) 센서 + 포텐셔미터(2단자 트림)로 서보 모터 각도를 제어하는 스케치
//
// 두 센서 모두 INPUT_PULLUP 트릭으로 2단자만 사용 → 보드의 단 하나뿐인 5V는 서보 전용.
//
// 배선:
//   서보 VCC                      -> 5V
//   서보 GND                      -> GND (Digital 섹션, D13/AREF 옆)
//   서보 신호                     -> D9
//
//   플랙스 센서 한쪽 다리         -> A0
//   플랙스 센서 반대쪽 다리       -> GND (Power #1)
//
//   포텐셔미터 Wiper (가운데 Out) -> A1
//   포텐셔미터 외측 단자 1개      -> GND (Power #2)
//   포텐셔미터 나머지 외측 단자   -> 연결 안 함 (open)
//
//   pinMode(A0, INPUT_PULLUP) / pinMode(A1, INPUT_PULLUP)으로 내부 ~20~50kΩ 풀업이
//   분압 저항 역할을 대신 한다 (외부 저항 불필요).
//
// 동작:
//   - 플랙스 센서를 구부릴수록 서보 기본 각도가 커진다 (30° -> 150°).
//   - 포텐셔미터는 ±OFFSET_MAX(°) 범위의 미세 조정(트림) 다이얼.
//     가운데에 두면 오프셋 0°, 양 끝으로 돌리면 ±30°만큼 더해지거나 빠짐.
//   - 최종 각도는 항상 30°~150° 사이로 클램핑.
//
// 캘리브레이션:
//   - 10kΩ 포트 + 내부 풀업이면 raw 범위가 0~1023 풀스윙이 아니라
//     약 0~256 정도로 좁아지므로, 시리얼 모니터로 양 끝 값을 보고
//     POT_RAW_MIN/POT_RAW_MAX를 실측값으로 조정한다.
//   - FLEX_MIN/FLEX_MAX도 손가락을 편/구부린 상태의 실제 값을 보고 미세 조정.
//   - 포트 회전 방향이 직관과 반대면 외측 단자를 반대쪽으로 옮기거나
//     map(potClamped, POT_RAW_MIN, POT_RAW_MAX, -OFFSET_MAX, OFFSET_MAX) 의
//     뒤쪽 두 인자(-OFFSET_MAX, OFFSET_MAX) 순서를 서로 뒤집는다.

#include <Servo.h>

Servo myServo;

const int SERVO_MIN = 30;
const int SERVO_MAX = 150;

// 플랙스 센서 raw 값 범위 (내장 풀업 기준 추정치).
// 보통 손가락을 편 상태 ~450, 완전히 구부린 상태 ~800.
const int FLEX_MIN = 450;
const int FLEX_MAX = 800;

// 포텐셔미터 raw 값 범위 (10kΩ + 내장 풀업 기준 추정치).
// 시리얼 모니터로 실제 양 끝 값 확인 후 조정.
const int POT_RAW_MIN = 0;
const int POT_RAW_MAX = 256;

// 포텐셔미터로 만들 수 있는 최대 오프셋(°). 가운데 = 0°, 양 끝 = ±OFFSET_MAX.
const int OFFSET_MAX = 30;

void setup() {
  Serial.begin(9600);
  pinMode(A0, INPUT_PULLUP);
  pinMode(A1, INPUT_PULLUP);
  myServo.attach(9);
  Serial.println("Flex + Pot(2-terminal) Trim Servo Control Ready");
}

void loop() {
  int flexValue = analogRead(A0);
  int potValue  = analogRead(A1);

  int flexClamped = constrain(flexValue, FLEX_MIN, FLEX_MAX);
  int flexAngle   = map(flexClamped, FLEX_MIN, FLEX_MAX, SERVO_MIN, SERVO_MAX);

  int potClamped = constrain(potValue, POT_RAW_MIN, POT_RAW_MAX);
  int offset     = map(potClamped, POT_RAW_MIN, POT_RAW_MAX, -OFFSET_MAX, OFFSET_MAX);
  int finalAngle = constrain(flexAngle + offset, SERVO_MIN, SERVO_MAX);

  myServo.write(finalAngle);

  Serial.print("flex: ");
  Serial.print(flexValue);
  Serial.print("  pot: ");
  Serial.print(potValue);
  Serial.print("  offset: ");
  Serial.print(offset);
  Serial.print("  angle: ");
  Serial.println(finalAngle);

  delay(15);
}
