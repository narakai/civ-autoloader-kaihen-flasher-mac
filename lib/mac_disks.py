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
    ["mount_point", "label", "kind", "total_bytes", "free_bytes", "fs_type", "removable"],
)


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
        ))

    results.sort(key=lambda d: (0 if d.removable else 1, d.label.lower()))
    return results
