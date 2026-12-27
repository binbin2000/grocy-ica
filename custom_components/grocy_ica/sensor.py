from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [
            Summary(entry.runtime_data, key, title)
            for key, title in [
                ("orders", "Köp"),
                ("net", "Varuvärde"),
                ("month", "Denna månad"),
                ("reviews", "Att granska"),
                ("mode", "Läge"),
            ]
        ]
    )


class Summary(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, key, title):
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"grocy_ica_{key}"
        self._attr_name = "Grocy ICA " + title
        if key in ("net", "month"):
            self._attr_native_unit_of_measurement = "SEK"

    @property
    def native_value(self):
        data = self.coordinator.data
        if self.key == "mode":
            return "Demo" if data["demo"] else "Ordinarie"
        if self.key in ("net", "month"):
            return data[self.key] / 100
        return data[self.key]
