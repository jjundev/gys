# 아두이노 실습 결과 보고서

**주제**: 서보 제어 · 포텐셔미터 · 초음파 센서
**일자**: 2026-04-28
**부품**: Arduino Uno · Tower Pro SG90 서보 · RobotDyn 슬라이드 포텐셔미터 10K · HC-SR04 초음파 센서
**라이브러리**: `Servo.h` (Arduino 내장)

---

## 1. 실습 1 — 서보 모터 스윕

서보 라이브러리 동작 확인을 위해 0°↔180° 왕복 회전을 구현했다.

**핀 연결**: 신호(주황) → D9, VCC(빨강) → 5V, GND(갈색) → GND

```cpp
#include <Servo.h>
Servo myServo;
void setup() { myServo.attach(9); }
void loop() {
  for (int a = 0; a <= 180; a++) { myServo.write(a); delay(15); }
  for (int a = 180; a >= 0; a--) { myServo.write(a); delay(15); }
}
```

<img src="KakaoTalk_20260429_230129336.jpg" width="280"> <img src="KakaoTalk_20260429_230129336_01.jpg" width="280">

*(좌) Arduino Uno + SG90 첫 연결 / (우) 서보 3선 케이블 ↔ 점퍼선 변환*

---

## 2. 실습 2 — 포텐셔미터 기반 제어

아날로그 입력(0~1023)을 서보 각도(0~180°)에 매핑.

**핀 연결**: 슬라이드 OUT → A0, VCC → 5V, GND → GND

```cpp
int potValue = analogRead(A0);
int angle = map(potValue, 0, 1023, 0, 180);
myServo.write(angle);
```

<img src="KakaoTalk_20260429_230129336_03.jpg" width="280"> <img src="KakaoTalk_20260429_230129336_02.jpg" width="280">

*(좌) RobotDyn 슬라이드 포텐셔미터 10K / (우) A0에 연결한 회로*

---

## 3. 실습 3 — 초음파 센서 기반 제어

거리에 따라 서보 각도를 제어하되, **빠르게 지나가는 물체는 무시**하는 안정성 카운터 알고리즘 적용.

**핀 연결**: VCC → 5V, Trig → D10, Echo → D11, GND → GND

```cpp
long readDistance() {                        // 거리 측정 (cm)
  digitalWrite(trigPin, LOW); delayMicroseconds(2);
  digitalWrite(trigPin, HIGH); delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  return pulseIn(echoPin, HIGH) / 58.0;
}

void loop() {
  long distance = constrain(readDistance(), 2, 50);
  // 거리가 5cm 이내로 3회 연속 유지될 때만 서보 이동
  if (abs(distance - stableDistance) <= 5) stableCount++;
  else { stableCount = 0; stableDistance = distance; }

  if (stableCount >= 3) {
    currentAngle = map(stableDistance, 2, 50, 0, 180);
    myServo.write(currentAngle);
  }
  delay(50);
}
```

<img src="KakaoTalk_20260429_230129336_04.jpg" width="280"> <img src="KakaoTalk_20260429_230129336_05.jpg" width="280">

*(좌) HC-SR04 단품 (Vcc/Trig/Echo/Gnd) / (우) 초음파 센서 + 서보 최종 회로*

---

## 4. 문제 발생 및 해결 방법

| # | 문제 | 원인 | 해결 |
|---|---|---|---|
| 1 | Arduino Uno에서 디버거 사용 불가 | Uno는 JTAG/SWD 미지원 | `Serial.print()`로 변수 값을 시리얼 모니터(9600 baud)에 출력해 동작 추적 |
| 2 | 컴파일 에러 — `'targetAngle' was not declared in this scope` | `if` 블록 안에서 변수 선언 후 블록 바깥에서 `Serial.print` 사용 | 변수 선언을 `if` 블록 바깥(상위 스코프)으로 이동 |
| 3 | 서보가 두 단계에 걸쳐 천천히 회전 | 스무딩식 `currentAngle += (target − current) × 0.1` 이 매 루프마다 남은 거리의 10%만 이동 → 로그 곡선 감속 | 스무딩 제거, 목표 각도로 직접 대입(`currentAngle = targetAngle`) |
| 4 | 거리 매핑 시 서보 각도가 미세하게 떨림 | HC-SR04 측정값 자체에 노이즈 존재 | 데드존(`DEAD_ZONE`)으로 작은 변화 무시 → 효과 미미 → **안정성 카운터 도입**으로 근본 해결 |
| 5 | 손이 센서 위를 휙 지나갈 때 서보가 움찔거림 | 순간적으로 거리값이 튀면 그대로 각도에 반영됨 | 거리가 ±5cm 이내로 **3회 연속** 유지될 때만 서보 이동하도록 안정성 카운터 추가 |

---

## 5. 결론 및 학습 포인트

1. **`map()` + `constrain()` 조합**으로 노이즈를 가진 입력을 안전한 출력 범위로 변환할 수 있다.
2. Arduino Uno는 디버거가 없으므로 **`Serial.print()`가 사실상의 디버거** 역할을 한다.
3. **부드러움 ↔ 반응속도 trade-off**: 스무딩은 부드러우나 느리고, 직접 매핑은 빠르나 노이즈에 민감하다. **안정성 카운터**는 두 장점을 절충해 *의도된 입력에는 즉시, 노이즈에는 무시*로 동작한다.
4. **알고리즘은 사용 시나리오에 맞춰 선택**해야 한다 — "빠르게 지나가는 물체 무시" 같은 사용자 의도가 알고리즘 선택의 핵심 기준이다.
