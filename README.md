# Civ-Autoloader + kaiHEN Flasher — macOS

**[English](#english) · [简体中文](#简体中文) · [繁體中文](#繁體中文) · [한국어](#한국어) · [日本語](#日本語)**

---

## English

An unofficial macOS GUI (Python + Tkinter) for the ESP32-S3 install path of
[SeanHeuc/Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader):
auto-detect and flash the latest official Civ-Autoloader ESP32-S3 release
(using your own `prod.keys`), write kaiHEN (SeanHeuc fork) and, optionally,
nx2-flow onto an SD card, and an in-app "INSTRUCTIONS" window with the full
install/boot walkthrough so you don't have to remember it.

**This app is a flashing/setup tool only. It does not contain, and does not
distribute, any Civ-Autoloader firmware, kaiHEN/nx2-flow SD files, or your
`prod.keys`** — firmware and SD files are downloaded on the spot from each
upstream project's own GitHub release the first time you use the matching
button; `prod.keys` must be your own, dumped from your own Switch 1 — this
app never fetches one for you.

- **Download the prebuilt app**: grab the latest `SWITCH2-Mac-Flasher.dmg`
  from this repo's [Releases](../../releases). It isn't signed with a paid
  Apple Developer ID, so Gatekeeper blocks it the first time — see the
  usage guide below for exactly how to approve it.
- **Full step-by-step usage guide** (Gatekeeper approval, flashing, SD
  card setup): [USAGE-EN.md](USAGE-EN.md).
- **Run from source**: also in [USAGE-EN.md](USAGE-EN.md); porting/dev
  details are in [README-MAC.md](README-MAC.md).
- Every push is rebuilt automatically by GitHub Actions — see
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml).
- This is only a macOS GUI wrapper around
  [Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader),
  [kaiHEN](https://github.com/SeanHeuc/kaihen) and
  [nx2-flow](https://github.com/Olmectron/nx2-flow) — for how the install
  chain actually works, its requirements and its risks, see those
  projects' own docs.

This is an unofficial, third-party tool, not affiliated with Nintendo. Use
only on hardware you own, at your own risk, and read upstream
Civ-Autoloader's
[`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)
first.

---

## 简体中文

这是 [SeanHeuc/Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)
ESP32-S3 安装路线的非官方 macOS 图形工具(Python + Tkinter):自动识别并
刷写 Civ-Autoloader 官方最新发布的 ESP32-S3 固件(使用你自己的
prod.keys)、把 kaiHEN(SeanHeuc fork)和(可选的)nx2-flow 写入 SD 卡,
并在 App 内置的"INSTRUCTIONS"窗口里给出完整的安装/开机步骤说明。

**这个 App 本身只是刷写/安装工具,不包含、也不分发 Civ-Autoloader 固件、
kaiHEN/nx2-flow 的 SD 卡文件,更不会帮你下载 prod.keys —— 固件和 SD
文件都在你点击操作时,从各自上游项目在 GitHub 上发布的 Release 里实时
下载;prod.keys 只能是你自己从自己的 Switch 1 导出的那一份,本程序绝不
会替你获取。**

- **下载打包好的 App**:到本仓库 [Releases](../../releases) 下载最新的
  `SWITCH2-Mac-Flasher.dmg`(没有用付费开发者证书签名,首次打开会被
  Gatekeeper 拦下,具体怎么放行见下面的使用说明)。
- **完整使用步骤(含 Gatekeeper 放行、刷写、SD 卡安装)**:见
  [操作说明.md](操作说明.md)。
- **从源码运行**:同样在 [操作说明.md](操作说明.md) 里。
- 每次提交都由 GitHub Actions 自动重新打包,见
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml)。
- 开发/移植细节、功能对照见 [README-MAC.md](README-MAC.md)(英文)。
- 这个工具只是给 [Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)、
  [kaiHEN](https://github.com/SeanHeuc/kaihen) 和
  [nx2-flow](https://github.com/Olmectron/nx2-flow) 做的 macOS 图形包装,
  真正的安装/开机原理、风险说明和前提条件以上游项目自己的文档为准。

这是非官方第三方工具,与 Nintendo 无关。请只在自己拥有的设备上使用,并
自行承担相应风险;使用前请先读上游 Civ-Autoloader 的
[`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)。

---

## 繁體中文

這是 [SeanHeuc/Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)
ESP32-S3 安裝路線的非官方 macOS 圖形工具(Python + Tkinter):自動偵測並
燒錄 Civ-Autoloader 官方最新發布的 ESP32-S3 韌體(使用你自己的
prod.keys)、把 kaiHEN(SeanHeuc fork)和(選用的)nx2-flow 寫入 SD 卡,
並在 App 內建的「INSTRUCTIONS」視窗裡提供完整的安裝/開機步驟說明。

**這個 App 本身只是燒錄/安裝工具,不包含、也不散布 Civ-Autoloader 韌體、
kaiHEN/nx2-flow 的 SD 卡檔案,更不會幫你下載 prod.keys——韌體和 SD
檔案都在你點擊操作時,從各自上游專案在 GitHub 上發布的 Release 即時
下載;prod.keys 只能是你自己從自己的 Switch 1 導出的那一份,本程式絕不
會替你取得。**

- **下載打包好的 App**:到本倉庫 [Releases](../../releases) 下載最新的
  `SWITCH2-Mac-Flasher.dmg`(未使用付費開發者憑證簽署,首次打開會被
  Gatekeeper 攔下,怎麼放行見下面的使用說明)。
- **完整使用步驟(含 Gatekeeper 放行、燒錄、SD 卡安裝)**:見
  [操作說明-繁體.md](操作說明-繁體.md)。
- **從原始碼執行**:同樣在 [操作說明-繁體.md](操作說明-繁體.md) 裡。
- 每次提交都由 GitHub Actions 自動重新打包,見
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml)。
- 開發/移植細節、功能對照見 [README-MAC.md](README-MAC.md)(英文)。
- 這個工具只是給 [Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)、
  [kaiHEN](https://github.com/SeanHeuc/kaihen) 和
  [nx2-flow](https://github.com/Olmectron/nx2-flow) 做的 macOS 圖形包裝,
  真正的安裝/開機原理、風險說明與前提條件以上游專案自己的文件為準。

這是非官方第三方工具,與 Nintendo 無關。請只在自己擁有的裝置上使用,並
自行承擔相應風險;使用前請先讀上游 Civ-Autoloader 的
[`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)。

---

## 한국어

[SeanHeuc/Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)의
ESP32-S3 설치 경로를 위한 비공식 macOS GUI(Python + Tkinter)입니다. 최신
공식 Civ-Autoloader ESP32-S3 릴리스를 자동 감지 후 플래싱하고(본인
소유의 `prod.keys` 사용), kaiHEN(SeanHeuc fork)과 선택적으로 nx2-flow를
SD 카드에 기록하며, 앱 내 "INSTRUCTIONS" 창에서 전체 설치/부팅 절차를
확인할 수 있습니다.

**이 앱은 플래싱/설치 도구일 뿐이며, Civ-Autoloader 펌웨어나
kaiHEN/nx2-flow SD 파일, `prod.keys`를 포함하거나 배포하지 않습니다.**
펌웨어와 SD 파일은 해당 버튼을 누를 때 각 상위 프로젝트의 GitHub
릴리스에서 즉시 다운로드되며, `prod.keys`는 반드시 본인의 Switch 1에서
직접 덤프한 것이어야 합니다 — 이 앱은 절대 대신 받아오지 않습니다.

- **빌드된 앱 다운로드**: 이 저장소의 [Releases](../../releases)에서 최신
  `SWITCH2-Mac-Flasher.dmg`를 받으세요. 유료 Apple Developer ID로 서명되지
  않았기 때문에 처음 열 때 Gatekeeper가 차단합니다 — 통과시키는 방법은 아래
  사용 설명서를 참고하세요.
- **전체 사용 설명서** (Gatekeeper 허용, 플래싱, SD 카드 설치 포함):
  [USAGE-KO.md](USAGE-KO.md)
- **소스에서 직접 실행**: 역시 [USAGE-KO.md](USAGE-KO.md)에 있습니다. 개발/
  포팅 세부 사항은 [README-MAC.md](README-MAC.md)(영문) 참고.
- 모든 커밋마다 GitHub Actions가 자동으로 다시 빌드합니다:
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml)
- 이 도구는 [Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader),
  [kaiHEN](https://github.com/SeanHeuc/kaihen),
  [nx2-flow](https://github.com/Olmectron/nx2-flow)를 위한 macOS GUI
  래퍼일 뿐입니다. 설치 체인의 실제 동작 원리, 요구 사항, 위험성은 각
  상위 프로젝트 문서를 따르세요.

이것은 비공식 서드파티 도구이며 Nintendo와는 무관합니다. 본인이 소유한
기기에서만, 본인 책임하에 사용하고, 먼저 상위 Civ-Autoloader의
[`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)를
읽으세요.

---

## 日本語

[SeanHeuc/Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader) の
ESP32-S3 インストール経路向けの非公式 macOS GUI(Python + Tkinter)です。
最新の公式 Civ-Autoloader ESP32-S3 リリースを自動検出してフラッシュし
(自分自身の `prod.keys` を使用)、kaiHEN(SeanHeuc フォーク)と、任意で
nx2-flow を SD カードに書き込み、アプリ内蔵の「INSTRUCTIONS」ウィンドウ
でインストール/起動手順を最後まで確認できます。

**このアプリはフラッシュ/セットアップツールにすぎません。Civ-Autoloader
のファームウェア、kaiHEN/nx2-flow の SD カードファイル、あなたの
`prod.keys` のいずれも含まれておらず、配布もしていません。** ファーム
ウェアと SD ファイルは、該当ボタンを押した瞬間にそれぞれの上流プロジェ
クト自身の GitHub リリースからその場でダウンロードされます。
`prod.keys` は必ず自分自身の Switch 1 からダンプした本人所有のものを
使ってください——このアプリが代わりに取得することは絶対にありません。

- **ビルド済みアプリをダウンロード**: この本リポジトリの
  [Releases](../../releases) から最新の `SWITCH2-Mac-Flasher.dmg` を
  入手してください。有料の Apple Developer ID で署名されていないため、
  初回起動時に Gatekeeper にブロックされます——許可する方法は下記の
  使用説明書を参照してください。
- **使用方法の全手順**(Gatekeeper の許可、フラッシュ、SD カードの
  セットアップを含む):現時点では日本語版の個別ガイドはまだなく、
  [USAGE-EN.md](USAGE-EN.md)(英語)を参照してください。
- **ソースから実行**: 同じく [USAGE-EN.md](USAGE-EN.md) に記載。移植/
  開発の詳細は [README-MAC.md](README-MAC.md)(英語)にあります。
- すべての push で GitHub Actions が自動的に再ビルドします——
  [.github/workflows/build-dmg.yml](.github/workflows/build-dmg.yml) 参照。
- これは [Civ-Autoloader](https://github.com/SeanHeuc/Civ-Autoloader)、
  [kaiHEN](https://github.com/SeanHeuc/kaihen)、
  [nx2-flow](https://github.com/Olmectron/nx2-flow) のための macOS GUI
  ラッパーにすぎません。インストールチェーンの実際の仕組み、必要条件、
  リスクについては、それぞれの上流プロジェクト自身のドキュメントを
  参照してください。

これは非公式のサードパーティ製ツールであり、Nintendo とは一切関係あり
ません。自分が所有する機器でのみ、自己責任で使用し、始める前に上流
Civ-Autoloader の
[`BRICK_RISKS.md`](https://github.com/SeanHeuc/Civ-Autoloader/blob/main/BRICK_RISKS.md)
を読んでください。
