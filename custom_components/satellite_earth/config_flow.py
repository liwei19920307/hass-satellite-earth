"""Config flow for Satellite Earth."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .api import (
    SatelliteEarthConfigError,
    async_fetch_config,
    find_image,
    list_images,
    list_satellites,
    list_views,
)
from .const import (
    CONF_IMAGE_ID,
    CONF_IMAGE_URL,
    CONF_LOCAL_FILENAME,
    CONF_SATELLITE_ID,
    CONF_SATELLITE_NAME,
    CONF_SAVE_LOCAL,
    CONF_UPDATE_INTERVAL,
    CONF_VIEW_ID,
    CONF_VIEW_NAME,
    DEFAULT_IMAGE_ID,
    DEFAULT_IMAGE_URL,
    DEFAULT_LOCAL_FILENAME,
    DEFAULT_NAME,
    DEFAULT_SATELLITE_ID,
    DEFAULT_SATELLITE_NAME,
    DEFAULT_SAVE_LOCAL,
    DEFAULT_UPDATE_INTERVAL,
    DEFAULT_VIEW_ID,
    DEFAULT_VIEW_NAME,
    DOMAIN,
)


class SatelliteEarthConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle Satellite Earth config flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._config: dict[str, Any] | None = None
        self._satellite_id: int | None = None
        self._view_id: int | None = None

    async def _ensure_config(self) -> dict[str, Any]:
        if self._config is None:
            self._config = await async_fetch_config(self.hass)
        return self._config

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}

        # Always have a catalog available (network or embedded fallback).
        try:
            config = await self._ensure_config()
            satellites = list_satellites(config)
        except Exception:  # noqa: BLE001
            return await self.async_step_fallback()

        if not satellites:
            return await self.async_step_fallback()

        if user_input is not None:
            self._satellite_id = int(user_input[CONF_SATELLITE_ID])
            return await self.async_step_view()

        options = [
            selector.SelectOptionDict(value=str(sid), label=name)
            for sid, name in satellites
        ]
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SATELLITE_ID, default=str(DEFAULT_SATELLITE_ID)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, mode="dropdown")
                ),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_view(self, user_input: dict[str, Any] | None = None):
        assert self._satellite_id is not None
        errors: dict[str, str] = {}
        config = await self._ensure_config()
        views = list_views(config, self._satellite_id)

        if user_input is not None:
            self._view_id = int(user_input[CONF_VIEW_ID])
            return await self.async_step_image()

        if not views:
            errors["base"] = "no_views"
            return self.async_show_form(
                step_id="view", data_schema=vol.Schema({}), errors=errors
            )

        default_view = (
            str(DEFAULT_VIEW_ID)
            if any(vid == DEFAULT_VIEW_ID for vid, _ in views)
            else str(views[0][0])
        )
        options = [
            selector.SelectOptionDict(value=str(vid), label=name) for vid, name in views
        ]
        schema = vol.Schema(
            {
                vol.Required(CONF_VIEW_ID, default=default_view): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, mode="dropdown")
                ),
            }
        )
        return self.async_show_form(step_id="view", data_schema=schema, errors=errors)

    async def async_step_image(self, user_input: dict[str, Any] | None = None):
        assert self._view_id is not None
        config = await self._ensure_config()
        images = list_images(config, self._view_id)

        if user_input is not None:
            image_id = int(user_input[CONF_IMAGE_ID])
            matched = find_image(config, image_id)
            if matched is None:
                return self.async_abort(reason="image_not_found")

            satellite, view, image = matched
            await self.async_set_unique_id(f"image_{image_id}")
            self._abort_if_unique_id_configured()

            name = user_input.get(CONF_NAME) or f"{satellite['name']} {view['name']}"
            return self.async_create_entry(
                title=name,
                data={
                    CONF_NAME: name,
                    CONF_SATELLITE_ID: satellite["id"],
                    CONF_VIEW_ID: view["id"],
                    CONF_IMAGE_ID: image["id"],
                    CONF_IMAGE_URL: image["url"],
                    CONF_SATELLITE_NAME: satellite["name"],
                    CONF_VIEW_NAME: view["name"],
                    CONF_UPDATE_INTERVAL: int(
                        user_input.get(
                            CONF_UPDATE_INTERVAL,
                            image.get("updateInterval", DEFAULT_UPDATE_INTERVAL),
                        )
                    ),
                    CONF_SAVE_LOCAL: bool(
                        user_input.get(CONF_SAVE_LOCAL, DEFAULT_SAVE_LOCAL)
                    ),
                    CONF_LOCAL_FILENAME: user_input.get(
                        CONF_LOCAL_FILENAME, DEFAULT_LOCAL_FILENAME
                    ),
                },
            )

        if not images:
            return self.async_abort(reason="no_images")

        default_image = (
            str(DEFAULT_IMAGE_ID)
            if any(iid == DEFAULT_IMAGE_ID for iid, _ in images)
            else str(images[0][0])
        )
        options = [
            selector.SelectOptionDict(value=str(iid), label=label)
            for iid, label in images
        ]
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_IMAGE_ID, default=default_image
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(options=options, mode="dropdown")
                ),
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Optional(
                    CONF_UPDATE_INTERVAL, default=DEFAULT_UPDATE_INTERVAL
                ): vol.All(vol.Coerce(int), vol.Range(min=60, max=86400)),
                vol.Optional(CONF_SAVE_LOCAL, default=DEFAULT_SAVE_LOCAL): bool,
                vol.Optional(
                    CONF_LOCAL_FILENAME, default=DEFAULT_LOCAL_FILENAME
                ): str,
            }
        )
        return self.async_show_form(step_id="image", data_schema=schema)

    async def async_step_fallback(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            await self.async_set_unique_id(f"image_{DEFAULT_IMAGE_ID}")
            self._abort_if_unique_id_configured()
            name = user_input.get(CONF_NAME) or DEFAULT_NAME
            return self.async_create_entry(
                title=name,
                data={
                    CONF_NAME: name,
                    CONF_SATELLITE_ID: DEFAULT_SATELLITE_ID,
                    CONF_VIEW_ID: DEFAULT_VIEW_ID,
                    CONF_IMAGE_ID: DEFAULT_IMAGE_ID,
                    CONF_IMAGE_URL: DEFAULT_IMAGE_URL,
                    CONF_SATELLITE_NAME: DEFAULT_SATELLITE_NAME,
                    CONF_VIEW_NAME: DEFAULT_VIEW_NAME,
                    CONF_UPDATE_INTERVAL: int(
                        user_input.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)
                    ),
                    CONF_SAVE_LOCAL: bool(
                        user_input.get(CONF_SAVE_LOCAL, DEFAULT_SAVE_LOCAL)
                    ),
                    CONF_LOCAL_FILENAME: user_input.get(
                        CONF_LOCAL_FILENAME, DEFAULT_LOCAL_FILENAME
                    ),
                },
            )

        schema = vol.Schema(
            {
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Optional(
                    CONF_UPDATE_INTERVAL, default=DEFAULT_UPDATE_INTERVAL
                ): vol.All(vol.Coerce(int), vol.Range(min=60, max=86400)),
                vol.Optional(CONF_SAVE_LOCAL, default=DEFAULT_SAVE_LOCAL): bool,
            }
        )
        return self.async_show_form(
            step_id="fallback",
            data_schema=schema,
            description_placeholders={"url": DEFAULT_IMAGE_URL},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> SatelliteEarthOptionsFlow:
        return SatelliteEarthOptionsFlow()


class SatelliteEarthOptionsFlow(config_entries.OptionsFlow):
    """Handle Satellite Earth options."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data = self.config_entry.data
        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_UPDATE_INTERVAL,
                    default=options.get(
                        CONF_UPDATE_INTERVAL,
                        data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=60, max=86400)),
                vol.Optional(
                    CONF_SAVE_LOCAL,
                    default=options.get(
                        CONF_SAVE_LOCAL, data.get(CONF_SAVE_LOCAL, DEFAULT_SAVE_LOCAL)
                    ),
                ): bool,
                vol.Optional(
                    CONF_LOCAL_FILENAME,
                    default=options.get(
                        CONF_LOCAL_FILENAME,
                        data.get(CONF_LOCAL_FILENAME, DEFAULT_LOCAL_FILENAME),
                    ),
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
