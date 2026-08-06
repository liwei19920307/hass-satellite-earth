"""Satellite Earth custom component."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.importlib import async_import_module

from .const import DOMAIN, PLATFORMS
from .coordinator import SatelliteEarthCoordinator
from .http_views import async_setup_http

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up shared HTTP endpoints."""
    await async_setup_http(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    await async_setup_http(hass)

    for platform in PLATFORMS:
        await async_import_module(hass, f"custom_components.{DOMAIN}.{platform.value}")

    coordinator = SatelliteEarthCoordinator(hass, entry)
    await coordinator.async_refresh()
    if coordinator.last_update_success is False:
        _LOGGER.warning(
            "Satellite Earth initial download failed for %s; will retry on schedule",
            entry.data.get("image_url"),
        )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    coordinator: SatelliteEarthCoordinator = hass.data[DOMAIN][entry.entry_id]
    coordinator.reload_interval()
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unloaded
