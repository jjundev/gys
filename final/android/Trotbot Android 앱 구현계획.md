# Trotbot Android 앱 구현계획

> **프로젝트**: 지능형융합제어시스템설계 3조 — Trotbot 원격조종 앱
> **문서 버전**: v1.1 (리프트 CN0023 위치서보 jog — hold-repeat 반영)
> **작성일**: 2026-06-11
> **상위 문서**: [`Trotbot 제어시스템 명세서.md`](Trotbot%20제어시스템%20명세서.md) (§7 Android 앱 항목의 상세 구현계획)
> **개발 방식**: 네이티브 (Android Studio · Java) — App Inventor 미사용, 프로토콜만 동일 채택
> **목표**: HC-05(SPP)로 단일 문자 명령(`0`~`9`)을 송신하는 hold-to-drive RC 리모컨

---

## 0. 이 문서의 범위

명세서 §7을 "그대로 따라 치면 동작하는" 수준으로 확장한 것. 아래를 모두 포함한다.

- 빌드 환경·제약 (한글 경로 회피)
- 프로젝트 파일 트리 / Gradle / 권한(Manifest)
- **복붙 가능한 전체 코드** — `BluetoothService.java`, `MainActivity.java`, `activity_main.xml`
- 송신 로직: 다리 hold-to-drive(연속회전 폭주 방지) + 리프트 hold-repeat jog(위치서보)
- 연결 UX·에러 처리·생명주기 안전장치
- 단계별 구현 체크리스트 / 테스트 계획 / 완료 기준(DoD)

아두이노 측·프로토콜·전원 설계는 상위 명세서를 단일 출처(SSOT)로 삼는다. 이 문서는 **앱만** 다룬다.

---

## 1. ⚠️ 빌드 환경 & 한글 경로 제약 (1순위 함정)

| 항목 | 값 | 비고 |
|---|---|---|
| IDE | Android Studio (Koala 이상) | |
| 언어 | **Java** | 명세서 코드 스니펫·PDF 학습자료와 일치. Kotlin 변환도 가능 |
| JDK | 17 (Android Studio 내장 JBR) | |
| `compileSdk` / `targetSdk` | 34 | Android 14 |
| `minSdk` | 21 (Lollipop) | SPP는 구버전부터 지원. 권한만 API 31 기준 분기 |
| 빌드 경로 | **`C:\dev\trotbot_app\`** | ASCII 전용 |

### 경로 운용 규칙 (반드시 지킬 것)
- 현재 작업트리(`...\현준대학\지융디\`)는 **한글**이라 Gradle/AGP가 깨진다.
- **원본(authoritative) 소스**는 버전관리를 위해 `final/android/` 에 둔다.
- **빌드는 ASCII 사본**(`C:\dev\trotbot_app\`)에서만 한다. 동기화는 `robocopy`:

```powershell
# 한글경로 → ASCII 빌드경로 미러링 (.gradle/build 산출물 제외)
robocopy "C:\Users\Hyunjun\Desktop\현준대학\지융디\final\android" `
         "C:\dev\trotbot_app" /MIR /XD .gradle build .idea
```

> APK가 나오면 거꾸로 `C:\dev\trotbot_app\app\build\outputs\apk\debug\app-debug.apk` 를 `final/android/` 로 복사해 보관.

---

## 2. 프로젝트 구조

새 프로젝트: **Empty Views Activity** (Compose 아님, View 시스템) · 패키지 `com.trotbot.rc`.

```
C:\dev\trotbot_app\                 ← ASCII 빌드 경로
└─ app/
   ├─ build.gradle                  ← §3
   └─ src/main/
      ├─ AndroidManifest.xml        ← §4 (권한)
      ├─ java/com/trotbot/rc/
      │  ├─ MainActivity.java       ← §7 (UI + hold-to-drive + 연결)
      │  └─ BluetoothService.java   ← §6 (SPP 연결·송신, 백그라운드 스레드)
      └─ res/
         ├─ layout/activity_main.xml   ← §8 (방향패드·그리퍼·정지)
         └─ values/strings.xml
```

클래스는 명세서대로 **2분할**: UI/생명주기(`MainActivity`) ↔ 통신(`BluetoothService`).

