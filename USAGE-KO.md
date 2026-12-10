# CivSwitchFS-kaiHEN Safe Edition Flasher — macOS 사용 설명서

**[简体中文](操作说明.md) · [繁體中文](操作說明-繁體.md) · [English](USAGE-EN.md) · [한국어](USAGE-KO.md)**

Windows용 `flasher-app/`를 macOS로 포팅한 버전으로, 기능은 동일합니다: ESP32
플래싱, SD 카드에 kaiHEN 파일 주입, Pico 플래싱. 개발/포팅 세부 사항은
[README-MAC.md](README-MAC.md)에 있으며, 이 문서는 "사용법"만 다룹니다.

## 준비물

- Mac(Apple Silicon이든 Intel이든 상관없음)
- ESP32 보드 하나: ESP32-S3, ESP32-S2(LOLIN S2 Mini), ESP32-WROOM 중 하나,
  용량은 무관
- 선택 사항: Raspberry Pi Pico 또는 Pico 2
- microSD 카드 한 장
- USB 케이블(충전 전용이 아닌 데이터 전송이 되는 케이블)

## 0단계 — 환경 설치, 또는 빌드된 앱 바로 다운로드

**환경을 따로 설치하고 싶지 않다면**, GitHub Actions가 커밋할 때마다
`SWITCH2-Mac-Flasher.dmg`를 다시 빌드해서 이 저장소의
[latest release](../../releases/tag/latest)에 올려둡니다. 다운로드해서
더블클릭으로 마운트한 뒤, 앱을 **응용 프로그램** 폴더로 드래그하면 됩니다.

