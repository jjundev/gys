#include <Stepper.h>

const int STEPS_PER_REV = 2048;   // 28BYJ-48 풀스텝, 한 바퀴
const int RPM           = 15;     // 회전 속도
const int TURNS         = 5;      // CW/CCW 각 회전 수

// ULN2003: IN1->D8, IN2->D9, IN3->D10, IN4->D11
// Stepper 라이브러리에는 IN1, IN3, IN2, IN4 순서로 전달
Stepper myStepper(STEPS_PER_REV, 8, 10, 9, 11);

void setup() {
  Serial.begin(9600);
  myStepper.setSpeed(RPM);
  Serial.println("Stepper 28BYJ-48 ready");

  Serial.print("CW ");
  Serial.print(TURNS);
  Serial.println(" turns start");
  myStepper.step(STEPS_PER_REV * TURNS);   // + : CW
  Serial.println("CW done");

  Serial.println("Pause 1s");
  delay(1000);

  Serial.print("CCW ");
  Serial.print(TURNS);
  Serial.println(" turns start");
  myStepper.step(-STEPS_PER_REV * TURNS);  // - : CCW
  Serial.println("CCW done");

  Serial.println("All done");
}

void loop() {
  // setup()에서 1회만 실행하고 정지
}
