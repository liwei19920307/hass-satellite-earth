"""Data update coordinator for Satellite Earth imagery."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_IMAGE_URL,
    CONF_LOCAL_FILENAME,
    CONF_SAVE_LOCAL,
    CONF_UPDATE_INTERVAL,
    DEFAULT_LOCAL_FILENAME,
    DEFAULT_SAVE_LOCAL,
    DEFAULT_TRANSPARENT_FILENAME,
    DEFAULT_TRANSPARENT_WALLPAPER_FILENAME,
    DEFAULT_UPDATE_INTERVAL,
    DEFAULT_WALLPAPER_FILENAME,
    DOMAIN,
    WWW_SUBDIR,
)
from .download import DownloadError, download_image
from .image_util import (
    make_transparent_png,
    make_wallpaper_jpeg,
    make_wallpaper_png,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class SatelliteEarthImage:
    """Cached satellite still image."""

    content: bytes
    content_type: str
    url: str
    fetched_at: datetime
    local_path: str | None = None
    wallpaper_path: str | None = None
    transparent_path: str | None = None
    clear_path: str | None = None


class SatelliteEarthCoordinator(DataUpdateCoordinator[SatelliteEarthImage]):
    """Periodically download satellite stills."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        interval = entry.options.get(
            CONF_UPDATE_INTERVAL,
            entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
        )
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=max(60, int(interval))),
        )

    @property
    def image_url(self) -> str:
        return self.entry.data[CONF_IMAGE_URL]

    @property
    def save_local(self) -> bool:
        return bool(
            self.entry.options.get(
                CONF_SAVE_LOCAL,
                self.entry.data.get(CONF_SAVE_LOCAL, DEFAULT_SAVE_LOCAL),
            )
        )

    @property
    def local_filename(self) -> str:
        name = self.entry.options.get(
            CONF_LOCAL_FILENAME,
            self.entry.data.get(CONF_LOCAL_FILENAME, DEFAULT_LOCAL_FILENAME),
        )
        return Path(str(name)).name or DEFAULT_LOCAL_FILENAME

    def local_www_path(self) -> Path:
        return Path(self.hass.config.path("www")) / WWW_SUBDIR / self.local_filename

    async def _async_update_data(self) -> SatelliteEarthImage:
        url = self.image_url
        try:
            content, content_type = await self.hass.async_add_executor_job(
                download_image, url
            )
        except DownloadError as err:
            raise UpdateFailed(f"Failed to download {url}: {err}") from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Failed to download {url}: {err}") from err

        if not content:
            raise UpdateFailed(f"Empty image from {url}")

        local_path = wallpaper_path = transparent_path = clear_path = None
        if self.save_local:
            (
                local_path,
                wallpaper_path,
                transparent_path,
                clear_path,
            ) = await self.hass.async_add_executor_job(self._write_local_files, content)

        return SatelliteEarthImage(
            content=content,
            content_type=content_type.split(";")[0].strip() or "image/jpeg",
            url=url,
            fetched_at=dt_util.utcnow(),
            local_path=local_path,
            wallpaper_path=wallpaper_path,
            transparent_path=transparent_path,
            clear_path=clear_path,
        )

    def _write_bytes(self, path: Path, data: bytes) -> str:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(path)
        return f"/local/{WWW_SUBDIR}/{path.name}"

    def _write_local_files(
        self, content: bytes
    ) -> tuple[str, str, str, str]:
        root = Path(self.hass.config.path("www")) / WWW_SUBDIR
        local = self._write_bytes(root / self.local_filename, content)
        wallpaper = self._write_bytes(
            root / DEFAULT_WALLPAPER_FILENAME, make_wallpaper_jpeg(content)
        )
        transparent = self._write_bytes(
            root / DEFAULT_TRANSPARENT_FILENAME, make_transparent_png(content)
        )
        clear = self._write_bytes(
            root / DEFAULT_TRANSPARENT_WALLPAPER_FILENAME, make_wallpaper_png(content)
        )
        return local, wallpaper, transparent, clear

    def reload_interval(self) -> None:
        interval = self.entry.options.get(
            CONF_UPDATE_INTERVAL,
            self.entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
        )
        self.update_interval = timedelta(seconds=max(60, int(interval)))
