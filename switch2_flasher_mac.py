#!/usr/bin/env python3
"""Civ-Autoloader + kaiHEN Flasher — macOS GUI.

Rebuilt around SeanHeuc/Civ-Autoloader (the tool chain actually verified
working on real hardware), replacing the earlier CivSwitchFS-kaiHEN-Safe-Edition
flow this app was originally built around. Feature set:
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
    ("中文", INSTRUCTIONS_TEXT_ZH),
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
        self.geometry("660x500")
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
        install_row.pack(anchor="w", padx=16, pady=(0, 8), fill="x")
        self.install_kaihen_btn = ttk.Button(
            install_row, text="INSTALL kaiHEN", command=self.install_kaihen, state="disabled")
        self.install_kaihen_btn.pack(side="left")
        self.install_nx2flow_btn = ttk.Button(
            install_row, text="INSTALL nx2-flow (optional)", command=self.install_nx2flow, state="disabled")
        self.install_nx2flow_btn.pack(side="left", padx=(8, 0))
        self.install_nx2exfat_btn = ttk.Button(
            install_row, text="INSTALL NX2 exFAT tool...", command=self.install_nx2_exfat_tool, state="disabled")
        self.install_nx2exfat_btn.pack(side="left", padx=(8, 0))

        self.summary_var = tk.StringVar(value="Select a card. Nothing is written until you press an INSTALL button.")
        ttk.Label(self, textvariable=self.summary_var, wraplength=620).pack(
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
