import os
import sys
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog

from PIL import Image, ImageDraw, ImageTk
import pystray
from pystray import Menu, MenuItem

from core.config_manager import load_config, save_config
from core.app_controller import AppController
from core.security import verify_password
from core.scheduler import (
    extend_current_lock,
    get_effective_lock_time,
    get_current_lock_end,
    get_next_lock_start,
)


tray_icon = None
controller = None

window_logo_photo = None


def resource_path(name):
    base = getattr(
        sys,
        "_MEIPASS",
        os.path.dirname(os.path.abspath(__file__))
    )

    return os.path.join(
        base,
        name
    )


LOGO_PATH = resource_path(
    os.path.join("assets", "logo.png")
)


def load_window_logo():
    global window_logo_photo

    try:
        image = Image.open(LOGO_PATH)

        window_logo_photo = ImageTk.PhotoImage(
            image
        )

        root.iconphoto(
            True,
            window_logo_photo
        )

    except Exception:
        pass


def get_logo_for_label(max_size=150):
    try:
        image = Image.open(LOGO_PATH)
        image.thumbnail(
            (max_size, max_size)
        )
        return ImageTk.PhotoImage(image)
    except Exception:
        return None


def build_tray_image():
    try:
        image = Image.open(LOGO_PATH)

        image.thumbnail(
            (64, 64)
        )

        return image
    except Exception:
        pass

    image = Image.new(
        "RGB",
        (64, 64),
        "#111111"
    )

    draw = ImageDraw.Draw(image)

    draw.rectangle(
        [13, 26, 51, 58],
        outline="#ffffff",
        width=2
    )

    draw.arc(
        [19, 18, 45, 40],
        180,
        360,
        fill="#ffffff",
        width=2
    )

    return image


def require_password(message="הזן סיסמת מנהל:"):
    password = simpledialog.askstring(
        "אימות נדרש",
        message,
        show="•",
        parent=root
    )

    if password is None:
        return False

    if not verify_password(password):
        messagebox.showerror(
            "גישה נדחתה",
            "הסיסמה שגויה.",
            parent=root
        )
        return False

    return True


def restore_window(icon=None, item=None):
    def _restore():
        try:
            root.deiconify()
            root.lift()
            root.focus_force()
        except Exception:
            pass

    root.after(
        0,
        _restore
    )


def quit_app(icon=None, item=None):
    if (
        controller is not None
        and controller.lock_manager.is_locked()
        and not controller.lock_manager.is_manually_unlocked()
    ):
        return

    if not require_password(
        "הזן סיסמת מנהל כדי לצאת מהתוכנה:"
    ):
        return

    if icon is not None:
        try:
            icon.stop()
        except Exception:
            pass

    root.after(
        0,
        root.destroy
    )


def hide_to_tray():
    if not require_password(
        "הזן סיסמת מנהל כדי לסגור את התוכנה לרקע:"
    ):
        return

    root.withdraw()


def enable_system():
    config = load_config()
    config["enabled"] = True
    save_config(config)

    update_ui()


def disable_system():
    if not require_password(
        "הזן סיסמה כדי לכבות את המערכת:"
    ):
        return

    config = load_config()
    config["enabled"] = False
    save_config(config)

    update_ui()


def extend_lock_time():
    if not require_password(
        "הזן סיסמה כדי להוסיף זמן לפני הנעילה:"
    ):
        return

    dialog = tk.Toplevel(root)
    dialog.title("הוספת זמן")
    dialog.resizable(False, False)
    dialog.transient(root)
    dialog.grab_set()

    tk.Label(
        dialog,
        text="לכמה זמן לדחות את הנעילה?",
        font=("Arial", 15, "bold"),
    ).pack(padx=30, pady=(20, 12))

    fields = tk.Frame(dialog)
    fields.pack()

    hours = tk.IntVar(value=1)
    minutes = tk.IntVar(value=0)

    tk.Label(fields, text="שעות", font=("Arial", 12)).grid(
        row=0, column=0, padx=8
    )
    tk.Spinbox(
        fields,
        from_=0,
        to=23,
        width=4,
        textvariable=hours,
        justify="center",
        font=("Arial", 14),
    ).grid(row=1, column=0, padx=8)

    tk.Label(fields, text="דקות", font=("Arial", 12)).grid(
        row=0, column=1, padx=8
    )
    tk.Spinbox(
        fields,
        from_=0,
        to=59,
        width=4,
        textvariable=minutes,
        justify="center",
        font=("Arial", 14),
    ).grid(row=1, column=1, padx=8)

    result = tk.Label(
        dialog,
        text="",
        fg="red",
        font=("Arial", 11),
    )
    result.pack(pady=(8, 0))

    def confirm():
        try:
            extra_minutes = hours.get() * 60 + minutes.get()
        except tk.TclError:
            result.config(text="יש להזין שעות ודקות תקינות")
            return

        if extra_minutes <= 0:
            result.config(text="יש לבחור לפחות דקה אחת")
            return

        config = load_config()
        if extend_current_lock(config, extra_minutes) is None:
            result.config(text="לא נמצאה נעילה מתוזמנת")
            return

        save_config(config)
        dialog.destroy()
        update_status("⏱️ זמן הנעילה נדחה בהצלחה", "green")
        update_lock_timer()

    buttons = tk.Frame(dialog)
    buttons.pack(pady=(15, 20))

    tk.Button(
        buttons,
        text="אישור",
        command=confirm,
        font=("Arial", 12, "bold"),
        padx=22,
        pady=5,
    ).pack(side=tk.RIGHT, padx=5)
    tk.Button(
        buttons,
        text="ביטול",
        command=dialog.destroy,
        font=("Arial", 12),
        padx=18,
        pady=5,
    ).pack(side=tk.LEFT, padx=5)


