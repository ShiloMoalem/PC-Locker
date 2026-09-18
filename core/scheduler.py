from datetime import datetime

from core.config_manager import load_config


DAY_NAMES = {
    0: "monday",
    1: "tuesday",
    2: "wednesday",
    3: "thursday",
    4: "friday",
    5: "saturday",
    6: "sunday",
}


def is_lock_time(config=None):
    if config is None:
        config = load_config()

    if not config.get("enabled", False):
        return False

    now = datetime.now()
    day_name = DAY_NAMES[now.weekday()]
    current_time = now.time()

    schedules = config.get("schedules", {})
    day_schedules = schedules.get(day_name, [])

    for schedule in day_schedules:
        start = datetime.strptime(
            schedule["start"],
            "%H:%M"
        ).time()

        end = datetime.strptime(
            schedule["end"],
            "%H:%M"
        ).time()

        # חלון רגיל
        if start < end:
            if start <= current_time < end:
                return True

        # חלון שעובר חצות
        else:
            if current_time >= start or current_time < end:
                return True

    return False