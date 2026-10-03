import tkinter as tk
import ctypes

from ui.lock_screen import get_monitors


GA_ROOT = 2
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010


class WarningPopup:
    # חלון אזהרה קטן שנפתח במסך השני (לא הראשי) רבע שעה לפני הנעילה.
    # אפשר לסגור אותו ללא סיסמה, והוא נסגר אוטומטית אחרי 5 שניות.
    WIDTH = 560
    HEIGHT = 280
    AUTO_CLOSE_MS = 5000

    def __init__(self, root, minutes=15, on_close=None):
        self.root = root
        self.minutes = minutes
        self.on_close = on_close
        self._closed = False

        self.window = tk.Toplevel(root)
        self.window.title("אזהרת נעילה")
        self.window.configure(bg="#1f1f1f")
        self.window.resizable(False, False)
        self.window.attributes("-topmost", True)

        self._build_ui()
        self._place_on_secondary_monitor()

        self.window.protocol(
            "WM_DELETE_WINDOW",
            self.close
        )

        self.window.bind(
            "<Escape>",
            lambda event: self.close()
        )

        # סגירה אוטומטית אחרי 5 שניות
        self.window.after(
            self.AUTO_CLOSE_MS,
            self.close
        )

    def _build_ui(self):
        title = tk.Label(
            self.window,
            text=(
                f"⚠️ המחשב יינעל בעוד "
                f"{self.minutes} דקות 😂🍆"
            ),
            fg="#ffcc00",
            bg="#1f1f1f",
            font=("Segoe UI Emoji", 22, "bold"),
            wraplength=self.WIDTH - 60,
            justify="center",
        )

        title.pack(
            expand=True,
            padx=30,
            pady=(35, 10)
        )

        tk.Label(
            self.window,
            text="אפשר לסגור את ההודעה הזאת בלי סיסמה",
            fg="#dddddd",
            bg="#1f1f1f",
            font=("Segoe UI Emoji", 13),
        ).pack(pady=(0, 5))

        tk.Button(
            self.window,
            text="סגור",
            command=self.close,
            font=("Segoe UI Emoji", 13, "bold"),
            bg="#3d3d3d",
            fg="white",
            activebackground="#555555",
            activeforeground="white",
            relief="flat",
            padx=35,
            pady=6,
            cursor="hand2",
        ).pack(pady=(5, 25))

    def _place_on_secondary_monitor(self):
        monitors = get_monitors()

        # המסך השני - כל מוניטור שאינו הראשי
        target = next(
            (
                monitor
                for monitor in monitors
                if not monitor["primary"]
            ),
            None
        )

        if target is None and monitors:
            target = monitors[0]

        if target is None:
            x = (
                self.window.winfo_screenwidth() - self.WIDTH
            ) // 2
            y = (
                self.window.winfo_screenheight() - self.HEIGHT
            ) // 2

        else:
            x = target["left"] + (
                target["width"] - self.WIDTH
            ) // 2
            y = target["top"] + (
                target["height"] - self.HEIGHT
            ) // 2

        self.window.geometry(
            "{}x{}".format(
                self.WIDTH,
                self.HEIGHT,
            )
        )

        self.window.update_idletasks()

        # Tk ממקם צירים שליליים ביחס לימין המסך הראשי,
        # ולכן ממקמים את החלון דרך Win32
        self._set_window_pos(x, y)

        self.window.lift()
        self.window.focus_force()

        # מיקום חוזר לוודא שהחלון נשאר על המסך השני
        self.window.after(
            500,
            lambda: self._set_window_pos(x, y)
        )

    def _set_window_pos(self, x, y):
        try:
            hwnd = ctypes.windll.user32.GetAncestor(
                self.window.winfo_id(),
                GA_ROOT,
            )

            ctypes.windll.user32.SetWindowPos(
                hwnd,
                0,
                x,
                y,
                0,
                0,
                SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE,
            )

        except Exception:
            pass

    def close(self):
        if self._closed:
            return

        self._closed = True

        try:
            self.window.destroy()

        except tk.TclError:
            pass

        if self.on_close:
            self.on_close()
