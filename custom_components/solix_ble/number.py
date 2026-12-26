"""number platform (C1000 Gen 2)."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from SolixBLE import C1000G2

from .c1000g2_control import GETTERS
from .entity import C1000G2Control

NUMBERS = {
    "ac_output_timeout": "AC Output Timeout",
    "dc_output_timeout": "DC Output Timeout",
}


async def async_setup_entry(hass, config_entry, async_add_entities) -> None:
    device = config_entry.runtime_data
    if type(device) is C1000G2:
        async_add_entities(C1000G2Number(device, *item) for item in NUMBERS.items())


class C1000G2Number(C1000G2Control, NumberEntity):
    _attr_native_min_value = 0
    _attr_native_max_value = 86400
    _attr_native_step = 300
    _attr_native_unit_of_measurement = "s"
    _attr_device_class = NumberDeviceClass.DURATION
    _attr_mode = NumberMode.BOX

    @property
    def native_value(self) -> int | None:
        return GETTERS[self._key](self._device)

    async def async_set_native_value(self, value: float) -> None:
        await self._write(int(value))
