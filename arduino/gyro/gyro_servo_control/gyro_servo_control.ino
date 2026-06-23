/* Get all possible data from MPU6050
* Accelerometer values are given as multiple of the gravity [1g = 9.81 m/s²]
* Gyro values are given in deg/s
* Angles are given in degrees
* Note that X and Y are tilt angles and not pitch/roll.
*
* License: MIT
*/
/*
* 예제2 (스몰프로젝트) 자이로센서로
* 2축팬틸트 프레임을 제어해보라!
* 바닥쪽 서보모터는 D9에 연결했고
* 머리쪽 서보모터는 D10에 연결했다.
*
* 서보가 의도와 반대로 회전하면 아래 SERVO_MIN / SERVO_MAX 를 뒤집을 것.
*/

#include "Wire.h"
#include <MPU6050_light.h>
#include <Servo.h>

Servo myservo1;
Servo myservo2;
MPU6050 mpu(Wire);

long timer = 0;
long printTimer = 0;

const int SERVO_MIN = 0;
const int SERVO_MAX = 180;

void setup() {
  Serial.begin(9600);
  Wire.begin();
  mpu.begin();
  //Serial.println(F("Calculating gyro offset, do not move MPU6050"));
  delay(1000);
  mpu.calcGyroOffsets();
  //Serialprintln("Done!\n");

  myservo1.attach(9);
  myservo2.attach(10);
}

void loop() {
  mpu.update();

  if (millis() - timer > 10) {
    float angleX = mpu.getAngleX();
    float angleY = mpu.getAngleY();

    int pan  = map(constrain((int)angleX, -90, 90), -90, 90, SERVO_MIN, SERVO_MAX);
    int tilt = map(constrain((int)angleY, -90, 90), -90, 90, SERVO_MIN, SERVO_MAX);

    myservo1.write(pan);
    myservo2.write(tilt);

    timer = millis();
  }

  if (millis() - printTimer > 200) {
    Serial.print("X="); Serial.print(mpu.getAngleX());
    Serial.print(" Y="); Serial.println(mpu.getAngleY());
    printTimer = millis();
  }
}