def cancel_lock_extension():
    if not require_password(
        "הזן סיסמה כדי לבטל את תוספת הזמן:"
    ):
        return

    config = load_config()
    if not config.get("lock_extension_until"):
        messagebox.showinfo(
            "אין תוספת זמן",
            "לא קיימת כרגע תוספת זמן לביטול.",
            parent=root,
        )
        return

    config["lock_extension_until"] = None
    save_config(config)
    update_status("תוספת הזמן בוטלה", "green")
    update_lock_timer()


def format_countdown(seconds):
    total_seconds = max(0, int(seconds))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def update_lock_timer():
    now = datetime.now()
    config = load_config()
    current_end = get_current_lock_end(config, now)
    lock_time = get_effective_lock_time(config, now)
    next_lock_start = get_next_lock_start(config, now)

    if not config.get("enabled", False) or lock_time is None:
        lock_timer_label.config(
            text="אין נעילה מתוזמנת כרגע",
            fg="gray",
        )
        cancel_extension_button.config(state="disabled")
    elif current_end is not None:
        remaining = (lock_time - now).total_seconds()
        lock_timer_label.config(
            text=(
                f"המחשב נמצא בחלון נעילה\n"
                f"סוף החלון הנוכחי בעוד {format_countdown(remaining)}\n"
                f"בשעה {lock_time:%H:%M:%S, %d/%m/%Y}"
            ),
            fg="red",
        )
        cancel_extension_button.config(
            state=(
                "normal"
                if config.get("lock_extension_until")
                else "disabled"
            )
        )
    elif next_lock_start is not None:
        remaining = (lock_time - now).total_seconds()
        lock_timer_label.config(
            text=(
                f"נעילה בעוד {format_countdown(remaining)}\n"
                f"בשעה {lock_time:%H:%M:%S, %d/%m/%Y}"
            ),
            fg="red",
        )
        cancel_extension_button.config(
            state=(
                "normal"
                if config.get("lock_extension_until")
                else "disabled"
            )
        )

    root.after(1000, update_lock_timer)


def update_ui():
    config = load_config()

    if config.get("enabled", False):
        mode_label.config(
            text="🟢 המערכת פעילה",
            fg="green"
        )

        enable_button.config(state="disabled")
        disable_button.config(state="normal")

    else:
        mode_label.config(
            text="🔴 המערכת כבויה",
            fg="red"
        )

        enable_button.config(state="normal")
        disable_button.config(state="disabled")


def update_status(text, color):
    status_label.config(
        text=text,
        fg=color
    )


def main():
    global root
    global status_label
    global mode_label
    global enable_button
    global disable_button
    global extend_button
    global lock_timer_label
    global cancel_extension_button
    global tray_icon
    global controller

    root = tk.Tk()

    root.title("PC Locker")
    root.geometry("600x650")
    root.resizable(False, False)

    load_window_logo()

    title = tk.Label(
        root,
        text="PC LOCKER",
        font=("Arial", 30, "bold")
    )
    title.pack(pady=10)

    if window_logo_photo is not None:
        logo_label_photo = get_logo_for_label(120)
        if logo_label_photo is not None:
            logo_label = tk.Label(
                root,
                image=logo_label_photo,
                bg=root.cget("bg")
            )
            logo_label.pack(pady=(0, 5))

    mode_label = tk.Label(
        root,
        text="",
        font=("Arial", 20, "bold")
    )
    mode_label.pack(pady=5)

    status_label = tk.Label(
        root,
        text="בודק...",
        font=("Arial", 16)
    )
    status_label.pack(pady=5)

    lock_timer_label = tk.Label(
        root,
        text="בודק זמן נעילה...",
        font=("Arial", 13, "bold"),
        justify="center",
    )
    lock_timer_label.pack(pady=(0, 5))

    enable_button = tk.Button(
        root,
        text="🟢 הפעל מערכת",
        command=enable_system,
        font=("Arial", 16),
        width=20,
        pady=5
    )
    enable_button.pack(pady=5)

    disable_button = tk.Button(
        root,
        text="🔴 כבה מערכת",
        command=disable_system,
        font=("Arial", 16),
        width=20,
        pady=5
    )
    disable_button.pack(pady=5)

    extend_button = tk.Button(
        root,
        text="⏱️ הוסף זמן לפני הנעילה",
        command=extend_lock_time,
        font=("Arial", 16),
        width=20,
        pady=5
    )
    extend_button.pack(pady=5)

    cancel_extension_button = tk.Button(
        root,
        text="↩️ בטל תוספת זמן",
        command=cancel_lock_extension,
        font=("Arial", 13),
        width=20,
        pady=4,
        state="disabled",
    )
    cancel_extension_button.pack(pady=3)

    update_ui()
    update_lock_timer()

    controller = AppController(
        root,
        update_status
    )

    controller.start()

    root.protocol(
        "WM_DELETE_WINDOW",
        hide_to_tray
    )

    tray_icon = pystray.Icon(
        "PC Locker",
        build_tray_image(),
        "PC-Locker",
        menu=Menu(
            MenuItem(
                "פתח את PC-Locker",
                restore_window,
                default=True
            ),
            MenuItem(
                "יציאה",
                quit_app
            ),
        ),
    )

    tray_icon.run_detached()

    root.mainloop()


if __name__ == "__main__":
    main()