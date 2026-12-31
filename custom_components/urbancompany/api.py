"""Small async client for the Urban Company discovery endpoint."""

from __future__ import annotations

from typing import Any

import aiohttp

from .const import API_URL
from urban_company_web.lock_parser import LockCard, parse_lock_cards


class UrbanCompanyApiError(Exception):
    """Base error for an unsuccessful Urban Company API call."""


class UrbanCompanyAuthError(UrbanCompanyApiError):
    """The supplied website session token was rejected."""


class UrbanCompanyClient:
    """Read lock cards using a user-provided website session token."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        access_token: str,
        city_key: str,
        device_id: str,
        session_id: str,
        latitude: float,
        longitude: float,
    ) -> None:
        self._session = session
        self._access_token = access_token
        self._city_key = city_key
        self._device_id = device_id
        self._session_id = session_id
        self._latitude = latitude
        self._longitude = longitude

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-brand-key": "urbanCompany",
            "x-device-id": self._device_id,
            "x-device-os": "desktop_web",
            "x-preferred-language": "english",
            "x-session-id": self._session_id,
            "x-version-code": "4.273.58",
            "x-version-name": "web_v4.273.58",
            "react-bundle-version": "1025",
        }

    def _payload(self) -> dict[str, Any]:
        return {
            "city_key": None,
            "cityKey": self._city_key,
            "countryKey": "IND",
            "discoveryPage": "homescreen",
            "locationDetails": {
                "lat": self._latitude,
                "long": self._longitude,
            },
            "homescreenAddress": {
                "ucAddress": {},
                "placeId": "",
                "formattedAddress": "",
            },
            "visibleBottomTabs": ["homescreen", "rewards", "store_homescreen"],
        }

    async def async_get_locks(self) -> list[LockCard]:
        """Fetch the homescreen and return the Native lock cards."""
        try:
            async with self._session.post(
                API_URL,
                headers=self._headers,
                json=self._payload(),
                timeout=aiohttp.ClientTimeout(total=20),
            ) as response:
                if response.status in (401, 403):
                    raise UrbanCompanyAuthError("The Urban Company session was rejected")
                if response.status != 200:
                    raise UrbanCompanyApiError(
                        f"Urban Company returned HTTP {response.status}"
                    )
                body = await response.json(content_type=None)
        except (UrbanCompanyAuthError, UrbanCompanyApiError):
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UrbanCompanyApiError("Could not read the Urban Company response") from err

        if not isinstance(body, dict) or body.get("isError") is True:
            raise UrbanCompanyApiError("Urban Company returned an error response")
        return parse_lock_cards(body)
