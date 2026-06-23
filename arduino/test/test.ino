#include <Servo.h>

Servo myServo;

void setup() {
  Serial.begin(9600);
  myServo.attach(9);
  Serial.println("Servo ready");
}

void loop() {
  for(int i = 0; i < 3; i++) {
    for (int angle = 0; angle <= 180; angle++) {
      myServo.write(angle);
      Serial.print("angle: ");
      Serial.println(angle);
      delay(15);
    }
    for (int angle = 180; angle >= 0; angle--) {
      myServo.write(angle);
      Serial.print("angle: ");
      Serial.println(angle);
      delay(15);
    }
  }
  while(true) {}
}
