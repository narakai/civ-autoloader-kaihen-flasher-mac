#!/usr/bin/env python3
"""Civ-Autoloader + kaiHEN Flasher — macOS GUI.

An unofficial macOS GUI for SeanHeuc/Civ-Autoloader's ESP32-S3 install
path. Feature set:
  - auto-detect an ESP32-S3 on a USB serial port and flash the latest
    Civ-Autoloader release (using your own prod.keys, never downloaded)
  - SD card picker: format FAT32/exFAT + install kaiHEN (SeanHeuc fork)
    and, optionally, nx2-flow (game-dump launcher)
  - an in-app "Instructions" window with the full install/boot steps,
    so you don't have to remember them

No Pico support — this app only targets the ESP32-S3 Civ-Autoloader path.

Run directly with `python3 switch2_flasher_mac.py`, or via venv/bin/python3
after running setup.sh once.
"""

import json
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import civauto_flash, esp32_flash, kaihen_sd, mac_disks, net, paths  # noqa: E402

RED = "#E60012"
CYAN = "#00C3E3"
INK = "#1A1A1A"
MUTED = "#6B6B6B"
GREEN = "#1EA05A"
AMBER = "#E19614"
BLUE = "#0082C8"

UPSTREAM_API = "https://api.github.com/repos/SeanHeuc/Civ-Autoloader/releases/latest"

PREFS_FILE = os.path.join(paths.app_data_dir(), "prefs.json")

INSTRUCTIONS_TEXT_ZH = """使用说明 / Civ-Autoloader + kaiHEN 安装与开机流程

【前提条件 - 必须满足】
  - Switch 2 系统固件必须是 23.0.1。千万不要升级到 23.5.0 或更新版本 ——
    那个版本已经把这整条漏洞链用到的系统漏洞补掉了，升级后无法再装。
  - 文明7（Civilization VII）实体卡带，版本 1.0.0。
  - 一台已破解（能跑 homebrew）的 Switch 1，用来导出你自己的 prod.keys。
    prod.keys 只能从你自己的机器导出，本程序绝不会替你从网上下载。
  - ESP32-S3（16MB flash / 8MB PSRAM）开发板一块。
  - microSD / microSD Express 卡（FAT32 或 exFAT 均可）。

【第一步：烧录 ESP32-S3】
  1. 在本程序"Browse..."里选好你自己的 prod.keys 文件。
  2. 用 USB 数据线插上 ESP32-S3，等上方状态变成 "Board found"。
  3. 点红色大按钮 FLASH，确认后等待烧录完成（不要拔线）。

【第二步：准备 SD 卡】
  1. 打开 "SD CARD FILES" 窗口，选中你的卡。
  2. 如果文件系统不是 FAT32/exFAT，先点 Format 格式化（会清空全卡）。
     推荐 FAT32：不需要任何系统驱动，直接能用；
     exFAT 需要 Switch 2 系统自带的驱动，部分机器缺失。
  3. 点 "INSTALL kaiHEN" 把 kaiHEN 文件写入卡根目录。
  4. （可选）想玩自己的游戏 dump，再点 "INSTALL nx2-flow"：
     之后把游戏文件放进 <卡>/nx2-flow/games/ ，
     如果是 .nsp/.xci 格式需要解包，还要把你自己的 prod.keys
     放一份到 <卡>/switch/prod.keys 。

【第三步：安装触发存档（每台主机只需做一次）】
  1. Switch 2 上打开《文明7》→ 多人游戏 → 无线 → 创建游戏，开着大厅别关。
  2. 给 ESP32-S3 通电（USB 供电即可），它会变成一个叫 "N-Hole" 的 Wi-Fi 热点。
  3. 轻点一下板子上的 BOOT 键（短按，不是长按）。
  4. 等待它自动加入大厅、推送存档，直到提示 "Install finished"。
  5. 完全关闭文明7，重新打开，选择 "Load Game"（读取存档）。

【第四步：每次开机都要做 —— 进入 kaiHEN】
  1. 文明7 → Load Game → 读取那个触发存档。
  2. 屏幕上会依次显示：Preparing kaiHEN... → Loading kaiHEN... → kaiHEN booted.
  3. 看到 "你可以关闭文明7了" 之后，完全关闭文明7。
  4. 回到主菜单（Home 界面），把光标移到任意一个游戏图标上
     （随便哪个 Switch 1 或 Switch 2 游戏都行），
     "按住 R 键的同时启动它"（不是进游戏后再按），就会弹出 hbmenu。

  注意：这整套是纯内存里跑的用户态漏洞，不是写进系统底层的 CFW。
  完全关机/重启后，第四步要重新走一遍；只是休眠待机通常不需要。

【安全提醒】
  - 全程让主机保持离线（只连 ESP32 开的那个热点，断开真实 Wi-Fi/移动网络）。
  - 千万不要让系统自动检查更新，更不能更新到 23.5.0 及以上。
"""

