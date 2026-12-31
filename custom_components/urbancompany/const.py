"""Constants for the Urban Company integration."""

from homeassistant.const import Platform

DOMAIN = "urbancompany"
PLATFORMS = [Platform.SENSOR]

CONF_ACCESS_TOKEN = "access_token"
CONF_CITY_KEY = "city_key"
CONF_DEVICE_ID = "device_id"
CONF_SESSION_ID = "session_id"

DEFAULT_CITY_KEY = "city_agra_v2"
API_URL = (
    "https://www.urbanclap.com/api/v2/growth/customerHomescreen/"
    "getDiscoveryScreenData"
)