유료 Apple Developer ID로 서명되어 있지 않아서(README-MAC.md의 "Why
unsigned" 참고), 처음 열 때 Gatekeeper가 막습니다. 최신 macOS(Ventura 이후)
에서는 마우스 우클릭 → **열기**가 바로 통하지 않을 수 있어서, 시스템 설정을
거치는 방법이 가장 확실합니다:

1. 앱을 더블클릭하면 "개발자를 확인할 수 없기 때문에 열 수 없습니다" 같은
   대화 상자가 뜹니다 — 이 단계에서는 **"완료"**를 눌러 닫으세요 (**"휴지통으
   로 이동"은 선택하지 마세요**).
2. **시스템 설정 → 개인정보 보호 및 보안**을 열고 맨 아래 **보안** 항목까지
   스크롤합니다. "'SWITCH2-Mac-Flasher'이(가) 사용이 차단되었습니다" 같은
   문구와 함께 **"그래도 열기"** 버튼이 보일 겁니다 — 그걸 누르세요.
3. 로그인 비밀번호나 Touch ID로 확인을 요청받습니다.
4. 앱을 다시 더블클릭하세요. 이번에는 대화 상자에 **"열기"** 버튼이 추가로
   보일 겁니다 — 누르면 끝. 이후로는 바로 더블클릭으로 실행됩니다.

메뉴 클릭이 번거롭다면, 다운로드한 앱에 다음 명령을 한 번 실행해도 됩니다
(위 과정과 효과는 동일합니다):

```bash
xattr -cr /Applications/SWITCH2-Mac-Flasher.app
```

**위 과정을 다 했는데도 앱이 열자마자 바로 사라지거나 꺼진다면**("개발자를
확인할 수 없다"는 대화 상자가 아니라 진짜로 실행이 안 되는 경우): 이건 권한
문제가 아니라 다른 문제입니다 — 아래 "문제 해결"의
`ModuleNotFoundError: tkinter` 항목을 보세요.

**소스 코드로 직접 실행하고 싶다면**, macOS에는 Python 3가 기본으로 있지만
Tkinter(GUI에 필요한 라이브러리)는 없을 수도 있습니다. 터미널을 열고 이
저장소 폴더로 이동한 뒤:

```bash
./setup.sh
```

이 스크립트가 하는 일:

1. `tkinter`가 있는지 확인하고, 없으면 Homebrew로 맞는 버전의 `python-tk`를
   자동 설치(Homebrew가 없다면 먼저 https://brew.sh에서 설치하라고 안내)
2. 독립된 가상환경 `venv/` 생성
3. 그 안에 `pyserial`(시리얼 포트 인식)과 `esptool`(ESP32 플래싱 도구 — Windows
   버전에 내장된 `esptool.exe`와 같은 도구)을 설치

오류 없이 끝나면 다음 단계로 넘어가면 됩니다.

## 1단계 — 펌웨어, SD 카드 파일, Pico 파일

Windows 버전과 마찬가지로, 이 파일들은 저장소나 빌드된 dmg 안에 들어있지
않습니다(이 프로젝트는 어디까지나 플래싱/주입 도구일 뿐, 상위 exploit 체인
자체의 파일은 포함하지 않습니다). **하지만 직접 준비하거나 빌드할 필요는
없습니다 — 앱이 처음 필요할 때 세 가지를 모두 자동으로 다운로드합니다.**
소스에서 실행할 때는 스크립트 옆에, 빌드된 앱을 쓸 때는
`~/Library/Application Support/SWITCH2Flasher-mac/` 안에 저장되며, 어디
있는지 신경 쓸 필요도 없습니다:

| 폴더 | 내용 | 언제 받아오는지 |
|---|---|---|
| `resources/` | `firmware-s3.bin.gz`, `firmware-s2.bin.gz`, `firmware-esp32.bin.gz` | 앱 시작 시, 없으면 Windows 버전 공개 릴리스의 .exe에서 바로 추출 |
| `sd/` | `manifest.txt` + kaiHEN SD 카드 파일들 | **SD CIV7 FILES**를 처음 누를 때 |
| `pico/` | `.uf2` 파일 4개(Pico 1/2, US/JIS) | **FLASH PICO (BOOTSEL)**을 처음 누를 때 |

터미널도, `arduino-cli`도, GitHub에서 zip을 직접 받는 과정도 필요 없이 전부
앱 안에서 처리됩니다. 한 번에 몇십 초 정도 인터넷이 필요하고(펌웨어·Pico
파일 각각 약 5 MB), 한 번 받으면 로컬에 캐시되어 다시 받지 않습니다. 다운로드가
실패해도(인터넷 연결이 없는 경우 등) 앱이 멈추지 않고 로그/상태줄에 실패를
표시할 뿐이며, 그래도 README-MAC.md의 방법대로 직접 빌드해서 넣을 수 있습니다.

## 2단계 — 앱 실행

```bash
./venv/bin/python3 switch2_flasher_mac.py
```

Windows 버전과 비슷하게 생긴 창이 뜹니다:

- 상단 상태 표시점(노란색 = 보드 탐색 중, 초록색 = 찾음, 빨간색 = 플래싱
  중/오류)
- 가운데 큰 버튼 — 보드가 연결되기 전까지는 "WAITING FOR BOARD"라고 쓰인
  회색 비활성 상태
- 아래쪽은 플래싱 로그
- 오른쪽 아래: **FLASH PICO (BOOTSEL)**, **CREDITS**, **CHECK FOR UPDATES**
- 오른쪽 위: **SD CIV7 FILES**

## 3단계 — ESP32 플래싱

1. USB 케이블로 보드를 Mac에 연결합니다.
2. 몇 초 기다리세요 — 앱이 2.5초마다 시리얼 포트를 다시 스캔합니다. 보드를
   찾으면 상태점이 초록색으로 바뀌고 버튼이 빨간색으로 바뀌며 "FLASH
   ESP32-S3" 같은 문구가 표시됩니다.
3. 큰 버튼을 누르면 확인 대화 상자가 뜨며 포트와 칩 종류가 정확히 표시됩니다
   — 보드를 잘못 꽂지 않았는지 확인하고 확인을 누르세요.
4. 진행 바가 끝날 때까지 기다립니다. "DONE - SWITCH2 SAFE"가 뜨면 완료된
   것입니다.
5. **진행 바가 움직이는 동안에는 케이블을 뽑지 마세요.**

플래싱이 끝나면 보드가 스스로 `SWITCH2`라는 이름의 Wi-Fi(비밀번호
`12345678`)를 만듭니다. 이후 과정은
[CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)
README의 "4단계 - 첫 실행"과 완전히 동일하니, 그 README를 따라 진행하면
됩니다.

### 보드를 찾지 못할 때

- "충전 전용"이 아닌 진짜 데이터 케이블로 바꿔보세요.
- USB 허브 대신 Mac 본체에 달린 포트를 우선 사용해보세요.
- 보드가 CH340/CP210x 같은 USB-UART 브리지 칩을 쓴다면 macOS에 보통 드라이버
  가 내장되어 있습니다. 시스템 로그에서 포트 자체가 전혀 보이지 않을 때만
  별도 드라이버를 찾아 설치하면 됩니다.
- 시리얼 포트를 점유하고 있는 다른 프로그램을 끄세요(Arduino IDE의 시리얼
  모니터, `screen`/`minicom` 등).

## 4단계 — SD 카드에 kaiHEN 파일 주입

1. microSD 카드를 Mac에 꽂습니다(카드 리더기도 괜찮습니다).
2. 오른쪽 위 **SD CIV7 FILES**를 누릅니다.
3. 처음 사용할 때는 GitHub에서 kaiHEN 릴리스를 자동으로 다운로드하고 해시를
   검증합니다 — 따로 할 일은 없습니다.
4. 목록에는 macOS가 인식한 외장 디스크만 표시됩니다(**시스템 부팅 디스크는
   절대 표시되지 않습니다**) — 볼륨 이름과 용량을 잘 확인하고 본인의 SD
   카드를 선택하세요.
5. 아래쪽에 여유 공간이 충분한지(약 59MB 필요) 표시되며, 충분해야만
   **INJECT** 버튼이 활성화됩니다.
6. **INJECT**를 누르고, 다시 뜨는 대화 상자에서 한 번 더 확인해야 실제로
   기록됩니다.
7. 각 파일은 쓰기 전후로 해시를 검사하며, 일치하지 않으면 즉시 오류를 내고
   멈춥니다 — 중간까지만 쓰인 파일이 남지 않습니다.

카드에 있던 기존 `kaihen`, `switch`, `hbmenu.nro`는 덮어써지고, 나머지
파일은 그대로 남습니다 — 카드 전체를 포맷하지는 않습니다.

## 5단계(선택) — Pico 플래싱

1. Pico의 BOOTSEL 버튼을 누른 채로 USB를 연결한 뒤 버튼을 놓습니다.
2. **FLASH PICO (BOOTSEL)**을 누르면, 처음 열 때는 `.uf2` 파일 4개를 먼저
   다운로드한 뒤(몇 초 정도) Pico를 자동으로 감지합니다(볼륨 이름은 보통
   `RPI-RP2` 또는 `RP2350`이며, Finder에서 직접 찾아다닐 필요는 없습니다).
3. 드롭다운에서 Pico 1인지 Pico 2인지, US인지 JIS 키보드 배열인지 선택합니다.
4. **FLASH**를 누르면 됩니다 — 완료되면 Pico가 스스로 재부팅합니다.

## 업데이트 확인

**CHECK FOR UPDATES**는 상위 펌웨어에 새 버전이 있는지 GitHub에 물어볼
뿐이며, 어떤 것도 자동으로 다시 빌드하지 않습니다. 실제로 펌웨어를
업데이트하려면
[CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)의
`BUILD.md` 2단계(`arduino-cli` 빌드 + `gzip_new.py` 압축)를 다시 한 번
수행한 뒤 `resources/`의 파일을 교체하면 됩니다.

## 문제 해결

- **다운로드한 앱이 열자마자 바로 사라지거나 꺼짐**(개발자를 확인할 수 없다는
  대화 상자가 아니라 실제로 실행이 안 되는 경우): 예전 빌드 과정의 버그였습니
  다 — 빌드에 쓰인 Python이 Tcl/Tk를 완전히 포함하지 않아서, 배포된 앱에 GUI
  라이브러리 자체가 빠져 있어 시작하자마자 멈췄던 것입니다. CI에서 이미
  고쳤습니다(이제 Tcl/Tk가 완전한 Python으로 고정해서 빌드하고, 빌드 후
  3초간 실행해서 살아있는지 확인하는 과정을 자동으로 거치므로 이런 반쪽짜리
  빌드는 더 이상 배포되지 않습니다). [latest release](../../releases/tag/latest)
  에서 새로 받으면 됩니다.
- **소스 코드로 실행할 때 창이 안 열리거나
  `ModuleNotFoundError: No module named 'tkinter'` 오류가 뜸**
  `setup.sh`가 제대로 끝나지 않았거나 `python-tk`를 설치하지 못한 것입니다 —
  `brew install python-tk@$(python3 -c 'import sys;print("%d.%d"%sys.version_info[:2])')`
  를 직접 실행해보세요.
- **`esptool: command not found`**
  시스템 기본 `python3`로 바로 실행하지 말고
  `venv/bin/python3 switch2_flasher_mac.py`로 실행하세요 — `esptool`은
  venv 안에 설치되어 있습니다.
- **SD 카드 목록이 비어 있음**
  카드가 macOS에 실제로 마운트되었는지(Finder 사이드바에 보이는지)
  확인하세요 — 마운트되지 않은 카드는 보이지 않습니다.
- **플래싱이 중간에 실패함**
  보드를 뽑았다 다시 꽂고 앱이 다시 인식할 때까지 기다린 뒤 **FLASH**를
  다시 누르세요 — esptool은 반복 재시도에도 문제없습니다.

## 이 GUI에 없는 것

"UPDATE FROM S8N"처럼 펌웨어를 원클릭으로 다시 빌드하는 자동화 과정은
포팅하지 않았습니다 — 그 단계 자체가 이미 플랫폼에 상관없이 동작하기
때문입니다(`node`/`python3`/`arduino-cli`). Mac에서는
[CivSwitchFS-kaiHEN-Safe-Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)의
`BUILD.md`에 있는 명령어를 직접 한 번 실행하는 쪽이 더 간단하고 확실해서,
따로 버튼을 만들 필요는 없었습니다.