INSTRUCTIONS_TEXT_ZH_TW = """使用說明 / Civ-Autoloader + kaiHEN 安裝與開機流程

【前提條件 - 必須滿足】
  - Switch 2 系統韌體必須是 23.0.1。千萬不要升級到 23.5.0 或更新版本 ——
    那個版本已經把這整條漏洞鏈用到的系統漏洞補掉了，升級後無法再裝。
  - 文明7（Civilization VII）實體卡帶，版本 1.0.0。
  - 一台已破解（能跑 homebrew）的 Switch 1，用來導出你自己的 prod.keys。
    prod.keys 只能從你自己的機器導出，本程式絕不會替你從網上下載。
  - ESP32-S3（16MB flash / 8MB PSRAM）開發板一塊。
  - microSD / microSD Express 卡（FAT32 或 exFAT 均可）。

【第一步：燒錄 ESP32-S3】
  1. 在本程式"Browse..."裡選好你自己的 prod.keys 檔案。
  2. 用 USB 數據線插上 ESP32-S3，等上方狀態變成 "Board found"。
  3. 點紅色大按鈕 FLASH，確認後等待燒錄完成（不要拔線）。

【第二步：準備 SD 卡】
  1. 打開 "SD CARD FILES" 視窗，選中你的卡。
  2. 如果檔案系統不是 FAT32/exFAT，先點 Format 格式化（會清空全卡）。
     推薦 FAT32：不需要任何系統驅動，直接能用；
     exFAT 需要 Switch 2 系統自帶的驅動，部分機器缺失。
  3. 點 "INSTALL kaiHEN" 把 kaiHEN 檔案寫入卡根目錄。
  4. （可選）想玩自己的遊戲 dump，再點 "INSTALL nx2-flow"：
     之後把遊戲檔案放進 <卡>/nx2-flow/games/ ，
     如果是 .nsp/.xci 格式需要解包，還要把你自己的 prod.keys
     放一份到 <卡>/switch/prod.keys 。

【第三步：安裝觸發存檔（每台主機只需做一次）】
  1. Switch 2 上打開《文明7》→ 多人遊戲 → 無線 → 創建遊戲，開著大廳別關。
  2. 給 ESP32-S3 通電（USB 供電即可），它會變成一個叫 "N-Hole" 的 Wi-Fi 熱點。
  3. 輕點一下板子上的 BOOT 鍵（短按，不是長按）。
  4. 等待它自動加入大廳、推送存檔，直到提示 "Install finished"。
  5. 完全關閉文明7，重新打開，選擇 "Load Game"（讀取存檔）。

【第四步：每次開機都要做 —— 進入 kaiHEN】
  1. 文明7 → Load Game → 讀取那個觸發存檔。
  2. 螢幕上會依次顯示：Preparing kaiHEN... → Loading kaiHEN... → kaiHEN booted.
  3. 看到 "你可以關閉文明7了" 之後，完全關閉文明7。
  4. 回到主選單（Home 介面），把游標移到任意一個遊戲圖示上
     （隨便哪個 Switch 1 或 Switch 2 遊戲都行），
     "按住 R 鍵的同時啟動它"（不是進遊戲後再按），就會彈出 hbmenu。

  注意：這整套是純記憶體裡跑的使用者態漏洞，不是寫進系統底層的 CFW。
  完全關機/重啟後，第四步要重新走一遍；只是休眠待機通常不需要。

【安全提醒】
  - 全程讓主機保持離線（只連 ESP32 開的那個熱點，斷開真實 Wi-Fi/行動網路）。
  - 千萬不要讓系統自動檢查更新，更不能更新到 23.5.0 及以上。
"""

INSTRUCTIONS_TEXT_KO = """사용 설명서 / Civ-Autoloader + kaiHEN 설치 및 부팅 절차

【전제 조건 — 모두 충족해야 함】
  - Switch 2 시스템 펌웨어는 반드시 23.0.1이어야 합니다. 23.5.0 이상으로
    절대 업데이트하지 마세요 — 이 전체 익스플로잇 체인이 의존하는 시스템
    취약점이 그 버전에서 패치되어, 업데이트하면 다시는 설치할 수 없습니다.
  - Civilization VII 실물 카트리지, 버전 1.0.0.
  - 이미 해킹되어 homebrew를 실행할 수 있는 Switch 1 — 본인 소유의
    prod.keys를 덤프하는 용도로만 사용합니다. prod.keys는 반드시 본인의
    기기에서 직접 추출해야 하며, 이 앱은 절대 대신 다운로드하지 않습니다.
  - ESP32-S3(16MB flash / 8MB PSRAM) 보드 1개.
  - microSD 또는 microSD Express 카드(FAT32 또는 exFAT 모두 가능).

【1단계: ESP32-S3 플래싱】
  1. 이 앱의 "Browse..."에서 본인의 prod.keys 파일을 선택합니다.
  2. USB 케이블로 ESP32-S3를 연결하고 위쪽 상태가 "Board found"로
     바뀔 때까지 기다립니다.
  3. 빨간색 큰 FLASH 버튼을 누르고 확인한 뒤 완료될 때까지 기다립니다
     (케이블을 뽑지 마세요).

【2단계: SD 카드 준비】
  1. "SD CARD FILES" 창을 열고 본인의 카드를 선택합니다.
  2. 파일 시스템이 FAT32/exFAT가 아니면 먼저 Format으로 포맷합니다
     (카드 전체가 지워집니다). FAT32는 별도 드라이버 없이 바로 동작하고,
     exFAT는 Switch 2 시스템 자체 드라이버가 필요한데 일부 기기에는
     없습니다.
  3. "INSTALL kaiHEN"을 눌러 kaiHEN 파일을 카드 루트에 씁니다.
  4. (선택) 본인의 게임 덤프를 플레이하려면 "INSTALL nx2-flow"도
     누르세요. 이후 게임 파일을 <카드>/nx2-flow/games/에 넣고,
     .nsp/.xci처럼 언팩이 필요한 경우 본인의 prod.keys를
     <카드>/switch/prod.keys에도 복사하세요.

【3단계: 트리거 세이브 설치(콘솔당 한 번만)】
  1. Switch 2에서: Civilization VII → 멀티플레이어 → 무선 → 게임 생성
     후 로비를 열어 둔 채로 둡니다.
  2. ESP32-S3에 전원을 연결합니다(USB 전원으로 충분) — "N-Hole"이라는
     이름의 Wi-Fi 액세스 포인트로 켜집니다.
  3. 보드의 BOOT 버튼을 한 번만 짧게 누릅니다(길게 누르지 않음).
  4. 로비에 참가하고 세이브를 전송할 때까지 기다리면 "Install
     finished"가 표시됩니다.
  5. Civilization VII를 완전히 종료한 뒤 다시 열고 "Load Game"을
     선택합니다.

【4단계: 매 부팅마다 — kaiHEN 진입】
  1. Civilization VII → Load Game → 그 트리거 세이브를 불러옵니다.
  2. 화면에 "Preparing kaiHEN..." → "Loading kaiHEN..." → "kaiHEN
     booted."가 차례로 표시됩니다.
  3. Civ VII를 닫아도 된다는 메시지가 뜨면 완전히 종료합니다.
  4. 홈 메뉴로 돌아가 아무 게임 타일에나(Switch 1이든 Switch 2든
     상관없음) 커서를 올리고 "실행하는 동시에 R 버튼을 누른 채로
     유지"하면(이미 게임에 들어간 뒤가 아니라) hbmenu가 열립니다.

  참고: 이 전체 체인은 순수하게 RAM에서만 동작하는 유저랜드 익스플로잇이며,
  시스템에 눌러 붙는 CFW가 아닙니다. 완전히 전원을 끄거나 재부팅하면
  사라지므로 4단계를 다시 해야 합니다. 절전 모드는 보통 다시 할 필요가
  없습니다.

【안전 수칙】
  - 작업 내내 콘솔을 오프라인 상태로 유지하세요(ESP32 자체 핫스팟에만
    연결하고, 실제 Wi-Fi/모바일 데이터는 끊으세요).
  - 시스템이 자동으로 업데이트를 확인하지 않게 하고, 절대 23.5.0 이상으로
    업데이트하지 마세요.
"""

