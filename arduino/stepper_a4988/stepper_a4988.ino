#define dirPin  2   // 방향 신호 (LOW=정방향, HIGH=역방향)
#define stepPin 3   // 펄스 입력 (HIGH→LOW 1회 = 1 step)

// NEMA17 (17HS4401S) 풀스텝 기준: 1회전 = 200 step (스텝각 1.8°)
// MS1/MS2/MS3 미연결 → 마이크로스테핑 없이 풀스텝 동작
const int stepsPerRevolution = 200;

void setup() {
  pinMode(stepPin, OUTPUT);
  pinMode(dirPin, OUTPUT);
}

void loop() {

  // ===== 시계 방향(CW) 5바퀴 = 1000 step, 약 2초 소요 =====
  digitalWrite(dirPin, LOW);   // STEP 펄스보다 먼저 셋업 (A4988 ≥200ns 요구)

  for (int i = 0; i < stepsPerRevolution * 5; i++) {

    digitalWrite(stepPin, HIGH);
    delayMicroseconds(1000);   // HIGH 유지 1ms

    digitalWrite(stepPin, LOW);
    delayMicroseconds(1000);   // LOW 유지 1ms → 총 주기 2ms = 500 step/s = 150 RPM
  }

  delay(1000);   // 방향 전환 전 1초 정지

  // ===== 반시계 방향(CCW) 5바퀴 =====
  digitalWrite(dirPin, HIGH);

  for (int i = 0; i < stepsPerRevolution * 5; i++) {

    digitalWrite(stepPin, HIGH);
    delayMicroseconds(1000);

    digitalWrite(stepPin, LOW);
    delayMicroseconds(1000);
  }

  delay(1000);
}
