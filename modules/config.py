import os
from dotenv import load_dotenv

load_dotenv()


def _string(name: str, default: str = "", aliases: tuple[str, ...] = ()) -> str:
    for key in (name, *aliases):
        value = os.getenv(key)
        if value is not None:
            return value
    return default


def _integer(name: str, default: int, aliases: tuple[str, ...] = ()) -> int:
    value = _string(name, "", aliases)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _floating(name: str, default: float, aliases: tuple[str, ...] = ()) -> float:
    value = _string(name, "", aliases)
    if not value:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _boolean(name: str, default: bool = False, aliases: tuple[str, ...] = ()) -> bool:
    value = _string(name, "", aliases)
    if not value:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "y", "да"}


BOT_TOKEN = _string("BOT_TOKEN")
ADMIN_ID = _integer("ADMIN_ID", 0)
PASSWORD = os.getenv("WINPILOT_PASSWORD") or os.getenv("PASSWORD") or ""
SESSION_TIMEOUT = _integer("SESSION_TIMEOUT", 1800)

WOL_MAC = _string("WOL_MAC")
WOL_BROADCAST = _string("WOL_BROADCAST", "255.255.255.255")

PILOT_LOCK_ON_EXIT = _boolean("PILOT_LOCK_ON_EXIT", True)

SCREEN_VIDEO_SECONDS = _integer("SCREEN_VIDEO_SECONDS", 30)
SCREEN_VIDEO_MAX_SECONDS = _integer("SCREEN_VIDEO_MAX_SECONDS", 300)
SCREEN_VIDEO_FPS = _floating("SCREEN_VIDEO_FPS", 20.0)
TELEGRAM_MAX_FILE_MB = _integer("TELEGRAM_MAX_FILE_MB", 50)

CAMERA_VIDEO_SECONDS = _integer("CAMERA_VIDEO_SECONDS", 5)
CAMERA_VIDEO_MAX_SECONDS = _integer("CAMERA_VIDEO_MAX_SECONDS", 30)

WINDOWS_UNLOCK_PASSWORD = _string("WINDOWS_UNLOCK_PASSWORD")
ENABLE_KEYBOARD_UNLOCK = _boolean("ENABLE_KEYBOARD_UNLOCK", True)

KNOWN_APPS = {
    "chrome": _string("APP_CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    "edge": _string("APP_EDGE", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    "firefox": _string("APP_FIREFOX", r"C:\Program Files\Mozilla Firefox\firefox.exe"),
    "opera": _string("APP_OPERA", r"C:\Users\{USERNAME}\AppData\Local\Programs\Opera\launcher.exe"),
    "telegram": _string("APP_TELEGRAM", r"C:\Users\{USERNAME}\AppData\Roaming\Telegram Desktop\Telegram.exe"),
    "discord": _string("APP_DISCORD", r"C:\Users\{USERNAME}\AppData\Local\Discord\Update.exe"),
    "spotify": _string("APP_SPOTIFY", r"C:\Users\{USERNAME}\AppData\Roaming\Spotify\Spotify.exe"),
    "steam": _string("APP_STEAM", r"C:\Program Files (x86)\Steam\Steam.exe"),
    "notepad": _string("APP_NOTEPAD", "notepad.exe"),
    "explorer": _string("APP_EXPLORER", "explorer.exe"),
    "taskmgr": _string("APP_TASKMGR", "taskmgr.exe"),
    "calc": _string("APP_CALC", "calc.exe"),
    "mspaint": _string("APP_MSPAINT", "mspaint.exe"),
    "code": _string("APP_CODE", r"C:\Users\{USERNAME}\AppData\Local\Programs\Microsoft VS Code\Code.exe"),
}
