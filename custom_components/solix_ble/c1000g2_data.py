"""Extra read-only decoding of C1000(X) Gen 2 (A1763) telemetry.

Offsets come from the A1763 MQTT map in thomluther/anker-solix-api, shifted by
one because the BLE value keeps the leading type byte. Nothing here writes to
the device.
"""

from datetime import timedelta

# Base unit only, expansion batteries are not accounted for
CAPACITY_WH = 1024


def read(device, key, begin, end):
    """Return the little-endian unsigned int at key[begin:end], or None."""
    data = device._data  # library has no public accessor for these fields
    if data is None or key not in data:
        return None
    raw = data[key].value_legacy
    if len(raw) < end:
        return None
    return int.from_bytes(raw[begin:end], "little")


def field(key, begin, size=1):
    return lambda device: read(device, key, begin, begin + size)


def choice(key, begin, names):
    return lambda device: names.get(read(device, key, begin, begin + 1))


def remaining_time(device):
    """Same format as the Wi-Fi integration, e.g. '45 days, 12:18:00'."""
    value = read(device, "a6", 7, 9)  # tenths of an hour
    return None if value is None else timedelta(minutes=value * 6)


def battery_energy(device):
    soc = read(device, "a5", 3, 4)
    return None if soc is None else round(CAPACITY_WH * soc / 100)


def firmware_version(device):
    data = device._data
    if data is None or "f9" not in data:
        return None
    raw = data["f9"].value_legacy[1:5]
    return ".".join(str(b) for b in reversed(raw)) if len(raw) == 4 else None


MODES = {0: "normal", 1: "smart"}

# key, name, getter, unit, device_class, state_class, options
SENSORS = [
    ("remaining_time", "Remaining Time", remaining_time, None, None, None, None),
    ("main_battery_soc", "Main Battery SOC", field("a6", 9), "%", "battery", "measurement", None),
    ("battery_capacity", "Battery Capacity", lambda d: CAPACITY_WH, "Wh", "energy_storage", None, None),
    ("battery_energy", "Battery Energy", battery_energy, "Wh", "energy_storage", "measurement", None),
    ("ac_input_limit", "AC Input Limit", field("a4", 5, 2), "W", "power", None, None),
    ("ac_output_timeout", "AC Output Timeout", field("a4", 1, 4), "s", "duration", None, None),
    ("dc_output_timeout", "DC Output Timeout", field("a4", 9, 4), "s", "duration", None, None),
    ("device_timeout", "Device Timeout", field("a4", 14, 2), "min", "duration", None, None),
    ("display_timeout", "Display Timeout", field("a4", 16, 2), "s", "duration", None, None),
    ("ac_output_mode", "AC Output Mode", choice("a4", 8, MODES), None, "enum", None, list(MODES.values())),
    ("dc_12v_output_mode", "DC 12V Output Mode", choice("a4", 13, MODES), None, "enum", None, list(MODES.values())),
    ("display_mode", "Display Mode", choice("a4", 18, {1: "low", 2: "medium", 3: "high"}), None, "enum", None, ["low", "medium", "high"]),
    ("temperature_unit", "Temperature Unit", choice("a4", 20, {0: "celsius", 1: "fahrenheit"}), None, "enum", None, ["celsius", "fahrenheit"]),
    ("soc_max", "SOC Max", field("d9", 4), "%", None, None, None),
    ("soc_min", "SOC Min", field("d9", 5), "%", None, None, None),
    ("firmware_version", "Firmware Version", firmware_version, None, None, None, None),
]

# key, name, getter
BINARY_SENSORS = [
    ("fast_charge", "Fast Charge", field("a4", 21)),
    ("display", "Display", field("a4", 22)),
    ("port_memory", "Port Memory", field("a4", 23)),
    ("ac_input_plug", "AC Input Plug", field("a7", 4)),
]

USB_PORTS = {"usb_c1_power": "aa", "usb_c2_power": "ab", "usb_c3_power": "ac", "usb_a1_power": "ae"}
PORT_STATUS = {0: "not_connected", 1: "output", 2: "input"}


def attributes(device, attribute):
    """Extra attributes for the sensors that already exist."""
    if attribute in USB_PORTS:
        status = read(device, USB_PORTS[attribute], 1, 2)
        return {"port_status": PORT_STATUS.get(status, "unidentified")}
    if attribute == "ac_power_out":
        return {"ac_frequency": read(device, "a4", 7, 8)}
    if attribute == "ac_power_in":
        return {"ac_input_plug_status": read(device, "a7", 4, 5)}
    if attribute == "battery_percentage":
        return {
            "state_of_health": read(device, "a5", 4, 5),
            "serialnumber": device.serial_number if device._data else None,
        }
    return None
