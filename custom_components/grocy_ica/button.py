from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Refresh(entry.runtime_data)])


class Refresh(CoordinatorEntity, ButtonEntity):
    _attr_unique_id = "grocy_ica_refresh"
    _attr_name = "Grocy ICA Uppdatera"

    async def async_press(self):
        await self.coordinator.async_request_refresh()
