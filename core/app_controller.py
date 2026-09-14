from core.app_killer import close_all_applications_async
from core.config_manager import load_config
from core.scheduler import is_lock_time
from core.locker import LockManager
from ui.lock_screen import LockScreen


class AppController:
    def __init__(self, root, status_callback=None):
        self.root = root
        self.status_callback = status_callback

        self.lock_manager = LockManager()
        self.lock_screen = None

    def start(self):
        self.update()
        self.sweep_applications()

    def sweep_applications(self):
        if (
            self.lock_manager.is_locked()
            and not self.lock_manager.is_manually_unlocked()
        ):
            close_all_applications_async()

        self.root.after(
            10000,
            self.sweep_applications
        )

    def update(self):
        config = load_config()

        # המערכת כבויה
        if not config.get("enabled", False):
            self.lock_manager.unlock()
            self.lock_manager.reset_manual_unlock()

            self.close_lock_screen()

            self.set_status(
                "⏸ המערכת אינה פעילה",
                "gray"
            )

        # אנחנו בתוך חלון נעילה
        elif is_lock_time():

            # נעילה שבוטלה באמצעות הסיסמה
            if self.lock_manager.is_manually_unlocked():

                self.set_status(
                    "🔓 הנעילה בוטלה באמצעות סיסמה",
                    "green"
                )

            else:
                entered_lock = self.lock_manager.lock()

                # נכנסנו עכשיו לחלון נעילה — סגור את כל האפליקציות
                if entered_lock:
                    close_all_applications_async()

                # אין מסך נעילה? צור אותו מחדש
                if self.lock_screen is None:
                    self.show_lock_screen()

                self.set_status(
                    "🔒 מצב נעילה פעיל",
                    "red"
                )

        # מחוץ לשעות הנעילה
        else:
            self.lock_manager.unlock()
            self.lock_manager.reset_manual_unlock()

            self.close_lock_screen()

            self.set_status(
                "🔓 מחוץ לשעות הנעילה",
                "green"
            )

        # בדיקה מחדש כל שנייה
        self.root.after(
            1000,
            self.update
        )

    def show_lock_screen(self):
        if self.lock_screen is not None:
            return

        self.lock_screen = LockScreen(
            self.root,
            self.manual_unlock,
            self.lock_screen_closed
        )

    def manual_unlock(self):
        self.lock_manager.manual_unlock_now()

    def lock_screen_closed(self):
        self.lock_screen = None

    def close_lock_screen(self):
        if self.lock_screen is None:
            return

        try:
            self.lock_screen.show_taskbar()
            self.lock_screen.window.destroy()
        except Exception:
            pass

        self.lock_screen = None

    def set_status(self, text, color):
        if self.status_callback:
            self.status_callback(
                text,
                color
            )