---

## 3. Gradle 설정 (`app/build.gradle`)

블루투스 클래식(SPP)은 프레임워크 기본 제공 → **추가 의존성 없음**.

```gradle
android {
    namespace 'com.trotbot.rc'
    compileSdk 34

    defaultConfig {
        applicationId "com.trotbot.rc"
        minSdk 21
        targetSdk 34
        versionCode 1
        versionName "1.0"
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
}

dependencies {
    implementation 'androidx.appcompat:appcompat:1.7.0'
    implementation 'androidx.constraintlayout:constraintlayout:2.1.4'
}
```

---

## 4. 권한 (`AndroidManifest.xml`)

Android 12(API 31)에서 BT 권한 체계가 바뀌었다 → **버전 분기**가 핵심.

```xml
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <!-- Android 12(API 31) 이상 -->
    <uses-permission android:name="android.permission.BLUETOOTH_CONNECT" />
    <uses-permission android:name="android.permission.BLUETOOTH_SCAN"
        android:usesPermissionFlags="neverForLocation" />

    <!-- Android 11(API 30) 이하 -->
    <uses-permission android:name="android.permission.BLUETOOTH"
        android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_ADMIN"
        android:maxSdkVersion="30" />
    <!-- 구버전에서 기기 '검색'에 필요. 이미 페어링된 기기만 쓰면 불필요할 수 있음 -->
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION"
        android:maxSdkVersion="30" />

    <uses-feature android:name="android.hardware.bluetooth" android:required="true" />

    <application
        android:label="Trotbot RC"
        android:theme="@style/Theme.AppCompat.Light.NoActionBar">
        <activity android:name=".MainActivity"
            android:screenOrientation="portrait"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

> **권한 단순화 전략**: HC-05는 **안드로이드 설정에서 미리 페어링(비번 `1234`)** 해두고, 앱은 `getBondedDevices()`(페어링 목록)만 쓴다. 그러면 런타임에 실제로 필요한 건 API 31+의 `BLUETOOTH_CONNECT` 하나로 사실상 충분하다. `BLUETOOTH_SCAN`·위치권한은 앱 내 "검색"을 구현할 때만 의미가 있다. 본 계획은 **페어링 목록 방식**을 1순위로 채택.

---

## 5. 통신 ↔ UI 매핑 (추적표)

명세서 §3 프로토콜을 UI 위젯·이벤트에 1:1로 묶는다. **앱이 보내는 바이트의 단일 출처.**

| UI 버튼 | 서보 타입 | DOWN(누름) | UP(뗌) | 이벤트 방식 |
|---|---|---|---|---|
| 전진 ▲ | 연속회전(다리) | `'1'` | `'0'` | hold (onTouch) |
| 후진 ▼ | 연속회전(다리) | `'2'` | `'0'` | hold |
| 우회전 ▶ | 연속회전(다리) | `'3'` | `'0'` | hold |
| 좌회전 ◀ | 연속회전(다리) | `'4'` | `'0'` | hold |
| 좌 넛지(위상) | 연속회전(다리) | `'L'` | — | **tap (onClick·자동종료)** |
| 우 넛지(위상) | 연속회전(다리) | `'R'` | — | **tap (onClick·자동종료)** |
| 그리퍼 올림 | **위치 서보**(리프트) | `'7'` 반복 | (중단) | **hold-repeat** |
| 그리퍼 내림 | **위치 서보**(리프트) | `'8'` 반복 | (중단) | **hold-repeat** |
| 잡기(파지) | **위치 서보** | `'5'` | — | **tap (onClick)** |
| 놓기 | **위치 서보** | `'6'` | — | **tap** |
| ■ 비상정지 | 다리+리프트 | `'0'`+`'9'` | — | tap |

핵심 규칙 3가지:
1. **다리(연속회전)** = 누르는 동안만 동작 → 손 떼면 즉시 정지바이트(`0`). 안 보내면 영원히 돈다.
2. **리프트(위치 서보 jog)** = 누르는 동안 `7`/`8`를 **반복 송신**해 스르륵 이동 → 떼면 반복만 멈추면 그 높이 유지(위치서보라 폭주 없음, 정지바이트 불필요). `9`는 명시적 위치유지용(비상정지·`onPause`에서만 사용).
3. **그리퍼 잡기/놓기(위치 서보)** = 한 번 탭 = 그 각도로 가서 유지. 정지바이트 없음.

---

## 6. `BluetoothService.java` — 연결·송신 (백그라운드 스레드)

`socket.connect()`·`out.write()`는 **블로킹 I/O** → UI 스레드에서 호출하면 ANR.
단일 스레드 `ExecutorService`가 소켓·OutputStream을 소유하고, 송신은 거기에 위임한다(순서 보장 + 저지연).

```java
package com.trotbot.rc;

