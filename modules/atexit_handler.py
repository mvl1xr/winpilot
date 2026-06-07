import atexit
import ctypes
import logging
import signal
from modules.config import PILOT_LOCK_ON_EXIT

log = logging.getLogger("WinPilot")
_lock_on_exit = PILOT_LOCK_ON_EXIT
_locked_once = False
_installed = False


def set_lock_on_exit(enabled: bool) -> None:
    global _lock_on_exit
    _lock_on_exit = enabled


def get_lock_on_exit() -> bool:
    return _lock_on_exit


def lock_workstation() -> None:
    ctypes.windll.user32.LockWorkStation()


def lock_on_exit() -> None:
    global _locked_once
    if not _lock_on_exit or _locked_once:
        return
    _locked_once = True
    try:
        log.info("Locking workstation on WinPilot exit")
        lock_workstation()
    except Exception as exc:
        log.error("Lock on exit failed: %s", exc)


def _signal_handler(signum, frame):
    lock_on_exit()
    raise SystemExit(0)


def _console_handler(event):
    lock_on_exit()
    return False


def _install_console_handler() -> None:
    try:
        handler_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)
        handler = handler_type(_console_handler)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(handler, True)
        globals()["_console_handler_ref"] = handler
    except Exception as exc:
        log.warning("Console close handler not installed: %s", exc)


def install_exit_lock_handlers() -> None:
    global _installed
    if _installed:
        return
    _installed = True
    atexit.register(lock_on_exit)
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, _signal_handler)
    _install_console_handler()
