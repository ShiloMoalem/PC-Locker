from datetime import datetime

from core.config_manager import APP_DIR, CONFIG_FILE


HEARTBEAT_FILE = APP_DIR / "heartbeat.txt"
LOCKED_FILE = APP_DIR / "locked.txt"
UNLOCKED_FILE = APP_DIR / "unlocked.txt"


def _now_text():
    return datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def _write(marker):
    try:
        with open(
            marker,
            "w",
            encoding="utf-8"
        ) as file:
            file.write(_now_text())

    except Exception:
        pass


def _remove(marker):
    try:
        marker.unlink(
            missing_ok=True
        )
    except Exception:
        pass


def get_config_path():
    return CONFIG_FILE


def touch_heartbeat():
    _write(HEARTBEAT_FILE)


def set_locked_marker():
    _write(LOCKED_FILE)
    _remove(UNLOCKED_FILE)


def set_unlocked_marker():
    _write(UNLOCKED_FILE)
    _remove(LOCKED_FILE)


def clear_markers():
    _remove(LOCKED_FILE)
    _remove(UNLOCKED_FILE)