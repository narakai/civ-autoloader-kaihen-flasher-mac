"""Shared HTTPS helper.

Some Python installs on macOS (notably python.org framework builds, and
PyInstaller-frozen apps built from them) don't have a usable system CA
bundle wired up for urllib's default SSL context, which surfaces as
`[SSL: CERTIFICATE_VERIFY_FAILED] unable to get local issuer certificate`
on every https:// request. The fix python.org ships for this (its
"Install Certificates.command") is exactly what this does: use certifi's
bundled CA file explicitly instead of relying on whatever the OS/Python
install resolved on its own.
"""

import ssl
import urllib.request

import certifi

USER_AGENT = "switch2-safe-flasher-mac"

_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def urlopen(request_or_url, timeout=30):
    """Like urllib.request.urlopen, but always verifies against certifi's
    CA bundle instead of whatever (possibly broken) default the running
    Python resolved on its own."""
    return urllib.request.urlopen(request_or_url, timeout=timeout, context=_CONTEXT)


def request(url, headers=None):
    merged = {"User-Agent": USER_AGENT}
    if headers:
        merged.update(headers)
    return urllib.request.Request(url, headers=merged)
