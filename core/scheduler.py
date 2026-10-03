from datetime import datetime, timedelta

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

DEFAULT_WARNING_MINUTES = 15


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


def get_warning_window(config=None):
    # מחזיר את מועד תחילת הנעילה שעבורה צריך להציג אזהרה,
    # או None אם אין כרגע חלון אזהרה (15 דקות לפני נעילה)
    if config is None:
        config = load_config()

    if not config.get("enabled", False):
        return None

    warning_minutes = int(
        config.get("warning_minutes", DEFAULT_WARNING_MINUTES)
    )

    now = datetime.now()

    schedules = config.get("schedules", {})

    # גם חלון שתחילת הנעילה שלו הייתה אתמול או תהיה מחר
    # (אזהרה שעוברת חצות)
    for day_offset in (1, 0, -1):
        day_name = DAY_NAMES[
            (now.weekday() - day_offset) % 7
        ]

        base_date = now.date() - timedelta(days=day_offset)

        for schedule in schedules.get(day_name, []):
            try:
                start_time = datetime.strptime(
                    schedule["start"],
                    "%H:%M"
                ).time()

            except (KeyError, ValueError):
                continue

            start_dt = datetime.combine(
                base_date,
                start_time
            )

            if (
                start_dt - timedelta(minutes=warning_minutes)
                <= now
                < start_dt
            ):
                return start_dt

    return None


def is_warning_time(config=None):
    return get_warning_window(config) is not None
