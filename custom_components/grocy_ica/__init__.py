"""Private household API client for Home Assistant OS."""

import logging
import re
from datetime import timedelta

from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

DOMAIN = "grocy_ica"
PLATFORMS = ["sensor", "todo", "button"]
LOGGER = logging.getLogger(__name__)


async def fetch(hass, options, body=None):
    host = options["host"].lower().replace("_", "-")
    if not re.fullmatch(r"(?:[a-z0-9]+-)?grocy-ica-beta", host):
        raise ValueError
    async with async_get_clientsession(hass).request(
        "GET" if body is None else "POST",
        f"http://{host}:8099/family/v1",
        headers={"Authorization": "Bearer " + options["token"]},
        json=body,
        timeout=10,
        allow_redirects=False,
    ) as response:
        if response.status == 401:
            raise PermissionError
        if response.status != 200:
            raise ValueError
        result = await response.json()
        if (
            not isinstance(result, dict)
            or not {"orders", "net", "month", "reviews", "items", "demo"}
            <= result.keys()
        ):
            raise ValueError
        return result


class Coordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(
            hass, LOGGER, name=DOMAIN, update_interval=timedelta(seconds=60)
        )
        self.entry = entry

    async def _async_update_data(self):
        try:
            fresh = await fetch(self.hass, self.entry.data)
        except (ClientError, ValueError, TimeoutError, PermissionError):
            raise UpdateFailed(
                "Grocy-ICA svarar inte. Kontrollera värdnamn och nyckel."
            ) from None
        if self.data is not None and self.data != fresh:
            self.hass.bus.async_fire(
                "grocy_ica_changed",
                {
                    "reviews": fresh["reviews"],
                    "orders": fresh["orders"],
                    "demo": fresh["demo"],
                },
            )
        return fresh


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = Coordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
