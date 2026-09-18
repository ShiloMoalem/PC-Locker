import tkinter as tk
import ctypes

from ctypes import wintypes

from core.security import verify_password


WH_KEYBOARD_LL = 13
HC_ACTION = 0
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105
VK_LMENU = 0xA4
VK_RMENU = 0xA5
VK_MENU = 0x12
VK_TAB = 0x09
VK_ESCAPE = 0x1B
VK_LWIN = 0x5B
VK_RWIN = 0x5C
VK_CONTROL = 0x11
LLKHF_ALTDOWN = 0x20
GA_ROOT = 2

class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


LowLevelKeyboardProc = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM,
)


class LockScreen:
    def __init__(self, root, on_unlock, on_close=None):
        self.root = root
        self.on_unlock = on_unlock
        self.on_close = on_close

        self._hook_proc = None
        self._hook_handle = None
        self._hook_installed = False
        self._alt_pressed = False
        self._hwnd = 0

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

        self.install_keyboard_hook()

        self._start_top_watch()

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

    def install_keyboard_hook(self):
        try:
            self._hook_proc = LowLevelKeyboardProc(
                self._low_level_keyboard_proc
            )

            module = ctypes.windll.kernel32.GetModuleHandleW(
                None
            )

            self._hook_handle = (
                ctypes.windll.user32.SetWindowsHookExW(
                    WH_KEYBOARD_LL,
                    self._hook_proc,
                    module,
                    0,
                )
            )

            self._hook_installed = (
                self._hook_handle != 0
            )

        except Exception:
            self._hook_installed = False

    def uninstall_keyboard_hook(self):
        if self._hook_installed and self._hook_handle:
            try:
                ctypes.windll.user32.UnhookWindowsHookEx(
                    self._hook_handle
                )
            except Exception:
                pass

            self._hook_installed = False

    def _low_level_keyboard_proc(
        self,
        n_code,
        w_param,
        l_param
    ):
        if n_code == HC_ACTION:
            try:
                key = ctypes.cast(
                    l_param,
                    ctypes.POINTER(KBDLLHOOKSTRUCT)
                ).contents

                is_alt = key.vkCode in (
                    VK_MENU,
                    VK_LMENU,
                    VK_RMENU,
                )

                if is_alt and w_param in (
                    WM_KEYDOWN,
                    WM_SYSKEYDOWN,
                ):
                    self._alt_pressed = True

                if is_alt and w_param in (
                    WM_KEYUP,
                    WM_SYSKEYUP,
                ):
                    self._alt_pressed = False

                alt_down = (
                    self._alt_pressed
                    or bool(key.flags & LLKHF_ALTDOWN)
                    or bool(
                        ctypes.windll.user32.GetAsyncKeyState(
                            VK_MENU
                        ) & 0x8000
                    )
                )

                win_down = bool(
                    (
                        ctypes.windll.user32.GetAsyncKeyState(
                            VK_LWIN
                        ) & 0x8000
                    )
                    or (
                        ctypes.windll.user32.GetAsyncKeyState(
                            VK_RWIN
                        ) & 0x8000
                    )
                )

                # Alt+Tab / Alt+Esc — לא לעבור בין חלונות
                if alt_down and key.vkCode in (
                    VK_TAB,
                    VK_ESCAPE,
                ):
                    return 1

                # Win+Tab / Win+הכל — גם מנוטרל
                if win_down and key.vkCode in (
                    VK_TAB,
                    VK_LWIN,
                    VK_RWIN,
                ):
                    return 1

                # Ctrl+Esc — תפריט התחל — חסום
                ctrl_down = bool(
                    ctypes.windll.user32.GetAsyncKeyState(
                        VK_CONTROL
                    ) & 0x8000
                )

                if (
                    ctrl_down
                    and key.vkCode == VK_ESCAPE
                ):
                    return 1

                # מקש Windows עצמו — חסום לחלוטין
                if (
                    key.vkCode in (VK_LWIN, VK_RWIN)
                    and w_param == WM_KEYDOWN
                ):
                    return 1

            except Exception:
                pass

        return ctypes.windll.user32.CallNextHookEx(
            self._hook_handle,
            n_code,
            w_param,
            l_param,
        )

    def _start_top_watch(self):
        try:
            raw = int(self.window.winfo_id())
            self._hwnd = ctypes.windll.user32.GetAncestor(
                raw,
                GA_ROOT,
            )
        except Exception:
            self._hwnd = 0

        self.window.after(
            500,
            self._enforce_top
        )

    def _enforce_top(self):
        try:
            self.window.lift()
            self.window.attributes("-topmost", True)

            if self._hwnd:
                ctypes.windll.user32.SetWindowPos(
                    self._hwnd,
                    -1,
                    0,
                    0,
                    0,
                    0,
                    0x0001 | 0x0002 | 0x0010,
                )

                foreground = (
                    ctypes.windll.user32.GetForegroundWindow()
                )

                if foreground != self._hwnd:
                    ctypes.windll.user32.SetForegroundWindow(
                        self._hwnd
                    )

        except Exception:
            pass

        if self.window.winfo_exists():
            self.window.after(
                500,
                self._enforce_top,
            )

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
        self.uninstall_keyboard_hook()

        self.show_taskbar()

        try:
            self.window.destroy()
        except tk.TclError:
            pass

        if self.on_close:
            self.on_close()