# Trotbot RC — Android 원격 조종 앱 개발 보고서

---

## 1. 프로젝트 개요

### 1.1 목적 및 배경

**Trotbot RC**는 HC-05 Bluetooth 모듈을 탑재한 4족 보행 로봇(Trotbot)을 안드로이드 스마트폰으로 원격 조종하기 위해 개발된 전용 컨트롤러 앱이다. 사용자는 앱을 통해 로봇의 다리 이동, 리프트(관절 높이), 그리퍼(집게) 동작을 직관적으로 제어할 수 있다.

기존의 시리얼 터미널 앱으로는 직관적인 hold-to-drive(누르는 동안 동작) 제어가 불가능하고, 텔레메트리 시각화도 어려웠다. 이를 해결하기 위해 로봇 전용 UI와 실시간 상태 모니터링 기능을 갖춘 네이티브 안드로이드 앱을 직접 개발하였다.

### 1.2 기본 정보

| 항목 | 내용 |
|------|------|
| 앱 이름 | Trotbot RC |
| 패키지명 | `com.trotbot.rc` |
| 언어 | Java 17 |
| 최소 지원 SDK | API 21 (Android 5.0 Lollipop) |
| 대상 SDK | API 34 (Android 14) |
| 화면 방향 | 세로(Portrait) 고정 |
| 화면 상시 켜짐 | 활성화 (`keepScreenOn`) |

---

## 2. 시스템 아키텍처

### 2.1 전체 구조

```
┌─────────────────────────────────────────────┐
│               Android 스마트폰                │
│                                             │
│  ┌──────────────┐    ┌────────────────────┐ │
│  │ MainActivity │───▶│ BluetoothService   │ │
│  │ (Controller) │◀───│ (Model / I/O)      │ │
│  └──────┬───────┘    └────────┬───────────┘ │
│         │                    │              │
│  ┌──────▼───────┐            │ RFCOMM SPP   │
│  │ activity_main│            │              │
│  │    .xml      │            │              │
│  │    (View)    │            │              │
│  └──────────────┘            │              │
└─────────────────────────────────────────────┘
                                │
                    ════════════╪════════════
                      Bluetooth (HC-05 SPP)
                    ════════════╪════════════
                                │
                     ┌──────────▼──────────┐
                     │   Trotbot 로봇 본체   │
                     │  (Arduino + HC-05)  │
                     └─────────────────────┘
```

### 2.2 아키텍처 패턴: MVP (Model–View–Presenter)

| 레이어 | 파일 | 역할 |
|--------|------|------|
| **Model** | `BluetoothService.java` | HC-05 SPP 통신, I/O 스레드 관리, 상태 콜백 |
| **View** | `activity_main.xml` 외 레이아웃 파일 | UI 정의, 터치 인터랙션 |
| **Presenter** | `MainActivity.java` | 사용자 입력 처리, 명령 생성, UI 상태 동기화 |

### 2.3 연결 상태머신

```
        [앱 실행]
            │
            ▼
         IDLE ──────────────────────────────────────────┐
          │  (연결 버튼 클릭 → 기기 선택)               │
          ▼                                             │
     CONNECTING                                         │
     (펄스 애니메이션)                                  │
          │ 성공                  실패 ─▶ IDLE + 토스트 │
          ▼                                             │
      CONNECTED ──────────────────────────────────▶  LOST
      (모든 제어 활성화)  (통신 중 끊김)         (재연결 필요)
```

---

## 3. 핵심 기능 명세

### 3.1 다리(Legs) 이동 제어

4방향 D-Pad 방식으로 로봇의 다리 보행을 제어한다.

- **동작 방식**: Hold-to-drive — 버튼을 누르는 동안만 해당 명령 바이트를 1회 전송하고, 손을 떼는 즉시 정지 명령(`'0'`)을 전송한다.
- **제어 방향**: 전진(`'1'`), 후진(`'2'`), 우회전(`'3'`), 좌회전(`'4'`)
- **안전 설계**: 터치 UP 이벤트 또는 앱이 백그라운드로 전환될 때(`onPause`) 반드시 정지 명령을 전송하여 로봇이 폭주하는 상황을 방지한다.

### 3.2 리프트(Lift) 제어

로봇 관절의 높이를 상하로 조절하는 jog 서보 방식이다.

- **동작 방식**: 버튼을 누르는 동안 일정 간격으로 명령 바이트를 반복 전송한다(jog 방식). 손을 떼면 현재 높이에서 위치를 유지한다.
- **제어 방향**: 올림(`'7'`), 내림(`'8'`)
- **위치 유지**: 버튼에서 손을 떼거나 `onPause` 시 위치유지 명령(`'9'`)을 전송한다.
- **민감도 조정**: 반복 전송 간격을 5단계로 조정 가능 (50ms ~ 250ms), 설정값은 `SharedPreferences`에 저장된다.

