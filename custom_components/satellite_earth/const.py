"""Constants for the Satellite Earth integration."""
from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "satellite_earth"
PLATFORMS: list[Platform] = [Platform.CAMERA]

CONFIG_URL = (
    "https://spaceeye-satellite-configs.s3.us-east-2.amazonaws.com/1.0.1/config.json"
)

CONF_SATELLITE_ID = "satellite_id"
CONF_VIEW_ID = "view_id"
CONF_IMAGE_ID = "image_id"
CONF_IMAGE_URL = "image_url"
CONF_SATELLITE_NAME = "satellite_name"
CONF_VIEW_NAME = "view_name"
CONF_UPDATE_INTERVAL = "update_interval"
CONF_SAVE_LOCAL = "save_local"
CONF_LOCAL_FILENAME = "local_filename"

DEFAULT_NAME = "Satellite Earth"
DEFAULT_UPDATE_INTERVAL = 1200
DEFAULT_SAVE_LOCAL = True
DEFAULT_LOCAL_FILENAME = "satellite_earth.jpg"
DEFAULT_WALLPAPER_FILENAME = "satellite_earth_wallpaper.jpg"
DEFAULT_TRANSPARENT_FILENAME = "satellite_earth.png"
DEFAULT_TRANSPARENT_WALLPAPER_FILENAME = "satellite_earth_clear.png"

WALLPAPER_EARTH_FILL = 0.78
WALLPAPER_ASPECT = (16, 9)

# Asia-friendly default: Himawari-8 Full Disk 2k
DEFAULT_SATELLITE_ID = 2
DEFAULT_VIEW_ID = 9
DEFAULT_IMAGE_ID = 37
DEFAULT_IMAGE_URL = "https://imagery.spaceeye.app/himawari/full-disk/2k.jpg"
DEFAULT_SATELLITE_NAME = "Himawari-8"
DEFAULT_VIEW_NAME = "Full Disk"

ATTR_IMAGE_URL = "image_url"
ATTR_SATELLITE = "satellite"
ATTR_VIEW = "view"
ATTR_LAST_UPDATED = "last_updated"
ATTR_LOCAL_PATH = "local_path"
ATTR_CLEAR_PATH = "clear_path"
ATTR_CLEAR_API_PATH = "clear_api_path"
ATTR_API_PATHS = "api_paths"

WWW_SUBDIR = "satellite_earth"
API_EARTH_JPG = "/api/satellite_earth/earth.jpg"
API_EARTH_PNG = "/api/satellite_earth/earth.png"
API_EARTH_CLEAR = "/api/satellite_earth/earth_clear.png"
API_EARTH_WALLPAPER = "/api/satellite_earth/earth_wallpaper.jpg"
# Back-compat alias used by camera attributes / older docs.
CLEAR_API_PATH = API_EARTH_CLEAR
API_IMAGE_PATHS = {
    "jpg": API_EARTH_JPG,
    "png": API_EARTH_PNG,
    "clear": API_EARTH_CLEAR,
    "wallpaper": API_EARTH_WALLPAPER,
}
