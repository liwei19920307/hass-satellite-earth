"""Download helpers — prefer curl (reliable on some HA hosts)."""
from __future__ import annotations

import logging
import shutil
import subprocess

_LOGGER = logging.getLogger(__name__)

USER_AGENT = "HomeAssistant-SatelliteEarth/1.2 (+https://www.home-assistant.io)"
DEFAULT_TIMEOUT = 30


class DownloadError(Exception):
    """Raised when an image cannot be downloaded."""


def download_image(url: str, timeout: int = DEFAULT_TIMEOUT) -> tuple[bytes, str]:
    """Download image bytes (blocking). Prefer curl, then urllib."""
    curl = shutil.which("curl")
    if curl:
        proc = subprocess.run(
            [
                curl,
                "-fsSL",
                "--max-time",
                str(timeout),
                "-A",
                USER_AGENT,
                "--compressed",
                url,
            ],
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout, "image/jpeg"
        err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
        _LOGGER.debug("curl failed for %s: %s", url, err or proc.returncode)

    import urllib.error
    import urllib.request

    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = resp.read()
            if not content:
                raise DownloadError("Empty response body")
            ctype = resp.headers.get("Content-Type", "image/jpeg")
            return content, ctype.split(";")[0].strip() or "image/jpeg"
    except urllib.error.HTTPError as err:
        raise DownloadError(f"HTTP {err.code}") from err
    except Exception as err:  # noqa: BLE001
        raise DownloadError(str(err) or err.__class__.__name__) from err
