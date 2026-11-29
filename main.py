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

COLORS = {
    "background": "#0b0f19",
    "panel": "#111827",
    "panel_deep": "#0b1220",
    "button": "#172033",
    "button_hover": "#26364f",
    "border": "#263449",
    "text": "#e5e7eb",
    "muted": "#94a3b8",
    "blue": "#60a5fa",
    "green": "#34d399",
    "red": "#f87171",
    "amber": "#fbbf24",
}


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
    dialog.configure(bg=COLORS["panel"])
    dialog.transient(root)
    dialog.grab_set()

    tk.Label(
        dialog,
        text="לכמה זמן לדחות את הנעילה?",
        font=("Arial", 15, "bold"),
        bg=COLORS["panel"],
        fg=COLORS["text"],
    ).pack(padx=30, pady=(20, 12))

    fields = tk.Frame(dialog, bg=COLORS["panel"])
    fields.pack()

    hours = tk.IntVar(value=1)
    minutes = tk.IntVar(value=0)

    tk.Label(
        fields, text="שעות", font=("Arial", 12),
        bg=COLORS["panel"], fg=COLORS["muted"],
    ).grid(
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
        bg=COLORS["button"],
        fg=COLORS["text"],
        buttonbackground=COLORS["button"],
        insertbackground=COLORS["text"],
        relief="flat",
        highlightthickness=1,
        highlightbackground=COLORS["border"],
    ).grid(row=1, column=0, padx=8)

    tk.Label(
        fields, text="דקות", font=("Arial", 12),
        bg=COLORS["panel"], fg=COLORS["muted"],
    ).grid(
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
        bg=COLORS["button"],
        fg=COLORS["text"],
        buttonbackground=COLORS["button"],
        insertbackground=COLORS["text"],
        relief="flat",
        highlightthickness=1,
        highlightbackground=COLORS["border"],
    ).grid(row=1, column=1, padx=8)

    result = tk.Label(
        dialog,
        text="",
        bg=COLORS["panel"],
        fg=COLORS["red"],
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

    buttons = tk.Frame(dialog, bg=COLORS["panel"])
    buttons.pack(pady=(15, 20))

    tk.Button(
        buttons,
        text="אישור",
        command=confirm,
        font=("Arial", 12, "bold"),
        padx=22,
        pady=5,
        bg=COLORS["blue"],
        fg="white",
        activebackground=COLORS["blue"],
        activeforeground="white",
        relief="flat",
        cursor="hand2",
    ).pack(side=tk.RIGHT, padx=5)
    tk.Button(
        buttons,
        text="ביטול",
        command=dialog.destroy,
        font=("Arial", 12),
        padx=18,
        pady=5,
        bg=COLORS["button"],
        fg=COLORS["text"],
        activebackground=COLORS["button_hover"],
        activeforeground=COLORS["text"],
        relief="flat",
        cursor="hand2",
    ).pack(side=tk.LEFT, padx=5)

    dialog.update_idletasks()
    x = root.winfo_x() + (root.winfo_width() - dialog.winfo_width()) // 2
    y = root.winfo_y() + (root.winfo_height() - dialog.winfo_height()) // 2
    dialog.geometry(f"+{max(0, x)}+{max(0, y)}")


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
            fg=COLORS["muted"],
        )
        cancel_extension_button.config(
            state="disabled",
            fg="#64748b",
        )
    elif current_end is not None:
        remaining = (lock_time - now).total_seconds()
        lock_timer_label.config(
            text=(
                f"המחשב נמצא בחלון נעילה\n"
                f"סוף החלון הנוכחי בעוד {format_countdown(remaining)}\n"
                f"בשעה {lock_time:%H:%M:%S, %d/%m/%Y}"
            ),
            fg=COLORS["red"],
        )
        cancel_extension_button.config(
            state="normal" if config.get("lock_extension_until") else "disabled",
            fg=COLORS["green"] if config.get("lock_extension_until") else "#64748b",
        )
    elif next_lock_start is not None:
        remaining = (lock_time - now).total_seconds()
        lock_timer_label.config(
            text=(
                f"נעילה בעוד {format_countdown(remaining)}\n"
                f"בשעה {lock_time:%H:%M:%S, %d/%m/%Y}"
            ),
            fg=COLORS["amber"],
        )
        cancel_extension_button.config(
            state="normal" if config.get("lock_extension_until") else "disabled",
            fg=COLORS["green"] if config.get("lock_extension_until") else "#64748b",
        )

    root.after(1000, update_lock_timer)


def update_ui():
    config = load_config()

    if config.get("enabled", False):
        mode_label.config(
            text="●  המערכת פעילה",
            fg=COLORS["green"]
        )

        enable_button.config(
            text="●  הפעל מערכת",
            state="disabled",
            bg="#17375e",
            fg=COLORS["blue"],
            disabledforeground=COLORS["blue"],
        )
        disable_button.config(
            text="○  כבה מערכת",
            state="normal",
            bg=COLORS["button"],
            fg=COLORS["text"],
        )

    else:
        mode_label.config(
            text="●  המערכת כבויה",
            fg=COLORS["red"]
        )

        enable_button.config(
            text="○  הפעל מערכת",
            state="normal",
            bg=COLORS["button"],
            fg=COLORS["text"],
        )
        disable_button.config(
            text="●  כבה מערכת",
            state="disabled",
            bg="#3b202b",
            fg=COLORS["red"],
            disabledforeground=COLORS["red"],
        )