### 3.3 그리퍼(Gripper) 제어

물체를 집거나 놓는 위치 서보 방식이다.

- **동작 방식**: 버튼 탭(1회 클릭) 시 명령 바이트를 1회만 전송한다. 서보 모터가 지정 위치로 이동하여 고정된다.
- **상태**: 닫힘(`'5'`) / 열림(`'6'`)
- **UI 피드백**: 현재 그리퍼 상태(열림/닫힘)를 알약(pill) 모양 뱃지로 실시간 표시한다.

### 3.4 비상정지

화면 중앙의 빨간색 정지 버튼을 탭하면 즉시 다리 정지 명령(`'0'`)을 전송한다. 연결이 끊긴 상태에서는 버튼이 비활성화된다.

### 3.5 Bluetooth 기기 관리

- 연결 버튼 클릭 시 스마트폰에 페어링된 Bluetooth 기기 목록을 바텀시트(Bottom Sheet)로 표시한다.
- HC-05 또는 HC-06 모듈은 자동으로 인식하여 "추천" 뱃지를 표시한다.
- 기기의 종류(오디오, 폰, 주변기기 등)와 MAC 주소를 함께 표시한다.
- 연결 중에는 상태 점과 펄스 애니메이션으로 진행 상태를 표시한다.

### 3.6 텔레메트리

조종 중 실시간으로 통신 상태를 모니터링할 수 있는 패널이다.

- **마지막 송신 바이트**: 가장 최근에 전송한 명령 문자 표시
- **상태 레이블**: 현재 동작 상태 (대기, 전진, 정지, 비상정지 등) 텍스트 표시
- **명령 로그 칩**: 최근 9개 명령을 분류별 색상 칩으로 표시 (DRIVE / STOP / GRIP)

---

## 4. 통신 프로토콜

### 4.1 Bluetooth SPP (Serial Port Profile) 구성

| 항목 | 값 |
|------|----|
| 통신 방식 | RFCOMM 기반 시리얼 소켓 |
| SPP UUID | `00001101-0000-1000-8000-00805F9B34FB` |
| 데이터 단위 | 1바이트 문자 |
| 방향 | 단방향 (앱 → 로봇) |
| 스레드 | `ExecutorService` 단일 스레드 풀 (백그라운드 I/O) |

로봇은 수신한 바이트에 따라 동작을 수행하며, 앱으로의 피드백 전송은 이 프로토콜에서 구현하지 않는다.

### 4.2 명령 바이트 정의

| 바이트 | 기능 | 동작 방식 | 전송 횟수 |
|--------|------|----------|----------|
| `'0'` | 다리 정지 | 즉시 정지 | 1회 (버튼 UP 시) |
| `'1'` | 전진 | hold 동안 1회 전송 | 1회 |
| `'2'` | 후진 | hold 동안 1회 전송 | 1회 |
| `'3'` | 우회전 | hold 동안 1회 전송 | 1회 |
| `'4'` | 좌회전 | hold 동안 1회 전송 | 1회 |
| `'5'` | 그리퍼 닫힘 | 탭 방식 | 1회 |
| `'6'` | 그리퍼 열림 | 탭 방식 | 1회 |
| `'7'` | 리프트 올림 | jog 반복 (민감도 간격) | 반복 |
| `'8'` | 리프트 내림 | jog 반복 (민감도 간격) | 반복 |
| `'9'` | 리프트 위치유지 | 현재 위치 고정 | 1회 (버튼 UP 시) |

### 4.3 서보 제어 방식 분류

| 구분 | 대상 | 방식 | 설명 |
|------|------|------|------|
| 연속회전 | 다리 모터 | 명령 ON / 정지 OFF | 폭주 방지를 위해 정지 바이트 필수 |
| Jog 서보 | 리프트 | 반복 전송으로 위치 이동 | 간격이 짧을수록 빠르게 이동 |
| 위치 서보 | 그리퍼 | 1회 전송으로 목표 위치 이동 | 이후 전원이 있는 한 위치 유지 |

---

## 5. 기술 스택

### 5.1 개발 환경 및 빌드

| 항목 | 버전 / 내용 |
|------|------------|
| 언어 | Java 17 |
| 빌드 시스템 | Gradle 8.7.2 |
| 컴파일 SDK | API 34 (Android 14) |
| 최소 SDK | API 21 (Android 5.0) |
| JVM 인수 | `-Xmx2048m` |
| Gradle 캐싱 | 활성화 (`org.gradle.caching=true`) |

