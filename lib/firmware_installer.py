"""Fetches the three ESP32 firmware images so the user never has to run
arduino-cli themselves just to use the GUI.

There's no standalone "firmware-s3.bin.gz" file published anywhere — the
Windows build only ever ships them embedded as .NET resources inside
CivSwitchFS-kaiHEN-Safe-Edition.exe (see that repo's BUILD.md step 1's
`/resource:firmware-s3.bin.gz,firmware-s3.bin.gz` etc.). So this downloads
just that one .exe out of the release zip (via release_fetch's ranged
reader — no need for the other ~200 MB in that archive) and pulls the
three gzip members back out of it directly.

How that works: each resource was created with Python's gzip module
(tools/gzip_new.py in the Windows repo), which writes the original
filename into the gzip header's FNAME field — e.g. "firmware-s3.bin".
.NET embeds resources back-to-back as raw bytes with no extra framing of
its own, so each one is still a byte-for-byte valid, independently
decompressible gzip stream sitting somewhere inside the .exe. This scans
for the gzip magic bytes, checks the FNAME field for a name we recognize,
and decompresses just that one member (zlib's gzip-aware decompressor
exposes `.unused_data`, which gives the exact byte length of one member
even when another one follows immediately after it in the same file).

This only ever reads from soniciso1/CivSwitchFS-kaiHEN-Safe-Edition's own
published release (the same project, same owner, same bytes it already
distributes to Windows users) — nothing is bundled into this app's own
.dmg, and nothing is fetched from, or reproduces, a third party's site.
"""

import gzip
import io
import re
import zlib

from . import paths, release_fetch
from .esp32_flash import FIRMWARE_GZ

# Maps the .NET resource's embedded gzip filename to our chip name.
_RESOURCE_NAME_TO_CHIP = {
    "firmware-s3.bin": "ESP32-S3",
    "firmware-s2.bin": "ESP32-S2",
    "firmware-esp32.bin": "ESP32-WROOM-32E",
}

_GZIP_MAGIC = re.compile(rb"\x1f\x8b\x08")


def _extract_gzip_members(data):
    """Returns {chip: raw_decompressed_bytes} for every recognized firmware
    resource found embedded in `data` (the .exe's raw bytes)."""
    found = {}
    for match in _GZIP_MAGIC.finditer(data):
        off = match.start()
        flg = data[off + 3]
        if not (flg & 0x08):  # FNAME flag not set — not one of ours
            continue
        name_end = data.find(b"\x00", off + 10)
        if name_end < 0:
            continue
        fname = data[off + 10:name_end].decode("latin1", "replace")
        chip = _RESOURCE_NAME_TO_CHIP.get(fname)
        if not chip or chip in found:
            continue
        try:
            do = zlib.decompressobj(16 + zlib.MAX_WBITS)
            out = do.decompress(data[off:])
        except zlib.error:
            continue
        found[chip] = out
    return found


def ensure_firmware(log=None, repo=release_fetch.DEFAULT_REPO):
    """Downloads+extracts any resources/firmware-*.bin.gz not already there.

    Returns the set of chips now available (whether just downloaded or
    already present before this call).
    """
    res_dir = paths.resource_dir()
    import os
    os.makedirs(res_dir, exist_ok=True)

    missing = [chip for chip, gz in FIRMWARE_GZ.items()
               if not os.path.isfile(os.path.join(res_dir, gz))]
    present = set(FIRMWARE_GZ) - set(missing)
    if not missing:
        return present

    if log:
        log("Fetching ESP32 firmware from the {} release...".format(repo))
    tag, zip_url = release_fetch.latest_release_zip_url(repo=repo)
    zf = release_fetch.open_remote_zip(zip_url)
    exe_names = [n for n in zf.namelist() if n.endswith(".exe") and "/" not in n]
    if not exe_names:
        raise ValueError("No .exe found in {} release {}".format(repo, tag))

    if log:
        log("Reading " + exe_names[0] + " from release " + tag + "...")
    exe_bytes = release_fetch.read_zip_member(zf, exe_names[0])

    extracted = _extract_gzip_members(exe_bytes)
    got = set()
    for chip in missing:
        raw = extracted.get(chip)
        if raw is None:
            if log:
                log("Could not find " + chip + " firmware inside " + exe_names[0])
            continue
        gz_path = os.path.join(res_dir, FIRMWARE_GZ[chip])
        with gzip.GzipFile(gz_path, "wb", compresslevel=9) as f:
            f.write(raw)
        got.add(chip)
        if log:
            log("Saved " + FIRMWARE_GZ[chip] + " ({} bytes raw)".format(len(raw)))

    return present | got