import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothSocket;
import android.os.Handler;
import android.os.Looper;

import java.io.IOException;
import java.io.OutputStream;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** HC-05(SPP) 연결을 소유하고 단일 명령 바이트를 백그라운드에서 송신한다. */
public class BluetoothService {

    /** SPP 표준 UUID — 고정 (명세서 §7) */
    public static final UUID SPP_UUID =
            UUID.fromString("00001101-0000-1000-8000-00805F9B34FB");

    public interface Listener {
        void onConnected(String deviceName);
        void onConnectFailed(String reason);
        void onDisconnected();          // 연결 후 끊김(쓰기 실패)
    }

    private final BluetoothAdapter adapter = BluetoothAdapter.getDefaultAdapter();
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final Listener listener;

    private BluetoothSocket socket;
    private OutputStream out;
    private volatile boolean connected = false;

    public BluetoothService(Listener listener) { this.listener = listener; }

    public boolean isConnected() { return connected; }

    /** 호출 전 BLUETOOTH_CONNECT 권한이 보장되어야 한다(MainActivity에서 확인). */
    @SuppressLint("MissingPermission")
    public void connect(final BluetoothDevice device) {
        io.execute(() -> {
            try {
                if (adapter.isDiscovering()) adapter.cancelDiscovery(); // 연결 전 검색 중단
                socket = device.createRfcommSocketToServiceRecord(SPP_UUID);
                socket.connect();                         // ★ 블로킹 — 백그라운드 필수
                out = socket.getOutputStream();
                connected = true;
                final String name = device.getName();
                ui.post(() -> listener.onConnected(name));
            } catch (IOException e) {
                connected = false;
                closeQuietly();
                ui.post(() -> listener.onConnectFailed(String.valueOf(e.getMessage())));
            }
        });
    }

    /** 명령 바이트 1개 송신. UI 스레드에서 호출해도 안전(내부에서 io 스레드로 위임). */
    public void send(final char c) {
        if (!connected) return;
        io.execute(() -> {
            try {
                out.write(c);
                out.flush();
            } catch (IOException e) {            // 주행 중 끊김 감지
                connected = false;
                closeQuietly();
                ui.post(listener::onDisconnected);
            }
        });
    }

    public void close() { io.execute(this::closeQuietly); }

    private void closeQuietly() {
        connected = false;
        try { if (out != null) out.close(); } catch (IOException ignored) {}
        try { if (socket != null) socket.close(); } catch (IOException ignored) {}
        out = null; socket = null;
    }
}
```

설계 포인트:
- **단일 스레드 executor** = 명령 순서 보장(전진 → 정지가 뒤집히지 않음) + ANR 방지.
- `send()`는 `connected=false`면 조용히 무시 → 연결 전 버튼 눌러도 크래시 없음.
- 쓰기 실패(`IOException`)를 끊김으로 간주해 UI에 콜백 → 사용자가 재연결 인지.

---

## 7. `MainActivity.java` — UI · 권한 · hold-to-drive

```java
package com.trotbot.rc;

import android.Manifest;
import android.annotation.SuppressLint;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.MotionEvent;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AlertDialog;
import androidx.appcompat.app.AppCompatActivity;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import java.util.ArrayList;
import java.util.List;

public class MainActivity extends AppCompatActivity implements BluetoothService.Listener {

    private static final int REQ_PERM = 100;
    private static final int LIFT_REPEAT_MS = 80;   // 리프트 jog 반복 주기(ms) — 누르는 동안 7/8 송신 간격
    private BluetoothService bt;
    private TextView txtStatus;
    private final Handler liftHandler = new Handler(Looper.getMainLooper());  // 리프트 jog 반복용

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        setContentView(R.layout.activity_main);

