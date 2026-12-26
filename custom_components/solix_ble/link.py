"""BLE link health, based on how old the last telemetry frame is."""

from datetime import datetime, timedelta

STALE_AFTER = timedelta(seconds=60)
CHECK_EVERY = timedelta(seconds=5)


def last_update(device) -> datetime | None:
    """Time of the last frame as an aware datetime (the library's is naive)."""
    value = device.last_update
    return None if value is None else value.astimezone()


def is_communicating(device) -> bool:
    value = last_update(device)
    if not device.available or value is None:
        return False
    return datetime.now().astimezone() - value < STALE_AFTER
