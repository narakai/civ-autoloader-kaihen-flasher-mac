# Civ-Autoloader + kaiHEN Flasher — macOS 사용 설명서

이 문서는 macOS 앱 자체에 대한 설명입니다: 다운로드/빌드 방법, Gatekeeper
통과 방법, ESP32-S3 플래싱, SD 카드 준비. 플래싱이 끝난 뒤 Switch 2에서
실제로 어떻게 진행하는지(설치/부팅 절차)는 이 문서에 따로 옮겨 적지 않고,
앱 안의 **INSTRUCTIONS** 창(영어/中文) 한 곳에서만 관리합니다 — 그래야
여러 문서가 서로 어긋나지 않습니다.

## 준비물

- macOS를 실행하는 Mac(Apple Silicon 또는 Intel 모두 가능).
- ESP32-S3 보드(16MB flash / 8MB PSRAM).
- 본인 소유의 `prod.keys` — 본인이 이미 해킹한 Switch 1에서 직접 덤프한
  것. 이 앱은 절대 대신 받아오거나 생성하지 않습니다.
- microSD 또는 microSD Express 카드.
- 펌웨어 **23.0.1**인 Switch 2와 물리 카트리지 **Civilization VII**
  버전 **1.0.0**. 시작하기 전에 상위 Civ-Autoloader의
  [`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)를
  먼저 읽으세요.

## 0단계 — 환경 설치, 또는 빌드된 앱 바로 다운로드

**가장 쉬운 방법: 빌드된 앱 다운로드.** 이 저장소의
[Releases](../../releases)에서 `SWITCH2-Mac-Flasher.dmg`를 받고, dmg를 열어
앱을 Applications 폴더로 드래그하세요.

유료 Apple Developer ID로 서명되지 않았기 때문에 처음 실행할 때
Gatekeeper가 막습니다. 아래 중 하나를 선택하세요:

- **시스템 설정 경로**: 한 번 더블클릭해서 열어 보면(차단됨), **시스템
  설정 → 개인정보 보호 및 보안**으로 가서 이 앱이 차단되었다는 메시지를
  찾아 **그래도 열기**를 클릭하고, 나타나는 확인 창에서 다시 확인합니다.
- **터미널 경로**(한 번만 실행, Settings 클릭 불필요):
  ```bash
  xattr -cr "/Applications/SWITCH2-Mac-Flasher.app"
  ```
  이후 평소처럼 열면 됩니다.

**또는 서명되지 않은 바이너리를 실행하고 싶지 않다면 소스에서 바로
실행하세요**:

```bash
git clone https://github.com/narakai/CivSwitchFS-kaiHEN-Safe-Edition-Mac.git
cd CivSwitchFS-kaiHEN-Safe-Edition-Mac
./setup.sh
./venv/bin/python3 switch2_flasher_mac.py
```

`setup.sh`는 `venv/`를 만들고 `pyserial` + `esptool` + `certifi`를
설치하며, `python3`에 `tkinter`가 없으면 Homebrew로 `python-tk`도
설치해 줍니다.

## 1단계 — 앱 실행 후 prod.keys 선택

앱을 실행하고 "prod.keys" 옆의 **Browse...**를 눌러 본인의 `prod.keys`
파일을 선택하세요. 다음에 다시 열면 기억되어 있으며, 이 파일은 업로드도
다운로드도 되지 않습니다.

## 2단계 — ESP32-S3 플래싱

보드를 USB로 연결하면 상태 표시가 **Board found**로 바뀝니다. 처음
사용할 때 앱이 백그라운드에서 최신 Civ-Autoloader ESP32-S3 릴리스
패키지를 다운로드합니다(한 번 인터넷 연결 필요, 이후 캐시됨).

보드와 패키지가 모두 준비되면 큰 버튼이 빨간색 **FLASH ESP32-S3**로
바뀝니다. 클릭하고 확인한 뒤 완료될 때까지 기다리세요(도중에 보드를
뽑지 마세요). 아래 로그 창에 esptool 자체 출력이 표시됩니다.

### 보드를 찾지 못할 때

- 다른 USB 케이블/포트를 사용해 보세요 — 일부 케이블은 전원 전용입니다.
- 그래도 `esptool`이 연결되지 않으면 **BOOT**를 누른 채로 **RESET**을
  살짝 눌렀다 놓은 뒤 **BOOT**를 놓고 다시 시도하세요.

## 3단계 — SD 카드 준비

**SD CARD FILES**를 클릭하고 목록에서 카드를 선택하세요.

- 파일 시스템이 FAT32나 exFAT가 아니면 먼저 **Format as FAT32** 또는
  **Format as exFAT**로 포맷하세요(카드 전체가 지워집니다 — FAT32는
  별도 드라이버 없이 어디서나 동작하고, exFAT는 Switch 기본 형식이지만
  일부 Switch 2 펌웨어에 드라이버가 없습니다).
- **INSTALL kaiHEN**을 클릭해 최신 kaiHEN(SeanHeuc fork)을 카드에
  씁니다.
- 선택적으로 **INSTALL nx2-flow**를 클릭하면 kaiHEN 기반 게임 덤프
  런처도 함께 설치됩니다. 이후 게임 덤프는 `<카드>/nx2-flow/games/`에
  넣고, `.nsp`/`.xci`처럼 언팩이 필요한 경우 본인의 `prod.keys`를
  `<카드>/switch/prod.keys`에도 복사하세요.

기록된 모든 파일은 해시로 검증된 뒤에야 완료로 표시됩니다.

## 4단계 — 앱 내 설명을 따라 진행

앱 상단의 **INSTRUCTIONS**를 클릭하면 "트리거 세이브 설치" + "매 부팅
시" 전체 절차를 영어/中文로 볼 수 있습니다. 보조 화면(또는 휴대폰)에
이 창을 띄워 두고 콘솔에서 따라 하면 편합니다.

## 업데이트 확인

**CHECK FOR UPDATES**는 Civ-Autoloader의 최신 릴리스 태그를 보여줄
뿐입니다 — 앱은 어차피 플래싱/설치할 때마다 최신 릴리스를 다시
받아오므로, 따로 "적용"할 업데이트는 없습니다.

## 문제 해결

| 증상 | 대처 |
|---|---|
| "그래도 열기" 후에도 계속 차단됨 | 위의 `xattr -cr` 명령을 실행한 뒤 다시 실행 |
| `esptool`이 보드에 연결 안 됨 | **BOOT**를 누른 채 **RESET**을 살짝 누른 뒤 **BOOT**를 놓고 재시도 |
| 보드는 찾았는데 플래싱 도중 실패 | 다른 USB 케이블/포트 사용; USB 허브 사용 금지 |
| SD 카드 버튼이 계속 비활성화됨 | 파일 시스템이 FAT32/exFAT가 아님 — 먼저 포맷 |
| 다운로드 실패(패키지/kaiHEN/nx2-flow) | 인터넷 연결 확인 후 재시도; 앱은 매번 최신 릴리스를 다시 확인함 |

## 이 앱이 하지 않는 것

- Pico 경로는 지원하지 않습니다 — Civ-Autoloader가 권장하는 완전 자동
  ESP32-S3 경로만 지원합니다.
- `prod.keys`를 대신 덤프하거나 생성하거나 다운로드하지 않습니다.
- Nintendo 펌웨어, 게임 파일, 또는 상위 프로젝트의 SD 카드 파일/펌웨어
  이미지를 포함하지 않습니다 — 모두 버튼을 누르는 순간 각 프로젝트의
  GitHub 릴리스에서 직접 받아옵니다.