        txtStatus = findViewById(R.id.txtStatus);
        bt = new BluetoothService(this);

        findViewById(R.id.btnConnect).setOnClickListener(v -> ensurePermsThenPick());

        // 다리(연속회전): 누르는 동안 동작 → 손 떼면 정지바이트('0')
        holdToDrive(R.id.btnFwd,   '1', '0');
        holdToDrive(R.id.btnBack,  '2', '0');
        holdToDrive(R.id.btnRight, '3', '0');
        holdToDrive(R.id.btnLeft,  '4', '0');

        // 리프트(위치 서보 jog): 누르는 동안 7/8 반복 송신=스르륵, 떼면 그 높이 유지
        holdToRepeat(R.id.btnLiftUp,   '7');
        holdToRepeat(R.id.btnLiftDown, '8');

        // 위치 서보(그리퍼 잡기/놓기): 탭 = 그 각도로 가서 유지
        findViewById(R.id.btnGrab).setOnClickListener(v -> bt.send('5'));
        findViewById(R.id.btnRelease).setOnClickListener(v -> bt.send('6'));

        // 비상정지: 다리·리프트 동시 정지
        findViewById(R.id.btnStop).setOnClickListener(v -> {
            liftHandler.removeCallbacksAndMessages(null);   // 리프트 jog 반복 중단
            bt.send('0'); bt.send('9');                     // 다리 정지 + 리프트 위치유지
        });
    }

    /** 다리(연속회전): DOWN에 동작문자, UP/CANCEL에 정지문자 — 폭주 방지 핵심 */
    @SuppressLint("ClickableViewAccessibility")
    private void holdToDrive(int id, final char down, final char up) {
        findViewById(id).setOnTouchListener((v, e) -> {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    bt.send(down); v.setPressed(true); return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:   // 손가락이 버튼 밖으로 미끄러져도 정지 보장
                    bt.send(up); v.setPressed(false); v.performClick(); return true;
            }
            return false;
        });
    }

    /** 리프트(위치 서보) jog: 누르는 동안 c('7'/'8')를 LIFT_REPEAT_MS마다 반복 송신해
     *  스르륵 상승/하강. 떼면 반복만 멈추면 위치서보가 그 각도에서 유지(폭주 없음). */
    @SuppressLint("ClickableViewAccessibility")
    private void holdToRepeat(int id, final char c) {
        final Runnable[] tick = new Runnable[1];
        tick[0] = () -> { bt.send(c); liftHandler.postDelayed(tick[0], LIFT_REPEAT_MS); };
        findViewById(id).setOnTouchListener((v, e) -> {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    v.setPressed(true);
                    liftHandler.removeCallbacks(tick[0]);   // 중복 방지
                    liftHandler.post(tick[0]);              // 즉시 1회 + 이후 반복
                    return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:             // 버튼 밖 이탈도 중단 보장
                    v.setPressed(false);
                    liftHandler.removeCallbacks(tick[0]);   // 반복 중단 → 그 높이서 멈춤
                    v.performClick();
                    return true;
            }
            return false;
        });
    }

    // ── 권한 확인 → 페어링 기기 선택 → 연결 ──
    private void ensurePermsThenPick() {
        String[] perms = (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S)
                ? new String[]{ Manifest.permission.BLUETOOTH_CONNECT,
                                Manifest.permission.BLUETOOTH_SCAN }
                : new String[]{ Manifest.permission.ACCESS_FINE_LOCATION };
        List<String> need = new ArrayList<>();
        for (String p : perms)
            if (ContextCompat.checkSelfPermission(this, p) != PackageManager.PERMISSION_GRANTED)
                need.add(p);
        if (need.isEmpty()) pickPairedDevice();
        else ActivityCompat.requestPermissions(this, need.toArray(new String[0]), REQ_PERM);
    }

    @Override
    public void onRequestPermissionsResult(int rc, @NonNull String[] p, @NonNull int[] r) {
        super.onRequestPermissionsResult(rc, p, r);
        if (rc != REQ_PERM) return;
        for (int g : r) if (g != PackageManager.PERMISSION_GRANTED) {
            toast("블루투스 권한이 필요합니다");
            return;
        }
        pickPairedDevice();
    }

    @SuppressLint("MissingPermission")
    private void pickPairedDevice() {
        BluetoothAdapter adapter = BluetoothAdapter.getDefaultAdapter();
        if (adapter == null) { toast("블루투스 미지원 기기"); return; }
        if (!adapter.isEnabled()) { toast("블루투스를 켜주세요"); return; }

        final List<BluetoothDevice> devices = new ArrayList<>(adapter.getBondedDevices());
        if (devices.isEmpty()) { toast("먼저 설정에서 HC-05와 페어링하세요"); return; }

        ArrayAdapter<String> names =
                new ArrayAdapter<>(this, android.R.layout.simple_list_item_1);
        for (BluetoothDevice d : devices) names.add(d.getName() + "\n" + d.getAddress());

        new AlertDialog.Builder(this)
                .setTitle("HC-05 선택")
                .setAdapter(names, (dlg, which) -> {
                    txtStatus.setText("연결 중…");
                    bt.connect(devices.get(which));
                })
                .show();
    }

    private void toast(String s) { Toast.makeText(this, s, Toast.LENGTH_SHORT).show(); }

    // ── BluetoothService.Listener ──
    @Override public void onConnected(String name)  { txtStatus.setText("연결됨: " + name); }
    @Override public void onConnectFailed(String r) { txtStatus.setText("연결 실패: " + r); }
    @Override public void onDisconnected()          { txtStatus.setText("연결 끊김 — 재연결 필요"); }

    // ── 안전장치: 앱이 백그라운드로 가면 로봇 정지, 종료 시 소켓 닫기 ──
    @Override protected void onPause()   { super.onPause(); liftHandler.removeCallbacksAndMessages(null); bt.send('0'); bt.send('9'); }
    @Override protected void onDestroy() { super.onDestroy(); bt.close(); }
}
```

설계 포인트:
- `ACTION_CANCEL`도 정지 처리 → 누른 채 손가락이 버튼 밖으로 미끄러져도 **로봇이 멈춘다**(10m 주행 안전).
- **리프트 jog**: `holdToRepeat`가 누르는 동안 `7`/`8`를 `LIFT_REPEAT_MS`(80ms)마다 송신 → "스르륵" 이동. 떼면(`UP`/`CANCEL`) 반복만 멈추고 위치서보가 그 각도 유지(정지바이트 불필요). `onPause`·비상정지에서 `liftHandler`를 비워 백그라운드 잔여 송신을 차단.
- `onPause()`에서 정지바이트(`0`) 전송 → 주행 중 전화 오거나 홈으로 나가도 다리 폭주 방지.
- 페어링 목록(`getBondedDevices`) 방식 → 검색/위치권한 부담 최소화.

---

## 8. 레이아웃 (`res/layout/activity_main.xml`)

상단 연결바 + 방향 패드(3×3) + 리프트/그리퍼 + 큰 비상정지. 스타일은 자유, **id만 코드와 일치**시키면 된다.

```xml
<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:padding="16dp"
    android:keepScreenOn="true">

    <!-- 연결 바 -->
    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content"
        android:orientation="horizontal" android:gravity="center_vertical">
        <Button android:id="@+id/btnConnect" android:layout_width="wrap_content"
            android:layout_height="wrap_content" android:text="연결" />
        <TextView android:id="@+id/txtStatus" android:layout_width="0dp"
            android:layout_height="wrap_content" android:layout_weight="1"
            android:paddingStart="12dp" android:text="연결 안 됨" android:textSize="16sp" />
    </LinearLayout>

    <!-- 방향 패드 -->
    <LinearLayout android:layout_width="match_parent" android:layout_height="0dp"
        android:layout_weight="1" android:orientation="vertical"
        android:gravity="center" android:layout_marginTop="12dp">

        <Button android:id="@+id/btnFwd"  android:text="▲ 전진"
            android:layout_width="120dp" android:layout_height="64dp" />

        <LinearLayout android:layout_width="wrap_content" android:layout_height="wrap_content"
            android:orientation="horizontal" android:layout_marginVertical="8dp">
            <Button android:id="@+id/btnLeft"  android:text="◀"
                android:layout_width="100dp" android:layout_height="64dp" />
            <Button android:id="@+id/btnStop"  android:text="■\n정지"
                android:layout_width="100dp" android:layout_height="64dp"
                android:layout_marginHorizontal="8dp" />
            <Button android:id="@+id/btnRight" android:text="▶"
                android:layout_width="100dp" android:layout_height="64dp" />
        </LinearLayout>

        <Button android:id="@+id/btnBack"  android:text="▼ 후진"
            android:layout_width="120dp" android:layout_height="64dp" />
    </LinearLayout>

    <!-- 리프트(위치 서보, jog) -->
    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content"
        android:orientation="horizontal" android:layout_marginTop="8dp">
        <Button android:id="@+id/btnLiftUp"   android:text="리프트 ▲ 올림"
            android:layout_width="0dp" android:layout_weight="1" android:layout_height="56dp" />
        <Button android:id="@+id/btnLiftDown" android:text="리프트 ▼ 내림"
            android:layout_width="0dp" android:layout_weight="1" android:layout_height="56dp"
            android:layout_marginStart="8dp" />
    </LinearLayout>

    <!-- 그리퍼(위치 서보) -->
    <LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content"
        android:orientation="horizontal" android:layout_marginTop="8dp">
        <Button android:id="@+id/btnGrab"    android:text="잡기"
            android:layout_width="0dp" android:layout_weight="1" android:layout_height="56dp" />
        <Button android:id="@+id/btnRelease" android:text="놓기"
            android:layout_width="0dp" android:layout_weight="1" android:layout_height="56dp"
            android:layout_marginStart="8dp" />
    </LinearLayout>
