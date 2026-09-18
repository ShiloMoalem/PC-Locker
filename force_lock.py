import ctypes
import sys

import win32con
import win32process
import win32security
import win32ts


def launch_in_session(command_line):
    session_id = win32ts.WTSGetActiveConsoleSessionId()

    if session_id == 0xFFFFFFFF:
        return False

    try:
        token = win32ts.WTSQueryUserToken(session_id)

    except Exception:
        return False

    try:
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
            command_line,
            None,
            None,
            False,
            win32con.CREATE_UNICODE_ENVIRONMENT |
            win32con.CREATE_NO_WINDOW,
            None,
            None,
            startup,
        )
        return True

    except Exception:
        return False


def main():
    ctypes.windll.user32.LockWorkStation()


if __name__ == "__main__":
    main()
    sys.exit(0)