### 5.2 사용 라이브러리

| 라이브러리 | 버전 | 용도 |
|-----------|------|------|
| `androidx.appcompat:appcompat` | 1.7.0 | Android 하위 버전 호환성 |
| `androidx.constraintlayout:constraintlayout` | 2.1.4 | 유연한 UI 레이아웃 |
| `org.jetbrains.kotlin:kotlin-bom` | 1.8.22 | Kotlin stdlib 버전 충돌 방지 |

### 5.3 Android 기본 API 활용

| API | 용도 |
|-----|------|
| `android.bluetooth.*` | Bluetooth 기기 탐색 및 SPP 소켓 통신 |
| `android.content.SharedPreferences` | 리프트 민감도 설정 영구 저장 |
| `java.util.concurrent.ExecutorService` | 백그라운드 Bluetooth I/O 스레드 관리 |
| `android.os.Handler` / `Looper` | UI 스레드와 백그라운드 스레드 간 통신 |
| `android.animation.*` | 버튼 스케일 애니메이션, 펄스 애니메이션 |

---

## 6. 소스 코드 구조

### 6.1 디렉토리 트리

```
android/
├── build.gradle                  # 프로젝트 레벨 빌드 설정
├── settings.gradle               # 모듈 설정
├── gradle.properties             # Gradle JVM 인수, 캐싱 설정
├── gradlew / gradlew.bat         # Gradle 래퍼
│
└── app/
    ├── build.gradle              # 앱 모듈 의존성, SDK 버전
    │
    └── src/main/
        ├── AndroidManifest.xml   # 권한, 컴포넌트, 앱 메타데이터
        │
        ├── java/com/trotbot/rc/
        │   ├── MainActivity.java # 메인 UI, 상태 관리 (668줄)
        │   └── BluetoothService.java  # HC-05 SPP 통신 (86줄)
        │
        └── res/
            ├── layout/
            │   ├── activity_main.xml   # 메인 화면 (746줄)
            │   ├── item_device.xml     # 기기 목록 아이템
            │   └── dialog_settings.xml # 민감도 설정 다이얼로그
            ├── drawable/               # 28개 XML 드로어블 (버튼, 아이콘, 배경)
            ├── font/                   # Pretendard 폰트 4종
            └── values/
                ├── colors.xml          # 19개 색상 정의
                ├── strings.xml         # 문자열 리소스
                └── themes.xml          # 앱 테마
```

### 6.2 주요 클래스 설명

#### `MainActivity.java`

앱의 핵심 Controller로, 668줄의 단일 파일에 다음 역할을 통합한다.

- **상태머신 관리**: `Conn` enum (IDLE / CONNECTING / CONNECTED / LOST)으로 연결 상태를 관리하며, 상태 전이 시마다 UI를 일괄 갱신한다.
- **HoldButton 처리**: 내부적으로 `TouchListener`를 구현한 hold 로직을 통해 `ACTION_DOWN` 시 명령 전송, `ACTION_UP` 또는 `ACTION_CANCEL` 시 정지/위치유지 명령 전송을 처리한다.
- **Jog 반복 전송**: `Handler.postDelayed()`를 재귀적으로 호출하는 방식으로 리프트 jog 반복 전송을 구현한다.
- **텔레메트리 갱신**: 명령 전송 시마다 마지막 바이트, 상태 레이블, 명령 칩 리스트를 업데이트한다.
- **생명주기 안전장치**: `onPause()`에서 진행 중인 jog 반복을 중단하고 정지 및 위치유지 명령을 전송한다.

#### `BluetoothService.java`

86줄의 경량 통신 모듈로, UI 로직과 Bluetooth I/O를 완전히 분리한다.

- **SPP 소켓 오픈**: `BluetoothDevice.createRfcommSocketToServiceRecord(UUID)`로 소켓 생성 후 `ExecutorService`의 단일 스레드에서 `socket.connect()`를 호출한다.
- **명령 전송**: `send(char)` 메서드로 1바이트를 `OutputStream`에 기록한다. UI 스레드에서 호출해도 안전하다 (내부적으로 스레드 분리).
- **콜백 인터페이스**: `Listener` 인터페이스를 통해 연결 성공(`onConnected`), 연결 실패(`onConnectFailed`), 통신 중 끊김(`onDisconnected`)을 `MainActivity`로 알린다.

