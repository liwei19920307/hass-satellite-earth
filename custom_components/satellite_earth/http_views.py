"""HTTP views that serve Satellite Earth images with no-cache headers."""
from __future__ import annotations

from pathlib import Path

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import (
    DEFAULT_LOCAL_FILENAME,
    DEFAULT_TRANSPARENT_FILENAME,
    DEFAULT_TRANSPARENT_WALLPAPER_FILENAME,
    DEFAULT_WALLPAPER_FILENAME,
    DOMAIN,
    WWW_SUBDIR,
)

# Public API name -> (disk filename resolver key, content-type)
# Disk names for jpg can follow the configured local_filename.
_API_FILES: dict[str, tuple[str, str]] = {
    "earth.jpg": ("local", "image/jpeg"),
    "earth.png": (DEFAULT_TRANSPARENT_FILENAME, "image/png"),
    "earth_clear.png": (DEFAULT_TRANSPARENT_WALLPAPER_FILENAME, "image/png"),
    "earth_wallpaper.jpg": (DEFAULT_WALLPAPER_FILENAME, "image/jpeg"),
}

_NO_CACHE = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}


def _resolve_disk_name(hass: HomeAssistant, key: str) -> str:
    """Map API key to on-disk filename under www/satellite_earth/."""
    if key != "local":
        return key
    domain_data = hass.data.get(DOMAIN, {})
    for value in domain_data.values():
        if hasattr(value, "local_filename"):
            return value.local_filename
    return DEFAULT_LOCAL_FILENAME


def _image_path(hass: HomeAssistant, api_name: str) -> Path | None:
    spec = _API_FILES.get(api_name)
    if spec is None:
        return None
    disk_key, _ = spec
    return Path(hass.config.path("www")) / WWW_SUBDIR / _resolve_disk_name(hass, disk_key)


class SatelliteEarthImageView(HomeAssistantView):
    """Serve exported Satellite Earth images without browser cache."""

    url = "/api/satellite_earth/{filename}"
    name = "api:satellite_earth:image"
    # Match /local behavior so CSS background-image can load it.
    requires_auth = False

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass

    async def get(self, request: web.Request, filename: str) -> web.StreamResponse:
        if filename not in _API_FILES:
            return web.Response(status=404, text="Unknown Satellite Earth image")

        path = _image_path(self.hass, filename)
        assert path is not None
        if not path.is_file():
            return web.Response(status=404, text=f"Satellite Earth image not found: {filename}")

        _, content_type = _API_FILES[filename]
        stat = await self.hass.async_add_executor_job(path.stat)
        etag = f'"{stat.st_mtime_ns}-{stat.st_size}"'
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=304, headers={**_NO_CACHE, "ETag": etag})

        data = await self.hass.async_add_executor_job(path.read_bytes)
        return web.Response(
            body=data,
            content_type=content_type,
            headers={**_NO_CACHE, "ETag": etag},
        )

    async def head(self, request: web.Request, filename: str) -> web.StreamResponse:
        if filename not in _API_FILES:
            return web.Response(status=404)

        path = _image_path(self.hass, filename)
        assert path is not None
        if not path.is_file():
            return web.Response(status=404)

        _, content_type = _API_FILES[filename]
        stat = await self.hass.async_add_executor_job(path.stat)
        etag = f'"{stat.st_mtime_ns}-{stat.st_size}"'
        return web.Response(
            status=200,
            content_type=content_type,
            headers={
                **_NO_CACHE,
                "ETag": etag,
                "Content-Length": str(stat.st_size),
            },
        )


async def async_setup_http(hass: HomeAssistant) -> None:
    """Register HTTP endpoints once."""
    if hass.data.get(DOMAIN, {}).get("http_registered"):
        return
    hass.http.register_view(SatelliteEarthImageView(hass))
    hass.data.setdefault(DOMAIN, {})["http_registered"] = True
