import tkinter as tk
import ctypes

from core.security import verify_password


class LockScreen:
    def __init__(self, root, on_unlock, on_close=None):
        self.root = root
        self.on_unlock = on_unlock
        self.on_close = on_close

        self.window = tk.Toplevel(root)

        self.configure_window()
        self.hide_taskbar()
        self.build_ui()

        self.window.protocol(
            "WM_DELETE_WINDOW",
            lambda: None
        )

        self.window.bind(
            "<Alt-F4>",
            lambda event: "break"
        )

        self.window.focus_force()

    def configure_window(self):
        self.window.attributes("-fullscreen", True)
        self.window.attributes("-topmost", True)
        self.window.overrideredirect(True)

        self.window.configure(
            bg="#111111"
        )

        self.window.lift()

    def hide_taskbar(self):
        try:
            taskbar = ctypes.windll.user32.FindWindowW(
                "Shell_TrayWnd",
                None
            )

            if taskbar:
                ctypes.windll.user32.ShowWindow(
                    taskbar,
                    0
                )

        except Exception:
            pass

    def show_taskbar(self):
        try:
            taskbar = ctypes.windll.user32.FindWindowW(
                "Shell_TrayWnd",
                None
            )

            if taskbar:
                ctypes.windll.user32.ShowWindow(
                    taskbar,
                    5
                )

        except Exception:
            pass

    def build_ui(self):
        title = tk.Label(
            self.window,
            text="🔒 המחשב נעול",
            fg="white",
            bg="#111111",
            font=("Arial", 40, "bold")
        )

        title.pack(pady=120)

        message = tk.Label(
            self.window,
            text="הזן סיסמה כדי לבטל את הנעילה",
            fg="white",
            bg="#111111",
            font=("Arial", 18)
        )

        message.pack(pady=20)

        self.password_entry = tk.Entry(
            self.window,
            show="•",
            font=("Arial", 24),
            justify="center"
        )

        self.password_entry.pack(
            pady=20
        )

        self.result_label = tk.Label(
            self.window,
            text="",
            fg="red",
            bg="#111111",
            font=("Arial", 14)
        )

        self.result_label.pack(
            pady=10
        )

        unlock_button = tk.Button(
            self.window,
            text="ביטול נעילה",
            command=self.check_password,
            font=("Arial", 18),
            padx=30,
            pady=10
        )

        unlock_button.pack(
            pady=20
        )

        self.password_entry.bind(
            "<Return>",
            lambda event: self.check_password()
        )

        self.password_entry.focus_set()

    def check_password(self):
        entered_password = self.password_entry.get()

        if verify_password(entered_password):
            self.on_unlock()
            self.close()

        else:
            self.result_label.config(
                text="סיסמה שגויה",
                fg="red"
            )

            self.password_entry.delete(
                0,
                tk.END
            )

            self.password_entry.focus_set()

    def close(self):
        self.show_taskbar()

        try:
            self.window.destroy()
        except tk.TclError:
            pass

        if self.on_close:
            self.on_close()