```java
interface Listener {
    void onConnected(String deviceName);
    void onConnectFailed(String reason);
    void onDisconnected();
}
```

---

## 7. UI/UX 설계

### 7.1 화면 구성

메인 화면은 단일 `Activity` 내에서 모든 기능을 제공하며, 3개의 레이어로 구성된다.

```
┌─────────────────────────────┐
│ 헤더 (로고 + 앱 이름 + 설정) │
├─────────────────────────────┤
│ 연결 카드 (상태 점 + 버튼)   │
├─────────────────────────────┤
│    방향 패드 (D-Pad)         │
│  ┌───┐                     │
│  │ ▲ │                     │
│  ├───┼───────────────┤      │
│  │ ◀ │  ● STOP  │ ▶ │      │
│  └───┴─────────────┴─┘      │
│       │ ▼ │                 │
│       └───┘                 │
├─────────────────────────────┤
│ 리프트 (올림 / 내림)         │
├─────────────────────────────┤
│ 그리퍼 (닫힘 / 열림 + 상태)  │
├─────────────────────────────┤
│ 텔레메트리 (어두운 패널)      │
│  마지막 바이트 | 상태 레이블  │
│  [명령 칩 × 9]               │
└─────────────────────────────┘

[바텀시트 — 기기 선택 (슬라이드 업)]
[토스트 — 하단 중앙 알림]
```

### 7.2 컬러 팔레트

| 색상 이름 | Hex | 용도 |
|-----------|-----|------|
| `bg_app` | `#F6F7F9` | 앱 배경 (밝은 회색) |
| `white` | `#FFFFFF` | 카드 배경 |
| `brand` | `#3182F6` | 브랜드 파란색 (버튼, 선택 상태, 연결) |
| `ink` | `#191F28` | 주 텍스트 |
| `ink2` | `#4E5968` | 보조 텍스트 |
| `gray` | `#8B95A1` | 회색 텍스트, 아이콘 |
| `line` | `#E5E8EB` | 카드 테두리, 구분선 |
| `danger` | `#F04452` | 정지 버튼, 에러 상태 |
| `danger_dark` | `#D22030` | 정지 버튼 눌림 상태 |
| `ok` | `#03B26C` | 연결됨 상태 점 |
| `green_dot` | `#15C47E` | 연결 상태 도트 |
| `disabled_text` | `#C4CBD3` | 비활성화된 버튼 텍스트 |
| `telemetry_bg` | `#191F28` | 텔레메트리 패널 배경 |

### 7.3 폰트

Pretendard 폰트를 4가지 굵기로 사용하여 한글 가독성을 최적화하였다.

| 파일 | 굵기 | 용도 |
|------|------|------|
| `pretendard_regular.ttf` | 400 | 기본 본문 텍스트 |
| `pretendard_medium.ttf` | 500 | 보조 레이블, 설명 |
| `pretendard_semibold.ttf` | 600 | 섹션 제목, 강조 텍스트 |
| `pretendard_bold.ttf` | 700 | 헤더, 주요 버튼 |

### 7.4 인터랙션 패턴

| 패턴 | 구현 방식 | 적용 대상 |
|------|----------|----------|
| Hold-to-drive | `ACTION_DOWN` → 명령 / `ACTION_UP` → 정지 | 다리 방향 버튼 |
| Jog 반복 | `Handler.postDelayed()` 재귀 호출 | 리프트 버튼 |
| 탭 전송 | `setOnClickListener` 1회 전송 | 그리퍼 버튼 |
| 스케일 애니메이션 | 누름: 0.95배 (90ms) / 뗌: 1.0배 (90ms) | 모든 제어 버튼 |
| 바텀시트 슬라이드 | `translationY` 애니메이션 (260ms) | 기기 선택 패널 |
| 펄스 애니메이션 | `ObjectAnimator` alpha 반복 | 연결 중 상태 점 |

---

## 8. 데이터 저장

### 8.1 SharedPreferences 구조

| 키 | 타입 | 기본값 | 설명 |
|----|------|--------|------|
| `lift_sensitivity` | `int` | `3` | 리프트 민감도 레벨 (0~4) |

### 8.2 민감도 레벨 대응표

| 레벨 | 반복 간격 | 설명 |
|------|----------|------|
| 0 | 250ms | 매우 낮음 (느리게 이동) |
| 1 | 150ms | 낮음 |
| 2 | 100ms | 중간 |
| 3 | 80ms | 높음 **(기본값)** |
| 4 | 50ms | 매우 높음 (빠르게 이동) |

레벨은 설정 다이얼로그의 `SeekBar`로 조정하며, "적용" 버튼 클릭 시 즉시 `SharedPreferences`에 저장된다.

