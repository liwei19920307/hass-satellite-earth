"""Camera platform for Satellite Earth."""
from __future__ import annotations

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    API_IMAGE_PATHS,
    ATTR_API_PATHS,
    ATTR_CLEAR_PATH,
    ATTR_IMAGE_URL,
    ATTR_LAST_UPDATED,
    ATTR_LOCAL_PATH,
    ATTR_SATELLITE,
    ATTR_VIEW,
    CLEAR_API_PATH,
    CONF_IMAGE_ID,
    CONF_SATELLITE_NAME,
    CONF_VIEW_NAME,
    DEFAULT_NAME,
    DOMAIN,
)
from .coordinator import SatelliteEarthCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SatelliteEarthCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SatelliteEarthCamera(coordinator, entry)])


class SatelliteEarthCamera(CoordinatorEntity[SatelliteEarthCoordinator], Camera):
    """Camera entity that serves live geostationary Earth imagery."""

    _attr_has_entity_name = False
    _attr_supported_features = CameraEntityFeature(0)

    def __init__(self, coordinator: SatelliteEarthCoordinator, entry: ConfigEntry) -> None:
        CoordinatorEntity.__init__(self, coordinator)
        Camera.__init__(self)
        self._entry = entry
        image_id = entry.data[CONF_IMAGE_ID]
        self._attr_unique_id = f"satellite_earth_camera_{image_id}"
        self._attr_name = entry.data.get(CONF_NAME, DEFAULT_NAME)
        self._attr_brand = "NOAA / JMA"
        self._attr_model = (
            f"{entry.data.get(CONF_SATELLITE_NAME)} "
            f"{entry.data.get(CONF_VIEW_NAME)}"
        ).strip()
        self._attr_frame_interval = 60.0
        self.content_type = "image/jpeg"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, str(image_id))},
            "name": self._attr_name,
            "manufacturer": "Satellite Earth",
            "model": self._attr_model,
        }

    @property
    def is_streaming(self) -> bool:
        return self.coordinator.data is not None

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        data = self.coordinator.data
        attrs: dict[str, str | None] = {
            ATTR_SATELLITE: self._entry.data.get(CONF_SATELLITE_NAME),
            ATTR_VIEW: self._entry.data.get(CONF_VIEW_NAME),
            ATTR_IMAGE_URL: self.coordinator.image_url,
        }
        if data is not None:
            attrs[ATTR_LAST_UPDATED] = data.fetched_at.isoformat()
            attrs[ATTR_LOCAL_PATH] = data.local_path
            attrs["wallpaper_path"] = data.wallpaper_path
            attrs["transparent_path"] = data.transparent_path
            attrs[ATTR_CLEAR_PATH] = data.clear_path
            attrs["clear_api_path"] = CLEAR_API_PATH
            attrs[ATTR_API_PATHS] = dict(API_IMAGE_PATHS)
            self.content_type = data.content_type
        return attrs

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        if self.coordinator.data is None:
            await self.coordinator.async_request_refresh()
        if self.coordinator.data is None:
            return None
        self.content_type = self.coordinator.data.content_type
        return self.coordinator.data.content
