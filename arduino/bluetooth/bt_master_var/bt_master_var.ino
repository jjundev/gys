#include <SoftwareSerial.h>
#define LED 10
#define VAR A0
SoftwareSerial BTSerial(2, 3); // BTSerial(Rx, Tx)
int brightness = 0;
int readVar = 0;
void setup() {
Serial.begin(9600);
BTSerial.begin(9600);
pinMode(LED, OUTPUT);
}
void loop() {
//--- VAR 값을 체크 후 LED Fade In/Out과 서보모터 구동용 BT신호 발송
readVar = map(analogRead(VAR),0,1023,0,179); //서보모터 각도(0~180도)
brightness = map(analogRead(VAR),0,1023,0,255);//LED 밝기(0~255)
Serial.println(readVar);
Serial.println(brightness);
BTSerial.write(readVar);
analogWrite(LED, brightness);
}
