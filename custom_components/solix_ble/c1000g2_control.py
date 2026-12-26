"""Write commands for the C1000(X) Gen 2 (A1763).

Field numbers and types come from the MQTT command map in anker-solix-api
(0101/0102/0103, which over BLE are 4101/4102/4103). Apart from AC/DC on/off,
they have NOT been confirmed on hardware.
"""

from .c1000g2_data import SENSORS, BINARY_SENSORS

GETTERS = {item[0]: item[2] for item in SENSORS}
GETTERS.update({item[0]: item[2] for item in BINARY_SENSORS})

# key: (command, parameter, type, size in bytes)
COMMANDS = {
    "ac_output_timeout": ("4101", "a3", 3, 4),
    "ac_input_limit": ("4101", "a4", 2, 2),
    "ac_output_mode": ("4101", "a6", 1, 1),
    "fast_charge": ("4101", "a7", 1, 1),
    "dc_output_timeout": ("4102", "a3", 3, 4),
    "dc_12v_output_mode": ("4102", "a4", 1, 1),
    "display": ("4103", "a2", 1, 1),
    "display_mode": ("4103", "a3", 1, 1),
    "display_timeout": ("4103", "a4", 2, 2),
    "temperature_unit": ("4103", "a5", 1, 1),
    "device_timeout": ("4103", "a6", 2, 2),
    "port_memory": ("4103", "a8", 1, 1),
    "soc_max": ("4103", "aa", 1, 1),
    "soc_min": ("4103", "ab", 1, 1),
}

# key: {label shown in HA: raw value}
OPTIONS = {
    "ac_input_limit": {str(w): w for w in range(100, 1201, 100)},
    "ac_output_mode": {"normal": 0, "smart": 1},
    "dc_12v_output_mode": {"normal": 0, "smart": 1},
    "device_timeout": {str(m): m for m in (0, 30, 60, 120, 240, 360, 720, 1440)},
    "display_mode": {"low": 1, "medium": 2, "high": 3},
    "display_timeout": {str(s): s for s in (0, 10, 20, 30, 60, 300, 1800)},
    "soc_max": {str(p): p for p in (80, 85, 90, 95, 100)},
    "soc_min": {str(p): p for p in (1, 5, 10, 15, 20)},
    "temperature_unit": {"celsius": 0, "fahrenheit": 1},
}


def current_option(device, key):
    """Return the option matching the telemetry, or None."""
    value = GETTERS[key](device)
    for label, raw in OPTIONS[key].items():
        # enum getters already return the label, numeric ones the raw value
        if value in (label, raw):
            return label
    return None


async def write(device, key, value: int) -> None:
    """Send one setting. The state only changes when telemetry confirms it."""
    command, parameter, kind, size = COMMANDS[key]
    values = {parameter: {"type": kind, "value": value.to_bytes(size, "little")}}

    # The SOC limits command carries both values: resend the other one unchanged
    if key in ("soc_max", "soc_min"):
        other = "soc_min" if key == "soc_max" else "soc_max"
        current = GETTERS[other](device)
        if current not in OPTIONS[other].values():
            raise ConnectionError(f"Current {other} unknown, nothing was sent")
        other_parameter = COMMANDS[other][1]
        values[other_parameter] = {"type": 1, "value": current.to_bytes(1, "little")}
        values = dict(sorted(values.items()))

    await device._send_command(
        cmd=command, parameters={"a1": {"value": "21"}, **values}
    )