---

## 9. Android 권한 및 호환성

### 9.1 선언된 권한

| 권한 | 적용 SDK | 사유 |
|------|---------|------|
| `BLUETOOTH_CONNECT` | API 31+ | 페어링된 기기 목록 조회 및 연결 |
| `BLUETOOTH_SCAN` | API 31+ | 주변 기기 검색 (위치정보 불필요 플래그 적용) |
| `BLUETOOTH` | API 21~30 | 구버전 Bluetooth 기본 권한 |
| `BLUETOOTH_ADMIN` | API 21~30 | 구버전 Bluetooth 기기 검색 |
| `ACCESS_FINE_LOCATION` | API 21~30 | Android 11 이하에서 BT 기기 검색 시 위치 권한 필요 |

### 9.2 버전별 런타임 권한 처리

Android 12(API 31) 이상과 미만의 권한 체계가 다르므로, 앱 실행 시 `Build.VERSION.SDK_INT`를 기준으로 요청 권한 목록을 분기한다.

```
if (SDK >= 31) {
    요청: [BLUETOOTH_CONNECT, BLUETOOTH_SCAN]
} else {
    요청: [BLUETOOTH, BLUETOOTH_ADMIN, ACCESS_FINE_LOCATION]
}
```

권한 거부 시에는 Toast 메시지로 안내하며, 연결 버튼을 비활성화 상태로 유지한다.

### 9.3 하드웨어 요구사항

```xml
<uses-feature android:name="android.hardware.bluetooth" android:required="true" />
```

Bluetooth 미지원 기기에는 Play Store에서 앱이 노출되지 않도록 필수 하드웨어로 선언하였다.

---

## 10. 구현 상세 — 주요 로직

### 10.1 HoldButton (Hold-to-Drive) 구현

다리 방향 버튼의 hold 동작은 `View.OnTouchListener`로 구현된다. `ACTION_DOWN` 이벤트에서 명령 바이트를 1회 전송하고, `ACTION_UP` 또는 `ACTION_CANCEL`에서 정지 바이트(`'0'`)를 전송한다. 버튼에서 손가락이 화면 밖으로 벗어나는 경우도 `ACTION_CANCEL`로 처리하여 안전하게 정지한다.

```
ACTION_DOWN  →  send('1') [예: 전진]
ACTION_UP    →  send('0') [정지]
ACTION_CANCEL→  send('0') [정지 (손가락 이탈)]
```

### 10.2 리프트 Jog 반복 전송 구현

`Handler.postDelayed()`를 재귀적으로 호출하는 방식으로 구현한다. `ACTION_DOWN` 시 첫 번째 Runnable을 등록하고, 각 Runnable의 실행 마지막에 자기 자신을 다시 `postDelayed()`로 등록한다. `ACTION_UP` 시 `removeCallbacks()`로 재귀를 중단하고 위치유지 명령(`'9'`)을 전송한다.

```
ACTION_DOWN → sendJog() 최초 실행
  sendJog():
    send('7')  // 올림 명령
    handler.postDelayed(sendJog, interval)  // 재귀 등록

ACTION_UP → handler.removeCallbacks(sendJog)
           send('9')  // 위치유지
```

### 10.3 비동기 Bluetooth I/O 처리

`BluetoothService`는 `Executors.newSingleThreadExecutor()`로 단일 백그라운드 스레드를 유지한다. `connect()`와 `send()` 호출은 이 스레드에 태스크로 제출(`executor.submit()`)되어 UI 스레드를 블로킹하지 않는다. 콜백(`onConnected`, `onDisconnected` 등)은 `Handler(Looper.getMainLooper())`를 통해 UI 스레드에서 실행된다.

```
UI 스레드            단일 I/O 스레드
    │                      │
    │──connect() submit──▶  │── socket.connect() [블로킹]
    │                      │
    │◀── onConnected() ─────│ (Handler → Main Looper)
    │                      │
    │──send('1') submit──▶  │── outputStream.write()
```

### 10.4 onPause 안전장치

앱이 백그라운드로 전환될 때(전화 수신, 홈 버튼 등) 로봇이 계속 동작하는 위험을 방지하기 위해 `onPause()`에서 다음 동작을 순서대로 수행한다.

1. 리프트 jog 반복 Runnable 즉시 제거
2. 다리 정지 명령(`'0'`) 전송
3. 리프트 위치유지 명령(`'9'`) 전송

---

*이 보고서는 `E:\AndroidLab\project_gys\final\android` 프로젝트를 기준으로 작성되었습니다.*
