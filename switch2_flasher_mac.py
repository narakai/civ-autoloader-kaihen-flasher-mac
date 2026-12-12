#!/usr/bin/env python3
"""CivSwitchFS-kaiHEN Safe Edition Flasher — macOS GUI.

A Tkinter port of flasher-app/app.cs (Windows WinForms). Same feature set:
  - auto-detect an ESP32 / ESP32-S2 / ESP32-S3 on a USB serial port and
    flash the matching CivSwitchFS-kaiHEN firmware with esptool
  - SD card picker + hash-verified kaiHEN file injection
  - Pico (BOOTSEL) UF2 flashing
  - a read-only "check for updates" against the s8n upstream repo

See README-MAC.md for what goes in resources/, sd/ and pico/, none of
which are checked into git (same as the Windows build).

Run directly with `python3 switch2_flasher_mac.py`, or via venv/bin/python3
after running setup.sh once.
"""

import json
import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lib import esp32_flash, firmware_installer, mac_disks, net, paths, pico_flash, sd_installer  # noqa: E402

RED = "#E60012"
CYAN = "#00C3E3"
INK = "#1A1A1A"
MUTED = "#6B6B6B"
GREEN = "#1EA05A"
AMBER = "#E19614"
BLUE = "#0082C8"

UPSTREAM_API = "https://api.github.com/repos/s8n/CivSwitchFS-kaiHEN/commits/slop"
BUILT_IN_UPSTREAM_SHORT = "c493222"


def run_async(fn, *args, **kwargs):
    t = threading.Thread(target=fn, args=args, kwargs=kwargs, daemon=True)
    t.start()
    return t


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


