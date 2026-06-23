/*
 * bluetooth_test.ino — HC-05 수신 에코 테스트
 * =============================================
 * 서보를 연결하지 않고 블루투스 데이터 전송만 확인한다.
 * Android 앱이 보낸 문자를 시리얼 모니터에 에코 출력.
 *
 * [결선] trotbot.ino와 동일
 *   HC-05 TXD → D2 (SoftwareSerial RX)
 *   HC-05 RXD → D3 (SoftwareSerial TX)
 *
 * [시리얼 모니터 설정]
 *   보드레이트: 9600
 *
 * [사용법]
 *   1) 업로드 후 HC-05 전원 인가
 *   2) Android 앱으로 페어링 + 연결
 *   3) 앱 버튼 누르면 → 시리얼 모니터에 "RX: 1" 등으로 수신 문자 표시
 */

#include <SoftwareSerial.h>

SoftwareSerial BT(2, 3);  // D2=RX(←HC-05 TX), D3=TX(→HC-05 RX)

void setup() {
  Serial.begin(9600);
  BT.begin(9600);
  Serial.println("BT ready");
}

void printAction(char c) {
  switch (c) {
    case '1': Serial.println("forward");        break;
    case '2': Serial.println("backward");       break;
    case '3': Serial.println("turn right");     break;
    case '4': Serial.println("turn left");      break;
    case '0': Serial.println("legs stop");      break;
    case '5': Serial.println("gripper closed"); break;
    case '6': Serial.println("gripper open");   break;
    case '7': Serial.println("lift up");        break;
    case '8': Serial.println("lift down");      break;
    case '9': Serial.println("lift hold");      break;
    default:  Serial.println("unknown");        break;
  }
}

void loop() {
  if (BT.available()) {
    char c = BT.read();
    Serial.print("RX: ");
    Serial.print(c);
    Serial.print(" -> ");
    printAction(c);
  }
}
