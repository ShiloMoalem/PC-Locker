import subprocess
import sys
from pathlib import Path


TASK_NAME = "PC-Locker"


def get_python_executable():
    project_dir = Path(__file__).resolve().parent.parent

    pythonw = project_dir / "venv" / "Scripts" / "pythonw.exe"

    if pythonw.exists():
        return pythonw

    return Path(sys.executable)


def get_main_script():
    return Path(__file__).resolve().parent.parent / "main.py"


def install_startup():
    python_executable = get_python_executable()
    main_script = get_main_script()

    command = (
        f'"{python_executable}" "{main_script}"'
    )

    result = subprocess.run(
        [
            "schtasks",
            "/Create",
            "/TN",
            TASK_NAME,
            "/SC",
            "ONLOGON",
            "/TR",
            command,
            "/RL",
            "HIGHEST",
            "/F"
        ],
        capture_output=True,
        text=True
    )

    return result.returncode == 0, result.stdout, result.stderr


def remove_startup():
    result = subprocess.run(
        [
            "schtasks",
            "/Delete",
            "/TN",
            TASK_NAME,
            "/F"
        ],
        capture_output=True,
        text=True
    )

    return result.returncode == 0


if __name__ == "__main__":
    success, stdout, stderr = install_startup()

    if success:
        print("PC-Locker startup installed successfully.")
    else:
        print("Failed to install startup.")
        print(stderr)