def update_status(text, color):
    color_map = {
        "green": COLORS["green"],
        "red": COLORS["red"],
        "gray": COLORS["muted"],
    }
    status_label.config(
        text=text,
        fg=color_map.get(color, COLORS["muted"])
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
    root.geometry("470x735")
    root.resizable(False, False)
    root.configure(bg=COLORS["background"])
    root.option_add("*Font", ("Segoe UI", 10))

    load_window_logo()

    shell = tk.Frame(
        root,
        bg=COLORS["panel"],
        highlightbackground=COLORS["border"],
        highlightthickness=1,
    )
    shell.pack(fill="both", expand=True, padx=10, pady=10)

    title_bar = tk.Frame(shell, bg=COLORS["panel_deep"], height=38)
    title_bar.pack(fill="x")
    title_bar.pack_propagate(False)
    tk.Label(
        title_bar,
        text="PC Locker",
        bg=COLORS["panel_deep"],
        fg=COLORS["text"],
        font=("Segoe UI", 10, "bold"),
    ).pack(side="right", padx=16, pady=9)

    content = tk.Frame(shell, bg=COLORS["panel"], padx=27, pady=16)
    content.pack(fill="both", expand=True)

    logo = tk.Canvas(
        content,
        width=92,
        height=92,
        bg=COLORS["panel"],
        highlightthickness=0,
    )
    logo.pack(pady=(2, 6))
    logo.create_oval(
        4, 4, 88, 88,
        fill="#1d4ed8",
        outline="#38bdf8",
        width=2,
    )
    logo.create_arc(
        30, 19, 62, 54,
        start=0,
        extent=180,
        style=tk.ARC,
        outline="#eff6ff",
        width=4,
    )
    logo.create_rectangle(27, 43, 65, 69, fill="#eff6ff", outline="")
    logo.create_oval(43, 50, 49, 56, fill="#1d4ed8", outline="")
    logo.create_line(46, 55, 46, 62, fill="#1d4ed8", width=2)

    tk.Label(
        content,
        text="PC-LOCKER  ·  YOUR PC, YOUR RULES",
        bg=COLORS["panel"],
        fg=COLORS["blue"],
        font=("Segoe UI", 8, "bold"),
    ).pack(pady=(0, 8))

    tk.Label(
        content,
        text="PC LOCKER",
        bg=COLORS["panel"],
        fg="#f3f4f6",
        font=("Segoe UI", 24, "bold"),
    ).pack(pady=(0, 16))

    status_card = tk.Frame(
        content,
        bg=COLORS["panel_deep"],
        highlightbackground=COLORS["border"],
        highlightthickness=1,
        padx=17,
        pady=14,
    )
    status_card.pack(fill="x", pady=(0, 17))

    mode_label = tk.Label(
        status_card,
        text="",
        bg=COLORS["panel_deep"],
        fg=COLORS["green"],
        font=("Segoe UI", 14, "bold"),
    )
    mode_label.pack(pady=(0, 7))

    status_label = tk.Label(
        status_card,
        text="מאתחל...",
        bg=COLORS["panel_deep"],
        fg=COLORS["muted"],
        font=("Segoe UI", 10),
        wraplength=340,
        justify="center",
    )
    status_label.pack(pady=(0, 9))

    lock_timer_label = tk.Label(
        status_card,
        text="בודק זמן נעילה...",
        bg=COLORS["panel_deep"],
        fg=COLORS["amber"],
        font=("Segoe UI", 10, "bold"),
        justify="center",
        wraplength=340,
    )
    lock_timer_label.pack()

    buttons = tk.Frame(content, bg=COLORS["panel"])
    buttons.pack(fill="x")

    button_style = {
        "font": ("Segoe UI", 11, "bold"),
        "width": 30,
        "pady": 10,
        "bd": 0,
        "relief": "flat",
        "highlightthickness": 1,
        "highlightbackground": COLORS["border"],
        "activebackground": COLORS["button_hover"],
        "activeforeground": COLORS["text"],
        "cursor": "hand2",
    }

    enable_button = tk.Button(
        buttons,
        text="○  הפעל מערכת",
        command=enable_system,
        bg=COLORS["button"],
        fg=COLORS["text"],
        disabledforeground=COLORS["blue"],
        **button_style,
    )
    enable_button.pack(fill="x", pady=(0, 8))

    disable_button = tk.Button(
        buttons,
        text="○  כבה מערכת",
        command=disable_system,
        bg=COLORS["button"],
        fg=COLORS["text"],
        disabledforeground=COLORS["red"],
        **button_style,
    )
    disable_button.pack(fill="x", pady=(0, 8))

    extend_button = tk.Button(
        buttons,
        text="⏱  הוסף זמן לפני הנעילה",
        command=extend_lock_time,
        bg=COLORS["button"],
        fg=COLORS["text"],
        **button_style,
    )
    extend_button.pack(fill="x", pady=(8, 8))

    cancel_extension_button = tk.Button(
        buttons,
        text="↩  בטל תוספת זמן",
        command=cancel_lock_extension,
        bg=COLORS["button"],
        fg=COLORS["muted"],
        disabledforeground="#64748b",
        font=("Segoe UI", 10),
        width=30,
        pady=9,
        bd=0,
        relief="flat",
        highlightthickness=1,
        highlightbackground=COLORS["border"],
        activebackground=COLORS["button_hover"],
        cursor="hand2",
        state="disabled",
    )
    cancel_extension_button.pack(fill="x")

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
