#include <Servo.h>

const int trigPin = 10;
const int echoPin = 11;
const int servoPin = 9;

const int DIST_MIN = 2;
const int DIST_MAX = 50;
const int STABLE_THRESHOLD = 5;  // 거리 변화 허용 범위 (cm)
const int STABLE_COUNT = 3;       // 안정 판정에 필요한 연속 횟수

// SG90 유효 토크 구간: 극단각(0°/180°) 회피
const int SERVO_MIN = 30;
const int SERVO_MAX = 150;

Servo myServo;
int currentAngle = 90;
long stableDistance = 0;
int stableCount = 0;

long readDistance() {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);
  return pulseIn(echoPin, HIGH) / 58.0;
}

void setup() {
  Serial.begin(9600);
  pinMode(trigPin, OUTPUT);
  pinMode(echoPin, INPUT);
  myServo.attach(servoPin);
  Serial.println("Distance Servo Control Ready");
}

void loop() {
  long distance = readDistance();
  distance = constrain(distance, DIST_MIN, DIST_MAX);

  if (abs(distance - stableDistance) <= STABLE_THRESHOLD) {
    stableCount++;
  } else {
    stableCount = 0;
    stableDistance = distance;
  }

  Serial.print("distance: ");
  Serial.print(distance);
  Serial.print("cm | stable: ");
  Serial.print(stableCount);
  Serial.print("/");
  Serial.print(STABLE_COUNT);

  if (stableCount >= STABLE_COUNT) {
    currentAngle = map(stableDistance, DIST_MIN, DIST_MAX, SERVO_MIN, SERVO_MAX);
    myServo.write(currentAngle);
    Serial.print(" | angle: ");
    Serial.print(currentAngle);
    Serial.println("°");
  } else {
    Serial.println(" | waiting...");
  }

  delay(50);
}
