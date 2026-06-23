/* Get all possible data from MPU6050
 * Accelerometer values are given as multiple of the gravity [1g = 9.81 m/s²]
 * Gyro values are given in deg/s
 * Angles are given in degrees
 * Note that X and Y are tilt angles and not pitch/roll.
 *
 * License: MIT
 */
/*
 * 예제1-1 가속도센서의 값을 시리얼 플로터로 관찰하자  (PLOT_MODE 1)
 * 예제1-2 자이로센서의 값을 시리얼 플로터로 관찰하자  (PLOT_MODE 2)
 * 예제1-3 각도값을 시리얼 플로터로 관찰하자          (PLOT_MODE 3)
 *
 * 사용법:
 *   1. 아래 PLOT_MODE 를 1, 2, 3 중 하나로 설정 후 업로드.
 *   2. Arduino IDE > Tools > Serial Plotter (9600 baud) 로 관찰.
 *   3. Plotter 초기 그래프가 setup 텍스트로 인해 흐려지는 것을 막기 위해
 *      VERBOSE_SETUP 기본값은 0. 캘리브레이션 진행 메시지를 보고 싶으면 1.
 *
 * 환경: Arduino IDE 1.8.10 이상 또는 2.x 권장
 *       (Serial Plotter 의 Label:value 범례 기능 지원 버전).
 */

#define PLOT_MODE     3   // 1=ACC, 2=GYRO, 3=ANGLE
#define VERBOSE_SETUP 0   // 0=Plotter 친화 (조용한 setup), 1=시리얼 메시지 출력

#include "Wire.h"
#include <MPU6050_light.h>

MPU6050 mpu(Wire);

long timer = 0;

void setup() {
  Serial.begin(9600);
  Wire.begin();
  mpu.begin();

#if VERBOSE_SETUP
  Serial.println(F("Calculating gyro offset, do not move MPU6050"));
#endif

  delay(1000);
  mpu.calcGyroOffsets();

#if VERBOSE_SETUP
  Serial.println(F("Done!\n"));
#endif
}

void loop() {
  mpu.update();

  if (millis() - timer > 100) {   // 10Hz
#if PLOT_MODE == 1
    // 예제1-1 가속도 (단위: g)
    Serial.print("X:");  Serial.print(mpu.getAccX());
    Serial.print(",Y:"); Serial.print(mpu.getAccY());
    Serial.print(",Z:"); Serial.println(mpu.getAccZ());

#elif PLOT_MODE == 2
    // 예제1-2 자이로 각속도 (단위: deg/s)
    Serial.print("X:");  Serial.print(mpu.getGyroX());
    Serial.print(",Y:"); Serial.print(mpu.getGyroY());
    Serial.print(",Z:"); Serial.println(mpu.getGyroZ());

#elif PLOT_MODE == 3
    // 예제1-3 융합 각도 (단위: deg)
    Serial.print("X:");  Serial.print(mpu.getAngleX());
    Serial.print(",Y:"); Serial.print(mpu.getAngleY());
    Serial.print(",Z:"); Serial.println(mpu.getAngleZ());

#else
  #error "PLOT_MODE must be 1, 2, or 3"
#endif

    timer = millis();
  }
}
