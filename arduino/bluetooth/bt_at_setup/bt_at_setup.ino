/*
 * Bluetooth HC-05 AT Command Setup
 * --------------------------------
 * 시리얼 모니터를 통해 HC-05 모듈에 AT 명령을 전송/수신하기 위한
 * 패스스루(passthrough) 스케치. 마스터/슬레이브 어느 쪽이든
 * 이 코드를 업로드한 뒤 모듈을 갈아끼우며 셋업한다.
 *
 * [결선]
 *   HC-05 VCC -> 5V
 *   HC-05 GND -> GND
 *   HC-05 TXD -> D2 (SoftwareSerial RX)
 *   HC-05 RXD -> D3 (SoftwareSerial TX)
 *   HC-05 EN  -> D8 (AT 모드 진입용 HIGH)
 *
 * [시리얼 모니터 설정] (필수)
 *   - 보드레이트: 9600
 *   - 라인엔딩 : Both NL & CR  (안 맞으면 응답 없음)
 *
 * [AT 모드 진입]
 *   1) 본 스케치 업로드
 *   2) HC-05의 KEY 버튼을 누른 채 전원(VCC) 연결
 *      또는 D8 HIGH 상태에서 전원 재인가
 *   3) 모듈 LED가 2초 주기로 느리게 깜빡이면 AT 모드 진입 성공
 *   4) 시리얼 모니터에 'ATcommand' 부트 메시지 확인
 *
 * [주요 AT 명령]
 *   AT                 - 연결 확인 (OK)
 *   AT+VERSION?        - 펌웨어 버전
 *   AT+ORGL            - 공장 초기화
 *   AT+NAME?           - 이름 조회 / AT+NAME=xxx 로 변경
 *   AT+PSWD?           - 패스워드 조회 / AT+PSWD=1234 로 변경
 *   AT+ADDR?           - 자기 주소 조회 (슬레이브에서 받아 마스터 BIND에 사용)
 *   AT+ROLE?           - 0=슬레이브 / 1=마스터
 *   AT+UART?           - 운용 보드레이트 (보통 9600,0,0)
 *   AT+CLASS=1         - BT 검색 인식 오류 해결 (강의 필수 설정)
 *   AT+CMODE=0         - 고정 주소 연결 모드 (마스터 전용)
 *   AT+BIND=xxxx,xx,xxxxxx - 슬레이브 주소 바인딩 (마스터 전용, 콤마 구분)
 *   AT+RESET           - 리셋
 *
 * [셋업 시퀀스]
 *   ▶ 슬레이브 측:
 *      AT+ORGL → AT+NAME=SLAVE01 → AT+ROLE=0 → AT+CLASS=1
 *      → AT+ADDR?  (응답 주소를 기록!)  → AT+RESET
 *
 *   ▶ 마스터 측:
 *      AT+ORGL → AT+NAME=MASTER01 → AT+ROLE=1 → AT+CMODE=0
 *      → AT+CLASS=1 → AT+BIND=<슬레이브 주소, 콜론→콤마>
 *      → AT+RESET
 *
 * [셋업 완료 후]
 *   - EN 선 분리 (또는 운용 코드 업로드)
 *   - 전원 재인가 → 통신 모드 진입
 *   - LED가 빠른 깜빡임(페어링 전) / 2회 깜빡임(연결됨)으로 변화
 */

#include <SoftwareSerial.h>

#define EN_PIN   8       // HC-05 EN/KEY 핀
#define AT_BAUD  38400   // HC-05 AT 모드 표준 보드레이트
#define PC_BAUD  9600    // PC ↔ 아두이노 시리얼 모니터 보드레이트

SoftwareSerial BTSerial(2, 3);  // BTSerial(RX, TX) — HC-05의 TXD/RXD와 교차 결선

void setup() {
  pinMode(EN_PIN, OUTPUT);
  digitalWrite(EN_PIN, HIGH);   // AT 모드 강제

  Serial.begin(PC_BAUD);
  BTSerial.begin(AT_BAUD);
  Serial.println("ATcommand");  // 부트 확인용
}

void loop() {
  // HC-05 → PC
  if (BTSerial.available()) {
    Serial.write(BTSerial.read());
  }
  // PC → HC-05
  if (Serial.available()) {
    BTSerial.write(Serial.read());
  }
}