INSTRUCTIONS_TEXT_JA = """使用説明 / Civ-Autoloader + kaiHEN インストール・起動手順

【前提条件 — すべて満たす必要があります】
  - Switch 2 のシステムファームウェアは 23.0.1 でなければなりません。
    23.5.0 以降には絶対にアップデートしないでください — この脆弱性
    チェーン全体が依存するシステムの脆弱性がそのバージョンで修正され、
    アップデート後は二度とインストールできなくなります。
  - Civilization VII の物理カートリッジ、バージョン 1.0.0。
  - 自分自身の prod.keys をダンプするためだけに使う、すでにハックされて
    homebrew を実行できる Switch 1。prod.keys は必ず自分自身の本体から
    取得したものを使ってください — このアプリが代わりにダウンロードする
    ことは絶対にありません。
  - ESP32-S3(16MB flash / 8MB PSRAM)ボード 1 枚。
  - microSD または microSD Express カード(FAT32 でも exFAT でも可)。

【ステップ1: ESP32-S3 をフラッシュする】
  1. このアプリの「Browse...」で自分自身の prod.keys ファイルを選びます。
  2. USB ケーブルで ESP32-S3 を接続し、上部の状態が "Board found" に
     変わるのを待ちます。
  3. 赤い大きな FLASH ボタンを押し、確認してから完了まで待ちます
     (途中でケーブルを抜かないでください)。

【ステップ2: SD カードを準備する】
  1. 「SD CARD FILES」ウィンドウを開き、自分のカードを選択します。
  2. ファイルシステムが FAT32/exFAT でない場合は先に Format で
     フォーマットします(カード全体が消去されます)。FAT32 は専用の
     システムドライバ不要でどこでも動作し、exFAT は Switch 2 純正の
     形式ですが、一部の本体ではドライバが不足しています。
  3. 「INSTALL kaiHEN」を押して kaiHEN ファイルをカードのルートに
     書き込みます。
  4. (任意)自分のゲームダンプで遊びたい場合は「INSTALL nx2-flow」も
     押してください。その後、ゲームファイルを <カード>/nx2-flow/games/
     に置き、.nsp/.xci のように展開が必要な場合は自分自身の prod.keys
     も <カード>/switch/prod.keys にコピーしてください。

【ステップ3: トリガーセーブのインストール(本体ごとに一度だけ)】
  1. Switch 2 で: Civilization VII → マルチプレイヤー → ワイヤレス →
     ゲームを作成し、ロビーを開いたままにします。
  2. ESP32-S3 に給電します(USB 給電で十分です) — 「N-Hole」という
     名前の Wi-Fi アクセスポイントとして立ち上がります。
  3. ボードの BOOT ボタンを一度だけ軽く押します(長押しではありません)。
  4. ロビーに参加してセーブを送信するまで待つと、"Install finished"
     と表示されます。
  5. Civilization VII を完全に終了してから再度開き、「Load Game」を
     選びます。

【ステップ4: 起動のたびに必要 — kaiHEN への移行】
  1. Civilization VII → Load Game → そのトリガーセーブを読み込みます。
  2. 画面には順番に "Preparing kaiHEN..." → "Loading kaiHEN..." →
     "kaiHEN booted." と表示されます。
  3. Civ VII を閉じてよいという表示が出たら、完全に終了します。
  4. ホームメニューに戻り、どのゲームのタイルでもよいので(Switch 1 でも
     Switch 2 でも構いません)カーソルを合わせ、「起動と同時に R ボタンを
     押したままにする」(ゲームに入ってから押すのではない)と hbmenu が
     開きます。

  注意: この一連の仕組みはすべて RAM 上だけで動くユーザーランドの
  脆弱性利用であり、システムに焼き付く CFW ではありません。完全な
  電源オフ/再起動を行うと消えるため、ステップ4をもう一度やり直す
  必要があります。スリープモードは通常やり直す必要はありません。

【安全に関する注意】
  - 作業中は本体を常にオフラインに保ってください(ESP32 自身の
    ホットスポットにのみ接続し、実際の Wi-Fi/モバイル通信は切断して
    ください)。
  - システムが自動でアップデートを確認しないようにし、23.5.0 以降には
    絶対にアップデートしないでください。
"""