</LinearLayout>
```

> `android:keepScreenOn="true"` — 주행 중 화면 꺼짐(슬립) 방지. 리프트는 hold-repeat(위치서보 jog), 잡기/놓기는 tap(위치서보)이라 일반 버튼으로 충분하다.

---

## 9. 사전 준비 — HC-05 페어링 (앱 외부, 1회)

앱 빌드 전에 **폰 설정에서 HC-05를 미리 페어링**해두면 앱은 목록에서 고르기만 하면 된다.

1. 아두이노에 HC-05 결선·전원, AT 설정 완료(명세서 §9: `AT+CLASS=1`, `AT+ROLE=0`, 비번 `1234`).
2. 폰 설정 → 블루투스 → `HC-05` 페어링(비번 `1234`).
3. 앱 실행 → **연결** → 목록에서 `HC-05` 선택 → "연결됨" 확인.

---

## 10. 구현 순서 (체크리스트)

명세서 §10 로드맵의 6번(앱)을 세분화. **아두이노 5번(통합 BT 제어)이 검증된 뒤** 시작.

- [ ] **A. 프로젝트 생성** — Empty Views Activity, 패키지 `com.trotbot.rc`, `C:\dev\trotbot_app\`
- [ ] **B. Manifest 권한** (§4) + `build.gradle` (§3)
- [ ] **C. `BluetoothService.java`** (§6) — 연결·송신·끊김 콜백
- [ ] **D. 레이아웃** (§8) — id만 정확히
- [ ] **E. `MainActivity` 연결부** (§7) — 권한 → 페어링 목록 → connect, 상태표시
- [ ] **F. 에코 검증** — 아두이노 `Serial.println(BT.read())`로 송신문자 확인 (버튼별 `1`~`9`,`0`)
- [ ] **G. hold-to-drive 배선** (§7) — 6개 hold + 2개 tap + 정지
- [ ] **H. 안전장치** — `onPause` 정지, `onDestroy` close, `ACTION_CANCEL` 정지
- [ ] **I. 실로봇 연동** — 버튼 ↔ 실제 서보 동작 일치 확인(방향 부호 포함)
- [ ] **J. 미션 리허설** — 명세서 §8 시나리오대로 10m 왕복

---

## 11. 테스트 계획

| 단계 | 방법 | 합격 기준 |
|---|---|---|
| 에코 | 아두이노 시리얼 모니터에 수신문자 출력 | 모든 버튼이 표의 문자(§5)와 일치 |
| 단일 명령 | 버튼 1개씩 누름 | 해당 서보만 의도대로 동작 |
| **정지 보장** | 전진 누른 채 손가락을 버튼 밖으로 빼기 | 손 떼는 순간(또는 이탈 순간) **다리 정지(`0`)** 수신 |
| 리프트 jog | 올림/내림 길게 hold | 누르는 동안 `7`/`8` **반복 수신**, 리프트 스르륵 이동; 떼면 그 높이 **유지** |
| 그리퍼 유지 | 잡기 1회 탭 | 위치서보가 닫힌 각도 **유지**(추가 바이트 없음) |
| 백그라운드 안전 | 주행 중 홈 버튼 | `onPause` 정지바이트로 로봇 멈춤 |
| 끊김 복구 | 주행 중 HC-05 전원 차단 | "연결 끊김" 표시 + 재연결 시 정상 |
| 연속 부하 | 방향 빠르게 연타·길게 hold | ANR/렉 없음, 명령 순서 유지 |

---

## 12. 엣지 케이스 / 알려진 함정

- **ANR**: `connect()`/`write()`를 UI 스레드에서 호출 금지 → 전부 `io` executor로 위임(§6).
- **다리 연속회전 폭주**: 정지바이트(`0`)를 안 보내면 영원히 돈다 → hold + `ACTION_CANCEL` 정지. 리프트는 위치서보라 폭주 없음 — 단 jog 반복 핸들러(`liftHandler`)를 `ACTION_UP`/`CANCEL`·`onPause`에서 반드시 중단(안 그러면 백그라운드에서 계속 송신).
- **권한 거부**: 사용자가 BT 권한 거부 시 토스트 후 동작 중단(크래시 X). 설정에서 재허용 안내.
- **BT 꺼짐**: `adapter.isEnabled()` 체크 → 토스트. (선택: `ACTION_REQUEST_ENABLE` 인텐트로 켜기 유도)
- **미페어링**: `getBondedDevices()` 비었으면 "설정에서 페어링" 안내.
- **send 시 미연결**: `connected` 가드로 조용히 무시.
- **접근성 린트**: `onTouch`만 쓰면 경고 → `performClick()` 호출로 무마(이미 §7 반영).
- **화면 회전**: 회전 시 Activity 재생성으로 소켓 끊김 → Manifest에서 `screenOrientation="portrait"` 고정으로 회피(이미 §4 반영).

---

## 13. 완료 기준 (Definition of Done)

1. 페어링된 HC-05에 **연결/끊김이 상태 텍스트로** 표시된다.
2. **10개 명령(`0`~`9`) 전부** 의도한 서보를 의도대로 구동한다(추적표 §5 일치).
3. 다리는 **누르는 동안만** 동작하고 **떼는 즉시 정지**한다(손가락 이탈 포함). 리프트는 **누르는 동안 스르륵 이동**하고 **떼면 그 높이를 유지**한다.
4. 그리퍼 잡기/놓기는 **한 번 탭으로 위치 유지**된다.
5. 백그라운드 전환·앱 종료 시 **로봇이 멈추고** 소켓이 닫힌다.
6. 10m 굴절 경로 왕복 미션(명세서 §8)을 앱만으로 텔레오퍼레이션 완수한다.

---

## 부록 A. 송신 바이트 빠른 참조 (앱 관점)

```
hold(다리, 누름→뗌):   전진 1→0   후진 2→0   우회전 3→0   좌회전 4→0
hold-repeat(리프트):   올림 7(반복)   내림 8(반복)   ← 떼면 그 높이 유지
tap(그리퍼):           잡기 5     놓기 6
tap(위상넛지):         좌 L     우 R   ← 뒤처진 다리 짧게 가속(아두이노가 자동 종료)
비상정지:              0 + 9  (다리 정지 + 리프트 위치유지)
```

## 부록 B. Kotlin으로 갈 경우 (선택)

구조는 동일. `OutputStream.write(c.code)`(Int 변환 주의), `setOnTouchListener { v, e -> ... }`, 코루틴(`Dispatchers.IO`)으로 `io` executor를 대체. 본 계획은 학습자료(Java/App Inventor) 연속성을 위해 **Java를 기본**으로 한다.
