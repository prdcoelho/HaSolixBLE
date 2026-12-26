"""binary_sensor platform (read only, C1000 Gen 2)."""

from homeassistant.components import bluetooth
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.core import callback
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from SolixBLE import C1000G2

from .c1000g2_control import COMMANDS
from .c1000g2_data import BINARY_SENSORS
from .link import CHECK_EVERY, is_communicating


async def async_setup_entry(hass, config_entry, async_add_entities) -> None:
    """Set up the binary sensors."""
    device = config_entry.runtime_data
    if type(device) is C1000G2:
        async_add_entities(
            SolixBinarySensor(device, *item)
            for item in BINARY_SENSORS
            if item[0] not in COMMANDS
        )
        async_add_entities([BLECommunication(device)])


class SolixBinarySensor(BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, device, key, name, getter) -> None:
        self._device = device
        self._getter = getter
        self._attr_translation_key = key
        self._attr_unique_id = f"{device.address}_{key}"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )
        self._update()

    def _update(self) -> None:
        value = self._getter(self._device)
        self._attr_available = self._device.available
        self._attr_is_on = None if value is None else bool(value)

    async def async_added_to_hass(self) -> None:
        self._device.add_callback(self._changed)

    async def async_will_remove_from_hass(self) -> None:
        self._device.remove_callback(self._changed)

    def _changed(self) -> None:
        self._update()
        self.async_write_ha_state()


class BLECommunication(BinarySensorEntity):
    """On while telemetry keeps arriving. Never unavailable while loaded."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_translation_key = "ble_communication"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, device) -> None:
        self._device = device
        self._attr_unique_id = f"{device.address}_ble_communication"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )
        self._attr_is_on = is_communicating(device)

    async def async_added_to_hass(self) -> None:
        # A timer is needed: silence does not trigger any device callback
        self.async_on_remove(
            async_track_time_interval(self.hass, self._refresh, CHECK_EVERY)
        )
        self._device.add_callback(self._refresh)
        self._refresh()

    async def async_will_remove_from_hass(self) -> None:
        self._device.remove_callback(self._refresh)

    @callback
    def _refresh(self, now=None) -> None:
        self._attr_is_on = is_communicating(self._device)
        info = bluetooth.async_last_service_info(
            self.hass, self._device.address, connectable=True
        )
        self._attr_extra_state_attributes = {
            "bt_mac": self._device.address,
            "wireless_type": "ble",
            "rssi": info.rssi if info else None,
        }
        self.async_write_ha_state()