INSTRUCTIONS_TEXT_EN = """Instructions — Civ-Autoloader + kaiHEN install & boot flow

[Requirements — all of these must be true]
  - Switch 2 system firmware must be 23.0.1. Never update to 23.5.0 or
    later — that release patched the underlying system exploit this
    whole chain depends on, permanently closing this install path.
  - Civilization VII physical cartridge, version 1.0.0.
  - A jailbroken Switch 1 (able to run homebrew), used only to dump your
    OWN prod.keys. prod.keys must come from your own console — this app
    never downloads one for you.
  - An ESP32-S3 board (16MB flash / 8MB PSRAM).
  - A microSD or microSD Express card (FAT32 or exFAT both work).

[Step 1 — flash the ESP32-S3]
  1. Pick your own prod.keys with "Browse..." in this app.
  2. Plug in the ESP32-S3 over USB and wait for "Board found" above.
  3. Press the big red FLASH button, confirm, and wait for it to finish
     (don't unplug the board).

[Step 2 — prepare the SD card]
  1. Open "SD CARD FILES" and select your card.
  2. If its filesystem isn't FAT32/exFAT, format it first (erases the
     whole card). FAT32 needs no system driver and just works; exFAT
     needs a driver some Switch 2 firmware is missing.
  3. Click "INSTALL kaiHEN" to write the kaiHEN files to the card root.
  4. Optional — to play your own game dumps, click "INSTALL nx2-flow"
     too. Afterwards, put game files in <card>/nx2-flow/games/, and if
     any are .nsp/.xci (need unpacking), also copy your own prod.keys
     to <card>/switch/prod.keys.

[Step 3 — install the trigger save (once per console)]
  1. On Switch 2: Civilization VII -> Multiplayer -> Wireless -> Create
     Game, and leave the lobby open.
  2. Power the ESP32-S3 (USB power is enough) — it comes up as a Wi-Fi
     access point named "N-Hole".
  3. Tap the board's BOOT button once (a short tap, not a long hold).
  4. Wait for it to join the lobby and push the save, until it shows
     "Install finished".
  5. Fully close Civilization VII, reopen it, and choose "Load Game".

[Step 4 — every boot: entering kaiHEN]
  1. Civilization VII -> Load Game -> load that trigger save.
  2. The screen runs through: "Preparing kaiHEN..." -> "Loading
     kaiHEN..." -> "kaiHEN booted."
  3. Once it says you can close Civ VII, close it completely.
  4. Back at the Home Menu, highlight any game tile (Switch 1 or
     Switch 2, doesn't matter) and HOLD R WHILE LAUNCHING IT (not after
     you're already in-game) — this opens hbmenu.

  Note: this whole chain runs purely in RAM — it is not a CFW baked
  into the system. A full power-off/reboot clears it, so step 4 must be
  repeated; sleep mode usually doesn't need a repeat.

[Safety]
  - Keep the console offline throughout (only join the ESP32's own
    hotspot; disconnect real Wi-Fi/mobile data).
  - Never let the system auto-check for updates, and never update to
    23.5.0 or later.
"""

INSTRUCTIONS_LANGUAGES = [
    ("English", INSTRUCTIONS_TEXT_EN),
    ("简体中文", INSTRUCTIONS_TEXT_ZH),
    ("繁體中文", INSTRUCTIONS_TEXT_ZH_TW),
    ("한국어", INSTRUCTIONS_TEXT_KO),
    ("日本語", INSTRUCTIONS_TEXT_JA),
]


def run_async(fn, *args, **kwargs):
    t = threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True)
    t.start()
    return t


def load_prefs():
    try:
        with open(PREFS_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_prefs(prefs):
    try:
        os.makedirs(os.path.dirname(PREFS_FILE), exist_ok=True)
        with open(PREFS_FILE, "w") as f:
            json.dump(prefs, f)
    except OSError:
        pass


class FlatButton(tk.Label):
    """A colored button. Aqua ignores bg on tk.Button, so draw it as a Label."""

    def __init__(self, master, command, **kwargs):
        kwargs.setdefault("disabledforeground", "white")
        super().__init__(master, **kwargs)
        self.command = command
        self.bind("<ButtonRelease-1>", self._on_release)

    def _on_release(self, event):
        inside = (0 <= event.x < self.winfo_width()
                  and 0 <= event.y < self.winfo_height())
        if inside and str(self.cget("state")) != "disabled":
            self.command()


class InstructionsWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Instructions / 使用说明")
        self.geometry("620x600")

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(10, 0))
        ttk.Label(top, text="Language / 语言：").pack(side="left", padx=(14, 6))
        self.lang_var = tk.StringVar(value=INSTRUCTIONS_LANGUAGES[0][0])
        lang_box = ttk.Combobox(
            top, textvariable=self.lang_var, state="readonly", width=12,
            values=[name for name, _ in INSTRUCTIONS_LANGUAGES])
        lang_box.pack(side="left")
        lang_box.bind("<<ComboboxSelected>>", lambda _e: self._render())

        self.text = tk.Text(self, wrap="word", padx=14, pady=12, font=("Helvetica", 12))
        scroll = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        ttk.Button(self, text="Close", command=self.destroy).pack(pady=8)

        self._render()

    def _render(self):
        body = dict(INSTRUCTIONS_LANGUAGES).get(self.lang_var.get(), INSTRUCTIONS_LANGUAGES[0][1])
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", body)
        self.text.configure(state="disabled")


class CreditsWindow(tk.Toplevel):
    TEXT = """Civ-Autoloader + kaiHEN Flasher (macOS)

This app flashes and sets up:
  SeanHeuc/Civ-Autoloader - the ESP32-S3 save-trigger installer and the
    two-stage FS-exploit -> kaiHEN boot chain this whole flow uses.
  SeanHeuc/kaihen - the kaiHEN build (fork of ouncebrew/kaihen) whose
    sdcard/ files this app writes to your SD card.
  Olmectron/nx2-flow (optional) - the kaiHEN-based game-dump launcher
    this app can also install.

All three are separate upstream projects; this app only automates
downloading their releases and running their own tools (esptool-based
flash_prebuilt.py, their own SD file layouts). No game files, keys or
Nintendo firmware are bundled or downloaded by this app — prod.keys
must be your own, dumped from your own Switch 1.

macOS port / GUI wrapper by the project owner.
"""

    def __init__(self, master):
        super().__init__(master)
        self.title("Credits")
        self.geometry("460x420")
        self.resizable(False, False)
        text = tk.Text(self, wrap="word", padx=12, pady=12)
        text.insert("1.0", self.TEXT)
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)
        ttk.Button(self, text="Close", command=self.destroy).pack(pady=8)


class SdCardWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("SD card files")
        self.geometry("680x520")
        self.resizable(False, False)
        self.busy = False

        ttk.Label(self, text="SD card to write", font=("", 12, "bold")).pack(
            anchor="w", padx=16, pady=(14, 4))

        columns = ("mount", "label", "kind", "size", "free", "fs")
        headers = {"mount": "Volume", "label": "Label", "kind": "Type",
                   "size": "Size", "free": "Free", "fs": "File system"}
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=8, selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=96 if col != "mount" else 160, anchor="w")
        self.tree.pack(padx=16, fill="x")
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self.update_selection())

        fmt_row = ttk.Frame(self)
        fmt_row.pack(anchor="w", padx=16, pady=8, fill="x")
        self.refresh_btn = ttk.Button(fmt_row, text="Refresh", command=self.fill_drives)
        self.refresh_btn.pack(side="left")
        self.format_fat32_btn = ttk.Button(
            fmt_row, text="Format as FAT32",
            command=lambda: self.format_selected("fat32"), state="disabled")
        self.format_fat32_btn.pack(side="left", padx=(8, 0))
        self.format_exfat_btn = ttk.Button(
            fmt_row, text="Format as exFAT",
            command=lambda: self.format_selected("exfat"), state="disabled")
        self.format_exfat_btn.pack(side="left", padx=(4, 0))

        install_row = ttk.Frame(self)
        install_row.pack(anchor="w", padx=16, pady=(0, 4), fill="x")
        self.install_kaihen_btn = ttk.Button(
            install_row, text="INSTALL kaiHEN", command=self.install_kaihen, state="disabled")
        self.install_kaihen_btn.pack(side="left")
        self.install_nx2flow_btn = ttk.Button(
            install_row, text="INSTALL nx2-flow (optional)", command=self.install_nx2flow, state="disabled")
        self.install_nx2flow_btn.pack(side="left", padx=(8, 0))

        # Its own row: three buttons on one line ran wider than the window
        # on some systems/font metrics, clipping this one off the visible
        # area entirely (not just truncating its label).
        install_row2 = ttk.Frame(self)
        install_row2.pack(anchor="w", padx=16, pady=(0, 8), fill="x")
        self.install_nx2exfat_btn = ttk.Button(
            install_row2, text="INSTALL NX2 exFAT tool...", command=self.install_nx2_exfat_tool, state="disabled")
        self.install_nx2exfat_btn.pack(side="left")

        self.summary_var = tk.StringVar(value="Select a card. Nothing is written until you press an INSTALL button.")
        ttk.Label(self, textvariable=self.summary_var, wraplength=640).pack(
            anchor="w", padx=16, fill="x")

        self.progress = ttk.Progressbar(self, maximum=100)
        self.progress.pack(padx=16, pady=(10, 2), fill="x")

        self.status_var = tk.StringVar(value="")
        log_frame = tk.Frame(self, bg="#171717")
        log_frame.pack(fill="both", expand=True, padx=16, pady=(4, 0))
        self.log_text = tk.Text(
            log_frame, bg="#171717", fg="#E8E8E8", font=("Menlo", 10),
            wrap="word", height=8, relief="flat")
        self.log_text.pack(fill="both", expand=True, padx=6, pady=4)
        self.log_text.configure(state="disabled")

        bottom = ttk.Frame(self)
        bottom.pack(side="bottom", anchor="e", padx=16, pady=14)
        ttk.Button(bottom, text="Close", command=self.destroy).pack(side="right")

        self._drives = []
        self.fill_drives()

    def _log(self, msg):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def fill_drives(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.install_kaihen_btn.configure(state="disabled")
        self.install_nx2flow_btn.configure(state="disabled")
        self.install_nx2exfat_btn.configure(state="disabled")
        self._drives = mac_disks.list_candidate_volumes()
        for d in self._drives:
            self.tree.insert("", "end", iid=d.mount_point, values=(
                d.mount_point, d.label, d.kind,
                "{:.0f} MB".format(d.total_bytes / (1024.0 * 1024.0)),
                "{:.0f} MB".format(d.free_bytes / (1024.0 * 1024.0)),
                d.fs_type,
            ))
        self.status_var.set(
            "No drives found. Insert the SD card, then press Refresh." if not self._drives
            else "Select the SD card.")

    def _selected_disk(self):
        sel = self.tree.selection()
        if not sel:
            return None
        for d in self._drives:
            if d.mount_point == sel[0]:
                return d
        return None

    def update_selection(self):
        disk = self._selected_disk()
        fmt_state = "disabled" if (self.busy or disk is None) else "normal"
        self.format_fat32_btn.configure(state=fmt_state)
        self.format_exfat_btn.configure(state=fmt_state)

        if self.busy or disk is None:
            self.install_kaihen_btn.configure(state="disabled")
            self.install_nx2flow_btn.configure(state="disabled")
            self.install_nx2exfat_btn.configure(state="disabled")
            return

        fs_upper = disk.fs_type.upper()
        fs_ok = fs_upper in mac_disks.SWITCH_COMPATIBLE_FS or any(
            code in fs_upper for code in mac_disks.SWITCH_COMPATIBLE_FS)
        self.summary_var.set(
            "{} {}  ·  {}  ·  free {:.1f} MB".format(
                disk.mount_point, disk.label, disk.fs_type or "unknown fs",
                disk.free_bytes / (1024.0 * 1024.0)))
        self.install_kaihen_btn.configure(state=("normal" if fs_ok else "disabled"))
        self.install_nx2flow_btn.configure(state=("normal" if fs_ok else "disabled"))
        self.install_nx2exfat_btn.configure(state=("normal" if fs_ok else "disabled"))
        if not fs_ok:
            self.status_var.set(
                "{} is {}, which the Switch can't read. Format it first (this "
                "erases the card). FAT32 needs no system driver; exFAT needs "
                "one some Switch 2 firmware is missing.".format(
                    disk.mount_point, disk.fs_type or "an unrecognized filesystem"))
        else:
            self.status_var.set("Ready.")

    def format_selected(self, fs):
        if self.busy:
            return
        disk = self._selected_disk()
        if disk is None:
            return
        if not disk.whole_disk:
            messagebox.showerror(
                "Can't format",
                "Could not identify the underlying disk for " + disk.mount_point + ".")
            return

        label = "FAT32" if fs == "fat32" else "exFAT"
        extra = (
            "FAT32 needs no system driver, so it works even on Switch 2 "
            "firmware missing the exFAT driver — at the cost of a 4 GB max "
            "file size per archive (nx2-flow can split larger dumps)."
            if fs == "fat32" else
            "This is the layout the Switch / Switch 2 natively expect, but "
            "some Switch 2 firmware is missing the driver for it."
        )
        if not messagebox.askyesno(
            "Format " + disk.mount_point + " as " + label,
            "This ERASES EVERYTHING on {} ({}, {:.1f} GB) and reformats it as "
            "a single {} partition (MBR scheme).\n\n{}\n\nThis cannot be undone.\n\n"
            "Continue?".format(
                disk.mount_point, disk.label, disk.total_bytes / (1024.0 ** 3),
                label, extra),
            icon="warning", default="no",
        ):
            return

        self.busy = True
        self.format_fat32_btn.configure(state="disabled")
        self.format_exfat_btn.configure(state="disabled")
        (self.format_fat32_btn if fs == "fat32" else self.format_exfat_btn).configure(
            text="FORMATTING...")
        self.refresh_btn.configure(state="disabled")
        self.install_kaihen_btn.configure(state="disabled")
        self.install_nx2flow_btn.configure(state="disabled")
        self.install_nx2exfat_btn.configure(state="disabled")
        self.status_var.set("Formatting " + disk.mount_point + " as " + label + "...")
        whole_disk = disk.whole_disk
        format_fn = mac_disks.format_fat32 if fs == "fat32" else mac_disks.format_exfat

        def work():
            try:
                format_fn(whole_disk, volume_name=disk.label or "SD")
                self.after(0, self._format_done, True, "", label)
            except Exception as exc:  # noqa: BLE001
                self.after(0, self._format_done, False, str(exc), label)

        run_async(work)

    def _format_done(self, ok, error, label):
        self.busy = False
        self.refresh_btn.configure(state="normal")
        self.format_fat32_btn.configure(text="Format as FAT32")
        self.format_exfat_btn.configure(text="Format as exFAT")
        if ok:
            self.status_var.set("Formatted as " + label + ". Refreshing drive list...")
            messagebox.showinfo("Done", "The card is now a single " + label + " partition.")
        else:
            self.status_var.set("Format failed: " + error)
            messagebox.showerror("Format failed", self.status_var.get())
        self.fill_drives()

    def _run_install(self, confirm_title, confirm_body, install_fn):
        if self.busy:
            return
        disk = self._selected_disk()
        if disk is None:
            return
        if not messagebox.askyesno(confirm_title, confirm_body, default="no"):
            return

        self.busy = True
        self.install_kaihen_btn.configure(state="disabled")
        self.install_nx2flow_btn.configure(state="disabled")
        self.install_nx2exfat_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self.progress["value"] = 0
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.status_var.set("Working on " + disk.mount_point + "...")
        target = disk.mount_point

        def log(msg):
            self.after(0, self._log, msg)

        def work():
            try:
                install_fn(target, log=log)
                self.after(0, self._install_done, True, "")
            except Exception as exc:  # noqa: BLE001
                self.after(0, self._install_done, False, str(exc))

        run_async(work)

    def install_kaihen(self):
        self._run_install(
            "Install kaiHEN",
            "Download the latest kaiHEN (SeanHeuc fork) release and write its "
            "sdcard/ files to this card's root?\n\n"
            "Existing kaihen/, switch/ and hbmenu.nro are overwritten. Nothing "
            "else on the card is touched.",
            kaihen_sd.install_kaihen,
        )

    def install_nx2flow(self):
        self._run_install(
            "Install nx2-flow",
            "Download the latest nx2-flow release (plus its matching kaiHEN "
            "fork patch) and write it to this card's root?\n\n"
            "After this, put game dumps in <card>/nx2-flow/games/. If you "
            "need to unpack .nsp/.xci files, also copy your own prod.keys to "
            "<card>/switch/prod.keys.",
            kaihen_sd.install_nx2flow,
        )

    def install_nx2_exfat_tool(self):
        # This is a local file already on your Mac (e.g. from an AIO_nx2-
        # local-updater toolkit you downloaded yourself) — pick the Switch 2
        # side .nro (commonly nx2-exfat-installer.nro) and copy it onto the
        # card's switch/ folder. Nothing is fetched from the internet here.
        initial_dir = os.path.expanduser("~/Downloads")
        for name in sorted(os.listdir(initial_dir)) if os.path.isdir(initial_dir) else []:
            if name.lower().startswith("aio_nx2-local-updater"):
                candidate = os.path.join(initial_dir, name, "SWITCH2_INSTALLER", "SD_CARD", "switch")
                if os.path.isdir(candidate):
                    initial_dir = candidate
                break
        src_path = filedialog.askopenfilename(
            title="Select the Switch 2 side .nro (e.g. nx2-exfat-installer.nro)",
            initialdir=initial_dir,
            filetypes=[("Switch homebrew", "*.nro"), ("all files", "*.*")],
        )
        if not src_path:
            return
        name = os.path.basename(src_path)
        self._run_install(
            "Install " + name,
            "Copy {} to this card's switch/ folder?\n\n"
            "This is a plain local file copy — nothing is downloaded. Use "
            "this on Switch 2 (kaiHEN) together with a Switch 1 running the "
            "matching LAN server .nro to install the exFAT driver.".format(name),
            lambda target, log: kaihen_sd.install_local_nro(src_path, target, log=log),
        )

    def _install_done(self, ok, error):
        self.busy = False
        self.refresh_btn.configure(state="normal")
        self.update_selection()
        if ok:
            self.progress["value"] = 100
            self.status_var.set("Done.")
            messagebox.showinfo("Done", "SD card written and every file hash-verified.")
        else:
            self.status_var.set("Failed: " + error)
            messagebox.showerror("Install failed", self.status_var.get())


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Civ-Autoloader + kaiHEN Flasher")
        self.geometry("660x660")
        self.resizable(False, False)
        self.configure(bg=RED)

        self.pkg_dir = None
        self.board = None
        self.scanning = False
        self.flashing = False

        prefs = load_prefs()
        self.keys_path_var = tk.StringVar(value=prefs.get("prod_keys_path", ""))

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.after(200, self._init_package)
        self._schedule_scan()

    # -- UI -------------------------------------------------------------
    def _build_ui(self):
        card = tk.Frame(self, bg="white")
        card.place(x=24, y=24, width=612, height=612)

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=16, pady=(12, 0))
        tk.Label(header, text="Civ-Autoloader", font=("Helvetica", 18, "bold"),
                 fg=INK, bg="white").pack(side="left")
        btns = tk.Frame(header, bg="white")
        btns.pack(side="right")
        help_label = tk.Label(btns, text="INSTRUCTIONS", fg=GREEN, bg="white",
                               font=("Helvetica", 10, "bold"), cursor="hand2",
                               relief="solid", bd=1, padx=8, pady=4)
        help_label.pack(side="left", padx=(0, 6))
        help_label.bind("<Button-1>", lambda _e: self.open_instructions())
        sd_label = tk.Label(btns, text="SD CARD FILES", fg=BLUE, bg="white",
                             font=("Helvetica", 10, "bold"), cursor="hand2",
                             relief="solid", bd=1, padx=8, pady=4)
        sd_label.pack(side="left")
        sd_label.bind("<Button-1>", lambda _e: self.open_sd_cards())

        tk.Label(card, text="+ kaiHEN", font=("Helvetica", 18, "bold"), fg=RED, bg="white").pack(
            anchor="w", padx=16)
        tk.Label(card, text="ESP32-S3  ·  CIV-AUTOLOADER INSTALLER",
                 font=("Helvetica", 9, "bold"), fg=MUTED, bg="white").pack(anchor="w", padx=16, pady=(2, 10))

        ttk.Separator(card).pack(fill="x", padx=16)

        keys_row = tk.Frame(card, bg="white")
        keys_row.pack(fill="x", padx=16, pady=(14, 0))
        tk.Label(keys_row, text="prod.keys:", font=("Helvetica", 10, "bold"),
                 fg=INK, bg="white").pack(side="left")
        self.keys_entry = tk.Entry(keys_row, textvariable=self.keys_path_var, state="readonly", width=48)
        self.keys_entry.pack(side="left", padx=(6, 6), fill="x", expand=True)
        ttk.Button(keys_row, text="Browse...", command=self.on_browse_keys).pack(side="left")
        tk.Label(card, text="Your own prod.keys, dumped from your own jailbroken Switch 1. "
                 "Never downloaded by this app.", fg=MUTED, bg="white",
                 font=("Helvetica", 8), wraplength=580, justify="left").pack(
            anchor="w", padx=16, pady=(2, 0))

        status_row = tk.Frame(card, bg="white")
        status_row.pack(fill="x", padx=16, pady=(12, 0))
        self.dot = tk.Canvas(status_row, width=12, height=12, bg="white", highlightthickness=0)
        self.dot_id = self.dot.create_oval(1, 1, 11, 11, fill=AMBER, outline="")
        self.dot.pack(side="left", pady=4)
        self.status_var = tk.StringVar(value="Looking for ESP32-S3...")
        tk.Label(status_row, textvariable=self.status_var, font=("Helvetica", 13, "bold"),
                 fg=INK, bg="white").pack(side="left", padx=8)

        self.detail_var = tk.StringVar(value="Checking USB serial ports.")
        tk.Label(card, textvariable=self.detail_var, fg=MUTED, bg="white").pack(
            anchor="w", padx=18, pady=(2, 0))
        self.port_var = tk.StringVar(value="")
        tk.Label(card, textvariable=self.port_var, fg=MUTED, bg="white", font=("Helvetica", 9)).pack(
            anchor="w", padx=18)

        self.flash_btn = FlatButton(
            card, text="WAITING FOR BOARD", font=("Helvetica", 15, "bold"),
            fg="white", bg="#C8C8C8", state="disabled", command=self.on_flash_click,
        )
        self.flash_btn.pack(fill="x", padx=16, pady=16, ipady=14)

        self.progress = ttk.Progressbar(card, maximum=100)
        self.progress.pack(fill="x", padx=16)

        tk.Label(card, text="FLASH LOG", font=("Helvetica", 8, "bold"), fg=MUTED, bg="white").pack(
            anchor="w", padx=16, pady=(12, 2))

        log_frame = tk.Frame(card, bg="#171717")
        log_frame.pack(fill="both", expand=True, padx=16)
        self.log_text = tk.Text(
            log_frame, bg="#171717", fg="#E8E8E8", insertbackground="white",
            font=("Menlo", 10), wrap="word", height=10, relief="flat",
        )
        self.log_text.pack(fill="both", expand=True, padx=6, pady=4)
        self.log_text.insert("1.0", "Ready. Pick your prod.keys, then plug in the ESP32-S3.\n")
        self.log_text.configure(state="disabled")

        footer = tk.Frame(card, bg="white")
        footer.pack(fill="x", padx=16, pady=(10, 10))
        right = tk.Frame(footer, bg="white")
        right.pack(side="right")
        ttk.Button(right, text="CREDITS", command=self.open_credits).pack(side="left", padx=4)
        ttk.Button(right, text="CHECK FOR UPDATES", command=self.check_upstream).pack(side="left", padx=4)

    # -- status helpers ---------------------------------------------------
    def set_status(self, title, detail, color):
        self.status_var.set(title)
        self.detail_var.set(detail)
        self.dot.itemconfig(self.dot_id, fill=color)

    def append_log(self, text):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def set_progress(self, pct):
        self.progress["value"] = pct

    def on_browse_keys(self):
        path = filedialog.askopenfilename(
            title="Select your own prod.keys",
            initialdir=os.path.expanduser("~"),
            filetypes=[("keys", "*.keys"), ("all files", "*.*")],
        )
        if path:
            self.keys_path_var.set(path)
            save_prefs({"prod_keys_path": path})
            self._refresh_flash_button()

    # -- lifecycle --------------------------------------------------------
    def _init_package(self):
        def log(s):
            self.after(0, self.append_log, s)

        def work():
            try:
                pkg_dir = civauto_flash.ensure_package(log=log)
                self.pkg_dir = pkg_dir
            except Exception as exc:  # noqa: BLE001
                log("Could not fetch the Civ-Autoloader ESP32 package: " + str(exc))
            self.after(0, self._refresh_flash_button)

        run_async(work)

    def _schedule_scan(self):
        if not self.scanning and not self.flashing and self.board is None:
            self.begin_scan()
        self.after(2500, self._schedule_scan)

    def begin_scan(self):
        if self.scanning or self.flashing:
            return
        self.scanning = True
        self.set_status("Looking for ESP32-S3...", "Checking USB serial ports.", AMBER)

        def work():
            tools = {"esptool": esp32_flash.esptool_command()}
            board = esp32_flash.find_board(tools, log=lambda s: self.after(0, self.append_log, s))
            self.after(0, self._scan_done, board)

        run_async(work)

    def _scan_done(self, board):
        self.scanning = False
        if board is not None and board.chip != "ESP32-S3":
            self.append_log("Found " + board.chip + " — Civ-Autoloader only supports ESP32-S3. Ignoring.")
            board = None
        self.board = board
        if board is None:
            self.set_status("Looking for ESP32-S3...", "No ESP32-S3 found yet.", AMBER)
            self.port_var.set("")
        else:
            self.set_status("Board found: " + board.chip, "Ready to flash.", GREEN)
            self.port_var.set("Port: " + board.port + (" · " + board.mac if board.mac else ""))
        self._refresh_flash_button()

    def _refresh_flash_button(self):
        keys_ok = bool(self.keys_path_var.get()) and os.path.isfile(self.keys_path_var.get())
        ready = (self.board is not None and self.pkg_dir is not None
                 and keys_ok and not self.flashing)
        if self.flashing:
            return
        if ready:
            self.flash_btn.configure(state="normal", text="FLASH " + self.board.chip, bg=RED)
        else:
            self.flash_btn.configure(state="disabled", text="WAITING FOR BOARD", bg="#C8C8C8")

    def on_flash_click(self):
        if self.board is None or self.flashing or self.pkg_dir is None:
            return
        keys_path = self.keys_path_var.get()
        if not keys_path or not os.path.isfile(keys_path):
            messagebox.showerror("No prod.keys", "Pick your own prod.keys first (Browse...).")
            return
        if not messagebox.askyesno(
            "Flash " + self.board.chip,
            "This erases the board and writes the latest Civ-Autoloader firmware, "
            "using your own prod.keys.\n\nPort: {}\nBoard: {}\nKeys: {}\n\nContinue?".format(
                self.board.port, self.board.chip, keys_path),
            default="no",
        ):
            return
        self.flashing = True
        self.flash_btn.configure(state="disabled", text="FLASHING...")
        self.set_progress(0)
        self.set_status("Flashing " + self.board.chip, "Do not unplug the board.", RED)

        def progress_cb(pct):
            self.after(0, self.set_progress, pct)

        def log_cb(line):
            self.after(0, self.append_log, line)

        def stage_cb(stage):
            self.after(0, lambda: self.set_status("Flashing " + self.board.chip, stage, RED))

        def work():
            try:
                ok = civauto_flash.flash(self.pkg_dir, keys_path, self.board.port,
                                          progress=progress_cb, log=log_cb, stage=stage_cb)
            except Exception as exc:  # noqa: BLE001
                log_cb("ERROR: " + str(exc))
                ok = False
            self.after(0, self._flash_done, ok)

        run_async(work)

    def _flash_done(self, ok):
        self.flashing = False
        board = self.board
        self.board = None  # force a re-scan to confirm the new state
        if ok:
            self.set_status("DONE - N-Hole ready", "Power-cycle the board; it comes up as N-Hole.", GREEN)
            messagebox.showinfo("Done", "Flashed " + (board.chip if board else "the board") +
                                 ".\n\nSee INSTRUCTIONS for the install/boot steps.")
        else:
            self.set_status("Flash failed", "Reconnect the board and try again.", RED)
            messagebox.showerror("Flash failed", "See the flash log for details.")
        self._refresh_flash_button()

    def open_sd_cards(self):
        SdCardWindow(self)

    def open_instructions(self):
        InstructionsWindow(self)

    def open_credits(self):
        CreditsWindow(self)

    def check_upstream(self):
        self.append_log("Checking SeanHeuc/Civ-Autoloader for a newer release...")

        def work():
            try:
                req = net.request(UPSTREAM_API)
                with net.urlopen(req, timeout=15) as resp:
                    data = json.load(resp)
                tag = data.get("tag_name", "?")
                self.after(0, self.append_log, "Latest release: " + tag +
                           " (this app always downloads the latest on first use / Refresh).")
            except Exception as exc:  # noqa: BLE001
                self.after(0, self.append_log, "Update check failed: " + str(exc))

        run_async(work)

    def _on_close(self):
        if self.flashing:
            messagebox.showinfo("Flashing", "The flash is still running. Wait for it to finish before closing.")
            return
        self.destroy()


def main():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
