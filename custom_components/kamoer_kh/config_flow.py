import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from .const import DOMAIN
from homeassistant.core import callback
from .polling import LIMITS, polling_options

class KamoerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return KamoerOptionsFlow()

    async def async_step_bluetooth(self, discovery_info):
        self.address = discovery_info.address
        await self.async_set_unique_id(self.address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": discovery_info.name}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title=f"Kamoer KH {self.address[-5:]}", data={"address": self.address})
        return self.async_show_form(step_id="confirm", data_schema=vol.Schema({}))

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            self.address = user_input["address"]
            await self.async_set_unique_id(self.address)
            self._abort_if_unique_id_configured()
            return await self.async_step_confirm()
        configured = self._async_current_ids()
        devices = {d.address: f"{d.name} ({d.address})" for d in bluetooth.async_discovered_service_info(self.hass, connectable=True) if d.name.startswith("KAMOER_KH_") and d.address not in configured}
        if not devices:
            return self.async_abort(reason="no_devices")
        return self.async_show_form(step_id="user", data_schema=vol.Schema({vol.Required("address"): vol.In(devices)}))


class KamoerOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=polling_options(user_input))
        current = polling_options(self.config_entry.options)
        schema = vol.Schema({
            vol.Required(key, default=current[key]): vol.All(vol.Coerce(int), vol.Range(min=low, max=high))
            for key, (_, low, high) in LIMITS.items()
        })
        return self.async_show_form(step_id="init", data_schema=schema)
