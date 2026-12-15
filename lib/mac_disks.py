"""Removable-volume listing for the SD card picker.

macOS port of SdCardForm.FillDrives() in flasher-app/app.cs, which used
System.IO.DriveInfo.GetDrives(). There is no DriveInfo equivalent on macOS,
so this asks `diskutil info -plist` about every mounted volume under
/Volumes and keeps the ones that are not the internal boot disk.
"""

import os
import plistlib
import shutil
import subprocess
from collections import namedtuple

DiskInfo = namedtuple(
    "DiskInfo",
    ["mount_point", "label", "kind", "total_bytes", "free_bytes", "fs_type", "removable",
     "whole_disk"],
)

# Filesystems the Nintendo Switch / Switch 2 can actually read. Anything
# else (NTFS from a Windows PC, APFS from this Mac, etc.) needs formatting
# before SD CIV7 FILES or the console itself will touch it. These are the
# short codes macOS's diskutil reports as FilesystemType (e.g. "msdos" for
# FAT/FAT32, "exfat" for exFAT) — not the human-readable FilesystemName
# ("MS-DOS (FAT32)"), which is what list_candidate_volumes falls back to
# only when FilesystemType is missing.
SWITCH_COMPATIBLE_FS = {"MSDOS", "EXFAT"}


class FormatError(Exception):
    pass


def _diskutil_info(mount_point):
    try:
        proc = subprocess.run(
            ["diskutil", "info", "-plist", mount_point],
            capture_output=True, timeout=5,
        )
        if proc.returncode != 0:
            return None
        return plistlib.loads(proc.stdout)
    except (OSError, subprocess.TimeoutExpired, plistlib.InvalidFileException):
        return None


def list_candidate_volumes():
    """Volumes that make sense as an SD-card destination: mounted, not the
    internal boot disk, not a network share or disk image mounted from one.
    Removable/external ones are returned first, like the Windows picker.
    """
    results = []
    try:
        names = sorted(os.listdir("/Volumes"))
    except OSError:
        return results

    for name in names:
        mount_point = os.path.join("/Volumes", name)
        if not os.path.isdir(mount_point) or os.path.islink(mount_point) and name == "Macintosh HD":
            pass
        info = _diskutil_info(mount_point)
        if not info:
            continue
        if info.get("Internal"):
            continue  # skip the boot disk / other internal volumes
        if info.get("VolumeType") == "APFS" and info.get("Internal"):
            continue
        # Network-mounted and disk-image-backed volumes aren't SD cards.
        protocol = str(info.get("BusProtocol") or "")
        if protocol.lower() in ("disk image", "", "file"):
            # A real external disk always reports a bus protocol (USB,
            # Secure Digital, Thunderbolt, PCI-Express, SATA...). Keep ones
            # with no protocol only if diskutil also says RemovableMedia.
            if not info.get("RemovableMedia"):
                continue

        total = info.get("TotalSize") or 0
        free = info.get("FreeSpace")
        if free is None:
            try:
                free = shutil.disk_usage(mount_point).free
            except OSError:
                free = 0

        removable = bool(info.get("RemovableMedia")) or protocol.upper() in (
            "USB", "SECURE DIGITAL", "SD CARD",
        )

        results.append(DiskInfo(
            mount_point=mount_point,
            label=info.get("VolumeName") or name,
            kind=protocol or "unknown",
            total_bytes=total,
            free_bytes=free,
            fs_type=info.get("FilesystemType") or info.get("FilesystemName") or "",
            removable=removable,
            whole_disk=info.get("ParentWholeDisk") or info.get("DeviceIdentifier") or "",
        ))

    results.sort(key=lambda d: (0 if d.removable else 1, d.label.lower()))
    return results


def _format_whole_disk(whole_disk_identifier, diskutil_fs_name, volume_name):
    """Shared implementation for format_exfat / format_fat32. See those for
    the public contract. diskutil_fs_name is the format name `diskutil
    eraseDisk` expects (e.g. "ExFAT" or "MS-DOS FAT32")."""
    if not whole_disk_identifier or not whole_disk_identifier.startswith("disk"):
        raise FormatError("Not a valid whole-disk identifier: " + repr(whole_disk_identifier))
    # Sanity check: refuse to touch the identifier the current boot volume
    # actually lives on, even if something upstream slipped a bad id in.
    boot_info = _diskutil_info("/")
    boot_whole = (boot_info or {}).get("ParentWholeDisk") or (boot_info or {}).get("DeviceIdentifier")
    if boot_whole and whole_disk_identifier == boot_whole:
        raise FormatError("Refusing to format the boot disk.")

    safe_name = "".join(c for c in volume_name if c.isalnum()) or "SD"
    # FAT32 volume labels are capped at 11 characters by the filesystem
    # itself; diskutil's own eraseDisk call fails on anything longer.
    if diskutil_fs_name == "MS-DOS FAT32":
        safe_name = safe_name[:11]
    proc = subprocess.run(
        ["diskutil", "eraseDisk", diskutil_fs_name, safe_name, "MBRFormat", whole_disk_identifier],
        capture_output=True, text=True, timeout=180,
    )
    if proc.returncode != 0:
        raise FormatError(((proc.stdout or "") + "\n" + (proc.stderr or "")).strip())
    return True


def format_exfat(whole_disk_identifier, volume_name="SD"):
    """Erases an ENTIRE disk (every partition on it, not just one volume)
    and recreates it as a single MBR-partitioned exFAT volume — the layout
    the Switch/Switch 2 expect for an SD card. Destructive and irreversible.

    whole_disk_identifier is the *whole* disk id from DiskInfo.whole_disk
    (e.g. "disk14"), not a partition id like "disk14s1" — `diskutil
    eraseDisk` operates on the whole disk.
    """
    return _format_whole_disk(whole_disk_identifier, "ExFAT", volume_name)


def format_fat32(whole_disk_identifier, volume_name="SD"):
    """Same as format_exfat, but FAT32 (MS-DOS FAT32) instead of exFAT.

    Useful when the console's system firmware is missing its exFAT driver
    (a known gap on some Switch 2 firmware versions) — FAT32 needs no such
    driver, at the cost of a 4 GB max file size, which the kaiHEN SD files
    are nowhere near.
    """
    return _format_whole_disk(whole_disk_identifier, "MS-DOS FAT32", volume_name)
