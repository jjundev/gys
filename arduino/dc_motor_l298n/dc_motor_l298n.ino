// ============================================
// RB35GM DC 모터 — 슬라이드 포텐셔미터로 속도/방향 제어
// ============================================
// 모터    : RB35GM 21TYPE DC 12V 1/100
// 드라이버: L298N (HW-095)
// 입력    : RobotDyn Analog Slide Potentiometer 10K (OA → A0)
// 전원    : DC 12V 어댑터
//
// 매핑 (center-zero):
//   - 포텐셔미터 중앙(512)     → 정지
//   - 중앙 ± 데드존(±50) 이내  → 정지 (자유 정지)
//   - 데드존 벗어남             → 정/역방향 + PWM 80~255 매핑
//
// ============================================

// --- 핀 ---
const int ENA = 9;    // PWM (속도)
const int IN1 = 8;    // 방향 1
const int IN2 = 7;    // 방향 2
const int POT = A0;   // 슬라이드 포텐셔미터 OA

// --- 매핑 상수 ---
const int POT_CENTER = 512;   // 10-bit ADC 중앙값
const int DEAD_ZONE  = 50;    // 정지 처리 폭 (±50)
const int MIN_PWM    = 80;    // 모터가 실제로 회전 시작하는 PWM 임계값
const int MAX_PWM    = 255;

// --- 시리얼 출력 주기 ---
const unsigned long SERIAL_INTERVAL_MS = 100;
unsigned long lastSerial = 0;

// ============================================
void setup() {
  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);

  Serial.begin(9600);
  Serial.println("RB35GM 포텐셔미터 제어 시작");
  Serial.println("POT | DIR  | PWM");
}

// ============================================
void loop() {
  int potValue = analogRead(POT);          // 0 ~ 1023
  int offset   = potValue - POT_CENTER;    // -512 ~ +511

  int pwm = 0;
  const char* dir = "STOP";

  if (offset > DEAD_ZONE) {
    // ─── 정방향 ───
    pwm = map(offset, DEAD_ZONE + 1, 511, MIN_PWM, MAX_PWM);
    pwm = constrain(pwm, MIN_PWM, MAX_PWM);
    digitalWrite(IN1, HIGH);
    digitalWrite(IN2, LOW);
    dir = "FWD ";
  }
  else if (offset < -DEAD_ZONE) {
    // ─── 역방향 ───
    pwm = map(-offset, DEAD_ZONE + 1, 512, MIN_PWM, MAX_PWM);
    pwm = constrain(pwm, MIN_PWM, MAX_PWM);
    digitalWrite(IN1, LOW);
    digitalWrite(IN2, HIGH);
    dir = "REV ";
  }
  else {
    // ─── 데드존: 자유 정지 ───
    digitalWrite(IN1, LOW);
    digitalWrite(IN2, LOW);
    pwm = 0;
  }

  analogWrite(ENA, pwm);

  // ─── 시리얼 출력 (100ms마다) ───
  if (millis() - lastSerial >= SERIAL_INTERVAL_MS) {
    lastSerial = millis();
    Serial.print(potValue);
    Serial.print("  | ");
    Serial.print(dir);
    Serial.print(" | ");
    Serial.println(pwm);
  }
}
