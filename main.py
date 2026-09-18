import os
import sys
import tkinter as tk
from tkinter import messagebox, simpledialog

from PIL import Image, ImageDraw, ImageTk
import pystray
from pystray import Menu, MenuItem

from core.config_manager import load_config, save_config
from core.app_controller import AppController
from core.security import verify_password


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
    global tray_icon
    global controller

    root = tk.Tk()

    root.title("PC Locker")
    root.geometry("600x500")
    root.resizable(False, False)

    load_window_logo()

    title = tk.Label(
        root,
        text="PC LOCKER",
        font=("Arial", 30, "bold")
    )
    title.pack(pady=10)

    if window_logo_photo is not None:
        logo_label_photo = get_logo_for_label(150)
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

    update_ui()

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