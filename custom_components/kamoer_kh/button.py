from homeassistant.components.button import ButtonEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .sensor import device_info

async def async_setup_entry(hass,entry,async_add_entities):
    async_add_entities([RefreshButton(entry)])

class RefreshButton(CoordinatorEntity,ButtonEntity):
    _attr_has_entity_name=True
    _attr_name='Refresh readings'
    def __init__(self,entry):
        super().__init__(entry.runtime_data)
        self._attr_unique_id=f"{entry.data['address']}_refresh"
        self._attr_device_info=device_info(entry)
    async def async_press(self):
        await self.coordinator.async_manual_refresh()
