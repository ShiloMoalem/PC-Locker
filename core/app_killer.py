import csv
import os
import subprocess
import sys
import threading


PROTECTED_NAMES = {
    "System",
    "Registry",
    "smss",
    "csrss",
    "wininit",
    "winlogon",
    "services",
    "lsass",
    "lsm",
    "svchost",
    "fontdrvhost",
    "dwm",
    "logonui",
    "sihost",
    "ctfmon",
    "explorer",
    "audiodg",
    "spoolsv",
    "SearchIndexer",
    "SearchHost",
    "taskhostw",
    "WmiPrvSE",
    "dllhost",
    "RuntimeBroker",
    "ShellExperienceHost",
    "StartMenuExperienceHost",
    "ApplicationFrameHost",
    "conhost",
    "OpenConsole",
    "WerFault",
    "CompatTelRunner",
}

SYSTEM_ROOT = os.environ.get("SystemRoot", r"C:\Windows").lower()

_KILL_BATCH_SIZE = 25


def _own_process_name():
    return os.path.basename(sys.executable).lower()


def _collect_processes():
    script = (
        "Get-CimInstance Win32_Process | "
        "Select-Object ProcessId,Name,ExecutablePath | "
        "ConvertTo-Csv -NoTypeInformation"
    )

    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except Exception:
        return []

    processes = []

    for row in csv.DictReader(result.stdout.splitlines()):
        try:
            processes.append(
                {
                    "pid": int(row["ProcessId"]),
                    "name": row["Name"] or "",
                    "path": row["ExecutablePath"] or "",
                }
            )
        except (KeyError, ValueError, TypeError):
            continue

    return processes


def _should_kill(process):
    pid = process["pid"]
    name = process["name"].lower()
    path = process["path"].lower()

    if pid <= 20:
        return False

    if not process["path"]:
        return False

    if name in PROTECTED_NAMES:
        return False

    if name == _own_process_name():
        return False

    if path.startswith(SYSTEM_ROOT):
        return False

    return True


def _kill_processes(pids):
    for start in range(0, len(pids), _KILL_BATCH_SIZE):
        chunk = pids[start:start + _KILL_BATCH_SIZE]

        args = ["taskkill", "/F", "/T"]
        for pid in chunk:
            args.append("/PID")
            args.append(str(pid))

        try:
            subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=15,
            )
        except Exception:
            pass


def close_all_applications():
    processes = _collect_processes()

    targets = [
        process["pid"]
        for process in processes
        if _should_kill(process)
    ]

    _kill_processes(targets)


def close_all_applications_async():
    threading.Thread(
        target=close_all_applications,
        daemon=True,
    ).start()