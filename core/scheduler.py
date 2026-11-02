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


def _schedule_datetimes(schedule, base_date):
    start = datetime.strptime(
        schedule["start"],
        "%H:%M"
    ).time()
    end = datetime.strptime(
        schedule["end"],
        "%H:%M"
    ).time()

    start_dt = datetime.combine(base_date, start)
    end_dt = datetime.combine(base_date, end)

    if end_dt <= start_dt:
        end_dt += timedelta(days=1)

    return start_dt, end_dt


def get_current_lock_end(config=None, now=None):
    if config is None:
        config = load_config()

    if not config.get("enabled", False):
        return None

    if now is None:
        now = datetime.now()

    schedules = config.get("schedules", {})

    for day_offset in (0, -1):
        base_date = now.date() + timedelta(days=day_offset)
        day_name = DAY_NAMES[base_date.weekday()]

        for schedule in schedules.get(day_name, []):
            try:
                start_dt, end_dt = _schedule_datetimes(
                    schedule,
                    base_date
                )
            except (KeyError, TypeError, ValueError):
                continue

            if start_dt <= now < end_dt:
                return end_dt

    return None


def get_next_lock_start(config=None, now=None):
    if config is None:
        config = load_config()

    if not config.get("enabled", False):
        return None

    if now is None:
        now = datetime.now()

    schedules = config.get("schedules", {})

    for day_offset in range(0, 8):
        base_date = now.date() + timedelta(days=day_offset)
        day_name = DAY_NAMES[base_date.weekday()]

        for schedule in schedules.get(day_name, []):
            try:
                start_dt, end_dt = _schedule_datetimes(
                    schedule,
                    base_date
                )
            except (KeyError, TypeError, ValueError):
                continue

            if start_dt > now:
                return start_dt

    return None


def get_next_lock_time(config=None, now=None):
    if config is None:
        config = load_config()

    if now is None:
        now = datetime.now()

    current_end = get_current_lock_end(config, now)
    if current_end is not None:
        return current_end

    return get_next_lock_start(config, now)


def get_effective_lock_time(config=None, now=None):
    if config is None:
        config = load_config()

    if now is None:
        now = datetime.now()

    lock_time = get_next_lock_time(config, now)
    extension_until = config.get("lock_extension_until")

    if isinstance(extension_until, str):
        try:
            extension_time = datetime.fromisoformat(extension_until)
            if extension_time > now:
                if lock_time is None or extension_time > lock_time:
                    return extension_time
        except ValueError:
            pass

    return lock_time


def extend_current_lock(config, extra_minutes, now=None):
    try:
        extra_minutes = int(extra_minutes)
    except (TypeError, ValueError):
        return None

    if extra_minutes <= 0:
        return None

    if now is None:
        now = datetime.now()

    current_end = get_current_lock_end(config, now)
    lock_time = current_end or get_next_lock_start(config, now)
    if lock_time is None:
        return None

    existing_until = config.get("lock_extension_until")
    if isinstance(existing_until, str):
        try:
            lock_time = max(
                lock_time,
                datetime.fromisoformat(existing_until)
            )
        except ValueError:
            pass

    extended_until = lock_time + timedelta(minutes=extra_minutes)
    config["lock_extension_until"] = extended_until.isoformat(
        timespec="seconds"
    )
    return extended_until


def _is_temporarily_extended(config, now):
    extension_until = config.get("lock_extension_until")
    if not isinstance(extension_until, str):
        return False

    try:
        return now < datetime.fromisoformat(extension_until)
    except ValueError:
        return False


def is_lock_time(config=None, now=None):
    if config is None:
        config = load_config()

    if not config.get("enabled", False):
        return False

    if now is None:
        now = datetime.now()

    if _is_temporarily_extended(config, now):
        return False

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
    if get_current_lock_end(config, now) is not None:
        return None

    lock_time = get_effective_lock_time(config, now)

    if lock_time is not None:
        warning_start = lock_time - timedelta(minutes=warning_minutes)

        if warning_start <= now < lock_time:
            return lock_time

    return None


def is_warning_time(config=None):
    return get_warning_window(config) is not None
