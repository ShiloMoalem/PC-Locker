import json
from pathlib import Path


APP_DIR = Path.home() / "PC-Locker"

CONFIG_FILE = APP_DIR / "config.json"


DEFAULT_CONFIG = {
    "enabled": False,
    "password": "ShiloMoalem",
    "schedules": {
        "monday": [
            {
                "start": "14:30",
                "end": "17:00"
            },
            {
                "start": "20:30",
                "end": "12:00"
            }
        ],
        "tuesday": [
            {
                "start": "20:30",
                "end": "12:00"
            }
        ],
        "wednesday": [
            {
                "start": "14:30",
                "end": "17:00"
            },
            {
                "start": "20:30",
                "end": "12:00"
            }
        ],
        "thursday": [
            {
                "start": "20:30",
                "end": "12:00"
            }
        ],
        "friday": [
            {
                "start": "20:30",
                "end": "12:00"
            }
        ],
        "saturday": [
            {
                "start": "20:30",
                "end": "12:00"
            }
        ],
        "sunday": [
            {
                "start": "20:30",
                "end": "12:00"
            }
        ]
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
            return json.load(file)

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