from copy import deepcopy
from pathlib import Path


# Directory remains available for logs and service marker files.
APP_DIR = Path.home() / "PC-Locker"
CONFIG_FILE = APP_DIR / "config.json"  # Legacy path; config is no longer read or written here.


def _weekday_schedule():
    """Locked periods for Sunday through Thursday."""
    return [
        {"start": "00:00", "end": "12:00"},
        {"start": "14:00", "end": "16:00"},
        {"start": "20:00", "end": "21:00"},
        {"start": "22:00", "end": "00:00"},
    ]


def _friday_schedule():
    """Friday is locked until 10:00, then open."""
    return [
        {"start": "00:00", "end": "10:00"},
    ]


def _saturday_schedule():
    """Saturday is open until 22:00, then locked until midnight."""
    return [
        {"start": "22:00", "end": "00:00"},
    ]


DEFAULT_CONFIG = {
    "enabled": True,
    "password": "8520",
    "lock_extension_until": None,
    "schedules": {
        **{
            day: _weekday_schedule()
            for day in (
                "sunday",
                "monday",
                "tuesday",
                "wednesday",
                "thursday",
            )
        },
        "friday": _friday_schedule(),
        "saturday": _saturday_schedule(),
    },
}

_runtime_config = deepcopy(DEFAULT_CONFIG)


def ensure_config():
    """Configuration lives in this Python module; no JSON file is needed."""
    return None


def load_config():
    return deepcopy(_runtime_config)


def load_config_from(app_dir):
    """Compatibility wrapper for the service; ignore external config files."""
    return load_config()


def save_config(config):
    """Keep UI changes in memory until this process exits."""
    global _runtime_config
    _runtime_config = deepcopy(config)
