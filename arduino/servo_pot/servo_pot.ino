#include <Servo.h>

Servo myServo;

const int SERVO_MIN = 30;
const int SERVO_MAX = 150;

void setup() {
  Serial.begin(9600);
  myServo.attach(9);
  Serial.println("Potentiometer Servo Control Ready");
}

void loop() {
  int potValue = analogRead(A0);
  int angle = map(potValue, 0, 1023, SERVO_MIN, SERVO_MAX);
  myServo.write(angle);
  Serial.print("pot: ");
  Serial.print(potValue);
  Serial.print(" -> angle: ");
  Serial.println(angle);
  delay(15);
}
