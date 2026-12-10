"""Fetches individual files out of the Windows build's GitHub release zip
without downloading the whole (~200+ MB) archive.

Used by firmware_installer.py (to pull the three ESP32 firmware images,
which only exist pre-built inside the Windows .exe's embedded resources)
and pico_flash.py (to pull the four Pico .uf2 files, which the release zip
already ships as plain files). Everything here reads from
soniciso1/CivSwitchFS-kaiHEN-Safe-Edition's own published release — the
same bytes that project already distributes publicly — never from a
third party's own site, and nothing here is bundled into this app's own
.dmg; it is fetched at runtime, the same pattern sd_installer.py already
uses for the kaiHEN SD files.

Implementation: zipfile only needs a file-like object with read/seek/tell
to extract one member — it does not require sequential access to the
whole archive. HTTPRangeFile below turns that into a couple of small
HTTP Range requests (one for the central directory, one or two for the
member's local header + data) regardless of how large the overall zip is.
"""

import json
import urllib.request
import zipfile

USER_AGENT = "switch2-safe-flasher-mac"
RELEASES_API = "https://api.github.com/repos/{repo}/releases/latest"
DEFAULT_REPO = "soniciso1/CivSwitchFS-kaiHEN-Safe-Edition"


MIN_FETCH = 512 * 1024  # zipfile issues many small reads; fetch generously
# and buffer so one zip member costs a handful of HTTP requests, not
# hundreds — GitHub's redirected download URL disconnects if hammered with
# a request per few KB.


class HTTPRangeFile:
    """A read-only, seekable file-like object backed by HTTP Range requests."""

    def __init__(self, url, timeout=30):
        self.url = url
        self.timeout = timeout
        self.pos = 0
        self.length = self._probe_length()
        self._buf = b""
        self._buf_start = 0

    def _probe_length(self):
        req = urllib.request.Request(
            self.url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            content_range = resp.headers.get("Content-Range")
            if content_range and "/" in content_range:
                return int(content_range.rsplit("/", 1)[1])
            # Server ignored the Range header and sent the whole thing back.
            length = resp.headers.get("Content-Length")
            if length:
                return int(length)
            return len(resp.read())

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        if whence == 0:
            self.pos = offset
        elif whence == 1:
            self.pos += offset
        elif whence == 2:
            self.pos = self.length + offset
        else:
            raise ValueError("bad whence")
        self.pos = max(0, min(self.pos, self.length))
        return self.pos

    def _buf_end(self):
        return self._buf_start + len(self._buf)

    def _fill_buffer(self, start, want):
        fetch_len = max(want, MIN_FETCH)
        end = min(start + fetch_len, self.length) - 1
        last_exc = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(
                    self.url,
                    headers={"User-Agent": USER_AGENT, "Range": "bytes={}-{}".format(start, end)},
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    self._buf = resp.read()
                self._buf_start = start
                return
            except Exception as exc:  # noqa: BLE001 - retry transient disconnects
                last_exc = exc
        raise last_exc

    def read(self, size=-1):
        if self.pos >= self.length:
            return b""
        want = (self.length - self.pos) if (size is None or size < 0) else size
        want = min(want, self.length - self.pos)

        # Serve straight from the buffer when possible.
        if not (self._buf_start <= self.pos and self.pos + want <= self._buf_end()):
            self._fill_buffer(self.pos, want)

        offset = self.pos - self._buf_start
        data = self._buf[offset:offset + want]
        self.pos += len(data)
        return data


def latest_release_zip_url(repo=DEFAULT_REPO, timeout=15):
    """Returns (tag_name, browser_download_url) of the release's .zip asset."""
    req = urllib.request.Request(
        RELEASES_API.format(repo=repo), headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    for asset in data.get("assets", []):
        name = asset.get("name", "")
        if name.lower().endswith(".zip"):
            return data.get("tag_name", "?"), asset["browser_download_url"]
    raise ValueError("Latest release of {} has no .zip asset".format(repo))


def open_remote_zip(url):
    return zipfile.ZipFile(HTTPRangeFile(url))


def read_zip_member(zf, name):
    with zf.open(name) as f:
        return f.read()
