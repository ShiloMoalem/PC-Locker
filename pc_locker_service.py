import os
import sys
import time
from datetime import datetime
from pathlib import Path

import servicemanager
import win32con
import win32process
import win32security
import win32service
import win32serviceutil
import win32ts

from core.config_manager import load_config_from
from core.scheduler import is_lock_time

SERVICE_NAME = "PC-LockerSvc"
GRACE_SECONDS = 12
ALIVE_SECONDS = 20
FORCE_COOLDOWN = 25

FORCE_TOOL = "PC-LockerForceLock.exe"
UI_EXE = "PC-Locker.exe"
TARGET_FILE = "service_target.txt"


class PCLockerService(win32serviceutil.ServiceFramework):
    _svc_name_ = SERVICE_NAME
    _svc_display_name_ = "PC-Locker Guard"
    _svc_description_ = (
        "Lockuje Ma-DaM per schedule; always windows locked "
        "even if the app process is killed."
    )

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.running = True
        self.last_force = 0.0
        self.odd_since = None

    @property
    def service_dir(self):
        if getattr(sys, "frozen", False):
            return Path(sys.executable).parent
        return Path(__file__).resolve().parent

    def log(self, message):
        entry = (
            f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
            f"{message}\n"
        )
        try:
            log_file = self.service_dir / "service.log"
            with open(
                log_file,
                "a",
                encoding="utf-8"
            ) as file:
                file.write(entry)

        except Exception:
            pass

    def target_app_dir(self):
        target_file = self.service_dir / TARGET_FILE

        try:
            home = target_file.read_text(
                encoding="utf-8"
            ).strip()
            path = Path(home) / "PC-Locker"
            if not path.exists():
                return None
            return path

        except Exception:
            return None

    def _fresh(self, marker, within):
        try:
            if not marker.exists():
                return False
            return (time.time() - marker.stat().st_mtime) <= within
        except Exception:
            return False

    def should_enforce(self):
        app_dir = self.target_app_dir()
        if app_dir is None:
            return False

        config = load_config_from(app_dir)

        if not config.get("enabled", False):
            return False

        if not is_lock_time(config):
            return False

        heartbeat = self._fresh(
            app_dir / "heartbeat.txt",
            ALIVE_SECONDS,
        )
        locked = self._fresh(
            app_dir / "locked.txt",
            ALIVE_SECONDS,
        )
        unlocked = self._fresh(
            app_dir / "unlocked.txt",
            ALIVE_SECONDS,
        )

        if heartbeat:
            if locked or unlocked:
                self.odd_since = None
                return False
            now = time.time()
            if self.odd_since is None:
                self.odd_since = now
            return (now - self.odd_since) > GRACE_SECONDS

        self.odd_since = None
        return True

    def launch_in_session(self, executable):
        session_id = win32ts.WTSGetActiveConsoleSessionId()

        if session_id == 0xFFFFFFFF:
            return False

        try:
            token = win32ts.WTSQueryUserToken(session_id)
            primary = win32security.DuplicateTokenEx(
                token,
                win32security.SecurityImpersonation,
                win32security.TOKEN_ALL_ACCESS,
                win32security.TokenPrimary,
                None,
            )
            win32security.SetTokenInformation(
                primary,
                win32security.TokenSessionId,
                (session_id,),
            )

            startup = win32process.STARTUPINFO()
            startup.dwFlags = win32con.STARTF_USESHOWWINDOW
            startup.wShowWindow = win32con.SW_HIDE

            win32process.CreateProcessAsUser(
                primary,
                None,
                f'"{executable}"',
                None,
                None,
                False,
                win32con.CREATE_UNICODE_ENVIRONMENT |
                win32con.CREATE_NO_WINDOW,
                None,
                self.service_dir.as_posix(),
                startup,
            )
            return True

        except Exception as error:
            self.log(f"launch failed {executable}: {error}")
            return False

    def enforce(self, app_dir):
        now = time.time()

        if (now - self.last_force) < FORCE_COOLDOWN:
            return

        self.last_force = now

        force_tool = self.service_dir / FORCE_TOOL
        heartbeat_ok = self._fresh(
            app_dir / "heartbeat.txt",
            ALIVE_SECONDS,
        )

        if not heartbeat_ok:
            self.launch_in_session(self.service_dir / UI_EXE)

            if force_tool.exists():
                self.launch_in_session(force_tool)
                self.log(
                    "ENFORCE: UI dead -> force workstation lock"
                )
            else:
                self.log(
                    "ENFORCE: UI dead but force tool missing"
                )
        else:
            self.log(
                "ENFORCE: UI alive without lock -> force lock"
            )
            if force_tool.exists():
                self.launch_in_session(force_tool)

    def run_watchdog(self):
        self.log("watchdog started")

        while self.running:
            try:
                app_dir = self.target_app_dir()
                if app_dir is not None and self.should_enforce():
                    self.enforce(app_dir)

            except Exception as error:
                self.log(f"error: {error}")

            time.sleep(5)

        self.log("watchdog stopped")

    def SvcStop(self):
        self.ReportServiceStatus(
            win32service.SERVICE_STOP_PENDING
        )
        self.running = False

    def SvcDoRun(self):
        servicemanager.LogMsg(
            servicemanager.EVENTLOG_INFORMATION_TYPE,
            servicemanager.PYS_SERVICE_STARTED,
            (self._svc_name_, ""),
        )
        self.run_watchdog()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        servicemanager.Initialize()
        servicemanager.PrepareToHostSingle(PCLockerService)
        servicemanager.StartServiceCtrlDispatcher()
    else:
        win32serviceutil.HandleCommandLine(PCLockerService)