// Gripper Servo Test
// OPEN_ANGLE / CLOSE_ANGLE must be tuned to the actual gripper mechanism.
// If the servo buzzes, jitters, or heats up at the endpoints, narrow the range immediately.
// External 5V supply is strongly recommended - loaded current is much higher than free-running.

#include <Servo.h>

Servo myServo;

const int SERVO_PIN    = 9;
const int OPEN_ANGLE   = 120;   // gripper fully open  (tune to mechanism)
const int CLOSE_ANGLE  = 60;    // gripper fully closed (tune to mechanism)
const int MID_ANGLE    = 90;    // partial grip (verification)
const int HOLD_DELAY   = 1500;  // hold each state (ms)
const int SWEEP_DELAY  = 30;    // per-degree sweep delay (ms)
const int PHASE_GAP    = 1500;  // gap between phases (ms)

void goTo(int angle, const char* label) {
  myServo.write(angle);
  Serial.print("[");
  Serial.print(label);
  Serial.print("] ");
  Serial.println(angle);
  delay(HOLD_DELAY);
}

void slowSweep(int from, int to) {
  Serial.print("sweep ");
  Serial.print(from);
  Serial.print(" -> ");
  Serial.println(to);
  if (from < to) {
    for (int a = from; a <= to; a++) {
      myServo.write(a);
      delay(SWEEP_DELAY);
    }
  } else {
    for (int a = from; a >= to; a--) {
      myServo.write(a);
      delay(SWEEP_DELAY);
    }
  }
}

void setup() {
  Serial.begin(9600);
  myServo.attach(SERVO_PIN);
  myServo.write(OPEN_ANGLE);    // safe initial state - gripper open
  Serial.print("Gripper Test Ready - pin=");
  Serial.print(SERVO_PIN);
  Serial.print(", open=");
  Serial.print(OPEN_ANGLE);
  Serial.print(", close=");
  Serial.println(CLOSE_ANGLE);
  Serial.println("NOTE: external 5V supply STRONGLY recommended for loaded operation");
  delay(PHASE_GAP);
}

void loop() {
  Serial.println("[Phase 1] discrete states");
  goTo(CLOSE_ANGLE, "CLOSE");
  goTo(MID_ANGLE,   "MID");
  goTo(OPEN_ANGLE,  "OPEN");
  goTo(MID_ANGLE,   "MID");
  goTo(CLOSE_ANGLE, "CLOSE");
  delay(PHASE_GAP);

  Serial.println("[Phase 2] slow sweep");
  slowSweep(CLOSE_ANGLE, OPEN_ANGLE);
  slowSweep(OPEN_ANGLE, CLOSE_ANGLE);
  delay(PHASE_GAP);

  Serial.println("[Phase 3] rest (OPEN)");
  myServo.write(OPEN_ANGLE);
  delay(PHASE_GAP);
}
