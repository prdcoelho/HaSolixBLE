"""Base class for the C1000 Gen 2 control entities."""

from bleak.exc import BleakError
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity import Entity

from .c1000g2_control import write


class C1000G2Control(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, device, key, name) -> None:
        self._device = device
        self._key = key
        self._attr_translation_key = key
        # Same split as the Wi-Fi integration: the rest stay under Controls
        if key not in ("ac_input_limit", "display", "fast_charge"):
            self._attr_entity_category = EntityCategory.CONFIG
        self._attr_unique_id = f"{device.address}_{key}"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )

    @property
    def available(self) -> bool:
        return self._device.available

    async def async_added_to_hass(self) -> None:
        self._device.add_callback(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        self._device.remove_callback(self.async_write_ha_state)

    async def _write(self, value: int) -> None:
        try:
            await write(self._device, self._key, value)
        except (ConnectionError, BleakError) as err:
            raise HomeAssistantError(f"Could not send {self._key}: {err}") from err