class CreditsWindow(tk.Toplevel):
    TEXT = """CivSwitchFS-kaiHEN Safe Edition

Exploit and loader
  Gezine - CivSwitch, the Remote JS Loader and the save-XSS trigger installer
  ItsNerisma - CivSwitchFS: fsp-srv promotion and persistent image research
  s8n - CivSwitchFS-kaiHEN: kaiHEN integration, persistent chain, tooling
  Ave - kaiHEN compatibility updates and release packaging

Filesystem groundwork
  Kurumuz - kaiHEN and the improved ns2jb fork
  Slapah - ns2jb filesystem port to CivSwitch
  Pepsipu - ns2jb fork

kaiHEN files shipped on the SD card
  ouncebrew - kaiHEN releases, libounce and OunceShell
  kurumuz - OunceShell
  switchbrew - service documentation

Launcher
  Alula - switch-artemis-launcher, the Seedsow launcher save and HTTP server

Earlier references
  Netflix-N-Hack and ufm42 - the chat-XSS core this chain descends from
  Element2424 - Pico-Switch-Controller, the base of the Pico firmware

macOS port of the Windows flasher app.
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
    def __init__(self, master, seed=False):
        super().__init__(master)
        self.title("SD card files")
        self.geometry("640x460")
        self.resizable(False, False)
        self.seed = seed
        self.busy = False
        self.source_dir = sd_installer.source_directory(seed=seed)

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

        btn_row = ttk.Frame(self)
        btn_row.pack(anchor="w", padx=16, pady=8, fill="x")
        self.refresh_btn = ttk.Button(btn_row, text="Refresh", command=self.fill_drives)
        self.refresh_btn.pack(side="left")

        self.summary_var = tk.StringVar(value="Select a card. Nothing is written until you press INJECT.")
        ttk.Label(self, textvariable=self.summary_var, wraplength=600).pack(
            anchor="w", padx=16, fill="x")

        self.progress = ttk.Progressbar(self, maximum=100)
        self.progress.pack(padx=16, pady=(10, 2), fill="x")

        self.status_var = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.status_var, wraplength=600).pack(
            anchor="w", padx=16, fill="x")

        bottom = ttk.Frame(self)
        bottom.pack(side="bottom", anchor="e", padx=16, pady=14)
        ttk.Button(bottom, text="Close", command=self.destroy).pack(side="right", padx=(8, 0))
        self.install_btn = ttk.Button(bottom, text="INJECT", command=self.inject, state="disabled")
        self.install_btn.pack(side="right")

        self._drives = []
        if self.source_dir is None:
            self._fetch_source()
        else:
            self._describe_source()
            self.fill_drives()

    def _describe_source(self):
        try:
            needed = sd_installer.needed_bytes(sd_installer.load_manifest(self.source_dir))
            self.summary_var.set(
                "Source: {}  ·  needs {:.1f} MB".format(self.source_dir, needed / (1024.0 * 1024.0)))
        except Exception as exc:  # noqa: BLE001
            self.summary_var.set("Source manifest error: " + str(exc))
            self.source_dir = None

    def _fetch_source(self):
        self.install_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self.summary_var.set("Downloading kaiHEN SD files (first use only)...")

        def log(msg):
            self.after(0, lambda: self.status_var.set(msg))

        def work():
            try:
                source_dir = sd_installer.ensure_source(seed=self.seed, log=log)
                self.after(0, self._fetch_source_done, source_dir, None)
            except Exception as exc:  # noqa: BLE001
                self.after(0, self._fetch_source_done, None, str(exc))

        run_async(work)

    def _fetch_source_done(self, source_dir, error):
        self.refresh_btn.configure(state="normal")
        if error:
            self.summary_var.set("Could not download the kaiHEN SD files: " + error)
            self.status_var.set("You can also build sd/ yourself — see README-MAC.md.")
            return
        self.source_dir = source_dir
        self._describe_source()
        self.status_var.set("")
        self.fill_drives()

    def fill_drives(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        self.install_btn.configure(state="disabled")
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
            else "Select the SD card, then press INJECT. No automatic writes.")

    def _selected_disk(self):
        sel = self.tree.selection()
        if not sel:
            return None
        for d in self._drives:
            if d.mount_point == sel[0]:
                return d
        return None

    def update_selection(self):
        if self.busy or self.source_dir is None:
            self.install_btn.configure(state="disabled")
            return
        disk = self._selected_disk()
        if disk is None:
            self.install_btn.configure(state="disabled")
            return
        try:
            needed = sd_installer.needed_bytes(sd_installer.load_manifest(self.source_dir))
        except Exception as exc:  # noqa: BLE001
            self.status_var.set("Manifest error: " + str(exc))
            self.install_btn.configure(state="disabled")
            return
        margin = 2 * 1024 * 1024
        fits = disk.free_bytes >= needed + margin
        self.summary_var.set(
            "{} {}  ·  free {:.1f} MB  ·  needs {:.1f} MB".format(
                disk.mount_point, disk.label,
                disk.free_bytes / (1024.0 * 1024.0), needed / (1024.0 * 1024.0)))
        self.install_btn.configure(state=("normal" if fits else "disabled"))
        self.status_var.set(
            ("Ready. INJECT writes the kaiHEN files to " + disk.mount_point + " only.") if fits
            else ("Not enough free space on " + disk.mount_point + "."))

    def inject(self):
        if self.busy or self.source_dir is None:
            return
        disk = self._selected_disk()
        if disk is None:
            return
        if not messagebox.askyesno(
            "Inject SD files",
            "Write the kaiHEN files to {} ({})?\n\n"
            "Existing kaihen, switch and hbmenu.nro files are overwritten. "
            "Nothing else on the card is touched.".format(disk.mount_point, disk.label),
            default="no",
        ):
            return

        self.busy = True
        self.install_btn.configure(state="disabled")
        self.refresh_btn.configure(state="disabled")
        self.progress["value"] = 0
        self.status_var.set("Writing " + disk.mount_point + "...")

        def progress_cb(pct, rel):
            self.after(0, lambda: (self.progress.configure(value=pct),
                                    self.status_var.set("Writing " + rel)))

        def work():
            try:
                sd_installer.copy(self.source_dir, disk.mount_point, progress=progress_cb)
                self.after(0, self._inject_done, True, "")
            except Exception as exc:  # noqa: BLE001
                self.after(0, self._inject_done, False, str(exc))

        run_async(work)

    def _inject_done(self, ok, error):
        self.busy = False
        self.refresh_btn.configure(state="normal")
        self.update_selection()
        if ok:
            self.progress["value"] = 100
            self.status_var.set("Done. The SD card has the kaiHEN files.")
            messagebox.showinfo("Done", "SD card written and every file verified against the manifest.")
        else:
            self.status_var.set("Failed: " + error)
            messagebox.showerror("SD inject failed", self.status_var.get())


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CivSwitchFS-kaiHEN Safe Edition Flasher")
        self.geometry("660x648")
        self.resizable(False, False)
        self.configure(bg=RED)

        self.tools = None
        self.board = None
        self.scanning = False
        self.flashing = False

        self.pico_dir = paths.pico_dir()
        self.pico_drive = None
        self.pico_flashing = False

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.after(200, self._init_tools)
        self.after(300, self._init_pico_files)
        self._watch_pico()
        self._schedule_scan()

    # -- UI -------------------------------------------------------------
    def _build_ui(self):
        card = tk.Frame(self, bg="white")
        card.place(x=24, y=24, width=612, height=600)

        header = tk.Frame(card, bg="white")
        header.pack(fill="x", padx=16, pady=(12, 0))
        tk.Label(header, text="CivSwitchFS-kaiHEN", font=("Helvetica", 18, "bold"),
                 fg=INK, bg="white").pack(side="left")
        sd_label = tk.Label(header, text="SD CIV7 FILES", fg=BLUE, bg="white",
                             font=("Helvetica", 10, "bold"), cursor="hand2",
                             relief="solid", bd=1, padx=8, pady=4)
        sd_label.pack(side="right")
        sd_label.bind("<Button-1>", lambda _e: self.open_sd_cards())

        tk.Label(card, text="Safe Edition", font=("Helvetica", 18, "bold"), fg=RED, bg="white").pack(
            anchor="w", padx=16)
        tk.Label(card, text="ESP32 / ESP32-S2 / ESP32-S3  ·  CIVSWITCHFS-KAIHEN INSTALLER",
                 font=("Helvetica", 9, "bold"), fg=MUTED, bg="white").pack(anchor="w", padx=16, pady=(2, 10))

        ttk.Separator(card).pack(fill="x", padx=16)

        status_row = tk.Frame(card, bg="white")
        status_row.pack(fill="x", padx=16, pady=(14, 0))
        self.dot = tk.Canvas(status_row, width=12, height=12, bg="white", highlightthickness=0)
        self.dot_id = self.dot.create_oval(1, 1, 11, 11, fill=AMBER, outline="")
        self.dot.pack(side="left", pady=4)
        self.status_var = tk.StringVar(value="Looking for ESP32...")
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
            font=("Menlo", 10), wrap="word", height=8, relief="flat",
        )
        self.log_text.pack(fill="both", expand=True, padx=6, pady=4)
        self.log_text.insert("1.0", "Ready. Plug in an ESP32, ESP32-S2 or ESP32-S3 with a USB data cable.\n")
        self.log_text.configure(state="disabled")

        # Pico flashing lives inline here now (no separate popup window), so
        # it gets its own control row plus a full-width status row below it
        # (the status text can grow to include a /Volumes/... mount path).
        footer_top = tk.Frame(card, bg="white")
        footer_top.pack(fill="x", padx=16, pady=(10, 2))
        tk.Label(footer_top, text="PICO:", font=("Helvetica", 9, "bold"),
                 fg=MUTED, bg="white").pack(side="left")
        self.pico_variant_var = tk.StringVar(value=pico_flash.VARIANTS[0][0])
        self.pico_variant_box = ttk.Combobox(
            footer_top, textvariable=self.pico_variant_var, state="readonly", width=22,
            values=[v[0] for v in pico_flash.VARIANTS],
        )
        self.pico_variant_box.pack(side="left", padx=(6, 6))
        self.pico_variant_box.bind("<<ComboboxSelected>>", lambda _e: self._update_pico_ui())
        self.pico_flash_btn = ttk.Button(
            footer_top, text="FLASH PICO", command=self.on_pico_flash_click, state="disabled")
        self.pico_flash_btn.pack(side="left")

        self.pico_var = tk.StringVar(value="pico: not in BOOTSEL")
        tk.Label(card, textvariable=self.pico_var, fg=MUTED, bg="white",
                 font=("Helvetica", 8, "bold"), wraplength=560, justify="left").pack(
            anchor="w", padx=16, pady=(0, 2))

        footer_bottom = tk.Frame(card, bg="white")
        footer_bottom.pack(fill="x", padx=16, pady=(2, 10))
        right = tk.Frame(footer_bottom, bg="white")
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

    # -- lifecycle --------------------------------------------------------
    def _init_tools(self):
        def work():
            try:
                tools = esp32_flash.ensure_tools()
                missing = [c for c in esp32_flash.FIRMWARE_GZ if c not in tools["firmware"]]
                if missing:
                    log = lambda s: self.after(0, self.append_log, s)  # noqa: E731
                    try:
                        firmware_installer.ensure_firmware(log=log)
                        tools = esp32_flash.ensure_tools()
                    except Exception as exc:  # noqa: BLE001
                        log("Could not fetch firmware automatically: " + str(exc) +
                            " (you can still build it yourself per README-MAC.md)")
                    still_missing = [c for c in esp32_flash.FIRMWARE_GZ if c not in tools["firmware"]]
                    if still_missing:
                        log("Still no firmware for: " + ", ".join(still_missing))
                self.tools = tools
            except Exception as exc:  # noqa: BLE001
                self.after(0, lambda: self.append_log("Tool setup failed: " + str(exc)))

        run_async(work)

    def _schedule_scan(self):
        if not self.scanning and not self.flashing and self.board is None:
            self.begin_scan()
        self.after(2500, self._schedule_scan)

    def begin_scan(self):
        if self.tools is None or self.scanning or self.flashing:
            return
        self.scanning = True
        self.set_status("Looking for ESP32...", "Checking USB serial ports.", AMBER)

        def work():
            board = esp32_flash.find_board(self.tools, log=lambda s: self.after(0, self.append_log, s))
            self.after(0, self._scan_done, board)

        run_async(work)

    def _scan_done(self, board):
        self.scanning = False
        self.board = board
        if board is None:
            self.set_status("Looking for ESP32...", "No supported board found yet.", AMBER)
            self.port_var.set("")
            self.flash_btn.configure(state="disabled", text="WAITING FOR BOARD", bg="#C8C8C8")
            return
        self.set_status("Board found: " + board.chip, "Ready to flash.", GREEN)
        self.port_var.set("Port: " + board.port + (" · " + board.mac if board.mac else ""))
        self.flash_btn.configure(state="normal", text="FLASH " + board.chip, bg=RED)

    def on_flash_click(self):
        if self.board is None or self.flashing:
            return
        if not messagebox.askyesno(
            "Flash " + self.board.chip,
            "This erases the board and writes the CivSwitchFS-kaiHEN firmware.\n\n"
            "Port: {}\nBoard: {}\n\nContinue?".format(self.board.port, self.board.chip),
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
                ok = esp32_flash.flash(self.tools, self.board, progress=progress_cb,
                                        log=log_cb, stage=stage_cb)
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
            self.set_status("DONE - SWITCH2 SAFE", "Reboot the board and join SWITCH2.", GREEN)
            messagebox.showinfo("Done", "Flashed " + (board.chip if board else "the board") + ".")
        else:
            self.set_status("Flash failed", "Reconnect the board and try again.", RED)
            messagebox.showerror("Flash failed", "See the flash log for details.")
        self.flash_btn.configure(state="disabled", text="WAITING FOR BOARD", bg="#C8C8C8")

    # -- Pico (BOOTSEL) ----------------------------------------------------
    def _init_pico_files(self):
        def work():
            try:
                pico_flash.ensure_pico_files(
                    self.pico_dir, log=lambda s: self.after(0, self.append_log, s))
            except Exception as exc:  # noqa: BLE001
                self.after(0, self.append_log,
                           "Could not fetch Pico UF2 files automatically: " + str(exc) +
                           " (you can also build them yourself — see README-MAC.md).")
            self.after(0, self._update_pico_ui)

        run_async(work)

    def _pico_variant_path(self, idx):
        return os.path.join(self.pico_dir, pico_flash.VARIANTS[idx][1])

    def _watch_pico(self):
        self._update_pico_ui()
        self.after(800, self._watch_pico)

    def _update_pico_ui(self):
        drive = pico_flash.find_bootsel_drive()
        self.pico_drive = drive
        if self.pico_flashing:
            pass  # status text is owned by the flash flow while it's running
        elif drive:
            info = pico_flash.read_info(drive)
            idx = pico_flash.guess_variant_index(info)
            if idx is not None:
                self.pico_variant_box.current(idx)
            first_line = info.splitlines()[0].strip() if info else ""
            self.pico_var.set("pico: BOOTSEL " + drive + (" (" + first_line + ")" if first_line else ""))
        else:
            self.pico_var.set("pico: not in BOOTSEL")

        idx = self.pico_variant_box.current()
        if idx < 0:
            idx = 0
        file_ready = os.path.isfile(self._pico_variant_path(idx))
        can_flash = bool(drive) and file_ready and not self.pico_flashing
        self.pico_flash_btn.configure(state=("normal" if can_flash else "disabled"))

    def on_pico_flash_click(self):
        if self.pico_flashing:
            return
        # Re-check right now rather than trusting the last poll: the drive
        # may have been yanked in the gap between polls, and clicking FLASH
        # against a gone/stale mount should fail closed, not try to copy to
        # a dead path.
        drive = pico_flash.find_bootsel_drive()
        self.pico_drive = drive
        if not drive:
            self._update_pico_ui()
            messagebox.showerror(
                "No Pico found",
                "No BOOTSEL drive is connected anymore. Hold BOOTSEL and plug "
                "the Pico back in, then try again.")
            return
        idx = self.pico_variant_box.current()
        if idx < 0:
            idx = 0
        variant_name = pico_flash.VARIANTS[idx][0]
        if not messagebox.askyesno(
            "Flash " + variant_name,
            "Write {} to the Pico at {}?\n\n"
            "This board plugs into the Nintendo Switch and acts as a USB "
            "keyboard/controller once flashed — as soon as it reboots into the "
            "new firmware it starts sending input on its own, with no prompt.\n\n"
            "When flashing finishes, unplug it from this Mac right away. "
            "If you leave it connected here, it will type into whatever window "
            "has focus on this computer. Only plug it into the Switch's USB "
            "port afterward.\n\nContinue?".format(variant_name, drive),
            default="no",
        ):
            return

        self.pico_flashing = True
        self.pico_flash_btn.configure(state="disabled", text="FLASHING...")
        self.pico_var.set("pico: flashing " + variant_name + "...")

        def work():
            try:
                # The confirm dialog above blocks while open; the board could
                # have been unplugged while the user was reading it, so check
                # once more right before writing instead of trusting `drive`.
                if pico_flash.find_bootsel_drive() != drive:
                    raise RuntimeError(
                        "The Pico was disconnected before flashing started. "
                        "Hold BOOTSEL and plug it back in, then try again.")
                target = pico_flash.flash(self.pico_dir, idx, mount_point=drive)
                self.after(0, self._pico_flash_done, True, os.path.basename(target))
            except Exception as exc:  # noqa: BLE001
                self.after(0, self._pico_flash_done, False, str(exc))

        run_async(work)

    def _pico_flash_done(self, ok, detail):
        self.pico_flashing = False
        self.pico_flash_btn.configure(text="FLASH PICO")
        if ok:
            self.pico_var.set("pico: flashed " + detail + " — do not leave it plugged into this Mac")
            messagebox.showwarning(
                "Unplug the Pico now",
                "Flashed " + detail + ".\n\n"
                "The Pico now runs as a USB keyboard/controller and will start "
                "sending input automatically as soon as it finishes rebooting — "
                "it will type into whatever window has focus on this Mac if you "
                "leave it connected.\n\n"
                "Unplug it now and connect it only to the Nintendo Switch's USB "
                "port.")
        else:
            self.pico_var.set("pico: flash failed")
            messagebox.showerror("Pico flash failed", detail)
        self._update_pico_ui()

    def open_sd_cards(self):
        SdCardWindow(self, seed=False)

    def open_credits(self):
        CreditsWindow(self)

    def check_upstream(self):
        self.append_log("Checking s8n/CivSwitchFS-kaiHEN for updates...")

        def work():
            try:
                req = net.request(UPSTREAM_API)
                with net.urlopen(req, timeout=15) as resp:
                    data = json.load(resp)
                head = (data.get("sha") or "")[:7]
                subject = (data.get("commit", {}).get("message") or "").splitlines()[0]
                up_to_date = head == BUILT_IN_UPSTREAM_SHORT
                msg = ("Up to date (s8n {}).".format(head) if up_to_date else
                       "Update available: s8n {} ({}). Rebuild with the steps "
                       "in BUILD.md / README-MAC.md.".format(head, subject))
                self.after(0, self.append_log, msg)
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
