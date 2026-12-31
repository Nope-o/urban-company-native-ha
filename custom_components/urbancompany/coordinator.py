"""Coordinator for Urban Company lock discovery data."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UrbanCompanyApiError, UrbanCompanyAuthError, UrbanCompanyClient
from .const import CONF_ACCESS_TOKEN, CONF_CITY_KEY, CONF_DEVICE_ID, CONF_SESSION_ID, DOMAIN
from urban_company_web.lock_parser import LockCard

_LOGGER = logging.getLogger(__package__)


class UrbanCompanyCoordinator(DataUpdateCoordinator[dict[str, LockCard]]):
    """Poll the website discovery endpoint for lock card data."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        access_token = entry.options.get(CONF_ACCESS_TOKEN, entry.data[CONF_ACCESS_TOKEN])
        city_key = entry.options.get(CONF_CITY_KEY, entry.data[CONF_CITY_KEY])
        self._client = UrbanCompanyClient(
            async_get_clientsession(hass),
            access_token,
            city_key,
            entry.data[CONF_DEVICE_ID],
            entry.data[CONF_SESSION_ID],
            hass.config.latitude,
            hass.config.longitude,
        )
        super().__init__(
            hass,
            logger=_LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=5),
        )

    async def _async_update_data(self) -> dict[str, LockCard]:
        """Fetch and index lock cards by appliance ID."""
        try:
            locks = await self._client.async_get_locks()
        except UrbanCompanyAuthError as err:
            raise UpdateFailed("Urban Company session expired or was rejected") from err
        except UrbanCompanyApiError as err:
            raise UpdateFailed(f"Could not update Urban Company lock data: {err}") from err
        return {lock.appliance_id: lock for lock in locks}
