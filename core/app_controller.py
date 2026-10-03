import traceback
from datetime import datetime

from core.app_killer import close_all_applications_async, close_priority_applications
from core.config_manager import APP_DIR, load_config
from core.service_bridge import (
    clear_markers,
    set_locked_marker,
    set_unlocked_marker,
    touch_heartbeat,
)
from core.scheduler import is_lock_time, get_warning_window
from core.locker import LockManager
from ui.lock_screen import LockScreen
from ui.warning_popup import WarningPopup


def record_error(source, error):
    try:
        APP_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            APP_DIR / "error.log",
            "a",
            encoding="utf-8"
        ) as file:
            file.write(
                f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
                f"{source}: {error}\n"
            )
            file.write(
                traceback.format_exc() + "\n"
            )

    except Exception:
        pass


class AppController:
    def __init__(self, root, status_callback=None):
        self.root = root
        self.status_callback = status_callback

        self.lock_manager = LockManager()
        self.lock_screen = None

        self.warning_popup = None
        self._warning_key = None

    def start(self):
        self.update()
        self.sweep_applications()

    def sweep_applications(self):
        try:
            if (
                self.lock_manager.is_locked()
                and not self.lock_manager.is_manually_unlocked()
            ):
                close_all_applications_async()

        except Exception as error:
            record_error("sweep", error)

        finally:
            self.root.after(
                10000,
                self.sweep_applications
            )

    def update(self):
        try:
            self._update_inner()

        except Exception as error:
            record_error("update", error)

        finally:
            self.root.after(
                1000,
                self.update
            )

    def _update_inner(self):
        touch_heartbeat()

        config = load_config()

        # המערכת כבויה
        if not config.get("enabled", False):
            clear_markers()

            self.lock_manager.unlock()
            self.lock_manager.reset_manual_unlock()

            self.close_lock_screen()
            self.close_warning()
            self._warning_key = None

            self.set_status(
                "⏸ המערכת אינה פעילה",
                "gray"
            )

        # אנחנו בתוך חלון נעילה
        elif is_lock_time(config):
            self.close_warning()

            # נעילה שבוטלה באמצעות הסיסמה
            if self.lock_manager.is_manually_unlocked():

                set_unlocked_marker()

                self.set_status(
                    "🔓 הנעילה בוטלה באמצעות סיסמה",
                    "green"
                )

            else:
                entered_lock = self.lock_manager.lock()

                # נכנסנו לחלון נעילה: קודם סוגרים את המשחקים (שלא יחסמו את המסך),
                # אחר-כך מעלים את מסך הנעילה, ואז סוגרים את כל השאר
                if entered_lock:
                    close_priority_applications()

                # אין מסך נעילה? צור אותו מחדש
                if self.lock_screen is None:
                    self.show_lock_screen()

                if entered_lock:
                    close_all_applications_async()

                set_locked_marker()

                self.set_status(
                    "🔒 מצב נעילה פעיל",
                    "red"
                )

        # מחוץ לשעות הנעילה
        else:
            clear_markers()

            self.lock_manager.unlock()
            self.lock_manager.reset_manual_unlock()

            self.close_lock_screen()
            self._update_warning(config)

            self.set_status(
                "🔓 מחוץ לשעות הנעילה",
                "green"
            )

    def show_lock_screen(self):
        if self.lock_screen is not None:
            return

        try:
            self.lock_screen = LockScreen(
                self.root,
                self.manual_unlock,
                self.lock_screen_closed
            )

        except Exception as error:
            record_error("lock_screen", error)

    def manual_unlock(self):
        self.lock_manager.manual_unlock_now()

    def lock_screen_closed(self):
        self.lock_screen = None

    def close_lock_screen(self):
        if self.lock_screen is None:
            return

        try:
            self.lock_screen.close()

        except Exception:
            pass

        self.lock_screen = None

    def _update_warning(self, config):
        # אזהרה של רבע שעה לפני הנעילה - נפתחת פעם אחת לכל חלון נעילה
        try:
            warning_window = get_warning_window(config)

            if warning_window is None:
                self.close_warning()
                self._warning_key = None
                return

            if self._warning_key == warning_window:
                return

            if self.warning_popup is None:
                self._show_warning()
                self._warning_key = warning_window

        except Exception as error:
            record_error("warning", error)

    def _show_warning(self):
        try:
            self.warning_popup = WarningPopup(
                self.root,
                on_close=self.warning_popup_closed
            )

        except Exception as error:
            record_error("warning_popup", error)
            self.warning_popup = None

    def warning_popup_closed(self):
        self.warning_popup = None

    def close_warning(self):
        popup = self.warning_popup
        self.warning_popup = None

        if popup is None:
            return

        try:
            popup.close()

        except Exception:
            pass

    def set_status(self, text, color):
        if self.status_callback:
            self.status_callback(
                text,
                color
            )