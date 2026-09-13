import tkinter as tk
from tkinter import messagebox, simpledialog

from core.config_manager import load_config, save_config
from core.app_controller import AppController


def enable_system():
    config = load_config()
    config["enabled"] = True
    save_config(config)

    update_ui()


def disable_system():
    password = simpledialog.askstring(
        "אימות נדרש",
        "הזן סיסמה כדי לכבות את המערכת:",
        show="•",
        parent=root
    )

    if password is None:
        return

    config = load_config()

    if password != str(config["password"]):
        messagebox.showerror(
            "גישה נדחתה",
            "הסיסמה שגויה.",
            parent=root
        )
        return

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

    root = tk.Tk()

    root.title("PC Locker")
    root.geometry("600x450")
    root.resizable(False, False)

    title = tk.Label(
        root,
        text="PC LOCKER",
        font=("Arial", 30, "bold")
    )
    title.pack(pady=30)

    mode_label = tk.Label(
        root,
        text="",
        font=("Arial", 20, "bold")
    )
    mode_label.pack(pady=10)

    status_label = tk.Label(
        root,
        text="בודק...",
        font=("Arial", 16)
    )
    status_label.pack(pady=15)

    enable_button = tk.Button(
        root,
        text="🟢 הפעל מערכת",
        command=enable_system,
        font=("Arial", 16),
        width=20,
        pady=8
    )
    enable_button.pack(pady=8)

    disable_button = tk.Button(
        root,
        text="🔴 כבה מערכת",
        command=disable_system,
        font=("Arial", 16),
        width=20,
        pady=8
    )
    disable_button.pack(pady=8)

    update_ui()

    controller = AppController(
        root,
        update_status
    )

    controller.start()

    root.mainloop()


if __name__ == "__main__":
    main()