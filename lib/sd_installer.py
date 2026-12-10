"""kaiHEN SD-card file injection — macOS port of SdInstaller in
flasher-app/app.cs. Same manifest format (sha256|size|relative-path),
same hash-before-and-after-copy guarantee, same GitHub release source.
Pure stdlib (hashlib/zipfile/urllib) so no extra pip dependency.
"""

import hashlib
import os
import urllib.request
import uuid
import zipfile
from collections import namedtuple

from . import paths

MANIFEST_NAME = "manifest.txt"

RELEASE_URL = (
    "https://github.com/s8n/CivSwitchFS-kaiHEN/releases/download/"
    "20261201/kaiHEN-20261201-civswitchfs.zip"
)
RELEASE_SHA256 = "4D2C0AA9F242951CE166F915DABF47E8922D2A814051C2A94CFF85258A7FE31B"
SEED_URL = (
    "https://github.com/ouncebrew/kaihen/releases/download/"
    "20261201.1/kaiHEN-20261201.1.zip"
)
SEED_SHA256 = "352AB7668B3BEAA2A096718BC9AEF687880DCDDAC31CA634B1229C5D6559D1BE"

SdEntry = namedtuple("SdEntry", ["hash", "size", "relative"])


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def source_directory(seed=False):
    """Returns the folder containing manifest.txt, or None."""
    candidates = []
    env = os.environ.get("SWITCH2_SD_SOURCE")
    if env:
        candidates.append(env)
    candidates.append(paths.sd_source_dir(seed=seed))
    for candidate in candidates:
        full = os.path.abspath(candidate)
        if os.path.isfile(os.path.join(full, MANIFEST_NAME)):
            return full
    return None


def _write_manifest(root):
    lines = []
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            full = os.path.join(dirpath, name)
            relative = os.path.relpath(full, root)
            lines.append("{}|{}|{}".format(
                sha256_file(full), os.path.getsize(full), relative))
    with open(os.path.join(root, MANIFEST_NAME), "w", encoding="ascii") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))


def ensure_source(seed=False, log=None):
    """Downloads + extracts the kaiHEN SD release if sd/ isn't there yet."""
    existing = source_directory(seed=seed)
    if existing:
        return existing

    target = paths.sd_source_dir(seed=seed)
    url = SEED_URL if seed else RELEASE_URL
    want_hash = SEED_SHA256 if seed else RELEASE_SHA256
    data_dir = paths.app_data_dir()
    temp = os.path.join(data_dir, "sd-download-" + uuid.uuid4().hex + ".zip")

    try:
        if log:
            log("Downloading kaiHEN 20261201 SD files...")
        req = urllib.request.Request(url, headers={"User-Agent": "switch2-safe-flasher-mac"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(temp, "wb") as out:
            out.write(resp.read())

        actual_hash = sha256_file(temp)
        if actual_hash != want_hash:
            raise ValueError("SD release checksum mismatch: " + actual_hash)

        if log:
            log("Extracting to " + target + " ...")
        if os.path.isdir(target):
            import shutil
            shutil.rmtree(target)
        os.makedirs(target, exist_ok=True)

        with zipfile.ZipFile(temp) as archive:
            for entry in archive.infolist():
                name = entry.filename.replace("\\", "/")
                if name.lower() == "bootstrap.bin":
                    dest = os.path.join(target, "kaihen", "bin", "bootstrap.bin")
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with archive.open(entry) as src, open(dest, "wb") as out:
                        out.write(src.read())
                    continue
                if not name.lower().startswith("sdcard/"):
                    continue
                relative = name[len("sdcard/"):]
                if not relative or relative.endswith("/"):
                    continue
                dest = os.path.join(target, relative)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with archive.open(entry) as src, open(dest, "wb") as out:
                    out.write(src.read())

        _write_manifest(target)
        if log:
            log("SD files ready: " + target)
        return target
    finally:
        if os.path.isfile(temp):
            os.remove(temp)


def load_manifest(source_dir):
    path = os.path.join(source_dir, MANIFEST_NAME)
    entries = []
    with open(path, encoding="ascii") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("|")
            if len(parts) != 3:
                raise ValueError("Bad manifest line: " + line)
            entries.append(SdEntry(
                hash=parts[0].strip().upper(),
                size=int(parts[1].strip()),
                relative=parts[2].strip(),
            ))
    if not entries:
        raise ValueError("Empty SD manifest.")
    return entries


def needed_bytes(entries):
    return sum(e.size for e in entries)


def copy(source_dir, destination_root, progress=None):
    """Copies every manifest entry, verifying hashes before and after.
    progress(pct:int, relative:str) is called after each file."""
    entries = load_manifest(source_dir)
    total = needed_bytes(entries)
    done = 0

    for entry in entries:
        src = os.path.join(source_dir, entry.relative)
        dst = os.path.join(destination_root, entry.relative)

        if not os.path.isfile(src):
            raise FileNotFoundError("Missing source file: " + src)
        if os.path.getsize(src) != entry.size or sha256_file(src) != entry.hash:
            raise ValueError("Source file does not match the manifest: " + entry.relative)

        os.makedirs(os.path.dirname(dst), exist_ok=True)
        import shutil
        shutil.copyfile(src, dst)

        if sha256_file(dst) != entry.hash:
            raise ValueError("Copy verification failed: " + entry.relative)

        done += entry.size
        if progress:
            pct = 100 if total == 0 else int((done * 100) / total)
            progress(pct, entry.relative)
