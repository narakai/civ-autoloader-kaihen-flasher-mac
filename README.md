# CivSwitchFS-kaiHEN Safe Edition Flasher — macOS

**[简体中文](#简体中文) · [繁體中文](#繁體中文) · [English](#english) · [한국어](#한국어)**

---

## 简体中文

这是 [CivSwitchFS-kaiHEN Safe Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)
Windows 版刷写工具的非官方 macOS 移植版(Python + Tkinter),功能一样:自动
识别并刷写 ESP32 固件、向 SD 卡注入 kaiHEN 文件(带哈希校验)、刷写 Pico
(BOOTSEL)。**这个项目本身只是刷写/注入工具,不包含、也不分发
CivSwitchFS-kaiHEN 固件、kaiHEN 的 SD 卡文件或 Pico UF2 ——那些来自上游各自
的项目,但不用你手动准备——App 会在第一次用到时自动从上游下载/提取。**

- **下载打包好的 App**:到本仓库 [Releases](../../releases) 下载最新的
  `SWITCH2-Mac-Flasher.dmg`(没有用付费开发者证书签名,首次打开会被
  Gatekeeper 拦下,具体怎么放行见下面的使用说明)。
- **完整使用步骤(含 Gatekeeper 放行、刷写、SD 卡注入)**:见
  [操作说明.md](操作说明.md)。
- **从源码运行**:同样在 [操作说明.md](操作说明.md) 里。
- 每次提交都由 GitHub Actions 自动重新打包,见
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml)。
- 开发/移植细节、功能对照见 [README-MAC.md](README-MAC.md)(英文)。

这是非官方第三方移植,与 Nintendo 无关。请只在自己拥有的设备上使用,并自行
承担相应风险。

---

## 繁體中文

這是 [CivSwitchFS-kaiHEN Safe Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)
Windows 版燒錄工具的非官方 macOS 移植版(Python + Tkinter),功能一致:自動
偵測並燒錄 ESP32 韌體、向 SD 卡注入 kaiHEN 檔案(含雜湊校驗)、燒錄 Pico
(BOOTSEL)。**本專案本身只是燒錄/注入工具,不包含、也不散布
CivSwitchFS-kaiHEN 韌體、kaiHEN 的 SD 卡檔案或 Pico UF2——那些來自上游各自
的專案,但不用你手動準備——App 會在第一次用到時自動從上游下載/提取。**

- **下載打包好的 App**:到本倉庫 [Releases](../../releases) 下載最新的
  `SWITCH2-Mac-Flasher.dmg`(未使用付費開發者憑證簽署,首次打開會被
  Gatekeeper 攔下,怎麼放行見下面的使用說明)。
- **完整使用步驟(含 Gatekeeper 放行、燒錄、SD 卡注入)**:見
  [操作說明-繁體.md](操作說明-繁體.md)。
- **從原始碼執行**:同樣在 [操作說明-繁體.md](操作說明-繁體.md) 裡。
- 每次提交都由 GitHub Actions 自動重新打包,見
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml)。
- 開發/移植細節、功能對照見 [README-MAC.md](README-MAC.md)(英文)。

這是非官方第三方移植,與 Nintendo 無關。請只在自己擁有的裝置上使用,並自行
承擔相應風險。

---

## English

An unofficial macOS port (Python + Tkinter) of the Windows flasher from
[CivSwitchFS-kaiHEN Safe Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition):
same feature set — auto-detect and flash an ESP32, inject the kaiHEN files
onto an SD card with hash verification, and flash a Pico over BOOTSEL.
**This project is the flashing/injection tool only. It does not contain,
and does not distribute, any CivSwitchFS-kaiHEN firmware, kaiHEN SD card
files, or Pico UF2s** — those come from their own upstream projects, but you don't have to fetch
them yourself — the app downloads/extracts them automatically the first
time it needs them.

- **Download the prebuilt app**: grab the latest `SWITCH2-Mac-Flasher.dmg`
  from this repo's [Releases](../../releases). It isn't signed with a paid
  Apple Developer ID, so Gatekeeper blocks it the first time — see the
  usage guide below for exactly how to approve it.
- **Full step-by-step usage guide** (Gatekeeper approval, flashing, SD
  card injection): [USAGE-EN.md](USAGE-EN.md).
- **Run from source**: also in [USAGE-EN.md](USAGE-EN.md); porting/dev
  details are in [README-MAC.md](README-MAC.md).
- Every push is rebuilt automatically by GitHub Actions — see
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml).

This is an unofficial, third-party port, not affiliated with Nintendo. Use
only on hardware you own, at your own risk.

---

## 한국어

[CivSwitchFS-kaiHEN Safe Edition](https://github.com/soniciso1/CivSwitchFS-kaiHEN-Safe-Edition)
Windows용 플래셔 도구를 Python + Tkinter로 포팅한 비공식 macOS 버전입니다.
기능은 동일합니다: ESP32 자동 감지 및 펌웨어 플래싱, 해시 검증을 거친
kaiHEN 파일의 SD 카드 주입, BOOTSEL을 통한 Pico 플래싱. **이 프로젝트는
플래싱/주입 도구 그 자체일 뿐이며, CivSwitchFS-kaiHEN 펌웨어나 kaiHEN SD
카드 파일, Pico UF2를 포함하거나 배포하지 않습니다.** 이들은 각각의 상위
프로젝트에서 제공되지만, 직접 준비할 필요 없이 앱이 처음 필요할 때 자동으로
다운로드/추출합니다.

- **빌드된 앱 다운로드**: 이 저장소의 [Releases](../../releases)에서 최신
  `SWITCH2-Mac-Flasher.dmg`를 받으세요. 유료 Apple Developer ID로 서명되지
  않았기 때문에 처음 열 때 Gatekeeper가 차단합니다 — 통과시키는 방법은 아래
  사용 설명서를 참고하세요.
- **전체 사용 설명서** (Gatekeeper 허용, 플래싱, SD 카드 주입 포함):
  [USAGE-KO.md](USAGE-KO.md)
- **소스에서 직접 실행**: 역시 [USAGE-KO.md](USAGE-KO.md)에 있습니다. 개발/
  포팅 세부 사항은 [README-MAC.md](README-MAC.md)(영문) 참고.
- 모든 커밋마다 GitHub Actions가 자동으로 다시 빌드합니다:
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml)

이것은 비공식 서드파티 포팅이며 Nintendo와는 무관합니다. 본인이 소유한
기기에서만, 본인 책임하에 사용하세요.
