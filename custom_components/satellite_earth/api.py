"""Satellite catalog helpers."""
from __future__ import annotations

import json
import logging
from typing import Any

from homeassistant.core import HomeAssistant

from .const import CONFIG_URL, DEFAULT_IMAGE_URL
from .download import DownloadError, download_image

_LOGGER = logging.getLogger(__name__)


class SatelliteEarthConfigError(Exception):
    """Raised when the satellite config cannot be loaded."""


# Minimal offline catalog so config flow never depends on a live network call.
FALLBACK_CONFIG: dict[str, Any] = {
    "satellites": [
        {
            "id": 2,
            "name": "Himawari-8",
            "views": [
                {
                    "id": 9,
                    "name": "Full Disk",
                    "imageSources": [
                        {
                            "id": 36,
                            "url": "https://imagery.spaceeye.app/himawari/full-disk/thumbnail.jpg",
                            "estimatedSize": "15K",
                            "updateInterval": 1200,
                            "dimensions": [270, 270],
                            "isThumbnail": True,
                        },
                        {
                            "id": 37,
                            "url": DEFAULT_IMAGE_URL,
                            "estimatedSize": "350K",
                            "updateInterval": 1200,
                            "dimensions": [1440, 1440],
                        },
                        {
                            "id": 38,
                            "url": "https://imagery.spaceeye.app/himawari/full-disk/5k.jpg",
                            "estimatedSize": "1.1M",
                            "updateInterval": 1200,
                            "dimensions": [2880, 2880],
                        },
                        {
                            "id": 39,
                            "url": "https://imagery.spaceeye.app/himawari/full-disk/8k.jpg",
                            "estimatedSize": "2.2M",
                            "updateInterval": 1200,
                            "dimensions": [4320, 4320],
                        },
                    ],
                }
            ],
        },
        {
            "id": 0,
            "name": "GOES-East",
            "views": [
                {
                    "id": 0,
                    "name": "Full Disk",
                    "imageSources": [
                        {
                            "id": 0,
                            "url": "https://imagery.spaceeye.app/goes-16/full-disk/thumbnail.jpg",
                            "estimatedSize": "20K",
                            "updateInterval": 1200,
                            "dimensions": [270, 270],
                            "isThumbnail": True,
                        },
                        {
                            "id": 1,
                            "url": "https://imagery.spaceeye.app/goes-16/full-disk/2k.jpg",
                            "estimatedSize": "400K",
                            "updateInterval": 1200,
                            "dimensions": [1440, 1440],
                        },
                        {
                            "id": 2,
                            "url": "https://imagery.spaceeye.app/goes-16/full-disk/5k.jpg",
                            "estimatedSize": "1.3M",
                            "updateInterval": 1200,
                            "dimensions": [2880, 2880],
                        },
                    ],
                }
            ],
        },
        {
            "id": 1,
            "name": "GOES-West",
            "views": [
                {
                    "id": 5,
                    "name": "Full Disk",
                    "imageSources": [
                        {
                            "id": 20,
                            "url": "https://imagery.spaceeye.app/goes-17/full-disk/thumbnail.jpg",
                            "estimatedSize": "19K",
                            "updateInterval": 1200,
                            "dimensions": [270, 270],
                            "isThumbnail": True,
                        },
                        {
                            "id": 21,
                            "url": "https://imagery.spaceeye.app/goes-17/full-disk/2k.jpg",
                            "estimatedSize": "360K",
                            "updateInterval": 1200,
                            "dimensions": [1440, 1440],
                        },
                        {
                            "id": 22,
                            "url": "https://imagery.spaceeye.app/goes-17/full-disk/5k.jpg",
                            "estimatedSize": "1.2M",
                            "updateInterval": 1200,
                            "dimensions": [2880, 2880],
                        },
                    ],
                }
            ],
        },
    ]
}


def _fetch_config_sync() -> dict[str, Any]:
    raw, _ctype = download_image(CONFIG_URL, timeout=20)
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or "satellites" not in data:
        raise SatelliteEarthConfigError("Invalid satellite config payload")
    return data


async def async_fetch_config(hass: HomeAssistant) -> dict[str, Any]:
    """Download satellite config via curl worker; fall back to embedded catalog."""
    try:
        return await hass.async_add_executor_job(_fetch_config_sync)
    except (DownloadError, SatelliteEarthConfigError, json.JSONDecodeError, OSError) as err:
        _LOGGER.warning("Using embedded satellite catalog (%s)", err)
        return FALLBACK_CONFIG


def find_image(
    config: dict[str, Any], image_id: int
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]] | None:
    for satellite in config.get("satellites", []):
        for view in satellite.get("views", []):
            for image in view.get("imageSources", []):
                if image.get("id") == image_id:
                    return satellite, view, image
    return None


def list_satellites(config: dict[str, Any]) -> list[tuple[int, str]]:
    return [(s["id"], s["name"]) for s in config.get("satellites", [])]


def list_views(config: dict[str, Any], satellite_id: int) -> list[tuple[int, str]]:
    for satellite in config.get("satellites", []):
        if satellite.get("id") == satellite_id:
            return [(v["id"], v["name"]) for v in satellite.get("views", [])]
    return []


def list_images(
    config: dict[str, Any], view_id: int, *, include_thumbnails: bool = False
) -> list[tuple[int, str]]:
    options: list[tuple[int, str]] = []
    for satellite in config.get("satellites", []):
        for view in satellite.get("views", []):
            if view.get("id") != view_id:
                continue
            for image in view.get("imageSources", []):
                if image.get("isThumbnail") and not include_thumbnails:
                    continue
                dims = image.get("dimensions") or []
                size = image.get("estimatedSize") or "?"
                if len(dims) >= 2:
                    label = f"{dims[0]}x{dims[1]} (~{size})"
                else:
                    label = f"id={image.get('id')} (~{size})"
                options.append((image["id"], label))
            return options
    return options
