import json
from pathlib import Path


APP_DIR = Path.home() / "PC-Locker"

CONFIG_FILE = APP_DIR / "config.json"


def _default_schedule():
    return [
        {
            "start": "00:00",
            "end": "12:00"
        },
        {
            "start": "14:00",
            "end": "17:00"
        },
        {
            "start": "20:00",
            "end": "00:00"
        }
    ]


DEFAULT_CONFIG = {
    "enabled": True,
    "password": "1987",
    "lock_extension_until": None,
    "schedules": {
        day: _default_schedule()
        for day in (
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        )
    }
}


def ensure_config():
    APP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG)


def load_config():
    return load_config_from(APP_DIR)


def load_config_from(app_dir):
    config_file = Path(app_dir) / "config.json"

    if config_file.exists():
        with open(
            config_file,
            "r",
            encoding="utf-8-sig"
        ) as file:
            config = json.load(file)
            if not isinstance(config.get("password"), str):
                config["password"] = DEFAULT_CONFIG["password"]
            return config

    return dict(DEFAULT_CONFIG)


def save_config(config):
    APP_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        CONFIG_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            config,
            file,
            ensure_ascii=False,
            indent=4
        )