"""select platform (C1000 Gen 2)."""

from homeassistant.components.select import SelectEntity
from SolixBLE import C1000G2

from .c1000g2_control import OPTIONS, current_option
from .entity import C1000G2Control

SELECTS = {
    "ac_input_limit": ("AC Input Limit", "W"),
    "ac_output_mode": ("AC Output Mode", None),
    "dc_12v_output_mode": ("DC 12V Output Mode", None),
    "device_timeout": ("Device Timeout", "min"),
    "display_mode": ("Display Mode", None),
    "display_timeout": ("Display Timeout", "s"),
    "soc_max": ("SOC Max", "%"),
    "soc_min": ("SOC Min", "%"),
    "temperature_unit": ("Temperature Unit", None),
}


async def async_setup_entry(hass, config_entry, async_add_entities) -> None:
    device = config_entry.runtime_data
    if type(device) is C1000G2:
        async_add_entities(C1000G2Select(device, key) for key in SELECTS)


class C1000G2Select(C1000G2Control, SelectEntity):
    def __init__(self, device, key) -> None:
        name, unit = SELECTS[key]
        super().__init__(device, key, name)
        self._attr_options = list(OPTIONS[key])
        if unit:
            self._attr_extra_state_attributes = {"unit_of_measurement": unit}

    @property
    def current_option(self) -> str | None:
        return current_option(self._device, self._key)

    async def async_select_option(self, option: str) -> None:
        await self._write(OPTIONS[self._key][option])
