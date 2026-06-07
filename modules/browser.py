import subprocess
import time
import psutil
import pygetwindow as gw
from telegram import Update
from telegram.ext import ContextTypes

BROWSER_NAMES = {
    "chrome.exe": {"label": "Chrome"},
    "msedge.exe": {"label": "Edge"},
    "firefox.exe": {"label": "Firefox"},
    "opera.exe": {"label": "Opera"},
    "brave.exe": {"label": "Brave"},
    "vivaldi.exe": {"label": "Vivaldi"},
}


def _running_browsers() -> list[str]:
    running = []
    seen = set()
    for proc in psutil.process_iter(["name"]):
        try:
            name = (proc.info["name"] or "").lower()
            if name in BROWSER_NAMES and name not in seen:
                seen.add(name)
                running.append(BROWSER_NAMES[name]["label"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return running


def _get_browser_windows() -> list[str]:
    windows = []
    browser_keywords = [
        "chrome", "edge", "firefox", "opera", "brave", "vivaldi",
        "mozilla", "internet explorer",
    ]
    try:
        for title in gw.getAllTitles():
            lower_title = title.lower()
            if title.strip() and any(keyword in lower_title for keyword in browser_keywords):
                windows.append(title)
    except Exception:
        pass
    return windows


def _get_tabs_from_windows() -> list[str]:
    tabs = []
    suffixes = [
        " - Google Chrome",
        " - Microsoft Edge",
        " - Mozilla Firefox",
        " - Opera",
        " - Brave",
        " - Vivaldi",
    ]
    for window in _get_browser_windows():
        title = window
        for suffix in suffixes:
            if title.endswith(suffix):
                title = title[:-len(suffix)]
                break
        if title.strip():
            tabs.append(title.strip())
    return tabs


async def cmd_browsers(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    browsers = _running_browsers()
    if not browsers:
        await update.message.reply_text("🌐 Нет запущенных браузеров.")
        return

    lines = ["🌐 Запущенные браузеры:\n"]
    for browser in browsers:
        lines.append(f"• {browser}")
    await update.message.reply_text("\n".join(lines))


async def cmd_tabs(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    tabs = _get_tabs_from_windows()
    if not tabs:
        await update.message.reply_text(
            "🔍 Вкладки не найдены.\n\n"
            "Показываются заголовки окон браузеров. Полный список всех вкладок требует расширения браузера."
        )
        return

    lines = ["📑 Вкладки браузеров:\n"]
    for index, tab in enumerate(tabs, 1):
        title = tab[:60] + "…" if len(tab) > 60 else tab
        lines.append(f"{index}. {title}")

    await update.message.reply_text("\n".join(lines) + "\n\nИспользуйте /tab <N> для переключения.")


async def cmd_tab(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("Использование: /tab <номер>\nПример: /tab 2")
        return

    number = int(ctx.args[0])
    tabs = _get_tabs_from_windows()

    if number < 1 or number > len(tabs):
        await update.message.reply_text(f"❌ Вкладки #{number} нет. Всего вкладок: {len(tabs)}")
        return

    target_title = tabs[number - 1]
    try:
        windows = gw.getWindowsWithTitle(target_title)
        if not windows:
            windows = [window for window in gw.getAllWindows() if target_title[:20] in window.title]

        if windows:
            windows[0].activate()
            await update.message.reply_text(f"✅ Переключено на: {target_title[:50]}")
        else:
            await update.message.reply_text("❌ Не удалось активировать вкладку.")
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_closetab(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args or not ctx.args[0].isdigit():
        await update.message.reply_text("Использование: /closetab <номер>")
        return

    number = int(ctx.args[0])
    tabs = _get_tabs_from_windows()

    if number < 1 or number > len(tabs):
        await update.message.reply_text(f"❌ Вкладки #{number} нет.")
        return

    target_title = tabs[number - 1]
    try:
        import keyboard

        windows = gw.getWindowsWithTitle(target_title)
        if not windows:
            await update.message.reply_text("❌ Окно не найдено.")
            return

        windows[0].activate()
        time.sleep(0.3)
        keyboard.send("ctrl+w")
        await update.message.reply_text(f"✅ Вкладка закрыта: {target_title[:50]}")
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")


async def cmd_browserwindows(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    windows = _get_browser_windows()
    if not windows:
        await update.message.reply_text("🌐 Окна браузеров не найдены.")
        return

    browser_map = {
        "chrome": "Chrome",
        "edge": "Edge",
        "firefox": "Firefox",
        "opera": "Opera",
        "brave": "Brave",
        "vivaldi": "Vivaldi",
    }
    groups: dict[str, list[str]] = {}

    for window in windows:
        lower_window = window.lower()
        label = "Другой"
        for key, name in browser_map.items():
            if key in lower_window:
                label = name
                break
        groups.setdefault(label, []).append(window)

    lines = ["🗃 Окна браузеров:\n"]
    for browser, browser_windows in groups.items():
        for index, window in enumerate(browser_windows, 1):
            title = window[:55] + "…" if len(window) > 55 else window
            lines.append(f"• {browser} #{index}: {title}")

    await update.message.reply_text("\n".join(lines))


async def cmd_open(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    if not ctx.args:
        await update.message.reply_text("Использование: /open <url>\nПример: /open https://google.com")
        return

    url = ctx.args[0]
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        subprocess.Popen(
            ["cmd", "/c", "start", "", url],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        await update.message.reply_text(f"🌐 Открываю: {url}")
    except Exception as exc:
        await update.message.reply_text(f"❌ Ошибка: {exc}")
