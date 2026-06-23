/*
 * MPU6050 자이로센서 단독 동작 확인 테스트
 * 시리얼 모니터(9600 baud)로 ANGLE / GYRO / ACC 출력.
 * 서보·외부 부품 없이 I2C 4선만 연결 (VCC, GND, SDA=A4, SCL=A5).
 *
 * I2C 실패 시: 1초마다 status 값을 시리얼에 찍고 D13 LED 토글로 진단.
 *
 * 참고: 아래 활성화된 두 print 줄은 PDF 원본에서 //로 주석 처리되어 있던
 *       것을 살린 것이며, PDF의 오타 'Serialprintln' 은 컴파일을 위해
 *       'Serial.println' 으로 수정함.
 */

#include "Wire.h"
#include <MPU6050_light.h>

MPU6050 mpu(Wire);

long printTimer = 0;

void setup() {
  Serial.begin(9600);
  Wire.begin();
  pinMode(LED_BUILTIN, OUTPUT);

  byte status = mpu.begin();
  Serial.print(F("MPU6050 status: "));
  Serial.println(status);     // 0 = OK

  // I2C 실패 진단 루프: 1초마다 status 재출력 + LED 토글
  while (status != 0) {
    digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
    Serial.print(F("MPU6050 status (retry): "));
    Serial.println(status);
    delay(1000);
    status = mpu.begin();
  }
  digitalWrite(LED_BUILTIN, LOW);

  Serial.println(F("Calculating gyro offset, do not move MPU6050"));
  delay(1000);
  mpu.calcGyroOffsets();
  Serial.println(F("Done!\n"));
}

void loop() {
  mpu.update();

  if (millis() - printTimer > 200) {   // 5Hz
    Serial.print(F("ANGLE  X=")); Serial.print(mpu.getAngleX(), 1);
    Serial.print(F(" Y="));        Serial.print(mpu.getAngleY(), 1);
    Serial.print(F(" Z="));        Serial.println(mpu.getAngleZ(), 1);

    Serial.print(F("GYRO   X=")); Serial.print(mpu.getGyroX(), 1);
    Serial.print(F(" Y="));        Serial.print(mpu.getGyroY(), 1);
    Serial.print(F(" Z="));        Serial.println(mpu.getGyroZ(), 1);

    Serial.print(F("ACC    X=")); Serial.print(mpu.getAccX(), 2);
    Serial.print(F(" Y="));        Serial.print(mpu.getAccY(), 2);
    Serial.print(F(" Z="));        Serial.println(mpu.getAccZ(), 2);

    Serial.println();
    printTimer = millis();
  }
}
